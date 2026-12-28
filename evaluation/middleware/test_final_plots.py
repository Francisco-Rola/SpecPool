"""Small synthetic S1/S4 summaries exercise the plotting pipeline without traces."""
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

import pandas as pd

from plots import plot_final_traces as traces


class FinalPlotsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for _, directory in traces.DATASETS:
            summary = self.root / directory / "summary"
            summary.mkdir(parents=True)
            rows = [
                dict(label=mode, workers=w, sample=s, serial_equivalent=True,
                     throughput_speedup=s, consensus_window_ms=300, overlap_tail_x=w*s)
                for mode, *_ in traces.STYLES for w in traces.WORKERS for s in (1, 2)
            ]
            data = pd.DataFrame(rows)
            data.to_csv(summary / "per-sample.csv", index=False)
            data.to_csv(summary / "consensus-sweep-per-sample.csv", index=False)
        self.summary = self.root / "01-s1" / "summary"

    def test_trace_render(self):
        data = traces.raw_data(self.root, 2)
        bars, curves, errors, _ = data
        self.assertEqual(bars["S1"][0], 75)
        self.assertEqual(errors["S1"][0], [25, 25])
        self.assertEqual(curves["S4"][0].tolist(), [1.5, 3, 6, 12, 24, 30])
        traces.plot(self.root, *data)
        for name in ("compact-headline", "trace-workers-s1", "trace-workers-s4"):
            self.assertTrue((self.root / (name + ".pdf")).read_bytes().startswith(b"%PDF-"))

    def test_mismatched_ids_with_expected_count(self):
        path = self.summary / "consensus-sweep-per-sample.csv"
        data = pd.read_csv(path)
        data["sample"] += 1
        data.to_csv(path, index=False)
        with self.assertRaisesRegex(ValueError, "worker sweep sample IDs"):
            traces.raw_data(self.root, 2)

    def test_failed_equivalence(self):
        path = self.summary / "per-sample.csv"
        data = pd.read_csv(path)
        data.loc[0, "serial_equivalent"] = False
        data.to_csv(path, index=False)
        with self.assertRaisesRegex(ValueError, "serial equivalence"):
            traces.raw_data(self.root, 2)

    def test_missing_worker(self):
        path = self.summary / "consensus-sweep-per-sample.csv"
        data = pd.read_csv(path)
        data[data.workers != 8].to_csv(path, index=False)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            traces.raw_data(self.root, 2)

    def test_granularity_archive(self):
        pairs = self.root / "pairs-samples.csv"
        pd.DataFrame([
            dict(dataset=name, mode="no-feedback", sample=i, candidate_tp=tp,
                 candidate_fp=1, candidate_fn=0)
            for name in ("conflictlab-multi-resource", "miniwarehouse-hot-0",
                         "miniwarehouse-hot-9000")
            for i, tp in enumerate((1, 5))
        ]).to_csv(pairs, index=False)
        records = self.root / "records-compact.jsonl"
        records.touch()
        archive = self.root / "synthetic.tar.gz"
        with tarfile.open(archive, "w:gz") as outer:
            for stage in ("native-profile", "native-resource", "native-fine", "divergence"):
                path = self.root / f"test-{stage}-compact.tar.gz"
                source = records if stage == "divergence" else pairs
                with tarfile.open(path, "w:gz") as inner:
                    inner.add(source, arcname=source.name)
                outer.add(path, arcname=path.name)

        script = Path(traces.__file__).with_name("plot_final_granularity.py")
        out = self.root / "figure7"
        subprocess.run([sys.executable, script, archive, "--samples", "2", "--out", out],
                       cwd=self.root, check=True)
        self.assertTrue((out / "granularity.pdf").read_bytes().startswith(b"%PDF-"))
        result = pd.read_csv(out / "native-granularity.csv")
        self.assertEqual(len(result), 9)
        self.assertTrue(result.precision.eq(75).all())

    def test_native_entry_points(self):
        for name in ("plot_final.py", "plot_final_granularity.py"):
            script = Path(traces.__file__).with_name(name)
            subprocess.run([sys.executable, script, "--help"], cwd=self.root,
                           stdout=subprocess.DEVNULL, check=True)
