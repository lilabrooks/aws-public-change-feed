# ADR-031: Verifying the live-window owner after ledger loss

- Status: Proposed
- Date: 2026-11-29
- Owner: Lila Brooks
- Relates to: [ADR-030](030-bounded-live-windows-and-terraform-parking.md), [hardening decisions in #217](https://github.com/lilabrooks/aws-public-change-feed/issues/217)

## Context

The controller reserves a generation before submitting its Step Functions
execution. During that interval the service can look parked. The single-row
controller allowed a second start on a missing or archived row in an offline replay.
Execution listings are eventually consistent. A bundle upload alone cannot
establish who won the conditional reservation.

## Decision

Keep Step Functions responsible for cleanup. Use two items in the existing
dev control table. The controller writes the owner and a new revision together
with a SHA-256 digest of the full owner item in one DynamoDB transaction.
Read both in one transaction before trusting the owner. An absent or mismatched
pair blocks activation, parked success, callback delivery and artifact retirement.
An operator initializes first use or adopts an independently verified, parked
legacy owner during an exclusive maintenance window. If Step Functions has
expired the legacy execution, its immutable closeout binds the generation and
successful execution to exact versions of the source bundle and parking
receipt. The runbook lists the checks for a later owner and the limits of
that proof.

Step Functions registers its callback token on the second item only when the
generation and execution match and the stop flag is clear. Changing the
execution clears the token. Early park records stop before reading the bound
token. A failed owner can transfer its original pinned bundle to parking-only
recovery. The [runbook](../runbooks/live-window.md#recovering-uncertain-ownership)
defines the independent checks and the point where an operator must stop.

## Consequences and rollout

With a newer reservation awaiting submission, the transaction's write
condition rejects a start from an archived row. The paired read also
prevents `live-park` from reporting that archived owner as parked.

The controller retries read conflicts on the pair with bounded backoff.
If callback registration overlaps an ownership write, the workflow retries
registration against the same owner and stop flag. A committed stop sends
the next attempt to normal parking. Exhausted conflicts take the existing
failure cleanup path.

The pair detects loss of either item and rollback across ownership revisions.
Callback registration happens between revisions. Losing only the current
token can delay an early park until its original deadline. Rewinding both
items together can produce a matching historical pair. A restored table must
stay isolated for inspection. The owner deferred ledger PITR for supervised
dev and accepts that prior row contents can be lost. [Scope and revisit conditions](../architecture/specification/05-security-and-operations.md#s3-access-records-and-live-control-ledger-recovery)

Before reserving or resubmitting an activation, the operator client checks
the deployed `AwaitPark` state against the same definition Terraform uses.
Keep the workflow stable through submission. If an older workflow writes a
token into the primary row, even the deadline parking build refuses that
owner before it can fence the functions. A supervisor must arrange manual
fencing if controls are live and ownership cannot be re-established.

Offline tests cover the controller and DynamoDB conditions. Before use, review
the workflow definition and the operator and build permissions, finish every
old owner, adopt the parked deployment and qualify the changed path in a
separately authorized supervised window. Reverting to an older controller
requires an exclusive parked cutover and reconciliation of the current owner.
Mixing controller versions can invalidate the pair.

References verified: 2026-11-29
