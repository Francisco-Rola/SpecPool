#!/usr/bin/env python3
"""Regenerate only Figure 7 from the native publication archive.

Usage (from the repository root):
    python3 evaluation/middleware/plots/plot_final_granularity.py \
        mw-publication3-all-compact.tar.gz --samples 3 --out final

Uses the same pooling, workload order, colors, and Matplotlib style as
plot_redesign.py. The only visual change is the coarse-granularity label.
"""
import argparse
from pathlib import Path

from plot_redesign import Plots, configure, load_archive
import matplotlib.pyplot as plt


class GranularityOnly(Plots):
    def save(self, fig, name):
        if name != 'granularity':
            raise RuntimeError(f'Unexpected plot: {name}')
        labels = fig.axes[0].get_legend_handles_labels()[1]
        if labels != ['Contract state', 'Storage object', 'Key']:
            raise RuntimeError(f'Unexpected granularity legend {labels!r}')
        try:
            fig.savefig(self.out / 'granularity.pdf', bbox_inches='tight',
                        pad_inches=.035, dpi=240)
        finally:
            plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--samples', type=int, default=3)
    parser.add_argument('--out', type=Path, default=Path('final'))
    args = parser.parse_args()
    if args.samples < 1:
        parser.error('--samples must be positive')
    configure()
    stages = load_archive(args.archive)
    try:
        required = {'native-profile', 'native-resource', 'native-fine', 'divergence'}
        missing = required - stages.keys()
        if missing:
            raise ValueError(f'Missing archive stages: {sorted(missing)}')
        GranularityOnly(stages, args.out, args.samples).granularity()
    finally:
        for stage in stages.values():
            stage.close()
    print(f'Generated {args.out / "granularity.pdf"} and '
          f'{args.out / "native-granularity.csv"}; no other figures changed.')


if __name__ == '__main__':
    main()
