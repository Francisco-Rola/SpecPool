#!/usr/bin/env python3
"""Final paper trace plots. Use raw CSVs when available, or restyle existing vector PDFs.
Vector mode preserves plotted coordinates, not raw samples; it cannot recover uncertainty.
"""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter

STYLES = [('BlockSTM','BlockSTM','#999999','s',':'),
          ('AriaFB','AriaFB','#CC79A7','v','-.'),
          ('Vegeta','Vegeta','#D55E00','^','--'),
          ('Rust-ACG','BEACON','#0072B2','o','-')]
WORKERS = np.array([1,2,4,8,16,20])
DATASETS = [('S1','01-s1'),('S4','02-s4')]
OLD_RGB = np.array([[107,114,128],[124,58,237],[217,119,6],[15,118,110]])/255

def configure():
    plt.rcParams.update({'font.family':'DejaVu Serif','font.size':8.5,
        'font.weight':'normal','axes.labelweight':'normal','axes.titleweight':'normal',
        'axes.labelsize':8.5,'axes.titlesize':8.5,'legend.fontsize':7.4,
        'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'ps.fonttype':42,
        'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,
        'lines.linewidth':1.4,'lines.markersize':3.5,'errorbar.capsize':2,'axes.axisbelow':True})

def raw_data(root, samples):
    import pandas as pd
    if samples < 1:
        raise ValueError("Expected a positive sample count")
    bars, curves, ranges, bar_ranges = {}, {}, {}, {}
    for ds, sub in DATASETS:
        base = root / sub / "summary"
        headline = pd.read_csv(base / "per-sample.csv")
        sweep = pd.read_csv(base / "consensus-sweep-per-sample.csv")
        if not headline.serial_equivalent.astype(str).str.lower().isin(["true", "1"]).all():
            raise ValueError(f"{ds}: serial equivalence failure")
        bars[ds], curves[ds], ranges[ds], bar_ranges[ds] = [], [], [], []
        expected = None
        for mode, *_ in STYLES:
            rows = headline[(headline.label == mode) & (headline.workers == 4)]
            ids = set(rows["sample"])
            if len(rows) != samples or rows["sample"].nunique() != samples:
                raise ValueError(f"{ds}/{mode}: missing or duplicate headline samples")
            if expected is None:
                expected = ids
            elif ids != expected:
                raise ValueError(f"{ds}/{mode}: mismatched headline sample IDs")
            speedup = rows.throughput_speedup.to_numpy(float)
            if not np.isfinite(speedup).all() or (speedup <= 0).any():
                raise ValueError(f"{ds}/{mode}: invalid headline speedup")
            times = 100 / speedup
            median = np.median(times)
            bars[ds].append(median)
            bar_ranges[ds].append([median - times.min(), times.max() - median])

            selected = sweep[(sweep.label == mode) & (sweep.consensus_window_ms == 300)]
            table = selected.pivot(index="workers", columns="sample", values="overlap_tail_x")
            if set(table.columns) != ids:
                raise ValueError(f"{ds}/{mode}: mismatched worker sweep sample IDs")
            values = table.reindex(WORKERS).to_numpy(float)
            if not np.isfinite(values).all() or (values <= 0).any():
                raise ValueError(f"{ds}/{mode}: incomplete or invalid worker sweep")
            median = np.median(values, axis=1)
            curves[ds].append(median)
            ranges[ds].append(np.stack([median - values.min(1), values.max(1) - median]))
    return bars, curves, bar_ranges, ranges


def vector_data(paper):
    import fitz
    bars={ds:[] for ds,_ in DATASETS}; curves={}
    with fitz.open(paper/'figures/condensed/compact-headline.pdf') as doc:
        p=doc[0];draw=p.get_drawings()
        base,top=draw[4]['rect'].y0,draw[8]['rect'].y0
        for c in OLD_RGB:
            rects=sorted([d['rect'] for d in draw if d['type']=='f' and d['fill'] and np.allclose(d['fill'],c,atol=.001) and d['rect'].y0>=0 and d['rect'].y1<=p.rect.height and abs(d['rect'].y1-base)<.01],key=lambda r:r.x0)
            if len(rects)!=2: raise ValueError('Unexpected headline vector geometry')
            for (ds,_),r in zip(DATASETS,rects):bars[ds].append(100*(base-r.y0)/(base-top))
    for ds,_ in DATASETS:
        with fitz.open(paper/f'figures/proposed/trace-workers-{ds.lower()}.pdf') as doc:
            p=doc[0];draw=p.get_drawings()
            grids=sorted([d['rect'].y0 for d in draw if d['type']=='s' and abs((d['width'] or 0)-.5)<.01 and d['rect'].width>160 and d['rect'].height<.01 and 0<d['rect'].y0<p.rect.height],reverse=True)
            if len(grids)!=3 or not np.allclose(np.diff(grids),np.diff(grids)[0],atol=.01):raise ValueError('Unexpected log-axis geometry')
            curves[ds]=[]
            for c in OLD_RGB:
                lines=[d for d in draw if d['type']=='s' and d['color'] and np.allclose(d['color'],c,atol=.001) and len(d['items'])==5 and all(i[0]=='l' for i in d['items']) and d['rect'].width>160 and 0<d['rect'].y0<=d['rect'].y1<p.rect.height]
                if len(lines)!=1:raise ValueError('Unexpected worker vector geometry')
                pts=[lines[0]['items'][0][1]]+[i[2] for i in lines[0]['items']]
                x=np.array([p.x for p in pts]); w=1+(x-x[0])*19/(x[-1]-x[0]);
                if not np.allclose(w,WORKERS,atol=.01):raise ValueError('Worker coordinate mismatch')
                curves[ds].append(10**((grids[0]-np.array([p.y for p in pts]))/(grids[0]-grids[1])))
    return bars,curves,None,None

