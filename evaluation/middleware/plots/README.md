# Plotting SpecPool results

Run `make list-plots` from the repository root to inventory the plotters in
this directory, including the three publication scripts. The command only lists filenames.
Install dependencies in the [development environment](../../../docs/development.md)
before rendering figures.

| Script | Input and purpose |
| --- | --- |
| `plot_final.py` | Native publication archive, seven PDFs for Figures 5–9 and supporting CSVs |
| `plot_final_granularity.py` | Figure 7 and its native granularity CSV in isolation |
| `plot_final_traces.py` | S1/S4 headline and worker sweeps from trace summaries or archived vector plots |
| `plot_redesign.py` | Native campaign archive, including feedback timing and divergence diagnostics |
| `plot_middleware.py` | Earlier matched campaign archive and summary tables |
| `plot_supplement.py` and `plot_mix.py` | Supplementary plots and NativeMix variants |
| `plot_trace_headline.py` and `plot_trace_workers.py` | S1/S4 trace result directories, separate from native samples |
| `summarize_shuffled_ablation.py` | Shuffled-order acquisition analysis |

The two shell launchers in this directory run experiments. They can require
substantial compute and external inputs. Use the Python entry points to plot
existing results. Keep scripts together because some share plotting helpers.

## Where to keep files

Keep the plotting scripts and shared modules together here. Put new CSV tables and PDFs under `benchmark-results/<run-id>/figures/`.
The existing root `final/` directory is ignored for compatibility with local
scripts. Both output locations are local only. Back up the input CSVs and
figures separately before cleaning or moving an experiment. No repository-wide
PDF or CSV exclusion applies to fixtures or documentation.

## Render publication figures

Run from the repository root with a fresh output directory. The scripts default
to `final/` and can replace files there. These commands keep native figures,
the single-figure check and the independent trace campaign separate.

```bash
plots=evaluation/middleware/plots
archive=mw-publication3-all-compact.tar.gz
out=benchmark-results/publication3/figures
python3 "$plots/plot_final.py" "$archive" --samples 3 --out "$out/native"
python3 "$plots/plot_final_granularity.py" "$archive" --samples 3 --out "$out/figure7"
python3 "$plots/plot_final_traces.py" --results benchmark-results/trace-paper5 \
  --samples 5 --out benchmark-results/trace-paper5/figures
```

The native command checks campaign settings and measured feedback timing.
It saves tables under `native/data/`. The standalone Figure 7 command needs
the native profile, resource, fine and divergence stages.

The trace command reads `per-sample.csv` and `consensus-sweep-per-sample.csv`
under both `01-s1/summary/` and `02-s4/summary/`. Within each dataset the
four-worker headline and the 300 ms sweep must use matching sample IDs for
all four strategies. Worker counts are 1, 2, 4, 8, 16 and 20.

For archival redrawing only, `--paper-vectors PAPER_DIRECTORY` reads existing
plots from `figures/condensed/` and `figures/proposed/` instead of CSVs. Keep
these redraws in a separate directory and label their source. PDF coordinates
cannot recover sample values or uncertainty.

## Three-repetition native diagnostics

Use the archive from [the final driver](../FINAL_PUBLICATION.md). From the
repository root, write into a fresh output directory for this run.

```bash
python3 evaluation/middleware/plots/plot_redesign.py \
  mw-publication3-all-compact.tar.gz --samples 3 \
  --warehouse-window-ms 300 --out benchmark-results/publication3-plots
```

Record the input archive, revision, sample count and plotting parameters with
the rendered outputs. Do not mix samples from different campaigns. Preserve
existing manuscript assets until you have compared their inputs and outputs.

## Earlier five-sample workflow

From the implementation repository root:

```bash
python3 -m pip install -r evaluation/middleware/plots/requirements.txt
python3 evaluation/middleware/plots/plot_middleware.py \
  mw-final5-all-compact.tar.gz --samples 5 \
  --out benchmark-results/paper-plots | tee benchmark-results/paper-table-values.txt
```

This produces compact-lanes, compact-complexity, compact-scaling and compact-divergence (PDF and PNG), timing-statistics.csv and planning-all-sizes.csv. Copy the four vector PDFs into the Overleaf project's `figures/condensed/` directory. The scaling plot stops at 1024, but the complete planning data are retained. The script prints table values and app accuracy; manually update the LaTeX tables, text, hardware and revision provenance when measurements change. No measurements are omitted from the underlying archive. Main plot error bars represent observed ranges, not confidence intervals. Speedups are medians of matched per-sample ratios. Precision/recall use pooled counts.

For supplemental plots (keep these separate from the manuscript):

```bash
python3 evaluation/middleware/plots/plot_supplement.py \
  mw-final5-all-compact.tar.gz --out benchmark-results/paper-supplement
python3 evaluation/middleware/plots/plot_mix.py \
  mw-final5-all-compact.tar.gz mw-remaining-mix-final-mix-compact.tar.gz \
  --out benchmark-results/paper-supplement
```

Optional fresh complete five-sample campaign (requires a clean checkout and a fresh tag):

```bash
MW_RUN_TAG=paper5 SAMPLES_OVERRIDE=5 \
  bash evaluation/middleware/plots/run_paper.sh
python3 evaluation/middleware/plots/plot_middleware.py \
  mw-paper5-all-compact.tar.gz --samples 5 \
  --out benchmark-results/paper-plots | tee benchmark-results/paper-table-values.txt
```

The original trace datasets are not included. By default the main plotter leaves the existing headline figure alone. To reproduce the archival crop explicitly, pass `--headline-pdf /path/to/fig01-real-workload-headline.pdf`. If the S1/S4 execution bundles are recovered, the optional `run_trace_headline.sh` runs their original headline scripts; `plot_trace_headline.py benchmark-results/trace-paper5 --out benchmark-results/paper-plots --workers 4 --samples 5` generates a fresh compact-headline PDF. The optional trace run requires original data and has not been tested end-to-end. Check its configuration and measured revision before replacing the headline. The original S3 oracle is not rerun by these scripts.

Before sharing any artifact with reviewers, remove personal identifiers, absolute paths and nonanonymous Git history or repository links. The original traces and local raw benchmark archives are not included in the repository.
