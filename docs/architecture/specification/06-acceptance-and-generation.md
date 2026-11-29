# 6. Acceptance and implementation sequence

## Live-window acceptance

The M4 / L-58 controller in accepted
[ADR-030](../../adr/030-bounded-live-windows-and-terraform-parking.md) adds these
checks without repeating the accepted matching, recovery, or load cohorts:

- Evaluate every Terraform lifecycle phase against the controller's expected
  trigger/concurrency map, including legacy null mode and shadow fencing.
- Reject out-of-scope plans, code changes, retained-resource deletion, unexpected
  output changes, stale owners, expired activation, and malformed windows.
- Bind permitted computed unknowns to the pinned provider schema. Exercise each
  computed-only Lambda/mapping attribute, reject known metadata changes and
  configurable unknowns (including nested or previously null inputs). Real
  transition plans remain a separate first-use gate.
  The normal repository gate initializes Terraform before running the offline
  provider-schema test; standalone unit runs report a skip if no provider is cached.
- Evaluate the actual mapping postcondition for absent and empty blocks and
  enabled metrics across every phase and legacy null mode. Only `stopping` and
  `parked` may bypass its metrics rejection. Trace the resulting plan decisions
  through mandatory shutdown and monitoring removal before final drift refusal;
  no successful parked receipt may result from unresolved metrics drift.
  Trace API read-back through snapshot and verification in
  every phase, accepting only absent/empty metrics and rejecting enabled or
  malformed configurations. Keep metrics changes outside the lifecycle
  allowlist. Fresh transition plans must preserve the empty representation
  while changing only permitted controls; post-apply convergence is a live gate.
- Evaluate the actual failure-queue policy renderer for every watcher/dispatcher
  runtime-presence combination, including absent rule lists and different
  account/Region inputs. Compare the full decoded policy against exact expected
  grants. Fresh toggle plans must keep the queue policy known and unchanged;
  both known and unknown policy mutations remain lifecycle refusals.
- Bind monitoring deletions to the actual declared alarm names. Prove normal
  removal/recreation and partial-failure recovery with fresh plans.
- Exercise stop before and after callback registration, repeated unpark/park,
  uncertain execution submission, and failed parking retries. Neither early
  stop nor a lost local waiter may cancel the durable cleanup owner.
- Exercise missing and rewound owner records, including a lost stop within
  one generation. Check start, parked success, callback delivery and pruning
  through their operator paths. A prior parked row must never make `live-park`
  report success while its successor holds a reservation awaiting submission.
  Exercise first use, legacy adoption before and after execution-history
  expiry, competing claims, exact reservation retries and parking-only takeover
  offline. Expired legacy adoption requires a uniquely attributable closeout,
  its retained bundle and parking receipt versions, and no evidence of a later
  owner. Capture the first window's closeout after its successor's, prune the
  successor's bundle, and verify that the surviving closeout blocks adoption
  before either ownership write. Exercise conflicting reads and callback
  registration, and refuse a changed `AwaitPark` definition before reserving
  or resubmitting an activation.
  A supervised cutover still needs deployed workflow, IAM and parking evidence.
- Interrupt a local test and fail its best-effort early-park request with provider
  and unexpected exceptions. Require exit 130, a fixed warning, and no private
  message or traceback. Interrupting unpark must not request early parking.
- Inject evidence/inventory/drain failures and prove mandatory fencing is still
  attempted. Keep test result, control result, evidence completeness, unresolved
  work, and deadline overrun separate.
- Bind build and queue timeouts, retry settings, invocation waits, minimum
  windows, and the readiness wait to the reviewed shared timing budget. Reject
  unknown/malformed budget fields and budgets too small for planned work.
- Reserve remaining activation work as well as case time, reject insufficient
  time before enabling, and reject overruns before readiness or delivery. Bind
  the notification timeout and full terminal-failure allowance to the budget.
- Read worker concurrency from canonical deployment policy in both the controller
  and Terraform fixture. Bind the exact mapping UUID to its IAM update grant;
  live replacement drift requires a separate comparison. Reject waiter success
  with incomplete evidence even if an execution reports `SUCCEEDED`.
- Exercise omitted/empty `CASE`, delivery refusal evidence and stop/outcome
  recording, and an immutable bundle containing the timing file and declared
  artifact inputs whose names include digits. Keep unknown-input rejection.
- Before operational use, complete service-side state-machine validation, exact
  IAM/plan review, manual and deadline round trips, loss of the local waiter,
  and final parked Terraform convergence. Local mocks are not the live proof.
- Bind the build role's S3 tag-refresh read to `apcf-config-dev` only. Removing
  that read or widening its resource fails regression checks; it grants no S3
  tag writes. Exercise provider refresh under the actual build role live.
- Bind artifact-object tag reads to the configuration bucket's application
  artifact prefix only, with no tag-write grant. Regression checks reject missing
  read actions, widened prefixes, and blanket `s3:*` grants. Require a full read-only plan
  under the build role before retrying recovery after a permission repair.
- Evaluate the actual schedule-tag IAM statement through Terraform in an
  isolated fixture. Require only `events:TagResource` on the three exact runtime
  rules, the four fixed runtime request-tag values, an exact allowed key set,
  and a non-null key set. Reject alternate/wildcard tag grants, tag removal,
  widened resources, missing conditions, changed values, and extra keys.
  Policy simulation must cover allowed and refused request contexts before
  maintenance apply; simulation does not replace live provider qualification.
