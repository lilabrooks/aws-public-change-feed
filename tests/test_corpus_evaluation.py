import hashlib
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate_corpus as harness  # noqa: E402

from aws_public_change_feed.announcements import (  # noqa: E402
    MAX_SUMMARY_CHARACTERS,
    MAX_TITLE_CHARACTERS,
    TRUNCATION_MARKER,
    sanitize,
)
from aws_public_change_feed.corpus import (  # noqa: E402
    CorpusItem,
    ExpectedMatch,
    Override,
    Threshold,
    Thresholds,
    load_corpus,
    load_thresholds,
)
from aws_public_change_feed.evaluation import Score, evaluate_corpus, format_report  # noqa: E402
from aws_public_change_feed.matching import (  # noqa: E402
    Announcement,
    load_risk_rules,
    load_services,
    match_announcement,
)
from aws_public_change_feed.normalize import normalize_text  # noqa: E402

CORPUS_PATH = ROOT / "corpus/announcements.json"
THRESHOLDS_PATH = ROOT / "corpus/thresholds.json"
PRODUCTION_POLICY_EVIDENCE_PATH = ROOT / "docs/evidence/production-policy.md"


BASE_ITEM = CorpusItem(
    id="example",
    provenance="synthetic",
    category="positive",
    canonical_url="https://corpus.invalid/synthetic/example",
    title="Amazon EKS announces end of support for a version",
    summary="",
    expected_matches=(ExpectedMatch("eks", "end-of-support"),),
)


def item(**overrides):
    return replace(BASE_ITEM, **overrides)


class ScoreTests(unittest.TestCase):
    def test_rates_are_undefined_rather_than_zero_when_nothing_applies(self):
        self.assertIsNone(Score().precision)
        self.assertIsNone(Score().recall)

    def test_rates_are_computed_from_counts(self):
        score = Score(true_positives=3, false_positives=1, false_negatives=1)
        precision = score.precision
        recall = score.recall
        assert precision is not None and recall is not None
        self.assertAlmostEqual(precision, 0.75)
        self.assertAlmostEqual(recall, 0.75)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        with (ROOT / "examples/config.yaml").open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        self.services = load_services(configuration)
        self.rules = load_risk_rules(configuration)
        self.thresholds = Thresholds(global_threshold=Threshold(0.95, 0.8))

    def evaluate(self, items, thresholds=None):
        return evaluate_corpus(items, self.services, self.rules, thresholds or self.thresholds)

    def test_a_correct_match_scores_as_a_true_positive(self):
        report = self.evaluate([item()])
        self.assertEqual(report.overall.true_positives, 1)
        self.assertTrue(report.passed)

    def test_an_unexpected_match_scores_as_a_false_positive(self):
        report = self.evaluate([item(expected_matches=())])
        self.assertEqual(report.overall.false_positives, 1)
        self.assertFalse(report.passed)
        self.assertIn("precision", report.failures[0])

    def test_a_missed_match_scores_as_a_false_negative(self):
        report = self.evaluate(
            [
                item(
                    id="silent",
                    title="Amazon EKS improves cluster startup",
                    expected_matches=(ExpectedMatch("eks", "end-of-support"),),
                )
            ]
        )
        self.assertEqual(report.overall.false_negatives, 1)
        self.assertFalse(report.passed)
        self.assertIn("recall", report.failures[0])

    def test_wrong_risk_type_counts_as_both_error_kinds(self):
        report = self.evaluate([item(expected_matches=(ExpectedMatch("eks", "security"),))])
        self.assertEqual(report.overall.false_positives, 1)
        self.assertEqual(report.overall.false_negatives, 1)

    def test_provenance_counts_are_reported(self):
        report = self.evaluate([item(), item(id="real", provenance="historical")])
        self.assertEqual((report.historical_count, report.synthetic_count), (1, 1))

    def test_a_pair_below_the_floor_does_not_gate_without_an_override(self):
        # ADR-018 gates on the global figures; per-pair rates are recorded.
        items = [item(id=f"positive-{index}") for index in range(20)]
        items.append(
            item(
                id="missed",
                title="Amazon RDS improves failover",
                expected_matches=(ExpectedMatch("rds", "end-of-support"),),
            )
        )
        report = self.evaluate(items)
        rds_outcome = next(outcome for outcome in report.pairs if outcome.pair == ("rds", "end-of-support"))
        self.assertFalse(rds_outcome.meets_thresholds)
        self.assertFalse(rds_outcome.is_gating)
        self.assertTrue(report.passed)

    def test_an_override_makes_its_pair_gate(self):
        items = [item(id=f"positive-{index}") for index in range(20)]
        items.append(
            item(
                id="missed",
                title="Amazon RDS improves failover",
                expected_matches=(ExpectedMatch("rds", "end-of-support"),),
            )
        )
        thresholds = Thresholds(
            global_threshold=Threshold(0.95, 0.8),
            overrides=(Override("rds", "end-of-support", 0.95, 0.8, "critical pair"),),
        )
        report = self.evaluate(items, thresholds)
        self.assertFalse(report.passed)
        self.assertIn("rds/end-of-support", report.failures[0])

    def test_report_records_the_figures_promotion_must_capture(self):
        text = format_report(self.evaluate([item()]))
        self.assertIn("overall: precision", text)
        self.assertIn("per service and risk type:", text)
        self.assertIn("approved thresholds:", text)


