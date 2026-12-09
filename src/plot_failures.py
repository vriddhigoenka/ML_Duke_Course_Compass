"""Visualize saved evaluation outputs without rerunning or tuning retrieval. AI-generated."""
import json
import os
from pathlib import Path
from src.ingest import ROOT

os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'data/evaluation/.matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def main():
    data=json.loads((ROOT/'data/evaluation/results.json').read_text())
    rows=[r for r in data['raw'] if r['titles'] and r['split']=='test']
    ids=list(dict.fromkeys(r['query_id'] for r in rows))
    labels=['Operating\nsystems','Relational\ndatabases','Human\nlanguage','Digital\nhardware','Ambiguous\nbuilding goal','Unsupported\nguarantee']
    fig,ax=plt.subplots(figsize=(11.8,5.9),layout='constrained')
    colors=['#666666','#00539B','#012169']
    for offset,(method,color) in enumerate(zip(['lexical','semantic','hybrid'],colors)):
        values=[next(r['ndcg'] for r in rows if r['query_id']==id and r['method']==method) for id in ids]
        bars=ax.bar(np.arange(len(ids))+(offset-1)*.25,values,width=.23,label=method.title(),color=color)
        ax.bar_label(bars,fmt='%.2f',padding=4,fontsize=8)
    ax.set_xticks(np.arange(len(ids)),labels,fontsize=10)
    ax.set_ylim(0,1.13);ax.set_yticks(np.linspace(0,1,6));ax.set_ylabel('nDCG@5 (higher is better)')
    ax.set_title('Where retrieval succeeds and fails',loc='left',fontweight='bold',color='#012169',pad=20)
    ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    ax.legend(loc='upper left',frameon=False,ncols=3)
    fig.supxlabel('Six held-out queries · titles included · fixed labeled relevance pool',fontsize=10)
    fig.text(.02,-.025,'AI-authored labels; unjudged courses score zero. Unsupported empty-label case receives zero by convention, not a defined recall estimate.',fontsize=8,color='#666666')
    out=ROOT/'docs/assets';out.mkdir(exist_ok=True)
    for extension in ['png','svg']:
        fig.savefig(out/f'failure-analysis.{extension}',dpi=170,bbox_inches='tight',facecolor='white')
    plt.close(fig)
    plot_data=[{k:r[k] for k in ['query_id','method','ndcg','ranking']} for r in rows]
    (ROOT/'data/evaluation/failure_plot_data.json').write_text(json.dumps(plot_data,indent=2))
    print('Rendered saved test results; no new retrieval experiments or model changes.')

if __name__=='__main__':main()