- Verify failure-only notification patterns, exact-topic publication roles,
  minimal payload transforms, retained rule ownership, and failure-preserving
  cleanup notification states. Keep these checks separate from live receipt
  evidence. For supervised short dev windows, reuse the confirmed unchanged
  build-failure receipt and record the unidentified terminal-email route and
  live failed-publication result as unverified. Require operator availability
  through terminal results, independent parked verification, and recovery of
  failed or uncertain cleanup. Before unattended use, complete
  [L-59](https://github.com/lilabrooks/aws-public-change-feed/issues/205): inspect
  existing terminal emails first, identify each required route's receipt, and
  qualify live failed-publication preservation under separate authorization.
  Do not repeat proven unchanged paths or introduce fault injection into an
  ordinary live window. Changed notification mechanisms require reassessment.
- Close only successful terminal sessions with exact owner input, complete
  converged receipts, and no recorded unresolved delivery or queue work. Allow
  a successful recovery owner; reject ambiguous receipts and changed ownership.
- Prune only reviewed exact versions after 90 days from verified closeout.
  Recheck the current owner before each deletion; reject changed previews,
  unknown schemas, missing ownership, future/expired clocks, cross-session
  references, and unversioned objects. Partial deletion must remain retryable
  without expanding the approved inventory, and absence must be read back.
- Preserve current-session artifacts, unresolved/failed sessions, unproven
  orphan uploads, new unapproved object versions, and immutable closeouts.
  Closure capture failure cannot block normal parking or disclose private
  error payloads. No live deletion follows from these local acceptance tests.

The fixed delivery protocol remains preview/hash/apply with one attempt and no
extension of a quiet sample. Observation completion alone does not prove a
positive match or replace the runtime acceptance criteria below.

The [September 8 supervised qualification](../../evidence/l57-l58-supervised-live-window-2026-09-08.md)
records the passing manual/deadline lifecycle and fixed L-57 observation for the
exact deployment. Per-use gates and requalification after relevant changes
remain mandatory; L-59's unperformed tests do not block supervised acceptance
and are not reported as passing.

## Resource-tag acceptance

- Every declared resource uses its component's shared tags or an exception
  checked against that root's locked provider schema. A new unclassified type,
  missing tags, or wrong component expression fails the coverage test.
- Real provider-free Terraform evaluation preserves supplementary input tags
  and fixes project, deployment, management, and component values, including
  the isolated preflight deployment. Tag expressions use only static identity
  inputs; live phase, deadline, and session data cannot enter them.
- Known tag additions/removals and unknown tag values remain outside routine
  toggle plans in every managed phase. Each refusal starts from a passing
  control-only plan with unchanged tags. Monitoring recreation inherits the
  complete tag map through every alarm's shared expression.
- Before live tagging maintenance, verify parked controls and no active owner,
  review complete private-input plans, and require tag-only in-place changes.
  Apply remains separately authorized. Read back tags and parked controls,
  then require fresh no-change plans and a newly reviewed bundle before unpark.
- Billing-tag activation and eventual report attribution are separate operator
  checks. Source coverage and Terraform validation do not prove either one.

## Terraform security scan acceptance

- Trivy scans every root in the Makefile's `TERRAFORM_ROOTS` inventory as a
  separate entry point, at LOW through CRITICAL severity. Each JSON output
  reaches the baseline comparator under its own root name.
- The inventory has one literal assignment and equals the immediate `infra/`
  directories containing Terraform source files. Appended assignments and
  source roots missing from the inventory fail the tests.
- Workflow tests compare scan commands, comparator inputs, and baseline roots
  against that inventory. A missing, extra, or duplicate scan or comparator
  input fails, including when a new Terraform root is added.
- The reviewed baseline classifies every finding. Changed findings fail the
  comparison. Tests load the committed baseline through the comparator, bind
  rule IDs and statuses to their reviewed classifications, restrict the PITR
  exception to preflight, and check occurrence paths against each root's source
  files, including preflight's central module. The security job and its steps
  must remain unconditional and may not tolerate errors.
  While the [operations SNS topic limitation](05-security-and-operations.md#operations-sns-topic-encryption)
  applies, retain one HIGH `AWS-0095` finding for `infra/central/sns.tf` in
  each of the central and preflight scans.
  The supervised-dev limitations retain five LOW `AWS-0089` occurrences
  across bootstrap (two), central, preflight and live-control, and one MEDIUM
  `AWS-0024` on the live-control table. Its disposition is separate from the
  two preflight occurrences. Source scans do not
  establish applied IAM permissions, encryption, recovery, or lifecycle state.

## Contract acceptance

- Given a clean checkout, the six canonical release and delivery examples load
  as one bundle, every document passes its paired JSON Schema, and all
  cross-document semantic checks pass. The separate illustrative Lambda
  package manifest passes its own schema and known-answer checks.
- Given documents that pass their schemas individually but disagree on projections, references, routes, or release data, bundle validation fails.
- Given an example edit that changes release or event identity inputs without recalculating dependent hashes, bundle validation fails.
- Given an unknown field in any owned object, validation fails.
- Given a mismatched release hash, version, key, route, environment policy, profile, service, alias, destination, or identity field, validation fails.
- Given a rejected configuration or event mutation, a regression test proves the rejection.
- Given an older contract version, runtime either has an explicit compatible reader or rejects it before state changes and secret reads.

## Release publication acceptance

Preconditions follow [ADR-019](../../adr/019-s3-preconditions-for-release-publication-and-promotion.md).

- Given a release object write, the request carries `If-None-Match: *`, and an existing object at that key returns `412` and is adopted only when its SHA-256 matches the computed hash.
- Given a promotion, the `If-Match` ETag comes from the same read that produced the state the publisher decided against.
- Given a stale ETag, promotion returns `412`, publication stops, both release IDs are reported, and no retry re-issues the write.
- Given a first promotion into a deployment with no pointer, the write uses `If-None-Match: *`, and a `412` there sends the publisher back to the `If-Match` path.
- Given `409` on promotion, the publisher re-reads the pointer and records convergence on the desired release rather than attributing the write to itself.
- Given `404` on an `If-Match` promotion, publication stops and raises an operational alarm, and no automatic fallback to `If-None-Match` re-creates a deleted pointer.
- Given 403 on an unversioned active-pointer read, the adapter lists with the
  complete key as `Prefix` and `MaxKeys=1`; no exact key becomes
  `ObjectMissing`, an exact key preserves the read denial, and a failed or
  malformed probe remains a refusal.
- Given a direct 404, a read with `versionId`, or a non-403 failure, the adapter
  issues no list request and preserves the existing classification.
- Given a read that supplies a `versionId`, the role holds `s3:GetObjectVersion`; a policy granting only `s3:GetObject` fails that read.
- Given release-publisher and feed-watcher IAM, each list grant names only the
  configuration bucket and requires the complete active-manifest prefix plus a
  maximum result count of 1.
- Given a rollback, the publisher reads the historical pointer version by ID and writes a new pointer carrying a fresh `promoted_at`, so the restored pointer never reproduces the ETag of the version it restores.
- Given concurrent publishers promoting different releases, exactly one pointer version wins each compare-and-swap and the loser stops without overwriting.

## Feed acquisition acceptance

- Given a live feed lease, another owner cannot claim it; after expiry, one new owner may take it with a higher state version.
- Given an unapproved scheme, host, port, credential-bearing URL, private or special IP, DNS rebind, redirect, invalid certificate, oversized body, unsupported content type, entity expansion, excessive items, excessive characters, or timeout, the fetch fails closed and does not advance validators.
- Given fetched bytes, an exact bounded snapshot becomes durable before parsing; a snapshot failure creates no announcement or candidate work and does not advance validators.
- Given a valid `304`, last success advances and no announcement work is created.
- Given one failed feed and three successful feeds, successful items continue and the failed feed keeps its prior checkpoint.
- Given overlapping feeds containing one canonical URL, one announcement is evaluated with merged sorted provenance.
- Given concurrent announcement updates, compare-and-swap preserves both revision and provenance histories; later observation time owns current content and equal times choose the lexically smaller revision ID.
- Given a feed response that creates candidates, ETag and Last-Modified advance only after all candidate and outbox records are durable.
- Given more than 25 candidate IDs, deterministic immutable response pages cover all sorted IDs; a zero-candidate response has one empty page, and a changed cross-feed coalescing result creates a distinct page-set identity without conflicting with an earlier replay marker.
- Given several fetched feeds in one invocation, the final checkpoint transaction advances all exact owned versions or none of them.
- Given a crash after partial durable writes, replay fills missing records without changing logical IDs or duplicating posted work.
- Given less than the invocation reserve, the watcher claims no additional feed and leaves it for a later schedule.

## Retained-source replay acceptance

- Given one exact retained snapshot and retained pointer version, preview verifies the runtime key, metadata, body digest, exact release object versions, application digest, parser limits, operator, purpose, and expected route set before writing a canonical plan.
- Preview runs against shadow stores seeded by strong reads. Announcement, response-page, candidate, delivery, and feed-checkpoint state remain byte-for-byte unchanged.
- Given an existing candidate and delivery record, apply reuses both and creates no delivery work. Given an existing candidate with a missing delivery record, apply rebuilds the request from that stored candidate.
- Given missing announcement, candidate, delivery, emission-reference, or page state, unchanged apply fills the missing records through the normal conditional writers and verifies their durable read-back.
- A changed snapshot, missing exact release, changed release reference, changed parser limit, changed route result, changed inspected state, changed plan byte, or wrong plan digest refuses apply before its first write.
- The source-replay role can read only retained snapshot and release inputs, can read or write only `ANNOUNCEMENT#*`, `RUN#*`, and `CANDIDATE#*` records, and has no feed-checkpoint, scan, query, delete, queue, secret, or snapshot-write permission.

## Matching acceptance

- Given service evidence and distinct positive risk evidence, the configured rule can match.
- Given only a service alias, only a risk term, an excluded term, overlapping evidence, or a substring without phrase boundaries, no candidate is emitted.
- Given a profile without the service, its environment is absent.
- Given a disabled environment, it is absent and its reason remains available for configuration review.
- Given two routes, each candidate contains only that route's sorted environment IDs.
- Given a title or summary edit, a new revision and candidate ID can result.
- Given only added provenance or corrected publication time, no new candidate is delivered.
- Given the historical corpus, recorded per-service and per-risk precision and recall meet the approved thresholds in [ADR-018](../../adr/018-corpus-evaluation-and-matching-thresholds.md).

## Candidate and outbox acceptance

- Given the same normalized inputs and release, repeated runs produce byte-equivalent identity fields.
- Given a rule ID rename with the same risk type and evidence, candidate identity remains unchanged.
- Given a risk type, service, revision, or route change, candidate identity changes.
- Given a changed matching environment set, audience fingerprint and candidate identity change.
- Given a candidate over its byte limit, no dispatchable delivery is created and the failure is visible.
- Given an existing candidate or delivery record, conditional writes preserve the prior immutable content.
- Given an expired terminal item that DynamoDB has not deleted, replacement succeeds only when the condition proves its TTL is in the past.
- Given unresolved work, TTL cannot delete the evidence needed for recovery.

## Dispatch and queue acceptance

- Given due `pending_queue` work, the dispatcher sends an exact version 3 request with group ID equal to destination key and dedupe ID equal to the claimed dispatch ID.
- Given an uncertain SQS result or failed post-send state update, redispatch reuses the claimed generation and dispatch ID.
- Given a future retry, the next due dispatch increments the generation and uses a new dispatch ID, including when it occurs inside SQS's deduplication window.
- Given SQS acceptance followed by a failed state update, redispatch remains safe and worker state suppresses an extra known post.
- Given an unknown SQS send outcome, the record remains recoverable and an alarmable metric is emitted.
- Given two destinations, one destination's ready-work ordering and rate delay do not block the other FIFO group.
- Given queue receives that perform no Slack call, the network-attempt counter does not change.
- Given a FIFO batch failure, the worker stops the batch and returns the failed and all unprocessed records in `batchItemFailures`.
- Given a retry scheduled through `next_action_at`, the worker acknowledges the current queue message and the dispatcher enqueues a fresh request only when due.
- Given a scheduled retry and newer ready work for one destination, the newer work may post first; both still obey destination pacing.
- Given redrive, the request reaches a FIFO DLQ with enough evidence to locate its delivery record.

## Slack acceptance

- Given valid incoming-webhook or bot configuration, the deployed worker posts a synthetic message to each route and records `posted`.
- Given routes sharing a destination, configuration validation rejects duplicate destination aliases or makes them use one identical destination key and pacing record, according to the concrete mode rule.
- Given source text containing Slack control characters or mention syntax, rendering displays it as text and does not create a source-controlled mention.
- Given high priority, only the configured user-group ID may be mentioned.
- Given `429`, the worker bounds `Retry-After`, releases work to durable scheduling, and performs no Lambda sleep for the delay.
- Given a reviewed retryable server response, attempts stop at `max_network_attempts` and terminal escalation is visible.
- Given a permanent credential, channel, hook, or payload error, state becomes `failed_terminal`.
- Given a timeout after bytes may have been sent or a worker crash during `sending`, state becomes `delivery_unknown` and is not retried automatically.
- Given duplicate queue delivery after `posted`, the worker performs no Slack call.

## Recovery acceptance

- Given the central root's defaults, both primary DynamoDB tables have PITR
  enabled for exactly 35 days; the isolated preflight root remains default-off.
- Given the central root, both Terraform-owned primary tables have DynamoDB
  deletion protection enabled. Given `preflight_mode`, both isolated tables
  have deletion protection disabled so the reviewed destroy plan remains
  applicable.
- Given the ordinary central rollout plan for deletion protection, both table
  changes are in-place updates with no delete, replacement, or unrelated
  action. Exact post-apply reads report deletion protection enabled on both
  primary tables.
- Given recovery preview, a stale or future start clock, wrong deployment path,
  account or role mismatch, dirty worktree, changed captured Terraform output
  bytes, unpaused watcher, enabled
  trigger, nonzero queue counter, actionable delivery state, source outside its
  PITR window, existing target, or exceeded inventory cap refuses before restore.
- Preview derives the shared restore timestamp from the earlier provider latest
  time, records the measured nominal-RPO result, reads every source item
  strongly, and records order-independent canonical digests, byte counts, item
  counts, item-type counts, delivery-state counts, and the items TTL-eligible by
  the deadline. It never treats a bounded sample as full-table proof, and fixed
  safety ceilings reject caps above 100,000 items or 256 MiB.
- Apply accepts only unchanged canonical plan bytes and digest, rechecks local,
  provider, source-inventory, and runtime state, and refuses to start a restore
  after the four-hour deadline.
- Evidence capture accepts the same exact plan and digest only under the
  separate recovery-evidence role. It uses one CloudTrail event-name filter,
  the plan's Region and recovery clock, and fixed pagination and event caps. It
  writes canonical evidence only after exactly one successful restore event
  for each target matches account, Region, recovery role and issuer, source
  ARN, target name, restore timestamp, and billing override.
- Both restore calls use the exact primary ARNs, exact derived destinations, and
  one shared UTC timestamp. An existing destination is reusable only when its
  provider restore summary matches both the source ARN and timestamp, or, when
  the summary is absent, exact digest-bound ADR-028 event evidence matches and
  the live table ARN equals the ARN derived from the source ARN and target
  name. Evidence never overrides a conflicting restore summary.
- One accepted restore followed by an uncertain second result is `partial`.
  A failed response is reread by exact destination name, and an unproved result
  stays ambiguous without automatic retry.
- An active restored table passes only when schema, billing, encryption, GSI,
  TTL, 35-day PITR, tags, and protected inventory equal the bound source state.
  Its TTL-eligible digest set may only shrink. Completion after the four-hour
  deadline remains incomplete.
- A successful machine result uses `restore_stage_status=completed` and always
  reports `exercise_status=incomplete_pending_cutover_rollback_and_trigger_restoration`.
  It never claims that the full exercise has completed.
- The recovery role can restore only the primary pair. It has DynamoDB's
  restore-dependent item actions only on exact restore-name prefixes, has no
  item-write action on a primary table, and has no table-delete action.
- The recovery-evidence role has only `cloudtrail:LookupEvents` on `*`, has no
  DynamoDB or runtime action, and retains no raw or unrelated CloudTrail event.
- Given central recovery staging before a restored pair is selected, Terraform
  accepts individual trigger overrides only with PITR enabled, the aggregate
  delivery and reconciler gates disabled, the watcher and dispatcher overrides
  explicitly false, and the worker override explicit. A true worker override
  is the drain stage and requires durable-executor pause false. A false worker
  override is the fully stopped stage and requires durable-executor pause true.
  Every other central-root override combination refuses.
- Given a cutover input, Terraform refuses unless PITR remains enabled, watcher
  execution pause has set all four durable executors to zero concurrency, all
  four trigger requests are false, the names use the primary restore prefixes,
  both names share one exercise ID, and the plan digest is lowercase SHA-256.
- Given an accepted cutover, every runtime environment, table and index IAM
  resource, alarm, dashboard dimension, and output uses the restored pair.
  Clearing the input returns all of them to the retained primary pair.
- Given overdue pending work, the reconciler makes it dispatchable or raises a bounded-age alarm.
- Given an expired sending lease, the reconciler marks it unknown.
- Given due pending or retryable work, the reconciler uses the dispatcher's existing claim and FIFO send path.
- Given an old queued record, the reconciler reports it without enqueuing another message because age does not prove absence from SQS.
- Given more recovery work than one bounded run may inspect or repair, the reconciler emits saturation and leaves the remainder durable for a later run.
- Given a DLQ item, the runbook can trace request, candidate, release, destination, and last state.
- Given delivery-DLQ recovery, one operator command can preview, start, inspect,
  and cancel the native SQS task without receiving or rewriting individual
  messages.
- Given preview or status, the tool verifies the exact FIFO source/DLQ policy
  pair, lists recent tasks, reports bounded approximate counts, and performs no
  SQS mutation.
- Given start, the tool requires explicit apply and a movement velocity from 1
  through 500, refuses an active task or wrong queue topology, and omits a
  custom destination so messages return to their original source queue.
- Given cancellation, the tool requires explicit apply and an exact handle for
  a currently running task. Given an ambiguous start or cancellation result,
  it directs the operator to status inspection before another mutation.
- Given any task report, neither the tool nor the runbook claims an exact
  message-count boundary. They state that cancellation can lag, new DLQ work
  can join a running task, source traffic can interleave, and SQS assigns new
  message IDs and enqueue times.
- Given an operator-approved unknown replay, audit history records operator, reason, old attempt, and new attempt before another call.
- Given a stale state version, wrong prior attempt, existing reservation,
  unexpected TTL, or full 25-entry history, an unknown replay writes nothing.
- Given a successful unknown replay, the existing dispatcher preserves the
  reserved attempt through FIFO queue acceptance. A destination-pacing retry
  preserves it through `failed_retryable` and redispatch, and the worker
  consumes it in the sending claim before contacting Slack.
- Given operator evidence that Slack already contains the unknown attempt's
  message, one preview-first action records bounded found-post history, moves
  the exact `delivery_unknown` record to `posted`, applies terminal retention,
  reserves no new attempt, and causes duplicate queue delivery to make no Slack
  call.
- Given each exact ADR-021 correction class, or one of its exact worker-
  exhaustible classes with bounded `attempts_exhausted = true` metadata, a live
  `failed_terminal` record produces a read-only preview and can conditionally
  reserve one terminal replay attempt.
- Given an unlisted response without exhausted-budget evidence, an immutable
  candidate/release/application or payload failure, malformed bounded outcome,
  expired or changed TTL, stale version or attempt, existing reservation, or
  full 25-entry terminal-replay history, terminal replay writes nothing.
- Given a successful terminal replay, dedicated history retains the prior
  response class, exhausted-budget flag, expiry, operator decision, and old and
  new attempts. The stored request, release, application digest, dispatch
  generation, and historical network-attempt count remain unchanged.
- Given a terminal replay after automatic attempts are exhausted, one reserved
  Slack call can succeed. Another retryable response increments the historical
  count and returns the record to `failed_terminal` without reopening the
  automatic budget.
- Given a write response lost after any of the three replay actions, a bounded
  strongly consistent reread reports success only when it proves that action's
  exact history entry and reserved attempt or posted closure. Every other
  post-write result remains ambiguous.

## Source-state retention migration acceptance

- Given a complete projected inventory within its reviewed cap, preview records the exact account, Region, table, assumed role session, active pointer version and ETag, release ID, configuration reference, migration clock, retention values, item counts, update rows, and canonical plan SHA-256 without writing DynamoDB.
- Given an announcement without expiry, its planned expiry equals `last_observed_at + announcement_state_ttl_days`; the write conditions on the observed state version and observation time, sets expiry, and increments the state version once.
- Given a legacy response page, its planned expiry equals `migration_as_of + feed_state_ttl_days`; the write conditions on every immutable proof field and the absence of expiry.
- Every announcement already at or past its derived TTL boundary is listed by exact key and target expiry before apply. TTL eligibility is reported separately from observed DynamoDB deletion.
- A malformed, failed, repeated-page, incomplete, or over-limit inventory produces no applicable plan. Feed checkpoints are counted by the scan bound but excluded from migration rows and never receive expiry.
- Apply accepts only the unchanged canonical plan bytes, unchanged inventory cap, unchanged active pointer, exact release, deployment inputs, Terraform outputs, role identity, and complete projected inventory.
- A conditional conflict stops the apply. Earlier proved updates and every untouched remaining row are reported separately, and the old plan is never retried.
- A lost or failed write response gets one strong reread. The item counts as completed only when that read proves the target; an unreadable result is ambiguous.
- A final bounded inventory validates announcement and page retention separately. It reports expired items still present and already-eligible announcements no longer returned as distinct TTL states.
- The temporary role policy permits only projected `Scan`, strong `GetItem`, and conditioned `UpdateItem` on the source-state table. The role defaults absent and is removed after the recorded migration.
- Conflict-inversion tests first prove that each guarded update succeeds, then change one bound field and prove it writes nothing.

## Removed-feed retirement acceptance

- Given one named feed absent from the exact active release, preview strongly
  reads only its `FEED#<name>` checkpoint and records the release, configuration
  digest, checkpoint state version, URL hash, exact content digest, lease and
  pending-work state, decision time, retention boundary, and canonical plan
  SHA-256 without writing DynamoDB.
- Given a feed still configured, a live lease, pending response work, a changed
  release, state version, URL, content field, decision input, or plan byte,
  retirement apply writes nothing. Each refusal test first proves the unchanged
  condition can proceed.
- Given an unchanged retirement plan, one exact-content conditional update
  records `retired_at`, `retire_after`, the decision identifier, and one higher
  state version while preserving the full checkpoint.
- Given a compaction time one second before `retire_after`, preview refuses.
  Given the exact boundary and unchanged full checkpoint, conditional apply
  replaces its content with the permanent feed-name and URL-hash tombstone.
- Given a tombstoned name in a release with a different URL hash, restoration
  refuses. Given the same name and URL plus a reviewed restoration decision,
  apply creates a valid active checkpoint that retains bounded restoration
  evidence and can be claimed by the watcher.
- Given a lost update response, one strong reread reports success only when the
  exact target is present. An unreadable or mismatched result is ambiguous and
  receives no automatic retry.
- The permanent operator role can get and conditionally update only the exact
  session-tagged feed key. It has no scan, query, put, delete, delivery-table,
  secret, queue, or deployment permission, and the watcher has no source-state
  deletion permission.

## Application package retirement acceptance

- Given deployment retention below 400 days or a newest-retained floor below 10, the tool refuses even if an older schema accepts the document.
- Given truncated, failed, over-limit, malformed, multiply versioned, noncurrent, metadata-mismatched, or delete-marker inventory, preview writes no applicable plan and deletes nothing.
- Given fewer than 10, exactly 10, or timestamp ties at the newest-package boundary, all packages covered by the floor remain retained.
- Given an age exactly at the cutoff, the package can be age-eligible; one second newer is not.
- Given a protected digest and VersionId, only that exact current record satisfies protection.
- Given preview, no S3 mutation occurs and canonical plan bytes have a stable SHA-256.
- Given changed deployment bytes, protection, inventory rows, ETag, VersionId, metadata, or classification, apply is stale before deletion.
- Given apply, every delete names one exact VersionId and recorded ETag; no key-only or batch delete is permitted.
- Given a delete response or exception, an exact-version read proves absence or presence; unreadable status is ambiguous and is not retried.
- Given a partial run, earlier proved deletions and untouched later candidates remain distinct. Only a final complete inventory proving all deleted and retained rows reports `applied`.
- The retirement role can list and retire only the exact artifact prefix. Publisher and runtime roles have no version-delete permission.

## Configuration release retirement acceptance

- Given deployment retention below 400 days or a newest-retained floor below
  10, the tool refuses even if an older schema accepts the document.
- Given truncated, failed, over-limit, malformed, incomplete, multiply
  versioned, noncurrent, hash-mismatched, or delete-marker release inventory,
  preview writes no applicable plan and deletes nothing.
- Given a malformed pointer version, a prefix sibling, a delete marker, no
  single current data version, an absent release, or an object-reference
  mismatch, preview refuses before deletion.
- Every release named by retained active-manifest history is protected. Every
  additional operator-supplied release ID must resolve to the exact inventory;
  an empty additional protection set requires an explicit assertion.
- Given fewer than 10, exactly 10, or timestamp ties at the newest-release
  boundary, all releases covered by the floor remain retained.
- Given an age exactly at the cutoff, an unprotected release can be eligible;
  one second newer is retained.
- Given preview, no S3 mutation occurs and canonical plan bytes have a stable
  SHA-256.
- Given changed deployment bytes, policy, explicit protection, pointer history,
  release inventory, ETag, VersionId, body hash, or classification, apply is
  stale before deletion.
- Given apply, every delete names one exact VersionId and recorded ETag under
  the release prefix. The active-manifest key is never deleted.
- Given a delete response or exception, one exact-version read proves absence
  or presence. An unreadable status is ambiguous and receives no automatic
  retry.
- Given a partial two-object release deletion, the same unchanged plan can
  resume only when fresh inventory proves that every missing row is one of its
  exact deletion candidates. A missing retained row or any new or changed row
  makes the plan stale.
- Only a final complete inventory matching the proved retained set reports
  `applied`. Partial, refused, failed, ambiguous, and unverified results exit
  nonzero.
- The publisher can list versions only for the exact release prefix and
  active-manifest key. Its version-delete permission covers only the release
  prefix. Runtime roles have no version-delete permission.

## Security acceptance

- Feed and dispatcher roles cannot read Slack secrets.
- Slack worker can read only configured Slack secret resources.
- No runtime role can assume a customer-account role.
- Bucket, queue, table, key, log, and secret policies pass least-privilege review.
- Feed and Slack URL validation has DNS-rebinding and redirect regression tests.
- Logs and fixtures contain no credential values or complete webhook URLs.
- Route-isolation integration tests prove that customer context cannot cross a destination boundary.

## Operations and capacity acceptance

- Every component emits a heartbeat and its documented metrics.
- Feed freshness is measured per feed and includes newest observed publication age.
- Given a watcher remaining-time stop or exhausted bounded conditional-state
  retry, the invocation fails for scheduled retry, emits `IncompleteRuns`, and
  does not emit `WatcherFaults`; given another watcher exception, the invocation
  emits `WatcherFaults` and the bounded outward error.
- Watcher faults alarm on one occurrence. Watcher incompletion and the
  AWS/Lambda error backstop alarm only after two consecutive 15-minute
  CloudWatch periods breach; neither alarm claims those samples came from two
  distinct scheduled events. The AWS/Lambda error alarm exists only while the
  watcher runtime is enabled.
- A missing-heartbeat alarm exists only when its corresponding conditional
  runtime is enabled.
- `ReleaseVerificationFailures` retains diagnostic alarm state with no
  notification actions; the invocation's `WatcherFaults` alarm owns paging.
- Alarm subscriptions are configured from reviewed alias/protocol descriptors
  and a private sensitive endpoint map with exactly matching keys. Receipt of a
  test notification is confirmed by an operator.
- A load test at the declared envelope records throughput, duration, concurrency, DynamoDB throttling, queue age, destination pacing, and Slack response classes.
- Given ADR-024 recovery preview, every trigger is disabled, the artifact and
  release identities are exact, all isolated queues are empty, and no
  actionable isolated record exists before the runner creates its two-case
  cohort.
- Given the recovery apply, one source-built `pending_queue` record reaches
  `posted` with one Slack network attempt and one source-built expired
  `sending` record reaches `delivery_unknown` with zero Slack attempts.
- Given the fixed load apply, exactly 5 source-built records are created per
  minute for 10 minutes. Generation stops at 50 records even when metrics or
  terminal states are missing, and a partial result is `incomplete` or
  `failed`, never extended to obtain a pass.
- Given an exercise preview, the expected account, region, deployment ID,
  backend key, configuration bucket, private destination, active release,
  exact persistent artifact VersionId, isolated catalog mirror, function
  identities, trigger states, and saved Terraform plan hash all bind one
  canonical plan.
- Given teardown preview, every planned resource action is `delete` or `no-op`
  under the preflight module or its identity guard. Apply retires only exact
  versions from the exact preflight configuration bucket, applies unchanged
  plan bytes, and reports success only when the preflight Terraform state is
  empty.
- Given any exercise apply, the persistent central Terraform state VersionId,
  table configuration, queue configuration, and alarm configuration still
  match preview, and none of the exact synthetic candidate IDs exists in the
  persistent delivery store. Any mismatch makes the run `failed`.
- Queue visibility, receive threshold, retry delay, network attempts, and reserved concurrency satisfy the tested timing model.
- Given a direct shadow invocation, the expected release ID, application digest, and complete sorted feed-name set must match before feed work. The completed outcome set names that same feed set exactly. The runtime loads and fetches through the deployed watcher path but constructs only fresh in-memory feed, snapshot, announcement, candidate, and delivery stores. Its execution role has no DynamoDB, S3 write, queue, or secret action; a separate operator role can invoke only this function. The result exposes the invocation ID, bounded counts, route IDs, feed outcomes, and only a digest of sorted candidate IDs. Fixed refusal codes survive the Lambda boundary.
- Given application-package publication, malformed or unsafe ZIP members,
  source drift from tracked `HEAD`, a missing or changed ADR-029 manifest, a
  missing configured module, and an unsupported handler declaration are each
  rejected before S3 write. The published exact version carries its byte
  digest, manifest digest, null-framed configured-handler digest, and S3
  SHA-256 checksum. A Linux Python 3.12 gate imports every handler from the
  installed package in an isolated environment. A central Terraform plan
  checks the S3 SHA-256 for every selection except the single exact legacy
  digest and VersionId named by L-53. That unchanged archive must pass the
  fixed legacy qualification command before downtime.
- Given configuration rollback, an unchanged saved Terraform plan first disables watcher, dispatcher, and reconciler scheduling while leaving worker execution available to drain. A second plan disables the worker trigger and sets reserved concurrency to zero for watcher, dispatcher, worker, and reconciler. The shadow evaluator remains callable at concurrency one. After exact read-back and one full longest active-invocation timeout, preview loads the current and retained pointer versions exactly, verifies both releases and the application compatibility gate, records the active pointer ETag and VersionId, and writes canonical plan bytes without mutation. Apply rebuilds the preview, promotes the retained references forward with a fresh time through the existing ETag compare-and-swap path, probes the restored active release, and returns an exact current-pointer read-back. Forward restoration uses the former active pointer VersionId through a second preview and apply; neither operation republishes release objects.
- Given the L-54 application-only follow-up, the L-42 evidence record and restricted manifest verify, and a recorded comparison classifies whether intervening changes can affect the reused exact-version, identity, integrity, compare-and-swap, compatibility-probe, or pointer-read-back claim. An unresolved material difference blocks reuse; an unrelated change does not require another live transition. Current and retained configuration and inventory references plus one retained-source replay resolve read-only, while the active pointer remains unchanged. Configuration mutation is never an automatic fallback. After drain, confirmed pause of all four durable executors, and one full longest-invocation timeout, the exercise captures its durable-state baseline. One saved plan selects the exact qualified predecessor across all five functions and a second restores the exact successor while all durable execution remains paused. Required read-backs and bounded shadow checks pass on both selections. The stopped-interval baseline comparison occurs after forward-package verification and before resumption; no Slack post or unexpected application write occurs in that interval. Restored controls, alarms, producer eligibility, normal operation, and Terraform convergence are verified separately after resumption.
- Release rollback and application rollback exercises preserve historical replay. Application rollback keeps all four triggers disabled and all four durable executors paused while one unchanged saved Terraform plan selects a retained digest and VersionId across watcher, shadow evaluator, dispatcher, and worker plus the reconciler's independent pair. A second saved plan restores the forward package before the recorded concurrency and trigger states resume.
- The watcher, dispatcher, and worker package inputs carry one identical digest and exact S3 object version; a mismatch cannot enable any of those runtimes.
- Every custom alarm declares its metric, dimension shape, and eligible runtime producer set; adding an unregistered alarm, changing its dimensions, or removing an eligible producer fails the reverse alarm-contract test.
- A shared-package input change triggers two same-toolchain builds with byte or SHA-256 comparison. Runtime source, production dependencies or lock, packaged schemas or assets, and package-builder inputs are shared-package inputs; documentation, site, tests, and Terraform alone are not.

## Implementation order

1. Keep schemas, examples, semantic validation, identity test vectors, and ADRs green.
2. Build the historical corpus and matcher evaluation harness.
3. Build immutable release publishing, promotion, loading, and rollback.
4. Implement safe feed fetching, snapshots, source state, normalization, and coalescing.
5. Implement matching, profile mapping, candidate construction, and durable outbox writes.
6. Implement dispatcher, FIFO queue handling, Slack worker, delivery states, and reconciler.
7. Add Terraform bootstrap and central roots with IAM, encryption, schedules, indexes, logs, alarms, and packaging.
8. Run integration, recovery, load, security, shadow, and production preflight tests.

Each step records the passing contracts, tests, or live-exercise result required before the next layer treats it as a dependency.

## Required test fixtures

- Valid RSS and Atom documents from each supported AWS feed shape.
- Conditional `304`, duplicate item, overlapping feeds, edited item, missing date, malformed XML, entity expansion, unsafe URL, redirect, oversized response, and partial feed failure.
- Service/risk positives, hard negatives, phrase boundaries, Unicode, HTML, distinct evidence spans, and excluded terms.
- One route, shared destination, separate destinations, disabled environment, changed profile, and route isolation.
- Every delivery transition, queue duplicate, state-write failure after SQS acceptance, `429`, bounded retry, terminal error, timeout, worker crash, stale lease, DLQ, found-post reconciliation, unknown replay, and terminal replay.
- Release hash mismatch, incompatible version, concurrent promotion, retained rollback, and expired terminal replacement.
- Precondition responses for release publication: `412` on create with matching and mismatching hashes, `412` on a stale promotion ETag, `409` on promotion with the desired release both present and absent on re-read, `404` on `If-Match` against a missing pointer, and a first promotion through `If-None-Match: *`.
- Current-pointer read variants: direct 404, 403 with no exact key, 403 with an
  exact key, a prefix sibling, list failure, malformed list response,
  versioned 403, and another provider status.
- An IAM policy granting `s3:GetObject` but not `s3:GetObjectVersion`, to prove exact-version reads fail closed.
- Publisher and watcher IAM variants with either exact-key list grant removed,
  the prefix widened, the result bound removed, or the list action widened.

## Generation rules

Generated code and infrastructure must follow the current contracts and accepted ADRs. Do not generate placeholder external interfaces, customer roles, account data collectors, or unbounded plugin hooks. Keep producer, matcher, release, state, dispatch, Slack, and operations packages separate behind typed internal interfaces. Runtime names and IAM policies derive from validated deployment input.

## Public walkthrough acceptance

The public page presents one service walkthrough, with captions and chapter
markers. Its current media manifest binds both video renditions, captions,
chapter track, poster, and editable frames; the original MVP assets retain
their separate historical manifest. Site validation rejects a second video player and any media whose bytes
differ from its recorded hash. The readiness explanation
links to the final assessment and preserves that assessment's scope and limits.

## References

References verified: 2026-07-13.

- [AWS Lambda testing guide](https://docs.aws.amazon.com/lambda/latest/dg/testing-guide.html)
- [AWS Well-Architected operational excellence](https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/welcome.html)
- [AWS Well-Architected security](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)