class CommittedCorpusTests(unittest.TestCase):
    def test_evaluator_defaults_to_the_dev_policy_relative_to_root(self):
        args = harness.parse_args([])
        self.assertEqual(args.config, Path("config/dev.yaml"))

    def test_corpus_passes_its_schema(self):
        self.assertEqual(harness.validate_document(CORPUS_PATH, ROOT / "schemas/corpus.schema.json"), [])

    def test_thresholds_pass_their_schema(self):
        self.assertEqual(harness.validate_document(THRESHOLDS_PATH, ROOT / "schemas/corpus-thresholds.schema.json"), [])

    def test_committed_thresholds_match_the_accepted_decision(self):
        thresholds = load_thresholds(THRESHOLDS_PATH)
        self.assertEqual(thresholds.global_threshold.min_precision, 0.95)
        self.assertEqual(thresholds.global_threshold.min_recall, 0.80)

    def test_production_policy_record_matches_its_exact_inputs_and_pair_evidence(self):
        evidence = PRODUCTION_POLICY_EVIDENCE_PATH.read_text(encoding="utf-8")
        revisions = [section for section in evidence.split("\n## ") if section.startswith(("Accepted ", "Proposed "))]
        self.assertTrue(revisions, "the evidence record must contain a policy revision")
        current = revisions[-1]
        input_rows = ["| Input | SHA-256 |", "| --- | --- |"]
        for path in (harness.DEFAULT_CONFIG_PATH, harness.CORPUS_PATH, harness.THRESHOLDS_PATH):
            digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            input_rows.append(f"| `{path}` | `{digest}` |")
        self.assertEqual(current.count(input_rows[0]), 1)
        self.assertIn("\n".join(input_rows), current)

        with (ROOT / harness.DEFAULT_CONFIG_PATH).open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        items = load_corpus(CORPUS_PATH)
        services = load_services(configuration)
        rules = load_risk_rules(configuration)
        report = evaluate_corpus(items, services, rules, load_thresholds(THRESHOLDS_PATH))
        scores = {outcome.pair: outcome.score for outcome in report.pairs}
        configured_pairs = sorted((service.id, rule.risk_type) for service in services for rule in rules)

        historical_counts = {pair: 0 for pair in configured_pairs}
        synthetic_counts = {pair: 0 for pair in configured_pairs}
        for entry in items:
            counts = historical_counts if entry.provenance == "historical" else synthetic_counts
            for pair in entry.expected_pairs:
                counts[pair] += 1

        def rate(value):
            return "undefined" if value is None else f"{value:.3f}"

        lines = [
            "<!-- production-policy-pairs:start -->",
            "| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for pair in configured_pairs:
            score = scores.get(pair, Score())
            lines.append(
                f"| `{pair[0]}/{pair[1]}` | {historical_counts[pair]} | {synthetic_counts[pair]} | "
                f"{rate(score.precision)} | {rate(score.recall)} |"
            )
        lines.append("<!-- production-policy-pairs:end -->")

        self.assertEqual(len(configured_pairs), 12)
        self.assertEqual(current.count(lines[0]), 1)
        self.assertIn("\n".join(lines), current)
        self.assertIn("This policy retains all 12 service/risk pairs.", current)

    def test_item_ids_are_unique(self):
        self.assertEqual(harness.duplicate_ids(CORPUS_PATH), [])

    def test_corpus_stays_within_its_size_ceiling(self):
        self.assertLessEqual(CORPUS_PATH.stat().st_size, harness.MAX_CORPUS_BYTES)

    def test_historical_text_is_not_truncated_by_a_foreign_normalization(self):
        # The guard that would have caught the real failure. Corpus text was
        # once staged by an ad-hoc fetch truncating at 400 characters while
        # production keeps 2000, so the harness scored text the runtime never
        # sees. A summary truncated anywhere but the production limit means it
        # came from somewhere other than the acquisition path.
        for entry in load_corpus(CORPUS_PATH):
            if entry.provenance != "historical":
                continue
            if entry.summary.rstrip().endswith(TRUNCATION_MARKER):
                with self.subTest(item=entry.id):
                    self.assertGreater(
                        len(entry.summary),
                        MAX_SUMMARY_CHARACTERS - 100,
                        f"{entry.id} is truncated well below the production limit",
                    )

    def test_historical_text_is_stable_under_production_normalization(self):
        # Complement, weaker on purpose: this catches un-sanitized HTML and
        # whitespace drift, but not the truncation case above, because a short
        # string is already a fixed point of a longer limit.
        for entry in load_corpus(CORPUS_PATH):
            if entry.provenance != "historical":
                continue
            with self.subTest(item=entry.id):
                self.assertEqual(sanitize(entry.summary, MAX_SUMMARY_CHARACTERS), entry.summary)
                self.assertEqual(sanitize(entry.title, MAX_TITLE_CHARACTERS), entry.title)

    def test_lambda_microvms_regional_availability_is_not_security_guidance(self):
        with (ROOT / harness.DEFAULT_CONFIG_PATH).open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        entry = next(
            item for item in load_corpus(CORPUS_PATH) if item.id == "aws-lambda-microvms-regional-availability"
        )

        self.assertEqual(entry.provenance, "historical")
        self.assertEqual(entry.category, "hard-negative")
        self.assertEqual(entry.expected_matches, ())
        self.assertEqual(
            entry.canonical_url,
            "https://aws.amazon.com/about-aws/whats-new/2026/08/lambda-microvms-5-additional-regions",
        )
        self.assertEqual(
            hashlib.sha256(f"{entry.title}\0{entry.summary}".encode()).hexdigest(),
            "aa2649e143fa1f6d94c4ceec85a27a8f72c80f661446e97a3d043d725546a7e4",
        )
        self.assertEqual(
            match_announcement(entry.announcement, load_services(configuration), load_risk_rules(configuration)),
            (),
        )

    def test_slack_summary_baseline_matches_current_corpus(self):
        lengths = [len(normalize_text(entry.summary)) for entry in load_corpus(CORPUS_PATH)]
        current_baseline = (
            f"The current baseline is that {sum(length > 300 for length in lengths)} of {len(lengths)} labeled "
            f"corpus summaries exceed 300 characters, compared with {sum(length > 1_200 for length in lengths)} "
            f"at the former 1,200-character cap. The normalized median is "
            f"{statistics.median(lengths):,g} and the maximum is {max(lengths):,}."
        )
        decision = (ROOT / "docs/adr/015-slack-rendering-rate-control-and-retry.md").read_text(encoding="utf-8")

        self.assertIn(current_baseline, " ".join(decision.split()))

    def test_november_security_bulletins_match_their_reviewed_labels_from_captured_text(self):
        entries = {entry.id: entry for entry in load_corpus(CORPUS_PATH)}
        configuration = yaml.safe_load((ROOT / harness.DEFAULT_CONFIG_PATH).read_text(encoding="utf-8"))
        services, rules = load_services(configuration), load_risk_rules(configuration)
        # Digests of the runtime-normalized title, NUL, and summary from the November 29 (UTC) RSS capture.
        for item_id, bulletin, service, alias, digest in (
            (
                "aws-bulletin-aurora-go-wrapper-dialect-detection",
                "2026-182-aws",
                "rds",
                "Aurora PostgreSQL",
                "dc8051550d3bd7e0d8cf701cada72d4b433b9d90a31b41589a3b37c38796505c",
            ),
            (
                "aws-bulletin-eks-private-ca-connector",
                "2026-187-aws",
                "eks",
                "EKS add-on",
                "abc0d4756badc716466b84bda7b23da0a1e98a6ad47ae645c2fdccf0374fd4a3",
            ),
        ):
            with self.subTest(bulletin=bulletin):
                entry = entries[item_id]
                self.assertEqual(
                    entry.canonical_url, f"https://aws.amazon.com/security/security-bulletins/rss/{bulletin}/"
                )
                self.assertEqual(entry.provenance, "historical")
                self.assertEqual(entry.category, "security-guidance")
                self.assertEqual(entry.expected_pairs, {(service, "security")})
                self.assertEqual(hashlib.sha256(f"{entry.title}\0{entry.summary}".encode()).hexdigest(), digest)
                matches = match_announcement(entry.announcement, services, rules)
                self.assertEqual([match.pair for match in matches], [(service, "security")])
                self.assertIn(alias, matches[0].matched_aliases)
                self.assertIn("CVE", matches[0].matched_terms)

    def test_pgactive_bulletin_keeps_its_captured_text_and_reviewed_label(self):
        entry = next(item for item in load_corpus(CORPUS_PATH) if item.id == "aws-bulletin-pgactive")
        self.assertEqual(entry.provenance, "historical")
        self.assertEqual(entry.category, "security-guidance")
        self.assertEqual(entry.expected_pairs, {("rds", "security")})
        self.assertEqual(entry.canonical_url, "https://aws.amazon.com/security/security-bulletins/rss/2026-198-aws/")
        self.assertEqual(
            hashlib.sha256(f"{entry.title}\0{entry.summary}".encode()).hexdigest(),
            "6768d01c34acf2e7effbf6a90cbc87b78797d41fa33c0771f69d9fc4f080d80f",
        )

    def test_component_bulletins_without_full_service_aliases_stay_unmatched(self):
        configuration = yaml.safe_load((ROOT / harness.DEFAULT_CONFIG_PATH).read_text(encoding="utf-8"))
        services, rules = load_services(configuration), load_risk_rules(configuration)
        for announcement in (
            Announcement("CVE in PostgreSQL client", "The AWS Advanced Go Wrapper is affected. Aurora is unaffected."),
            Announcement(
                "CVE in aws-privateca-issuer on Kubernetes",
                "Only self-managed clusters are affected. EKS is unaffected.",
            ),
        ):
            with self.subTest(title=announcement.title):
                self.assertEqual(match_announcement(announcement, services, rules), ())

    def test_oracle_maintenance_hard_negative_uses_the_archived_rss_fixture(self):
        fixtures = json.loads((ROOT / "tests/fixtures/rds_minor_versions.json").read_text(encoding="utf-8"))
        fixture = fixtures["2026-11-13-oracle-maintenance"]
        entry = next(i for i in load_corpus(CORPUS_PATH) if i.id == "aws-rds-oracle-automatic-minor-upgrade-downtime")
        self.assertEqual(
            (entry.canonical_url, entry.title, entry.summary),
            (fixture["source_url"], fixture["title"], fixture["summary"]),
        )
        self.assertEqual(entry.provenance, "historical")
        self.assertEqual(entry.category, "hard-negative")
        self.assertEqual(entry.expected_matches, ())

    def test_synthetic_hard_negatives_exercise_the_region_exclusion_and_alias_boundary(self):
        configuration = yaml.safe_load((ROOT / harness.DEFAULT_CONFIG_PATH).read_text(encoding="utf-8"))
        services = load_services(configuration)
        rules = load_risk_rules(configuration)
        entries = {entry.id: entry for entry in load_corpus(CORPUS_PATH)}
        regional = entries["syn-negative-excluded-term"]
        tutorial = entries["syn-negative-substring-boundary"]
        for entry in (regional, tutorial):
            with self.subTest(item=entry.id):
                self.assertEqual(entry.expected_matches, ())
                self.assertEqual(match_announcement(entry.announcement, services, rules), ())

        version_rule = next(rule for rule in rules if rule.risk_type == "service-version-update")
        no_region_exclusion = replace(
            version_rule, none_terms=tuple(t for t in version_rule.none_terms if t != "now available in")
        )
        regional_matches = match_announcement(regional.announcement, services, [no_region_exclusion])
        self.assertEqual([match.pair for match in regional_matches], [("rds", "service-version-update")])

        self.assertIn("aws lambda", tutorial.title.casefold())
        whole_alias = replace(tutorial.announcement, title=tutorial.title.replace("AWS Lambdas", "AWS Lambda"))
        tutorial_matches = match_announcement(whole_alias, services, rules)
        self.assertEqual([match.pair for match in tutorial_matches], [("lambda", "breaking-change")])

    def test_corpus_covers_the_categories_chapter_04_requires(self):
        categories = {entry.category for entry in load_corpus(CORPUS_PATH)}
        required = {
            "positive",
            "hard-negative",
            "overlapping-services",
            "generic-prose",
            "punctuation-variant",
            "unicode",
            "html",
            "edit",
            "security-guidance",
        }
        self.assertEqual(required - categories, set())

    def test_expected_services_and_risk_types_exist_in_the_selected_dev_policy(self):
        with (ROOT / harness.DEFAULT_CONFIG_PATH).open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        service_ids = {service.id for service in load_services(configuration)}
        risk_types = {entry.risk_type for entry in load_risk_rules(configuration)}
        for entry in load_corpus(CORPUS_PATH):
            for expected in entry.expected_matches:
                self.assertIn(expected.service_id, service_ids, entry.id)
                self.assertIn(expected.risk_type, risk_types, entry.id)

    def test_reviewed_false_positives_stay_unmatched_under_the_dev_policy(self):
        # Each item is the regression case for one literal the 2026-10-05
        # revision changed. The global floors tolerate a one-item regression
        # under the approved thresholds, so these are pinned by name.
        # Every other label stays under the floors, as ADR-018 decides.
        regression_cases = {
            "aws-bulletin-connect-salesforce-lambda": "removed alias 'Lambda function'",
            "aws-health-version-catalog": "removed term 'end-of-support'",
            "aws-rds-amd-m8a-instances": "removed term 'engine versions'",
            "aws-aurora-rds-amd-r8a-instances": "removed term 'engine versions'",
        }
        with (ROOT / harness.DEFAULT_CONFIG_PATH).open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        services = load_services(configuration)
        rules = load_risk_rules(configuration)
        entries = {entry.id: entry for entry in load_corpus(CORPUS_PATH)}
        for item_id, guarded in regression_cases.items():
            with self.subTest(item=item_id, guards=guarded):
                entry = entries[item_id]
                self.assertEqual(entry.expected_matches, ())
                self.assertEqual(match_announcement(entry.announcement, services, rules), ())

    def test_committed_corpus_meets_the_approved_thresholds(self):
        result = subprocess.run(
            [sys.executable, "scripts/evaluate_corpus.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_an_explicit_root_relative_policy_controls_the_evaluation(self):
        with (ROOT / "config/dev.yaml").open(encoding="utf-8") as handle:
            configuration = yaml.safe_load(handle)
        for service in configuration["services"].values():
            service["aliases"] = ["service alias absent from the corpus"]

        with tempfile.TemporaryDirectory() as directory:
            selected_root = Path(directory)
            shutil.copytree(ROOT / "corpus", selected_root / "corpus")
            shutil.copytree(ROOT / "schemas", selected_root / "schemas")
            selected = selected_root / "selected.yaml"
            selected.write_text(yaml.safe_dump(configuration, sort_keys=False), encoding="utf-8")
            relative = selected.relative_to(selected_root)
            output = io.StringIO()
            errors = io.StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                result = harness.main(["--root", str(selected_root), "--config", str(relative)])

        self.assertEqual(result, 1)
        self.assertIn("recall 0.000", output.getvalue())
        self.assertIn("recall 0.000", errors.getvalue())


class CommandPolicyTests(unittest.TestCase):
    CONFIG_PATH_HELP = "policy path, relative to --root unless absolute (default: config/dev.yaml)"

    @staticmethod
    def normalize_help(text):
        soft_hyphen_wraps_removed = re.sub(r"(?<=\w)-\r?\n[ \t]+(?=\w)", "-", text)
        return " ".join(soft_hyphen_wraps_removed.split())

    def run_help(self, script, columns):
        result = subprocess.run(
            [sys.executable, script, "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            env=os.environ | {"COLUMNS": str(columns)},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return self.normalize_help(result.stdout)

    def assert_config_path_help(self, text):
        self.assertIn(self.CONFIG_PATH_HELP, text)

    def assert_help_is_terminal_width_independent(self, script):
        narrow = self.run_help(script, 40)
        normal = self.run_help(script, 100)
        self.assertEqual(narrow, normal)
        self.assert_config_path_help(narrow)

    def test_make_recipes_select_the_dev_policy_explicitly(self):
        lines = (ROOT / "Makefile").read_text(encoding="utf-8").splitlines()
        expected = {
            "evaluate-corpus:": "\t$(PYTHON) scripts/evaluate_corpus.py --config config/dev.yaml",
            "screen-feeds:": "\t$(PYTHON) scripts/screen_feeds.py --config config/dev.yaml",
        }
        for target, recipe in expected.items():
            with self.subTest(target=target):
                position = lines.index(target)
                self.assertEqual(lines[position + 1], recipe)

    def test_readme_documents_both_config_path_forms(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Relative paths resolve from `--root`", text)
        self.assertRegex(text, r"absolute paths\s+are accepted")

    def test_evaluator_help_is_terminal_width_independent(self):
        self.assert_help_is_terminal_width_independent("scripts/evaluate_corpus.py")

    def test_feed_screen_help_is_terminal_width_independent(self):
        self.assert_help_is_terminal_width_independent("scripts/screen_feeds.py")

    def test_evaluator_help_check_rejects_lost_absolute_path_wording(self):
        help_text = self.run_help("scripts/evaluate_corpus.py", 100)
        missing_absolute_wording = help_text.replace(" unless absolute", "")
        self.assertNotEqual(missing_absolute_wording, help_text)
        with self.assertRaises(AssertionError):
            self.assert_config_path_help(missing_absolute_wording)

    def test_feed_screen_help_check_rejects_lost_absolute_path_wording(self):
        help_text = self.run_help("scripts/screen_feeds.py", 100)
        missing_absolute_wording = help_text.replace(" unless absolute", "")
        self.assertNotEqual(missing_absolute_wording, help_text)
        with self.assertRaises(AssertionError):
            self.assert_config_path_help(missing_absolute_wording)


class CorpusRejectionTests(unittest.TestCase):
    """Every rejected corpus mutation keeps a regression case, per AGENTS.md."""

    def mutated(self, mutate):
        with CORPUS_PATH.open(encoding="utf-8") as handle:
            document = json.load(handle)
        mutate(document)
        with (ROOT / "schemas/corpus.schema.json").open(encoding="utf-8") as handle:
            schema = json.load(handle)
        validator = jsonschema.Draft202012Validator(
            schema,
            format_checker=harness.contract_format_checker(),
        )
        return list(validator.iter_errors(document))

    def test_unknown_field_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["items"][0].update({"weight": 2})))

    def test_missing_provenance_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["items"][0].pop("provenance")))

    def test_unknown_category_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["items"][0].update({"category": "misc"})))

    def test_non_https_url_is_rejected(self):
        self.assertTrue(
            self.mutated(lambda document: document["items"][0].update({"canonical_url": "http://corpus.invalid/x"}))
        )

    def test_malformed_timestamp_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["items"][0].update({"published_at": "tomorrow"})))

    def test_blank_title_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["items"][0].update({"title": "   "})))

    def test_duplicate_expected_match_is_rejected(self):
        def duplicate(document):
            entry = document["items"][0]
            entry["expected_matches"] = [
                {"service_id": "eks", "risk_type": "end-of-support"},
                {"service_id": "eks", "risk_type": "end-of-support"},
            ]

        self.assertTrue(self.mutated(duplicate))

    def test_uppercase_service_id_is_rejected(self):
        def uppercase(document):
            document["items"][0]["expected_matches"] = [{"service_id": "EKS", "risk_type": "end-of-support"}]

        self.assertTrue(self.mutated(uppercase))

    def test_duplicate_item_id_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            with CORPUS_PATH.open(encoding="utf-8") as handle:
                document = json.load(handle)
            document["items"].append(dict(document["items"][0]))
            path = Path(directory) / "announcements.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            self.assertTrue(harness.duplicate_ids(path))


class ThresholdRejectionTests(unittest.TestCase):
    def mutated(self, mutate):
        with THRESHOLDS_PATH.open(encoding="utf-8") as handle:
            document = json.load(handle)
        mutate(document)
        with (ROOT / "schemas/corpus-thresholds.schema.json").open(encoding="utf-8") as handle:
            schema = json.load(handle)
        return list(jsonschema.Draft202012Validator(schema).iter_errors(document))

    def test_rate_above_one_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["global"].update({"min_precision": 1.5})))

    def test_negative_rate_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["global"].update({"min_recall": -0.1})))

    def test_missing_recall_is_rejected(self):
        self.assertTrue(self.mutated(lambda document: document["global"].pop("min_recall")))

    def test_override_without_reason_is_rejected(self):
        def override(document):
            document["overrides"] = [
                {"service_id": "eks", "risk_type": "end-of-support", "min_precision": 0.9, "min_recall": 0.9}
            ]

        self.assertTrue(self.mutated(override))


if __name__ == "__main__":
    unittest.main()