def save(fig,out,name):
    fig.savefig(out/f'{name}.pdf',bbox_inches='tight',pad_inches=.035)
    plt.close(fig)

def plot(out,bars,curves,bar_ranges,ranges):
    fig,ax=plt.subplots(figsize=(3.32,2.0))
    fig.subplots_adjust(left=.18,right=.985,bottom=.16,top=.75)
    x=np.arange(2); width=.19
    for i,(_,label,col,_,_) in enumerate(STYLES):
        vals=[bars[ds][i] for ds,_ in DATASETS]
        err=None if bar_ranges is None else np.array([bar_ranges[ds][i] for ds,_ in DATASETS]).T
        rects=ax.bar(x+(i-1.5)*width,vals,width*.89,color=col,label=label,yerr=err,error_kw={'lw':.7,'capsize':2})
        if err is None:
            ax.bar_label(rects,labels=[f'{v:.1f}' if v<100 else f'{v:.0f}' for v in vals],padding=1.5,fontsize=7.1,bbox=dict(facecolor='white',edgecolor='none',pad=.2))
    ax.set(xticks=x,xticklabels=['S1','S4'],ylabel='Post-order time\n(% of Serial)',ylim=(0, max(140, max(max(bars[ds]) for ds,_ in DATASETS)*1.15)))
    if bar_ranges is not None: ax.set_ylim(0,max(ax.get_ylim()[1],1.08*max(bars[ds][i]+bar_ranges[ds][i][1] for ds,_ in DATASETS for i in range(4))))
    ax.axhline(100,color='#555555',linestyle=':',lw=.8);ax.grid(axis='y',alpha=.2)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.03),ncol=2,frameon=False,handlelength=1.3,columnspacing=1.3)
    save(fig,out,'compact-headline')
    lo=min(min(v) for ds,_ in DATASETS for v in curves[ds]); hi=max(max(v) for ds,_ in DATASETS for v in curves[ds]);
    if ranges is not None:
        lo=min(min(v-e[0]) for ds,_ in DATASETS for v,e in zip(curves[ds],ranges[ds]));hi=max(max(v+e[1]) for ds,_ in DATASETS for v,e in zip(curves[ds],ranges[ds]))
    for ds,_ in DATASETS:
        fig,ax=plt.subplots(figsize=(3.32,1.9));fig.subplots_adjust(left=.17,right=.985,bottom=.22,top=.76)
        for i,(_,label,col,mark,ls) in enumerate(STYLES):
            kwargs=dict(color=col,marker=mark,linestyle=ls,label=label)
            if ranges is None:ax.plot(WORKERS,curves[ds][i],**kwargs)
            else:ax.errorbar(WORKERS,curves[ds][i],yerr=ranges[ds][i],**kwargs)
        ax.set(xlabel='Workers',ylabel='Tail speedup (×)',yscale='log',xticks=WORKERS,xlim=(.35,20.8),ylim=(min(.35,lo*.85),max(160,hi*1.17)))
        ax.yaxis.set_major_locator(LogLocator(base=10));ax.yaxis.set_minor_formatter(NullFormatter());ax.grid(axis='y',which='major',alpha=.2)
        ax.axhline(1,color='#555555',ls=':',lw=.8)
        ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,handlelength=1.6,columnspacing=1.4)
        save(fig,out,f'trace-workers-{ds.lower()}')

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--results',type=Path);g.add_argument('--paper-vectors',type=Path);p.add_argument('--samples',type=int,default=5);p.add_argument('--out',type=Path,default=Path('final'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    configure();data=raw_data(a.results,a.samples) if a.results else vector_data(a.paper_vectors);plot(a.out,*data)
    print('Source:', 'raw trace CSVs' if a.results else 'existing PDF vector geometry (no new measurements or error bars)')
if __name__=='__main__':main()
