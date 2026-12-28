#!/usr/bin/env python3
"""Regenerate only Middleware paper Figures 5--9 from publication3 measurements.

Run from the implementation checkout:
    python3 evaluation/middleware/plots/plot_final.py mw-publication3-all-compact.tar.gz

Seven vector PDFs go into final/ (or --out); CSVs go into its data/ subdirectory.
No benchmarks, tables, trace plots, or other paper figures are generated.
"""
import argparse
import json
from pathlib import Path

from plot_redesign import (
    CL, MW, MODES, LABELS, Plots, configure, load_archive,
    np, pd, plt, ScalarFormatter, NullFormatter,
)

REQUIRED = {'contention', 'complexity', 'scalability', 'native-profile',
            'native-resource', 'native-fine', 'divergence'}
FIGURES = ('original-contention', 'phases', 'scaling-current',
           'compact-complexity', 'granularity', 'divergence-reuse-performance',
           'window-native')
GRAPH_MAX = 4096
GRAPH_STYLES = [
    ('cl-serial', 'CL-1', '#777777', 's'),
    ('cl-24', 'CL-24', '#009E73', '^'),
    ('cl-independent', 'CL-indep.', '#0072B2', 'o'),
    ('mw-uniform', 'MW-U', '#D55E00', 'D'),
    ('mw-hot', 'MW-H', '#CC79A7', 'v'),
]


