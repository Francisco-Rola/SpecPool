# What a receipt must prove

Given one initial world and one decided sequence, compare execution with a
serial engine processing that sequence. The reference is the canonical prefix
immediately before each transaction. Matching the final store alone can hide a
different event, return value or failed transaction.

## Rust engine

1. A worker sees a launch-time view of successful predecessor versions. Its own
   overlay masks those versions. Speculation cannot modify the canonical world.
2. A receipt belongs to one engine and records the request, context, status,
   reads and detached effects. Inspection borrows a ReceiptView. No mutable
   dereference is exposed. Previously written code that edited fields must use
   a fixture or construct a dependency inside a validator unit test.
3. The strict execution entry point rejects duplicates, foreign receipts and
   mismatched requests or contexts before applying writes. Split-phase
   reconciliation discards unmatched predictions and executes missing requests.
4. Validate point reads including absence, ordered range results including
   phantoms, balances, all-denomination queries and contract metadata.
   Writes that mask a read locally must also mask it during validation.
   A blind write alone does not require the old value.
5. Apply a valid receipt or replay a stale request. Failed top-level calls
   retain dependencies and no commit-ready effects. A changed input can make
   replay succeed. Reads influencing a reverted child may still affect its parent.
6. Reused, replayed and freshly executed counts sum to decided transactions.
   Omitted predictions are accounted for separately. Timing may change with
   worker count. State and supported transaction outputs must agree.

Height, time and chain ID participate in receipt matching. Position does not.
Contracts reading Env.transaction.index must not use cross-position reuse.
Other execution inputs outside tracked dependencies must remain fixed.

Engine clones share a canonical writer mutex. A reconciliation holds it across
validation, replay and application. Speculative workers never take that mutex.
Native callbacks must use their transaction context and must not re-enter an
engine writer. A reader can see an intermediate committed prefix. There is no
whole-block snapshot isolation for external readers. Deferred execution returns
writes without reserving the world. The caller must enforce ordering and
validity until application. The writer mutex does not specify consensus order.

## Wasmd evaluator

The regular runner indexes receipts by candidate position. A successful
launch publishes a detached delta. Validation checks the latest canonical
writer for each relevant location. A writer absent from the launch view or
replayed since launch forces reconsideration. Include discarded speculative
writes in the invalidation footprint even when replay no longer writes them.

A repeated write to the same location replaces the latest writer. When
different locations share a fingerprint, the point index conservatively tracks
earlier writers as well. This can cause extra replay.
An ambiguous store binding cannot be used to capture a delta. Range checks use
raw keys and store identity. The reference scan can report extra overwritten
predecessors. Compare results with serial execution before interpreting replay
counts. Store names must be unique and stable across the evaluation.

A speculative failure is replayed. A failed canonical replay rejects the
benchmark run. Do not retry on a partially applied world. The evaluator uses
an infinite gas meter and checks committed state against the serial branch.
This does not certify gas, fees, logs or complete protocol equivalence.

The divergence diagnostic reuses one completed preparation on disposable
branches. It guards against removed and reordered visible writers and checks
each changed order against its own serial execution. Only the original order
updates feedback. Its cutoff is modeled after the fact.

## Regression map

| Property | Fixture |
| --- | --- |
| All six orders, eight candidate subsets, one and three workers | generated_candidate_orders_match_serial_execution in validation_replay.rs |
| Failed calls, metadata, phantoms, masks and foreign receipts | validation_replay.rs and validation.rs |
| Launch visibility, cutoffs, omitted writers | parallel_execution.rs |
| Atomic nested execution | bundle_execution.rs |
| Latest-writer lookup, aliasing and bridge shutdown | beacon_invariants_test.go and rust_symbgraph_bridge_test.go |
| Feedback timing | evaluation/middleware/test_feedback_tail.py |

These are bounded tests. They do not prove safety for arbitrary contracts or
every thread interleaving.
