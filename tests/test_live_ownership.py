"""Single-row loss, takeover and first use through the offline operator paths."""

import io
import json
import sys
import unittest
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import Mock, patch

import boto3
from botocore.exceptions import ClientError
from moto import mock_aws

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import live_ownership as ownership  # noqa: E402
import live_retention as retention  # noqa: E402
import live_window as live  # noqa: E402


class LiveOwnershipTests(unittest.TestCase):
    def setUp(self):
        aws = mock_aws()
        aws.start()
        self.addCleanup(aws.stop)
        self.db = boto3.client(
            "dynamodb", region_name="us-east-1", aws_access_key_id="test", aws_secret_access_key="test"
        )
        self.db.create_table(
            TableName="control",
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        self.c = object.__new__(live.Controller)
        self.c.config = {
            "table": "control",
            "bucket": "test-bucket",
            "state_machine": "test:stateMachine:control",
            "project": "control",
        }
        self.owners = self.c.ownership = ownership.OwnerLedger(self.db, "control")
        self.states, self.s3, self.builds = Mock(), Mock(), Mock()
        self.c.clients = {"stepfunctions": self.states, "s3": self.s3, "codebuild": self.builds}
        self.controls = Mock()
        self.c.verify = self.controls  # type: ignore[method-assign]
        self.jobs: dict[str, dict[str, Any]] = {}
        self.states.list_executions.side_effect = lambda **kw: {
            "executions": [
                {"executionArn": arn}
                for arn, job in reversed(self.jobs.items())
                if job["status"] == kw.get("statusFilter", job["status"])
            ][:1]
        }

        def describe(executionArn):
            if executionArn not in self.jobs:
                raise ClientError({"Error": {"Code": "ExecutionDoesNotExist"}}, "DescribeExecution")
            return self.jobs[executionArn]

        def start(stateMachineArn, name, input):
            arn = stateMachineArn.replace(":stateMachine:", ":execution:") + ":" + name
            if arn in self.jobs:
                raise ClientError({"Error": {"Code": "ExecutionAlreadyExists"}}, "StartExecution")
            self.jobs[arn] = {"status": "RUNNING", "input": input}

        self.states.describe_execution.side_effect = describe
        self.states.start_execution.side_effect = start
        self.callback = {
            "TableName": "control",
            "Key": {"id": {"S": "dev-owner"}},
            "UpdateExpression": "SET callback_token = :token",
            "ConditionExpression": "generation = :generation AND #owner = :execution AND #stop = :no",
            "ExpressionAttributeNames": {"#owner": "execution", "#stop": "stop"},
            "ExpressionAttributeValues": {
                ":generation": {"S": "{% $states.input.operation %}"},
                ":no": {"Bool": False},
                ":token": {"S": "{% $states.context.Task.Token %}"},
                ":execution": {"S": "{% $states.context.Execution.Id %}"},
            },
        }
        self.states.describe_state_machine.side_effect = lambda **kw: {
            "definition": json.dumps(
                {
                    "States": {
                        "AwaitPark": {
                            "Resource": "arn:aws:states:::aws-sdk:dynamodb:updateItem.waitForTaskToken",
                            "Arguments": self.callback,
                        }
                    }
                }
            )
        }
        self.s3.list_object_versions.return_value = {"IsTruncated": False}
        self.s3.put_object.return_value = {"VersionId": "v1"}
        self.builds.get_paginator.return_value.paginate.return_value = [{"ids": []}]
        self.bundle = self.enterContext(patch.object(live, "bundle", return_value=(b"source", "revision")))

    def begin(self):
        self.c.initialize_ownership()
        live.start(self.c, "2h", "observation")
        return self.c.ledger()

    def register(self, item, token):
        return self.db.update_item(
            TableName="control",
            Key=ownership.GUARD,
            UpdateExpression=self.callback["UpdateExpression"],
            ConditionExpression=self.callback["ConditionExpression"],
            ExpressionAttributeNames=self.callback["ExpressionAttributeNames"],
            ExpressionAttributeValues={
                ":generation": item["generation"],
                ":execution": item["execution"],
                ":no": {"BOOL": False},
                ":token": {"S": token},
            },
        )

    def test_lost_or_rewound_record_blocks_start_park_prune_and_callbacks(self):
        self.c.initialize_ownership()
        unused, _ = self.owners.records()
        live.start(self.c, "2h", "observation")
        active, guard = self.owners.records()
        self.register(active, "private")
        self.c.update(active["generation"]["S"], {"stop": True})
        stopped, stopped_guard = self.owners.records()
        for label, row, witness in [
            ("lost owner", {}, stopped_guard),
            ("lost guard", stopped, {}),
            ("predecessor", unused, stopped_guard),
            ("old stop flag", active, stopped_guard),
            ("rewound guard", stopped, guard),
            ("rewritten phase", {**stopped, "phase": {"S": "parked"}}, stopped_guard),
        ]:
            with self.subTest(label):
                for key, item in [(ownership.KEY, row), (ownership.GUARD, witness)]:
                    if item:
                        self.db.put_item(TableName="control", Item=item)
                    else:
                        self.db.delete_item(TableName="control", Key=key)
                for action in [
                    lambda: live.start(self.c, "2h", "observation"),
                    lambda: live.request_park(self.c),
                    lambda: retention.preview(self.c),
                    lambda: self.c.initialize_ownership(),
                ]:
                    with self.assertRaises(ownership.OwnershipError):
                        action()
        self.states.start_execution.assert_called_once()
        self.states.send_task_success.assert_not_called()
        self.s3.put_object.assert_called_once()
        self.s3.delete_object.assert_not_called()

    def test_conditional_claims_and_stop_registration_are_atomic(self):
        self.c.initialize_ownership()
        before = self.c.ledger()
        live.start(self.c, "2h", "observation")
        item = self.c.ledger()
        with self.assertRaises(ownership.OwnerChanged):
            self.owners.commit(before, {**item, "generation": {"S": "loser"}})
        self.assertEqual(self.c.ledger(), item)
        with self.assertRaises(ClientError) as wrong_owner:
            self.register({**item, "execution": {"S": "another-execution"}}, "foreign-token")
        self.assertEqual(wrong_owner.exception.response["Error"]["Code"], "ConditionalCheckFailedException")
        self.register(item, "early-stop")
        self.assertEqual(live.request_park(self.c)["execution"], item["execution"]["S"])
        self.states.send_task_success.assert_called_once_with(taskToken="early-stop", output="{}")
        with self.assertRaises(ClientError) as late:
            self.register(item, "late")
        self.assertEqual(late.exception.response["Error"]["Code"], "ConditionalCheckFailedException")

    def test_an_archived_parked_owner_cannot_hide_a_new_running_window(self):
        first = self.begin()
        self.c.update(first["generation"]["S"], {"stop": True, "phase": "parked"})
        self.jobs[first["execution"]["S"]]["status"] = "SUCCEEDED"
        prior, _ = self.owners.records()
        with patch.object(live, "try_closeout", return_value={"status": "closed"}):
            second = live.start(self.c, "2h", "observation")
        self.assertEqual(self.jobs[second["execution"]]["status"], "RUNNING")
        self.db.put_item(TableName="control", Item=prior)
        with self.assertRaises(ownership.OwnershipError):
            live.start(self.c, "2h", "observation")
        with self.assertRaises(ownership.OwnershipError):
            live.request_park(self.c)
        self.assertEqual(self.states.start_execution.call_count, 2)

    def test_lost_current_callback_keeps_stop_and_deadline_owned(self):
        item = self.begin()
        _, before_token = self.owners.records()
        self.register(item, "current")
        self.db.put_item(TableName="control", Item=before_token)
        result = live.request_park(self.c)
        self.assertEqual(result["execution"], item["execution"]["S"])
        self.assertIn("deadline", result["detail"])
        current = self.c.ledger()
        self.assertTrue(current["stop"]["BOOL"])
        self.assertEqual(current["cleanup_at"], item["cleanup_at"])
        self.states.send_task_success.assert_not_called()
        self.states.start_execution.assert_called_once()

    def test_lost_guard_stops_an_approved_prune_before_the_next_deletion(self):
        self.begin()
        op = "c" * 32
        keys = [
            {"key": f"bundles/{op}-{'a' * 64}.zip", "version": "v1"},
            {"key": f"evidence/{op}/receipt-{'b' * 32}.json", "version": "v2"},
        ]
        now = live.utc()
        manifest = {
            "schema": 1,
            "bucket": self.c.config["bucket"],
            "operation": op,
            "execution": "test:execution:control:" + op,
            "closed_at": (now - retention.RETENTION).isoformat(),
            "outcome": "observation_complete",
            "receipt": keys[1],
            "objects": keys,
        }
        self.s3.get_paginator.return_value.paginate.return_value = [
            {"Versions": [{"Key": f"closeouts/{op}.json", "VersionId": "receipt"}]}
        ]
        self.s3.get_object.side_effect = lambda **kw: {"Body": io.BytesIO(json.dumps(manifest).encode())}
        plan = retention.preview(self.c, now)
        self.assertEqual(plan["sessions"][0]["objects"], keys)
        self.s3.delete_object.side_effect = lambda **kw: self.db.delete_item(TableName="control", Key=ownership.GUARD)
        self.s3.head_object.side_effect = ClientError({"Error": {"Code": "404"}}, "HeadObject")
        with self.assertRaises(ownership.OwnershipError):
            retention.prune(self.c, plan, retention.digest(plan), now)
        self.s3.delete_object.assert_called_once_with(
            Bucket=self.c.config["bucket"], Key=keys[0]["key"], VersionId="v1"
        )

    def test_missing_parked_execution_needs_its_own_closeout_and_pinned_source(self):
        item = self.begin()
        item = self.c.update(item["generation"]["S"], {"stop": True, "phase": "parked"})
        self.jobs.clear()
        self.s3.get_paginator.return_value.paginate.return_value = []
        with self.assertRaisesRegex(live.Refused, "closeout is unverified"):
            live.request_park(self.c)
        op = item["generation"]["S"]
        payload = json.loads(item["input"]["S"])
        pinned = {"key": payload["source"].split("/", 1)[1], "version": payload["version"]}
        receipt = {"key": f"evidence/{op}/receipt-{'a' * 32}.json", "version": "receipt"}
        manifest = {
            "schema": 1,
            "bucket": self.c.config["bucket"],
            "operation": op,
            "execution": item["execution"]["S"],
            "closed_at": live.stamp(live.utc()),
            "outcome": "observation_complete",
            "receipt": receipt,
            "objects": [pinned, receipt],
        }
        self.s3.get_paginator.return_value.paginate.return_value = [
            {"Versions": [{"Key": f"closeouts/{op}.json", "VersionId": "v1"}]}
        ]
        self.s3.get_object.side_effect = lambda **kw: {"Body": io.BytesIO(json.dumps(manifest).encode())}
        self.assertEqual(live.request_park(self.c)["status"], "parked")
        with patch.dict(pinned, version="another-version"), self.assertRaisesRegex(live.Refused, "pinned source"):
            live.request_park(self.c)

    def test_only_exact_reserved_name_and_bytes_can_resume(self):
        item = self.begin()
        arn = item["execution"]["S"]
        self.jobs.clear()  # crash after the transaction and before submission
        self.states.start_execution.reset_mock()
        self.assertEqual(live.start(self.c, "2h", "observation")["execution"], arn)
        self.states.start_execution.assert_called_once_with(
            stateMachineArn=self.c.config["state_machine"], name=arn.rsplit(":", 1)[1], input=item["input"]["S"]
        )
        self.jobs[arn]["input"] = " " + item["input"]["S"]
        with self.assertRaisesRegex(live.Refused, "input differs"):
            live.start(self.c, "2h", "observation")
        with self.assertRaisesRegex(live.Refused, "input differs"):
            live.request_park(self.c)
        self.states.send_task_success.assert_not_called()

    def test_ready_requires_running_owner_and_usable_time_after_physical_readback(self):
        item = self.begin()
        op, arn = item["generation"]["S"], item["execution"]["S"]
        self.c.update(op, {"phase": "live"})
        self.assertEqual(live.wait_for(self.c, terminal=False, expected_execution=arn)["status"], "ready")
        with patch.dict(self.jobs[arn], status="FAILED"), self.assertRaisesRegex(live.Refused, "FAILED"):
            live.wait_for(self.c, terminal=False, expected_execution=arn)
        with (
            patch.object(live, "utc", return_value=retention.timestamp(item["cleanup_at"]["S"])),
            self.assertRaisesRegex(live.Refused, "expired"),
        ):
            live.wait_for(self.c, terminal=False, expected_execution=arn)
        self.controls.side_effect = lambda phase: self.c.update(op, {"stop": True})
        with self.assertRaisesRegex(live.Refused, "owner changed"):
            live.wait_for(self.c, terminal=False, expected_execution=arn)

    def test_park_honors_unsubmitted_reservation_with_stop_already_set(self):
        item = self.begin()
        self.jobs.clear()
        self.states.start_execution.reset_mock()
        arn = live.request_park(self.c)["execution"]
        self.assertEqual(arn, item["execution"]["S"])
        self.states.start_execution.assert_called_once_with(
            stateMachineArn=self.c.config["state_machine"], name=item["generation"]["S"], input=item["input"]["S"]
        )
        self.assertTrue(self.c.ledger()["stop"]["BOOL"])
        with patch.dict("os.environ", LIVE_EXECUTION=arn), self.assertRaisesRegex(live.Refused, "stop requested"):
            self.c.owner(item["generation"]["S"], enabling=True)

    def test_terminal_owner_transfers_only_to_parking_with_original_bundle(self):
        item = self.begin()
        self.register(item, "old-token")
        job = self.jobs[item["execution"]["S"]]
        with patch.dict(job, status="PENDING_REDRIVE"), self.assertRaisesRegex(live.Refused, "confirmed terminal"):
            live.request_park(self.c)
        job["status"] = "FAILED"
        result = live.request_park(self.c)
        current = self.c.ledger()
        self.assertNotEqual(result["execution"], item["execution"]["S"])
        self.assertEqual(json.loads(current["input"]["S"]), {**json.loads(item["input"]["S"]), "action": "park"})
        self.assertEqual(current["generation"], item["generation"])
        self.assertNotIn("callback_token", current)
        self.states.send_task_success.assert_not_called()
        with self.assertRaises(live.Refused):
            self.c.update(item["generation"]["S"], {"phase": "live"}, expected_execution=item["execution"]["S"])

    def test_expired_reservation_cannot_reactivate(self):
        item = self.begin()
        self.c.update(item["generation"]["S"], {"reserved_at": live.stamp(live.utc() - timedelta(days=91))})
        self.jobs.clear()
        with self.assertRaisesRegex(live.Refused, "parking-only"):
            live.start(self.c, "2h", "observation")
        recovery = live.request_park(self.c)
        self.assertNotEqual(recovery["execution"], item["execution"]["S"])
        self.assertEqual(json.loads(self.jobs[recovery["execution"]]["input"])["action"], "park")

    def test_unused_or_parked_controls_require_independent_idle_work(self):
        self.c.initialize_ownership()
        self.jobs["another"] = {"status": "RUNNING"}
        for action in [lambda: live.start(self.c, "2h", "observation"), lambda: live.request_park(self.c)]:
            with self.assertRaisesRegex(live.Refused, "workflow"):
                action()
        self.jobs.clear()
        self.builds.get_paginator.return_value.paginate.return_value = [{"ids": []}, {"ids": ["older-build"]}]
        for result in [
            {"builds": [{"id": "older-build", "buildComplete": False}]},
            {"builds": [], "buildsNotFound": ["older-build"]},
        ]:
            self.builds.batch_get_builds.return_value = result
            with self.assertRaisesRegex(live.Refused, "build"):
                live.request_park(self.c)
        self.builds.batch_get_builds.return_value = {"builds": [{"id": "older-build", "buildComplete": True}]}
        self.assertEqual(live.request_park(self.c)["status"], "parked")
        self.bundle.assert_not_called()

    def test_first_use_rejects_old_definition_or_any_retained_history(self):
        with patch.dict(self.callback, Key=ownership.KEY), self.assertRaisesRegex(live.Refused, "callback workflow"):
            self.c.initialize_ownership()
        for prefix in ("bundles/", "evidence/", "closeouts/"):
            with self.subTest(prefix):
                self.s3.list_object_versions.side_effect = lambda Bucket, Prefix, MaxKeys, selected=prefix: {
                    "IsTruncated": False,
                    "DeleteMarkers": [{"Key": "old"}] if Prefix == selected else [],
                }
                with self.assertRaisesRegex(live.Refused, "retained control history"):
                    self.c.initialize_ownership()
        self.assertEqual(self.owners.records(), ({}, {}))
        self.jobs["old"] = {"status": "SUCCEEDED"}
        with self.assertRaisesRegex(live.Refused, "previously used"):
            self.c.initialize_ownership()

    def test_parked_legacy_adoption_requires_exact_execution_and_bundle(self):
        item = self.begin()
        arn = item["execution"]["S"]
        raw = {**item, "phase": {"S": "parked"}, "stop": {"BOOL": True}, "callback_token": {"S": "legacy-secret"}}
        del raw["owner_revision"]
        self.db.put_item(TableName="control", Item=raw)
        self.db.delete_item(TableName="control", Key=ownership.GUARD)
        finished = live.utc()
        self.jobs[arn].update(status="SUCCEEDED", stopDate=finished)
        source = json.loads(raw["input"]["S"])["source"].split("/", 1)[1]
        version = {"Key": source, "VersionId": "v1", "LastModified": finished - timedelta(hours=1)}
        pages = self.s3.get_paginator.return_value.paginate
        for versions in [
            [],
            [{**version, "VersionId": "wrong"}],
            [version, {**version, "Key": "bundles/orphan", "LastModified": finished}],
        ]:
            pages.return_value = [{"Versions": versions}]
            with self.assertRaisesRegex(live.Refused, "bundle history"):
                self.c.initialize_ownership()
        pages.return_value = [{"Versions": [version]}]
        wrong = "test:execution:control:foreign"
        with patch.dict(self.jobs, {wrong: self.jobs[arn]}):
            self.db.put_item(TableName="control", Item={**raw, "execution": {"S": wrong}})
            with self.assertRaisesRegex(live.Refused, "original input"):
                self.c.initialize_ownership()
        self.db.put_item(TableName="control", Item=raw)
        with (
            patch.dict(self.jobs[arn], input=" " + raw["input"]["S"]),
            self.assertRaisesRegex(live.Refused, "original input"),
        ):
            self.c.initialize_ownership()
        self.assertEqual(self.c.initialize_ownership()["status"], "initialized")
        self.assertNotIn("callback_token", self.c.ledger())
        self.assertEqual(self.c.ledger()["execution"], item["execution"])
        self.assertEqual(self.c.initialize_ownership()["status"], "already_initialized")