class FinalPlots(Plots):
    def __init__(self, stages, out, samples):
        self.figure_out = out
        self.generated = set()
        super().__init__(stages, out / 'data', samples)

    def save(self, fig, name):
        if name not in FIGURES or name in self.generated:
            raise ValueError(f'Unexpected or duplicate final figure: {name}')
        fig.savefig(self.figure_out / f'{name}.pdf', bbox_inches='tight',
                    pad_inches=.035, dpi=240)
        plt.close(fig)
        self.generated.add(name)
        print(f'Wrote {self.figure_out / (name + ".pdf")}')

    def paper_contention(self, d):
        # Figure 5: exact existing between-block tail, with no superheading.
        fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.35))
        fig.subplots_adjust(left=.085, right=.98, bottom=.22, top=.75, wspace=.28)
        panels = [(axs[0], MW, ['0','25','50','75','90','99'], '(a) MiniWarehouse'),
                  (axs[1], CL, ['384','96','24','6','1'], '(b) ConflictLab')]
        for ax, ds, labels, title in panels:
            for m in MODES:
                self.err(ax, np.arange(len(ds)),
                         self.matrix(d, 'tail_between_blocks_x_300', m, ds).values,
                         **self.line_style(m))
            ax.set(xticks=range(len(ds)), xticklabels=labels, title=f'{title}, C = 300 ms',
                   xlabel='Hot warehouse accesses (%)' if ax is axs[0] else 'Independent lanes',
                   ylabel='Tail speedup (×)' if ax is axs[0] else None, yscale='log')
            ax.axhline(1, color='#333333', ls=':', lw=.7)
            ax.grid(axis='y', alpha=.2)
            ax.yaxis.set_minor_formatter(NullFormatter())
        handles, labels = axs[0].get_legend_handles_labels()
        fig.legend(handles, labels, frameon=False, loc='upper center',
                   bbox_to_anchor=(.5,.98), ncol=6, handlelength=1.4, columnspacing=.8)
        self.save(fig, 'original-contention')

    def paper_phases(self, r):
        # Phase costs add exactly: validation and replay are subsets of reconciliation.
        q=r[(r.workers==4)&r['mode'].isin(['contract-reuse','symbolic'])].copy()
        def field(name):return q[name].fillna(0) if name in q else 0
        q['Planning']=field('symb_plan_nanos');q['Execution']=field('symb_preexecution_nanos');q['Validation']=field('symb_validation_nanos');q['Replay']=field('symb_replay_execution_nanos');q['Reconcile other']=field('symb_reconciliation_nanos')-q.Validation-q.Replay;q['Feedback']=field('symb_feedback_build_nanos')+field('symb_rust_feedback_nanos')
        phases=['Planning','Execution','Validation','Replay','Reconcile other','Feedback'];q['Other']=q.strategy_total_nanos-q[phases].sum(axis=1);phases+=['Other']
        if (q[phases]<0).any().any():raise ValueError('Overlapping phase accounting')
        means=q.groupby(['dataset','mode'])[phases].mean()/1e6;means.to_csv(self.out/'phase-means.csv'); phases.remove('Other')
        ds=[CL[-1],CL[2],CL[0],MW[0],MW[-2]];labels=['CL-1','CL-24','CL-384','MW-U','MW-H'];fig,ax=plt.subplots(figsize=(3.32,2.2),layout='constrained')
        for j,m in enumerate(['contract-reuse','symbolic']):
            a=means.loc[[(x,m) for x in ds]];bottom=np.zeros(len(ds));xx=np.arange(len(ds))+(j-.5)*.37
            for phase,col in zip(phases,['#D55E00','#0072B2','#56B4E9','#E69F00','#009E73','#777777']):
                ax.bar(xx,a[phase],.34,bottom=bottom,color=col,label=phase if j==0 else None,edgecolor='white',linewidth=.25);bottom+=a[phase].values
            for x in xx:ax.text(x,-.025,'S' if j==0 else 'B',transform=ax.get_xaxis_transform(),ha='center',va='top',fontsize=7)
        ax.set(xticks=range(len(ds)),xticklabels=labels,ylabel='Elapsed time (ms/block)');ax.tick_params(axis='x',pad=10,length=0);ax.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=3,frameon=False,fontsize=6.8,handlelength=1,columnspacing=.7);ax.grid(axis='y',alpha=.2);self.save(fig,'phases')
    def complexity(self):
        z=self.csv('complexity','timing-samples.csv');z.to_csv(self.out/'complexity-timing-samples.csv',index=False);fig,ax=plt.subplots(figsize=(3.32,2.15),layout='constrained')
        for lane,col,marker in [(1,'#777777','s'),(24,'#D55E00','^'),(384,'#0072B2','o')]:
            ds=[f'conflictlab-lanes-{lane}-work-{w}' for w in [1,32768,131072,524288,786432]];base=self.matrix(z,'total_ms','contract-reuse',ds);b=self.matrix(z,'total_ms','symbolic',ds);cost=np.median(self.matrix(z,'serial_ms','contract-reuse',ds),axis=1)*1000/7680
            self.err(ax,cost,base.values/b.values,color=col,marker=marker,label=f'{lane} lane'+('' if lane==1 else 's'))
        ax.set(xlabel='Serial cost per transaction (µs)',ylabel='Speedup over SpecPool (×)',ylim=(0,None));ax.axhline(1,ls=':',color='#555555',lw=.7);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False,loc='center right',ncol=1,fontsize=7.4);self.save(fig,'compact-complexity')
    def paper_scalability(self):
        # Figure 6(b): retain all raw observations; display the shared complete range.
        d = self.csv('scalability', 'planning-samples.csv')
        d.to_csv(self.out / 'planning-all-sizes.csv', index=False)
        failed = d[~d.status.eq('ok')]
        if not failed.empty and not ((failed.workload=='mw-hot') & (failed.n>1024) &
                                     (failed.status=='timeout-or-killed')).all():
            raise ValueError('Unexpected planning probe failure: inspect archive')
        q = d[(d.probe=='graph-diagnostic') & d.status.eq('ok')]
        required = ['indexed_relationships','indexed_large_relationships',
                    'scalar_small_or_invalid','scalar_history_or_disabled']
        if any(c not in q or q[c].isna().any() for c in required):
            raise ValueError('Missing indexed-path counters; rebuild the FFI')
        large = q[(q.workload=='mw-uniform') & (q.n>=2048)]
        if large.empty or not (large.indexed_large_relationships>0).any():
            raise ValueError('Large warehouse relationships did not exercise tiled indexing')
        shown = d[(d.probe=='graph-plain') & (d.n<=GRAPH_MAX)].copy()
        # Require the same measured sizes and all successful samples for every workload.
        sizes = set(shown.n)
        if GRAPH_MAX not in sizes:
            raise ValueError(f'Missing measured {GRAPH_MAX}-candidate endpoint')
        fig, ax = plt.subplots(figsize=(3.32,1.95), layout='constrained')
        endpoint = []
        for w, label, col, marker in GRAPH_STYLES:
            rows = shown[shown.workload==w]
            if (set(rows.n)!=sizes or rows.duplicated(['n','sample']).any() or
                not rows.groupby('n').size().eq(self.samples).all() or
                not rows.status.eq('ok').all() or
                not np.isfinite(rows.plan_wall_nanos).all() or
                not rows.plan_wall_nanos.gt(0).all()):
                raise ValueError(f'Incomplete graph-only measurements through {GRAPH_MAX}: {w}')
            a = rows.pivot(index='n', columns='sample', values='plan_wall_nanos').sort_index()/1e6
            med, rng = self.stats(a.values)
            ax.plot(a.index, med, color=col, marker=marker, label=label)
            ax.errorbar(a.index, med, yerr=rng, fmt='none', ecolor=col, capsize=2)
            v = a.loc[GRAPH_MAX]
            endpoint.append(dict(workload=w, label=label, candidates=GRAPH_MAX,
                                 samples=len(v), median_ms=v.median(), min_ms=v.min(),
                                 max_ms=v.max()))
        pd.DataFrame(endpoint).to_csv(self.out/'planning-4096-summary.csv', index=False)
        ax.set(xscale='log', yscale='log', xlabel='Candidate transactions',
               ylabel='Planning time (ms)')
        ax.set_xticks([32,128,384,1024,2048,4096])
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.grid(axis='y', alpha=.2)
        ax.legend(frameon=False, ncol=2, fontsize=7.2)
        self.save(fig, 'scaling-current')

    def paper_window(self, d):
        # Figure 9: same absolute 300 ms sweep; no projected/normalized figures.
        xs = list(range(0,301,25))
        cases = [(CL[2],'CL-24','#0072B2','o'),(MW[0],'MW-U','#009E73','s'),
                 (MW[-2],'MW-H','#D55E00','^')]
        fig, ax = plt.subplots(figsize=(3.32,2.38), layout='constrained')
        for ds, label, col, marker in cases:
            for m, ls in [('contract-reuse','--'),('symbolic','-')]:
                a = d[(d.dataset==ds)&(d['mode']==m)&(d.workers==4)].sort_values('sample')
                v = np.stack([a[f'tail_between_blocks_pct_{w}'].values for w in xs])
                self.err(ax, xs, v, color=col, marker=marker, linestyle=ls,
                         label=f'{label} / {LABELS[m]}', markevery=2, linewidth=1.2)
        ax.set(xlabel='Ordering window (ms)', ylabel='Tail (% of serial time)',
               ylim=(0,None), xlim=(0,max(xs)))
        ax.set_xticks([0,50,100,150,200,250,300])
        ax.grid(axis='y', alpha=.2)
        ax.axvspan(250,300,color='#CCCCCC',alpha=.18,zorder=0)
        ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.01),
                  ncol=2,fontsize=6.9,handlelength=1.9,columnspacing=.8)
        self.save(fig, 'window-native')


