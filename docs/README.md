# Engineering guide

Start with the [architecture](architecture.md) to see where Rust scheduling
ends and each execution environment begins. Follow a receipt through
[validation and replay](correctness.md) to understand the constraints on reuse.

| Task | Guide |
| --- | --- |
| Build, test or diagnose a checkout | [Development](development.md) |
| Understand persistent keys and dense local indexes | [Profile identity decision](adr/0001-profile-identity.md) |
| Inspect graph compaction and adaptive scheduling | [Implementation notes](implementation-summary.md) |
| Compare measurements across revisions | [Reproducibility](reproducibility.md) |
| Choose an evaluator or render an existing run | [Experiment index](../evaluation/README.md) |
| Check attribution and release constraints | [Provenance](provenance.md) |

The [historical VM audit](audits/cosmosse-vm-audit.md) concerns an earlier
fork. Use the runtime manifest and lockfile for the current engine dependencies.
