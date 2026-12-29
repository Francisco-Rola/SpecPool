# Reproducing SpecPool experiments

## Choose the question first

| Question | Entry point | Inputs and interpretation |
| --- | --- | --- |
| Does replay preserve the fixture's result? | make demo | No trace or consensus process |
| How long does the scheduling step take? | make benchmark | One fixed three-call graph, release build, no parsing or feedback in the timer |
| How much does point validation cost? | Go benchmark below | 384 distinct writes and point checks, including index construction |
| How do two scheduling policies compare? | [Matched smoke workflow](../evaluation/middleware/README.md) | Generated native calls with the same Wasmd executor and validator |
| Which native configuration should I reconstruct? | [Final native campaign](../evaluation/middleware/FINAL_PUBLICATION.md) | Three timed repetitions with separate one-sample verification stages |
| Where are the historical trace inputs? | [Evaluation inventory](../evaluation/README.md#frozen-external-inputs) | External S1/S3/S4 bundles, access traces and manifests required |

```sh
(cd benchmarks/cosmos-wasmd-blockstm-s3 && go test -mod=readonly -run '^$' -bench '^BenchmarkBeaconValidation$' -benchmem -count=5)
```

The scheduler and index measurements are local microbenchmarks. Neither
predicts block latency. Use an idle machine, fix CPU allocation and alternate
baseline and changed builds. Warm caches consistently. Retain all repetitions,
report the median and spread, and record bytes and allocations for Go.
Do not infer a speedup from one run. Compare on the same workload version.

## Native campaign

The final native driver is run_redesign.sh with the settings linked above.
The earlier matched workflow defaults to five samples. Keep those data
separate. The ordinary timed configuration uses 20 blocks of 384 transactions
and four workers, subject to explicit sweep overrides. The grouping baseline
implements a historical contract grouping policy on supplied targets. It
shares the evaluator and omits the original predictor and ordering pipeline.

The divergence diagnostic tests seven alternatives, including reversing or
replacing the last 5%, 10% or 20%. It charges planning and the preceding
feedback time against a modeled cutoff. The work completes before receipt
availability is evaluated. Compare each changed block with its own serial
branch. Never use the entire diagnostic run wall time as a latency sample.

## Metrics

For block i, let P be planning plus speculative execution, R reconciliation and
remaining execution, Fprev the previous block's deferred feedback (zero on the
first block), and C the available ordering interval. With deferred feedback,
the modeled remaining execution is:

```text
tail = R + max(0, P + Fprev - C)
```

For synchronous accounting do not charge feedback twice. Report raw phase
times, total work, replay counts and the chosen window alongside ratios.
Post-order speedup compares serial execution with R. A modeled tail includes
overrun. Neither measures sustained network throughput. Include serial and
single-lane contention controls. Keep failed, timed-out and undefined samples
visible and separate from valid zero measurements.

## Record and preserve

1. Preserve an unmodified source revision for each paper campaign. The current
   snapshot is not certified as the exact revision used for any figure.
2. Record revision, clean status, lockfile and binary hashes, Rust/Go/Python
   versions, Python package freeze, OS, CPU model, affinity, RAM and load.
3. Save resolved flags and environment overrides, seeds, profile and workload
   hashes, calibration, worker counts, cache policy, samples and run order.
   Redact credentials and private paths before sharing.
4. Save raw JSONL, per-block serial checks, resource logs, sample summaries,
   plotting version and final figures together. Reject incomplete or mismatched
   runs. Retain raw data outside Git with access permissions appropriate to it.
5. Compare time and memory distributions on the same host after checking
   equivalent outputs. Investigate changes exceeding observed run-to-run
   variability. Keep the original data when changing validation or locking.

The original trace bundles, measured outputs and campaign revision must be
obtained separately to replicate historical figures. The cluster workflow and
older planning notes are retained for provenance. A smoke run does not
reconstruct a publication result.
