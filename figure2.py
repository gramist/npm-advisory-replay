"""Plot rolling historical reach; shaded endpoints include days before inventory collection."""
from pathlib import Path
from datetime import date,datetime,timezone
import calendar,csv,argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
BASE=Path(__file__).resolve().parent
def plot(out,source):
    out.mkdir(exist_ok=True,parents=True)
    with (source/'reach.csv').open(encoding='utf-8',newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['series']=='rolling' and r['panel'].startswith('sep')]
    for r in rows:
        year=r['panel'][-4:]
        r['panel']=year+'Q4'
        r['post_collection']=str(int(r['start']>=year+'-09-29'))
        for a,b in [('H','C'),('MA','C'),('H','MA')]:
            r[a+'_'+b+'_pct']=round(100*int(r[a])/int(r[b]),6) if int(r[b]) else ''
    for lang in ('en',):
        def t(a,b):return a if lang=='en' else b
        plt.rcParams.update({'font.family':['Liberation Serif','DejaVu Serif'],'font.size':8.6,'axes.linewidth':.6,'pdf.fonttype':42,'axes.unicode_minus':False})
        fig,axes=plt.subplots(3,1,figsize=(7,4.7),sharex=True,sharey=True)
        fig.subplots_adjust(left=.085,right=.985,bottom=.19,top=.955,hspace=.22)
        styles=[('H_C_pct','#215783','-','o'),('MA_C_pct','#97552e','--',''),('H_MA_pct','#222222','-','^')]
        for ax,y in zip(axes,(2023,2024,2025)):
            panel=[r for r in rows if r['panel']==f'{y}Q4']
            x=[date.fromisoformat(r['end']) for r in panel]
            pre=[k for k,r in enumerate(panel) if r['post_collection']=='0']
            mid=x[pre[-1]]+(x[pre[-1]+1]-x[pre[-1]])/2
            ax.axvspan(x[0],mid,color='.93',zorder=0)
            ax.grid(axis='y',color='.82',linewidth=.45);ax.set_axisbelow(True)
            for key,col,ls,marker in styles:
                ax.plot(x,[float(r[key]) if r[key] else float('nan') for r in panel],color=col,ls=ls,marker=marker,ms=2.8,lw=1.05,zorder=3)
            ax.set_title(t(f'September {y} files',f'{y}년 9월 파일'),fontsize=9,loc='left',pad=1.5)
            ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
            ax.set_xlim(x[0],x[-1]);ax.set_ylim(0,103);ax.set_yticks([0,50,100])
        axes[1].set_ylabel(t('Share of advisories (%)','권고 비율 (%)'))
        xt=[date(2022,2,28),*(date(y,1,31) for y in (2023,2024,2025,2026)),date(2026,11,30)]
        axes[-1].set_xticks(xt,labels=[d.strftime('%Y-%m') for d in xt])
        axes[-1].get_xticklabels()[0].set_ha('left')
        axes[-1].get_xticklabels()[-1].set_ha('right')
        axes[-1].set_xlabel(t('Window ending on the last UTC date of the month','92일 구간의 종료 월말 (UTC)'))
        labels=[t('Matched / all admissions','매칭 / 전체 편입'),t('Active installed name / all admissions','활성 설치명 / 전체 편입'),t('Matched / active installed name','매칭 / 활성 설치명')]
        handles=[Line2D([0],[0],color=c,ls=l,marker=m,ms=3,lw=1.1) for _,c,l,m in styles]
        handles.append(Patch(color='.90'));labels.append(t('Window starts before inventory collection ended','파일 수집 완료 전에 시작한 구간'))
        fig.legend(handles,labels,ncol=2,loc='lower center',bbox_to_anchor=(.5,.003),frameon=False,fontsize=8.4)
        fig.savefig(out/'Figure_2.pdf',metadata={'Creator':'Matplotlib figure2.py','CreationDate':datetime(2026,12,8,tzinfo=timezone.utc)})
        plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=BASE/'figures');p.add_argument('--source',type=Path,default=BASE);a=p.parse_args();plot(a.out,a.source)
