"""Transactional ownership checks for the supervised dev live-window controller."""

from __future__ import annotations

import time
import uuid
from typing import Any

from botocore.exceptions import ClientError
from live_retention import digest

KEY = {"id": {"S": "dev"}}
GUARD = {"id": {"S": "dev-owner"}}
OWNER_FIELDS = ("generation", "execution", "stop")


class OwnershipError(ValueError):
    """A safe-to-display ownership refusal."""


class OwnerChanged(OwnershipError):
    """Another writer won the conditional ownership transaction."""


def guard_fields(row: dict[str, Any]) -> dict[str, Any]:
    return {"digest": {"S": digest(row)}, **{field: row[field] for field in OWNER_FIELDS if field in row}}


def checked(row: dict[str, Any], guard: dict[str, Any]) -> dict[str, Any]:
    if (
        not row.get("owner_revision", {}).get("S")
        or "callback_token" in row
        or {k: v for k, v in guard.items() if k != "callback_token"} != {**GUARD, **guard_fields(row)}
    ):
        raise OwnershipError("live ownership is unverified; follow the uncertain-ownership recovery runbook")
    return {**row, **({"callback_token": guard["callback_token"]} if "callback_token" in guard else {})}


class OwnerLedger:
    def __init__(self, db: Any, table: str):
        self.db = db
        self.table = table

    def records(self) -> tuple[dict[str, Any], dict[str, Any]]:
        reads = [{"Get": {"TableName": self.table, "Key": key}} for key in (KEY, GUARD)]
        delays = iter((0.05, 0.1, 0.2))
        while True:
            try:
                result = self.db.transact_get_items(TransactItems=reads)
                break
            except ClientError as error:
                # Some SDK responses omit per-item reasons. A bounded retry of
                # the complete read is safe even for an unclassified cancellation.
                reasons = {r.get("Code") for r in error.response.get("CancellationReasons", [])}
                delay = next(delays, None)
                if (
                    error.response["Error"]["Code"] != "TransactionCanceledException"
                    or reasons - {"None", "TransactionConflict"}
                    or delay is None
                ):
                    raise
                time.sleep(delay)
        row, guard = result["Responses"]
        return row.get("Item", {}), guard.get("Item", {})

    def read(self) -> dict[str, Any]:
        return checked(*self.records())

    def _update(
        self, key: dict[str, Any], values: dict[str, Any], remove: set[str], expected: dict[str, Any]
    ) -> dict[str, Any]:
        # None in a condition means the attribute must be absent. Every actual
        # value in these requests is a DynamoDB AttributeValue.
        names = {field: f"#n{i}" for i, field in enumerate(sorted(values.keys() | remove | expected.keys()))}
        args = {f":v{i}": value for i, value in enumerate(values.values())}
        expression = "SET " + ", ".join(f"{names[field]} = :v{i}" for i, field in enumerate(values))
        if remove:
            expression += " REMOVE " + ", ".join(names[field] for field in sorted(remove))
        conditions = []
        for i, (field, value) in enumerate(expected.items()):
            if value is None:
                conditions.append(f"attribute_not_exists({names[field]})")
            else:
                conditions.append(f"{names[field]} = :e{i}")
                args[f":e{i}"] = value
        return {
            "Update": {
                "TableName": self.table,
                "Key": key,
                "UpdateExpression": expression,
                "ConditionExpression": " AND ".join(conditions),
                "ExpressionAttributeNames": {alias: field for field, alias in names.items()},
                "ExpressionAttributeValues": args,
            }
        }

    def commit(self, previous: dict[str, Any], desired: dict[str, Any], *, initialize: bool = False) -> None:
        old = dict(previous)
        if not initialize:
            old.pop("callback_token", None)  # read() joined this from the guard
        row = {k: v for k, v in desired.items() if k != "callback_token"}
        row["owner_revision"] = {"S": uuid.uuid4().hex}
        changes = {k: v for k, v in row.items() if k != "id" and old.get(k) != v}
        if initialize:
            expected = {**old, "owner_revision": None} if old else {"id": None}
            guard_expected: dict[str, Any] = {"id": None}
        else:
            expected = old
            guard_expected = {"digest": guard_fields(old)["digest"]}
        fields = guard_fields(row)
        clear = set(OWNER_FIELDS) - fields.keys()
        if initialize or old.get("execution") != row.get("execution"):
            clear.add("callback_token")
        try:
            self.db.transact_write_items(
                TransactItems=[
                    self._update(KEY, changes, old.keys() - row.keys(), expected),
                    self._update(GUARD, fields, clear, guard_expected),
                ]
            )
        except ClientError as error:
            reasons = error.response.get("CancellationReasons", [])
            if error.response["Error"]["Code"] == "TransactionCanceledException" and any(
                reason.get("Code") in {"ConditionalCheckFailed", "TransactionConflict"} for reason in reasons
            ):
                raise OwnerChanged("ownership changed during the transaction; recheck the current owner") from error
            raise
