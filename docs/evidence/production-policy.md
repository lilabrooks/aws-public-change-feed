# Production feed and matching policy

Owner decision: Accepted on 2026-09-01. The owner accepted a matcher revision
on 2026-10-06; see [Accepted 2026-10-05 revision](#accepted-2026-10-05-revision).
The [2026-11-28 proposal](#proposed-2026-11-28-revision) adds three phrases
for minor releases. A [follow-up proposal](#proposed-2026-11-28-removal-of-generic-version-terms)
removes two generic terms and labels the four November screen matches. Pull
requests #228 and #229 merged into `main` on November 28. A dev readback at
20:42 EST that evening confirmed the merged configuration. [Dev promotion record](#dev-policy-promotion)
The [November 28 corpus review](#proposed-2026-11-28-corpus-revision)
measured the merged November configuration against three additional historical
announcements. PR #232 merged the two aliases evaluated on that corpus and
the same feed capture. The latest replay counts the pgactive bulletin as a
historical RDS security miss. Dev S3 later selected the config with both
aliases. [Alias comparison](#proposed-2026-11-28-security-bulletin-aliases) · [pgactive label and results](#proposed-2026-11-28-pgactive-corpus-label) · [Dev S3 alias promotion](#dev-s3-alias-promotion)

## Decision

The reviewed policy in [`config/dev.yaml`](../../config/dev.yaml) is the
production-preflight feed and matching policy. It is retained byte-for-byte:
four feeds, the EKS, RDS, and Lambda service catalog, the
`standard-customer-stack` profile, and all four risk rules.

The global corpus floors remain 0.950 precision and 0.800 recall. Per-pair
overrides remain absent because the samples below cannot support stable
pair-specific floors. Release publication, deployment identity, inventory
identity, and the final readiness disposition remain part of the later M3
gate.

## Exact inputs

These digests bound the 2026-09-01 decision and its evaluation inputs. The
accepted revision below supersedes them:

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `66545778ea430d4abb7cb27bd491e455a8719827be3c49e5cb33ffa0645f0bc1` |
| `corpus/announcements.json` | `036f150393a186ffc109442eea5eed1c27bbd38c9015f3a1e2060b92d9438694` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

## Corpus result

`make evaluate-corpus` passed on 2026-09-01 with 47 items: 32 historical and
15 synthetic. It reported 29 true positives, no false positives, and no false
negatives. Overall precision and recall were both 1.000.

The 2026-09-01 disposition for every configured service and risk-type pair was
retain. Historical and synthetic columns count positive labels. Precision
and recall use the complete corpus. `undefined` means the corpus has no
expected or predicted positive for that pair.

| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 2 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 1 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 0 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 7 | 0 | 1.000 | 1.000 |
| `rds/service-version-update` | 1 | 3 | 1.000 | 1.000 |

## Evidence limits

Six pairs have no historical positive. Four more have one. The two remaining
pairs have two and seven historical positives. A perfect rate over one or two
positives is a thin observation, and a synthetic positive supplies contract
coverage rather than evidence of AWS wording in the field.

For a pair with no positive, the 32 historical items still exercise its false-
positive behavior. They cannot measure recall. The quiet persistent-dev feed
sample remains base-rate evidence and was not extended to obtain a positive
result.

The four configured feeds expose no deeper archive through the runtime
acquisition path used for corpus admission. Narrowing one thin pair is also not
an existing policy operation: service membership and risk rules are global, so
the current contract would remove a whole service or risk rule. The accepted
course keeps useful review coverage and carries the sample limit into the final
gate.

## Revisit conditions

Reopen the pair dispositions when the runtime acquisition path supplies a new
historical positive, a reviewed label exposes a false positive or false
negative, the enabled services or risk rules change, or the per-pair samples
become large enough to justify an override under
[ADR-018](../adr/018-corpus-evaluation-and-matching-thresholds.md).

Any matcher or risk-term change still runs the corpus evaluator and the live
feed screen required by the repository rules. The 2026-09-01 decision changed
no matcher, risk term, release bytes, or runtime behavior; the accepted
revision below removes three matcher literals.

## Accepted 2026-10-05 revision

The repository owner accepted this revision on 2026-10-06.

A live screen on 2026-10-05 (`make screen-feeds`) reported ten production
matches with no corpus label. Each was labeled from its runtime-normalized
text by what the announcement means, not by what the matcher detects. Six
announce changes to watched services. Four are false positives. An independent
review on 2026-10-05 reshaped the first draft, and the owner decided both
label questions it raised.

### Label decisions

- **Minor engine releases are version updates.** A new minor engine version
  that operators are advised to adopt is labeled `service-version-update`. It
  is also labeled `security` when its text cites CVE fixes. The owner applied
  this on 2026-10-05 to the two new PostgreSQL items and to the two earlier
  items that shared their security-only label: Aurora PostgreSQL 18.4 and RDS
  for MySQL 8.4.11. No configured term detects a minor release, so all four
  are recorded as false negatives rather than relabeled to fit the matcher.
- **The AWS Health version catalog is not an end-of-support announcement.**
  It lists RDS, EKS, and Lambda among its covered services, but it changes no
  support date. The owner decided this label.
- **The Amazon Connect Salesforce Lambda bulletin is not a Lambda service
  issue.** The vulnerable component is an Amazon Connect integration that is
  implemented as Lambda functions. Client-library bulletins such as the JDBC
  wrapper and Powertools for AWS Lambda remain positives, because those
  components exist to serve the watched service. The owner decided this label.

### Policy change

Three literals are removed. Each one had no historical true positive and at
least one false positive.

- **The `lambda` alias `Lambda function`.** It had no true positive. Its one
  false positive was bulletin 2026-115-AWS. It never matched the plural
  `Lambda functions`.
- **The end-of-support term `end-of-support`.** It had no true positive at
  all. Its three false positives all came from the AWS Health catalog launch.
  `end of support`, `end of life`, and `end-of-life` remain.
- **The version term `engine versions`.** Its only true positive was
  synthetic (`syn-rds-punctuation-variant`). Its two false positives were RDS
  instance-family launches that close with a pointer to "the specific engine
  versions that support these instance classes". The singular
  `engine version` remains. It has two synthetic true positives and no false
  positive.

The first draft instead excluded the instance-launch pointer through the
version rule's `none` list. The review measured removing the plural as a
smaller alternative. A `none` entry suppresses the whole rule for an
announcement, including clear version evidence elsewhere in its text. The review searched the corpus, today's 240 live announcements, and the 231
announcements the eight candidate feeds yield through the runtime path. In
all of that text, the plural occurred in a true-positive sense only in
synthetic items. Its other real occurrences named
DocumentDB and OpenSearch, which no configured service matches. The owner
chose removal on 2026-10-05.

Feeds, services, profiles, risk rules, and thresholds are otherwise unchanged.
The release built from this policy has a different identity from the active dev
release, so it must be published before the next live window. The delivery
preflight compares the active release configuration with the reviewed policy
supplied through `--config`.

### Revised exact inputs

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `d022094fbf852be0735ceffcf03fc3ff538cd4cd591d6261a95b533f2ce5bd55` |
| `corpus/announcements.json` | `2fbef37cba1c0eaace88ca1e5aabebf6e88c50d7e3862d890ef07b908db56e0e` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

### Revised corpus result

`make evaluate-corpus` passed on 2026-10-05 with 57 items: 42 historical and
15 synthetic. It reported 34 true positives, no false positives, and 5 false
negatives. Overall precision was 1.000 and recall 0.872, against floors of
0.950 and 0.800. All five misses are `rds/service-version-update`: the four
minor releases and the synthetic plural item.

The selected disposition for every configured service and risk-type pair is
**retain**. Columns have the same meaning as in the 2026-09-01 table.

| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 3 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 10 | 0 | 1.000 | 1.000 |
| `rds/service-version-update` | 5 | 3 | 1.000 | 0.375 |

### Revised evidence limits

**Pair coverage.** Five pairs have no historical positive and three have one.
The remaining four have two, three, five, and ten.

**Version-update recall.** `rds/service-version-update` now has five
historical positives and detects one of them, the SQL Server cumulative
updates. Two synthetic items supply the rest of its 0.375 recall. ADR-018 records pair
figures without gating on them, so this revision passes. The figure shows the
pair's thin recall that the earlier security-only labels had hidden. A term
for minor releases is the evident next candidate. It needs its own live
screen and evaluation before adoption.

**What guards the removals.** The global floors alone do not guard them.
Restoring each literal in isolation produced these results:

| Literal restored | Precision | Recall | Global gate |
| --- | --- | --- | --- |
| alias `Lambda function` | 0.971 | 0.872 | passes |
| plural `engine versions` | 0.946 | 0.897 | fails, by less than one false positive |
| term `end-of-support` | 0.919 | 0.872 | fails |

A test therefore names the four false-positive items as regression cases.
Each of the three restorations fails it on the item it guards. Every other
label stays under the global floors, as ADR-018 decides. A missed match on an
unrelated item does not fail the test.

**Hyphenated end-of-support wording.** Removing `end-of-support` narrows
recall on that wording for the end-of-support pairs. EKS and RDS have no
historical end-of-support positive, so the corpus cannot measure that loss in
either direction. AWS wording varies: one 2019 EKS documentation entry,
"Announcing discontinuation of support of Kubernetes 1.10", matches no
end-of-support term under either policy.

**What the screen can show.** The clean live screen after this revision reuses
the announcements that motivated it. It cannot show how the policy treats
future wording.

**Feed sources.** All four configured URLs returned their feeds without
redirects, with items published within the last four days. Eight other AWS
feeds were run through the runtime parser and matcher, and none was added:

- The three AWS blog feeds produced no match.
- The `docs.aws.amazon.com` history feeds need a host-allowlist change.
- Three of them exceed the 200-item parser limit, which rejects the whole
  feed.
- Their items mostly share one canonical URL, which the runtime uses as
  announcement identity. All 284 Aurora entries share one link, and 633 of
  634 RDS entries share another.

**M3 evidence.** The M3 readiness assessment of 2026-09-06 assessed the
2026-09-01 policy. Its delivery, recovery, load, rollback, and operations
evidence concerns mechanics rather than which announcements match, so it is
retained. The candidate counts it records came from the earlier policy. Its
corpus and pair-disposition row describes that policy, and this section
supersedes that row.

## Proposed 2026-11-28 revision

Add three phrases to the shared `watched-service-version-update` rule in
`config/dev.yaml`. The rule checks title and summary for each configured
service. All observed gains came from RDS.

### Corpus replay

Each row uses the same 57 announcements from `main` at `0859fda` (42
historical, 15 synthetic). TP, FP and FN count service/risk pairs across
the corpus. Overall precision was 1.000 in every run.

| Added to the October rule | RDS version updates found | TP | FP | FN | Overall recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 3/8 | 34 | 0 | 5 | 0.872 |
| `latest minor versions` | 5/8 | 36 | 0 | 3 | 0.923 |
| `newer minor versions` | 4/8 | 35 | 0 | 4 | 0.897 |
| `Extended Support minor versions` | 4/8 | 35 | 0 | 4 | 0.897 |
| All three | 7/8 | 38 | 0 | 1 | 0.974 |

`latest minor versions` recovered two Aurora PostgreSQL releases. The other
phrases recovered RDS for MySQL 8.4.11 and a PostgreSQL Extended Support
release, respectively. The sole remaining miss is `syn-rds-punctuation-variant`,
which uses the plural `engine versions` removed in October.

### November feed screen

At 21:49 UTC on November 28, the production acquisition path fetched 100
items published November 20–27 from the [official What’s New RSS feed](https://aws.amazon.com/about-aws/whats-new/recent/feed/).
Both policies scored the same normalized titles and summaries. Both matched
four URLs. The pair count rose from four to five.

| Announcement | October match and wording | Result with the three phrases |
| --- | --- | --- |
| [Nov 26 PostgreSQL 18.7 and other minors](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-rds-postgresql-18-7-17-12-16-16-15-20-14-25/) | `rds/security` on `CVEs` and `vulnerabilities` | Keeps security and adds `rds/service-version-update` on `latest minor versions`. Both labels apply. |
| [Aurora MySQL 384 ACUs](https://aws.amazon.com/about-aws/whats-new/2026/11/aurora-serverless-mysql-supports-384-acu/) | `rds/service-version-update` on `engine version` | Same false positive. The announcement raises the capacity limit and lists prerequisites. |
| [Lambda function state events](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-lambda-function-state-events/) | `lambda/service-version-update` on `new version` | Same false positive. The phrase describes a customer's function deployment. |
| [Oracle Replica First Patching](https://aws.amazon.com/about-aws/whats-new/2026/11/rds-oracle-replica-first-patching/) | `rds/service-version-update` on `engine version` | Same false positive. The announcement changes the patching procedure. |

`make screen-feeds` reported these four URLs as unlabeled. The other three
configured feeds contributed 71 more announcements and zero matches.
`newer minor versions` and `Extended Support minor versions` had zero hits
in this sample. The corpus supplies a historical positive for each.

The acquisition log recorded these response hashes at capture time. Replaying
the four retained bodies yields the same 171 announcements.

| Feed | Items | SHA-256 of response bytes |
| --- | ---: | --- |
| AWS What’s New | 100 | `01a34461ea8ca5213445926da0deeb280ce000a482eea46c4386c815f7474196` |
| AWS News Blog | 20 | `f2e72a724d8522fa4792c802cdce012d5e9bed8f45fc8d01bf5cba752fa7f04b` |
| AWS Security Bulletins | 31 | `b52db5dee98574098684373e516b79a1c0269c60a1102bb73a89afc45138f91b` |
| AWS Security Blog | 20 | `16176432962bb1707d4671a8d36ec7ed912c5f429e7623020debcf086d6bb707` |

Replacing the three phrases with `minor versions` gives the same service/risk
pairs on the 57 items and the captured feed. It changes the recorded match
terms on four corpus items and two feed items. It also misclassifies the
November 13 Oracle downtime fixture.

The [November regression fixtures](../../tests/fixtures/rds_minor_versions.json)
came from outside this 57-item replay. The November 26 case uses the complete
runtime-normalized RSS title and summary. The November 10 PostgreSQL Extended
Support and November 13 Oracle downtime fixtures use the complete titles and
summaries from the [November 14 archived What’s New feed](https://web.archive.org/web/20261114134455id_/https://aws.amazon.com/about-aws/whats-new/recent/feed/).
The archived response has SHA-256 `f3f6e43753b8c548a5babca19b9a731c499706154d1093ee38c40adc7ae02197`.
The November 18 MySQL 8.4.13 fixture uses an article title and excerpt.

Before the November matcher was promoted, a read-only check of the dev pointer and its pinned configuration
returned SHA-256 `66545778ea430d4abb7cb27bd491e455a8719827be3c49e5cb33ffa0645f0bc1`.
That pointer recorded a September 6 promotion and selected the policy from before the October revision.

### Proposed inputs and pair results

`make evaluate-corpus` passed the approved global floors of 0.950 precision
and 0.800 recall. This policy retains all 12 service/risk pairs. Per-pair
rates use the complete corpus, including synthetic items.

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `4a4911be34ca8ae563063706be8b3d2ca521e0cf3c93d8e990667b505d10fd1f` |
| `corpus/announcements.json` | `2fbef37cba1c0eaace88ca1e5aabebf6e88c50d7e3862d890ef07b908db56e0e` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 3 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 10 | 0 | 1.000 | 1.000 |
| `rds/service-version-update` | 5 | 3 | 1.000 | 0.875 |

## Proposed 2026-11-28 removal of `new version`

The first follow-up removed only `new version`. On the 57 items it scored
38 TP, 0 FP and 1 FN. The recorded 22:33 UTC run of `scripts/screen_feeds.py`,
the command behind `make screen-feeds`, fetched 100, 20, 31 and 20 items.
It reported three unlabeled announcements: PostgreSQL 18.7, Aurora 384 ACUs
and Oracle Replica First Patching. The latter two matched `engine version`.
The [revised follow-up below](#proposed-2026-11-28-removal-of-generic-version-terms)
addresses them as well.

## Proposed 2026-11-28 removal of generic version terms

Remove `new version` and `engine version` from the shared version-update rule.
In the Lambda announcement, “once a new version becomes active” refers to a
customer’s function. The Aurora announcement names an engine prerequisite for
384 ACUs. Oracle describes testing a patch on a replica. These are three
distinct uses of version wording in announcements about other changes.

Neither term identified a historical version update on the original corpus.
The two matches lost by removing `engine version` are `syn-edit-revision` and
`syn-rds-end-of-support`. Both keep their `rds/end-of-support` label. This
follows the [October decision](#accepted-2026-10-05-revision) to remove a
generic term with historical false positives despite synthetic coverage.
The plural `new versions` had zero matches in the corpus and the four-feed screen.

### Same inputs across policies

The fixed 57-item replay preserves the 3/8 to 7/8 comparison for the three
minor-release phrases. Removing both generic terms detects all five historical
RDS version updates on those same items (5/8 overall). On the 100-item What’s
New capture, only the November 26 PostgreSQL release matches. It earns both
`rds/security` and `rds/service-version-update`. The other 71 feed items
produce zero matches under all four policies.

| Policy | Version updates on 57 | URLs / pairs on What’s New | False pairs on What’s New | TP / FP / FN on 61 | Precision / recall on 61 |
| --- | ---: | ---: | ---: | ---: | ---: |
| October | 3/8 | 4 / 4 | 3 | 35 / 3 / 6 | 0.921 / 0.854 |
| Three minor-release phrases | 7/8 | 4 / 5 | 3 | 40 / 3 / 1 | 0.930 / 0.976 |
| Also remove `new version` | 7/8 | 3 / 4 | 2 | 40 / 2 / 1 | 0.952 / 0.976 |
| Remove both generic terms | 5/8 | 1 / 2 | 0 | 38 / 0 / 3 | 1.000 / 0.927 |

The 61-item corpus includes the four announcements that the October and
three-phrase policies matched on this feed. It stores their complete
runtime-normalized titles and summaries. The release has both RDS labels.
The three hard negatives each have a regression for the specific version pair
that fired. Reintroducing `new version` fails the Lambda case. Reintroducing
`engine version` fails the Aurora and Oracle cases.

A scratch alternative required an engine-version mention plus configured
end-of-support wording. Allowing singular and plural mentions recovered all
three synthetic misses, scoring 8/8 on the original items with the same two
correct feed pairs. It added zero historical matches. The current config
supports one rule per risk type. Expressing that condition alongside the
independent release terms would require a change to that contract.

### Proposed inputs and pair results

`make evaluate-corpus` scores 61 items (46 historical and 15 synthetic).
The global floors are 0.950 precision and 0.800 recall. Six historical RDS
version updates match, including November 26. Overall RDS version-update
recall is 6/9. This policy retains all 12 service/risk pairs.

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `e7ad8ea5340117e85159542820f5d361b5e8bfd4c2c55e96068522c73eb01f56` |
| `corpus/announcements.json` | `be87967134a95e30c284991d9ba16c45a21b3ce5343ba05ea290543a7d16bbd5` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

<!-- production-policy-pairs:start -->
| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 3 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 11 | 0 | 1.000 | 1.000 |
| `rds/service-version-update` | 6 | 3 | 1.000 | 0.667 |
<!-- production-policy-pairs:end -->

## Proposed 2026-11-28 corpus revision

At 20:09 EST on November 28 (01:09 UTC on November 29), the four configured public feeds returned 171
normalized announcements. The matcher produced two pairs on one item, the
November 26 PostgreSQL release already in the corpus. A review that also
included the unmatched announcements identified two security bulletins.

- The AWS Advanced Go Wrapper vulnerability affects Aurora PostgreSQL.
  The corpus already labels earlier Aurora client-wrapper bulletins
  `rds/security`. [AWS bulletin 2026-182-AWS](https://aws.amazon.com/security/security-bulletins/rss/2026-182-aws/)
- The AWS Private CA Connector for Kubernetes bulletin covers a general
  Kubernetes component. It explicitly lists EKS add-on versions before
  `v1.12.0-eksbuild.1` as affected, which supports `eks/security`.
  [AWS bulletin 2026-187-AWS](https://aws.amazon.com/security/security-bulletins/rss/2026-187-aws/)

Replaying these four responses through `FeedWatcher` produced the same 171
canonical URLs, publication times, titles and summaries as the
[21:49 UTC November 28 screen](#november-feed-screen). Only the What’s New
response changed at the byte level.

| Feed | Items | Response SHA-256 at 01:09 UTC on November 29 |
| --- | ---: | --- |
| AWS What’s New | 100 | `c2c027c8a079024f8d76e87d4869c93dfd4d974743617ecfbd2a1751c3c202dd` |
| AWS News Blog | 20 | `f2e72a724d8522fa4792c802cdce012d5e9bed8f45fc8d01bf5cba752fa7f04b` |
| AWS Security Bulletins | 31 | `b52db5dee98574098684373e516b79a1c0269c60a1102bb73a89afc45138f91b` |
| AWS Security Blog | 20 | `16176432962bb1707d4671a8d36ec7ed912c5f429e7623020debcf086d6bb707` |

The third addition comes from the November 14 What’s New RSS archive
documented above. Its full November 13 Oracle entry describes shorter
maintenance downtime and carries zero labels. Adding the phrase
`automatic minor version upgrades` in a scratch run produced a version alert
on this entry. The same phrase added no pair on the previous 61 items.

Two synthetic hard negatives now exercise their intended conditions. Without
the `now available in` exclusion, the regional announcement matches on
`cumulative update`. Treating the `AWS Lambda` alias as a plain substring
makes a tutorial about “AWS Lambdas” produce a breaking-change alert. The
punctuation example keeps its expected labels and records the earlier removals
of `engine version` and `engine versions`.

`make evaluate-corpus` scores 64 announcements (49 historical and 15
synthetic). It detects 38 of 43 expected pairs, with zero false positives.
Precision is 1.000 and recall is 0.884. The five misses are the two security
bulletins and the three synthetic RDS version cases from the 61-item replay.
The September dev configuration, replayed offline on the same corpus,
produced 36 true positives, nine false positives, and seven misses (precision
0.800, recall 0.837). The global floors are 0.950 precision and 0.800 recall.
This policy retains all 12 service/risk pairs.

The added EKS bulletin takes `eks/security` from 3/3 to 3/4 (0.750), below
the 0.800 recall floor used for the corpus as a whole. RDS security moves
from 11/11 to 11/12. Neither bulletin contains a configured service alias.
In a diagnostic replay, adding `Amazon EKS` or `Amazon Aurora` to the
respective title made the existing security rule match `CVE`. This review
retains both historical labels and the global-only thresholds. The follow-up
is to evaluate candidate service names against the same corpus and feed sample
and measure any new false alerts. [ADR-018](../adr/018-corpus-evaluation-and-matching-thresholds.md)

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `e7ad8ea5340117e85159542820f5d361b5e8bfd4c2c55e96068522c73eb01f56` |
| `corpus/announcements.json` | `a4171fc59526b37fd3d780d0bfd010916c695e55977e76e388d5fd1008ae08b1` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

<!-- production-policy-pairs:start -->
| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 4 | 0 | 1.000 | 0.750 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 12 | 0 | 1.000 | 0.917 |
| `rds/service-version-update` | 6 | 3 | 1.000 | 0.667 |
<!-- production-policy-pairs:end -->

### Dev policy promotion

At 20:40:17 EST on November 28 the dev pointer still selected the September 6
configuration (`66545778…`). Its successor records `2026-11-29T01:40:42Z`
(20:40:42 EST on November 28) for release
`f50683a7cab7cb9af733ce4b313859266b29e01bd164f104fec370361f1ddb64`.

The publisher’s compatibility probe passed. At 20:42:48 EST the operator
reread the pointer and both pinned S3 objects. The configuration SHA-256 was
`e7ad8ea5340117e85159542820f5d361b5e8bfd4c2c55e96068522c73eb01f56`,
matching `config/dev.yaml` in merge commit `17296ff`. The inventory bytes
matched the prior release. Before and after promotion, the watcher’s
EventBridge schedule was disabled and its Lambda reserved concurrency was zero.

## Proposed 2026-11-28 security bulletin aliases

For issue #231, this proposal adds `Aurora PostgreSQL` to RDS and `EKS add-on` to EKS.
The Go Wrapper bulletin names the affected database dialect. The Private CA
Connector bulletin identifies an affected EKS add-on version in its summary.
In each case the existing security rule supplies the independent `CVE` match.
Issue #231 tracked the owner's decision on these aliases. The 20:42 EST
dev readback on November 28 still showed the baseline configuration.
[Issue #231](https://github.com/lilabrooks/aws-public-change-feed/issues/231) · [Earlier dev promotion](#dev-policy-promotion)

The baseline was `main` at `c5e7e2f`. Each trial used the same 64 labeled items
and the same 171 feed items. We verified all four retained response hashes,
replayed the bytes through `FeedWatcher` with the deployment limits, and compared
every service/risk pair by canonical URL. Six feed items also appear in the
corpus, including both target bulletins. Each alias recovered one distinct
historical announcement across the two replays. The other 165 feed items yielded
no new pairs with the proposed aliases. [Capture counts and SHA-256 hashes](#proposed-2026-11-28-corpus-revision)

| RDS alias added | EKS alias added | Corpus TP / FP / FN | Matched feed items | Feed pairs |
| --- | --- | ---: | ---: | ---: |
| — | — | 38 / 0 / 5 | 1 | 2 |
| `Aurora PostgreSQL` | — | 39 / 0 / 4 | 2 | 3 |
| — | `EKS add-on` | 39 / 0 / 4 | 2 | 3 |
| **`Aurora PostgreSQL`** | **`EKS add-on`** | **40 / 0 / 3** | **3** | **4** |
| `Aurora` | `EKS` | 40 / 0 / 3 | 3 | 4 |
| `AWS Advanced Go Wrapper` | `aws-privateca-issuer` | 40 / 0 / 3 | 3 | 4 |
| `PostgreSQL` | — | 39 / 0 / 4 | 3 | 4 |
| — | `Kubernetes` | 39 / 0 / 4 | 3 | 4 |
| `PostgreSQL` | `Kubernetes` | 40 / 0 / 3 | 5 | 6 |

The proposed aliases added exactly two pairs on each replay, `rds/security`
for bulletin 2026-182-AWS and `eks/security` for 2026-187-AWS. The November 26
PostgreSQL release kept both original labels. No prior pair disappeared.
Both CloudWatch Observability add-on posts already named `Amazon EKS` and
produced no pair under either policy. The corpus item about AWS Transform
names Aurora PostgreSQL as a migration target and also stayed unmatched.

The bare names and proposed phrases produced identical pairs on both samples.
Match evidence gained an alias on 21 existing corpus pairs with the bare
names and on six with the proposed phrases. The proposal favors phrases that
name the engine or managed add-on directly.

Two synthetic test cases mention an upstream component and say “Aurora is
unaffected” or “EKS is unaffected.” Both omit the full proposed alias. Adding
the corresponding bare name, component name or generic alias to the policy
makes each case match. With “Aurora PostgreSQL is unaffected” or “EKS add-on
is unaffected” substituted, the baseline produces no pair and the proposal
produces the corresponding security pair. The matcher recognizes the literal
phrase even in a negated sentence. These tests sit outside the two replay totals.

The generic names each added one further feed pair. `Kubernetes` produced a
false `eks/security` alert on the Envoy launch, which discusses proxy patching
and Kubernetes integration. `PostgreSQL` produced an unlabeled `rds/security`
pair on the pgactive bulletin. RDS release notes list pgactive 2.1.7 for
PostgreSQL 17.8, within the upstream bulletin's affected range. The patch
status of the managed build is unverified. The 64-item corpus excluded this
bulletin. The [subsequent label decision](#proposed-2026-11-28-pgactive-corpus-label)
records it as a miss for both policies.
[AWS bulletin 2026-198-AWS](https://aws.amazon.com/security/security-bulletins/2026-198-aws/) · [RDS for PostgreSQL release notes](https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-versions.html)

`make evaluate-corpus` scored the proposed policy at 1.000 precision and
0.930 recall, above the 0.950 and 0.800 global floors. EKS security went
from 3/4 to 4/4 and RDS security from 11/12 to 12/12. The three misses are
synthetic RDS version updates. This policy retains all 12 service/risk pairs.

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `378ad693c7f11faf78286dec8268ca5499afc8a557f06bf62cf2dfc1b8f65444` |
| `corpus/announcements.json` | `a4171fc59526b37fd3d780d0bfd010916c695e55977e76e388d5fd1008ae08b1` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

<!-- production-policy-pairs:start -->
| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 4 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 12 | 0 | 1.000 | 1.000 |
| `rds/service-version-update` | 6 | 3 | 1.000 | 0.667 |
<!-- production-policy-pairs:end -->

## Proposed 2026-11-28 pgactive corpus label

For issue #231, the owner retained the `Aurora PostgreSQL` and `EKS add-on`
aliases merged in #232 and labeled bulletin 2026-198-AWS a historical
`rds/security` case. RDS for PostgreSQL 17.8 included pgactive 2.1.7.
The bulletin covers upstream versions from 2.1.0 up to, but excluding,
2.1.10. This makes it potentially relevant to RDS users who enabled the
extension. The managed build's patch status is unverified.
[AWS bulletin](https://aws.amazon.com/security/security-bulletins/2026-198-aws/) · [RDS release notes](https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-versions.html)

The fixture takes its URL, publication time, title and summary from the
November 28 four-feed capture replayed through `FeedWatcher`. The captured
text contains `CVE` and no configured RDS alias. Prefixing the title with
`Amazon RDS` in a diagnostic replay made the security rule fire under both
the policy active at 20:42 EST and the merged policy. On the original 171 feed
items the merged aliases still added exactly the Go Wrapper and Private CA
Connector bulletin matches and lost none.
[Capture hashes](#proposed-2026-11-28-corpus-revision) · [Alias comparison](#proposed-2026-11-28-security-bulletin-aliases)

The corpus now has 65 items (50 historical and 15 synthetic) with 44 expected
pairs. That earlier dev policy scored 38 true positives, zero false
positives and six misses on these items (recall 0.864). The merged policy
scored 40 true positives, zero false positives and four misses (precision
1.000, recall 0.909), above the global floors of 0.950 and 0.800. It caught
12 of 13 expected `rds/security` matches. The other three misses are synthetic
RDS version updates. This policy retains all 12 service/risk pairs.

| Input | SHA-256 |
| --- | --- |
| `config/dev.yaml` | `378ad693c7f11faf78286dec8268ca5499afc8a557f06bf62cf2dfc1b8f65444` |
| `corpus/announcements.json` | `9d684eb26f786993f94305cda8e487ae7be3f46fda0c08f9c54a45662a80a4ef` |
| `corpus/thresholds.json` | `bbd6eb5d530fe6e3e1653a0b2f15508e33df7ccdb45f817f1f66a7a8ed21b25a` |

<!-- production-policy-pairs:start -->
| Service and risk type | Historical positives | Synthetic positives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| `eks/breaking-change` | 0 | 0 | undefined | undefined |
| `eks/end-of-support` | 0 | 3 | 1.000 | 1.000 |
| `eks/security` | 4 | 0 | 1.000 | 1.000 |
| `eks/service-version-update` | 2 | 3 | 1.000 | 1.000 |
| `lambda/breaking-change` | 0 | 2 | 1.000 | 1.000 |
| `lambda/end-of-support` | 1 | 0 | 1.000 | 1.000 |
| `lambda/security` | 1 | 1 | 1.000 | 1.000 |
| `lambda/service-version-update` | 1 | 0 | 1.000 | 1.000 |
| `rds/breaking-change` | 0 | 0 | undefined | undefined |
| `rds/end-of-support` | 0 | 4 | 1.000 | 1.000 |
| `rds/security` | 13 | 0 | 1.000 | 0.923 |
| `rds/service-version-update` | 6 | 3 | 1.000 | 0.667 |
<!-- production-policy-pairs:end -->

## Dev S3 alias promotion

On November 28, 2026, dev S3 promoted `Aurora PostgreSQL` for RDS and
`EKS add-on` for EKS. The active pointer moved from the earlier release
(`f50683a7…`) to `c72555a05273793f66402b563ba5441ba7b2e679e93814c17e2e2d447f1ae642`.
The publisher’s compatibility probe returned the new release ID.

At 23:03:34 EST (04:03:34 UTC on November 29), the operator reread the
active pointer and the exact S3 versions it named. The config matched
`config/dev.yaml` at `f950829` byte for byte. Its SHA-256 was
`378ad693c7f11faf78286dec8268ca5499afc8a557f06bf62cf2dfc1b8f65444`.
The inventory bytes matched the previous release. [Config at the promoted commit](https://raw.githubusercontent.com/lilabrooks/aws-public-change-feed/f950829b07a5608de3296643420827bc1c1907d8/config/dev.yaml)

During preview, the plan set the pointer’s `promoted_at` field to
`2026-11-29T04:02:11Z` (23:02:11 EST). The operator checked the watcher
immediately before running `apply` and again after it completed.

| Watcher check on November 28 (EST) | EventBridge schedule | Lambda reserved concurrency |
| --- | --- | ---: |
| Before promotion, 23:03:16 | `DISABLED` | `0` |
| After promotion, 23:03:32 | `DISABLED` | `0` |

References verified: 2026-11-28.
