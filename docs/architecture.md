# SpecPool architecture

The SpecPool extension uses an Adaptive Conflict Graph (ACG) for scheduling. There are two
execution environments. A Rust engine supports controlled experiments and
differential testing. The Wasmd evaluator embeds the Rust planner in a Go
process and runs its own storage and reconciliation code.

```mermaid
flowchart TD
  P["Source-derived JSON"] --> G["Profiles and predicates"]
  G --> S["Rust transaction scheduler"]
  S --> A["Rust runtime adapter"]
  A --> R["CosmWasm engine"]
  R --> V["Validate values and ranges"]
  S --> F["Rust static library"]
  F --> W["Go Wasmd evaluator"]
  W --> I["Validate visible writers"]
  V --> D["Serial reference comparison"]
  I --> D
```

## From profile to dependency

The offline inputs describe reads, writes and conditions relating keys to
call arguments. The compiler normalizes these inputs. It does not infer a
profile from arbitrary bytecode. See the [identity decision](adr/0001-profile-identity.md)
for stable keys versus dense local IDs. The evaluator derives a family identity
in family_code_hash. That identifier is not a digest of deployed bytecode.

The candidate builder groups calls by profile and instance. It preserves one
node per atomic transaction, even when several calls contribute evidence.
When all members of a key group must execute in order, a chain can preserve
reachability without materializing every pair. The scheduler uses hard edges,
soft risk and confidence to decide which ordering constraints to keep.
Adapter-level bank and funds dependencies are included before final reduction.
A missing symbolic profile can leave a call unscheduled relative to another
call. The VM still executes it and concrete validation remains essential.

## From dependency to receipt

A diagnostic level is a description of a DAG, not a phase barrier. A new task
can launch when its own predecessors finish. The engine validates plan coverage
and ordering in [plan.rs](../runtime/crates/acg-cosmwasm-engine/src/plan.rs).
The Go coordinator freezes completed predecessors at launch. Only successful
deltas enter block-local multi-version storage. Reads select a visible earlier
version or fall back to block-start state. Workers write into isolated overlays.

The Rust engine validates concrete values in canonical order. Go indexes
canonical writes by store and raw key and consults a point fingerprint index
for candidate locations. A changed order requires additional checks. See
[correctness](correctness.md) for replay, failure and ordering rules.

## Ownership across the bridge

One evaluator goroutine owns a runner and the plan, execution and feedback
sequence. A bridge must remain at one address and must never be copied.
Its mutex serializes plan, feedback and close calls on the same handle. It
does not make two concurrent block runs valid. Complete pending feedback
before the next plan. After a bridge panic or failed update, discard that run
and close the handle.

The C ABI takes a borrowed JSON slice for a single call. Rust decodes owned
requests, returns a buffer and supplies its deallocator. Go copies the response
before releasing that buffer. No store or keeper crosses the ABI. A caller
outside the Go wrapper must guarantee exclusive use and one final free.

## Further reading

The [implementation notes](implementation-summary.md) describe compaction,
adaptive feedback and historical metrics. The [experiment guide](reproducibility.md)
distinguishes measured runtime costs from modeled overlap.
