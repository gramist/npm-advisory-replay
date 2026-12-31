"""Render matched, unmatched and openclaw admissions and native finding increments."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import csv
ROOT=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))

def plot(rows,stocks,out,lang):
    def txt(en,ko):return en if lang=='en' else ko
    plt.rcParams.update({'font.family':['Liberation Serif','DejaVu Serif'],'pdf.fonttype':42,'axes.unicode_minus':False,'font.size':9,'axes.linewidth':.65})
    fig,(a,b)=plt.subplots(2,1,figsize=(7.18,4.45),gridspec_kw={'height_ratios':(1.18,1)},sharex=True)
    fig.subplots_adjust(left=.093,right=.978,top=.904,bottom=.113,hspace=.53)
    x=range(len(rows));ds=[r['end'][:7] for r in rows]
    hit=[int(r['matched_582']) for r in rows];claw=[int(r['openclaw']) for r in rows]
    assert all(int(r['openclaw_matched'])==0 for r in rows)
    rest=[int(r['unmatched_582'])-c for r,c in zip(rows,claw)];base=[i+j for i,j in zip(hit,rest)]
    for ax in (a,b):
        ax.set_axisbelow(True);ax.grid(axis='y',lw=.35,color='0.82');ax.tick_params(axis='both',pad=2,length=3,width=.5,labelsize=8.2)
        ax.spines[['top','right']].set_visible(False)
    a.bar(x,hit,.85,color='#214d6a',label=txt('Matched by month end','해당 월말 매칭'))
    a.bar(x,rest,.85,bottom=hit,color='#d4d4d4',edgecolor='#888',lw=.28,label=txt('Unmatched, other IDs','미매칭, 그 밖의 ID'))
    a.bar(x,claw,.85,bottom=base,color='#f1d3b2',edgecolor='#754a27',lw=.32,hatch='////',label=txt('Unmatched, openclaw IDs','미매칭, openclaw ID'))
    a.legend(loc='upper left',ncol=1,fontsize=8.0,frameon=False,handlelength=1.7,labelspacing=.2,borderaxespad=.2)
    a.set_ylabel(txt('New advisory IDs','신규 편입 ID'))
    a.set_title(txt('(a) First admissions to the reviewed npm catalogue','(a) 검토된 npm 권고 목록의 최초 편입'),loc='left',fontsize=10.2,pad=3)
    a.set_ylim(0,680);a.set_xlim(-.7,len(rows)-.2)
    xi=ds.index('2026-03');a.annotate(txt('March: 599, including 265 openclaw','3월 599개, openclaw 265개 포함'),xy=(xi,599),xytext=(xi-18,610),ha='left',fontsize=8,bbox=dict(facecolor='white',alpha=.93,edgecolor='none',pad=.6),arrowprops=dict(arrowstyle='-',lw=.65,color='0.2'))
    xi=ds.index('2026-11');a.text(xi,136,'118',ha='center',va='bottom',fontsize=8,bbox=dict(facecolor='white',edgecolor='none',pad=.2))
    a.tick_params(axis='x',labelbottom=True)
    b.set_title(txt('(b) Change in OSV-Scanner findings per file since the preceding month end','(b) 직전 월말 대비 파일당 OSV-Scanner 경고 순증'),loc='left',fontsize=10.2,pad=4)
    b.axhline(0,lw=.5,color='#777')
    leg=[]
    for q,c,m in [('2023Q4','#214d6a','o'),('2024Q4','#916137','s'),('2025Q4','#34724b','^')]:
        obs=[r for r in stocks if r['cohort']==q];assert [r['date'][:7] for r in obs[1:]]==ds
        y=[(int(r['project_advisory_pairs'])-int(k['project_advisory_pairs']))/int(r['files']) for k,r in zip(obs,obs[1:])]
        # Only adjacent observations both following collection are joined by solid lines.
        start=next(i for i,k in enumerate(obs[:-1]) if k['date']>=q[:4]+'-09-30')
        b.plot(list(x)[:start+1],y[:start+1],color=c,lw=1.1,ls=':')
        b.plot(list(x)[start:],y[start:],color=c,lw=1.1,marker=m,ms=2.7,mfc='white',mew=.7)
        leg.append(Line2D([],[],marker=m,color=c,ms=3.1,mfc='white',lw=1.1,label=txt(q[:4]+' files',q[:4]+'년 파일')))
    b.set_ylabel(txt('Net findings / file','파일당 경고 순증'))
    b.yaxis.set_major_locator(MaxNLocator(nbins=5,integer=True))
    b.legend(handles=leg,ncol=3,fontsize=8.1,frameon=False,loc='upper left',columnspacing=1.2,handlelength=1.3)
    ticks=[ds.index(d) for d in ('2022-03','2022-12','2023-12','2024-12','2025-12','2026-05','2026-11')]
    b.set_xticks(ticks,[ds[i] for i in ticks]);b.set_xlabel(txt('Month end (UTC)','월말 (UTC)'),labelpad=2)
    out.mkdir(exist_ok=True,parents=True)
    fig.savefig(out/'Figure_3.pdf',metadata={'CreationDate':None,'Title':txt('Calendar admissions and findings','월별 권고 편입과 매칭 경고')})
    plt.close(fig)
if __name__=='__main__':
    rows=read(ROOT/'monthly-admissions.csv')
    assert len(rows)==57 and all(int(r['matched_582'])+int(r['unmatched_582'])==int(r['first_npm']) for r in rows)
    assert [(int(r['first_npm']),int(r['openclaw'])) for r in rows if r['end']=='2026-03-31']==[(599,265)]
    assert rows[-1]['first_npm']=='118'
    plot(rows,read(ROOT/'file-stocks.csv'),ROOT/'figures','en')