def validate_design(stages, samples):
    missing = REQUIRED - stages.keys()
    if missing:
        raise ValueError(f'Missing publication stages: {sorted(missing)}')
    if 'records-compact.jsonl' not in stages['divergence'].getnames():
        raise ValueError('Expected native publication3 divergence measurements')
    for stage in sorted(REQUIRED - {'scalability'}):
        meta = dict(line.split('=',1) for line in stages[stage].extractfile('design.txt')
                    .read().decode().splitlines() if '=' in line)
        expected_work = '1 32768 131072 524288 786432' if stage=='complexity' else '786432'
        if (meta.get('conflictlab_work_iterations')!=expected_work or
            meta.get('conflictlab_storage_rounds')!='3' or meta.get('order_lines')!='15' or
            meta.get('feedback_after_commit')!='1' or meta.get('samples')!=str(samples) or
            meta.get('pair_samples')!=str(samples)):
            raise ValueError(f'Inconsistent final workload or sample settings: {stage}')
    design = json.load(stages['scalability'].extractfile('design.json'))
    if (design.get('cl_work_iterations')!=786432 or design.get('warehouse_order_lines')!=15 or
        design.get('samples')!=samples):
        raise ValueError('Inconsistent planning workload')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--out', type=Path, default=Path('final'))
    parser.add_argument('--samples', type=int, default=3)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    configure()
    stages = load_archive(args.archive)
    try:
        validate_design(stages, args.samples)
        plots = FinalPlots(stages, args.out, args.samples)
        d, raw = plots.native_samples('contention')
        sym = d[d['mode']=='symbolic']
        if sym.empty or not sym.feedback_after_commit.all() or not d.feedback_split_measured.all():
            raise ValueError('Paper requires measured between-block feedback; no model substitution')
        plots.paper_contention(d)
        plots.paper_phases(raw)
        plots.paper_scalability()
        plots.complexity()
        plots.granularity()
        plots.native_divergence()
        plots.paper_window(d)
        if plots.generated != set(FIGURES):
            raise RuntimeError('Incomplete final figure set')
    finally:
        for stage in stages.values():
            stage.close()
    print(f'Only Figures 5--9 generated in {args.out}; supporting data in {args.out / "data"}')


if __name__ == '__main__':
    main()
