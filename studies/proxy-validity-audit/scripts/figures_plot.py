"""Draw figures/paper_*.pdf from the tables written by figures_data.py. Only the two scan excerpts are raster.
Run from anywhere: python studies/proxy-validity-audit/scripts/figures_plot.py (the scan figure needs the two
page scans; see FIGURES.md)."""
import os, hashlib,json,subprocess
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from scipy.stats import spearmanr
from decimal import Decimal,ROUND_HALF_UP
mpl.rcParams.update({'font.size':10,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#83929f','axes.labelcolor':'#223745','text.color':'#152938','xtick.color':'#344858','ytick.color':'#344858','axes.axisbelow':True})
HERE=Path(__file__).resolve().parents[1];T=HERE/'tables';ROOT=HERE.parents[1]
B='#00669b';O='#b24810';K='#192e3b';G='#617583'
def save(n):
    plt.savefig(HERE/'figures'/('paper_'+n+'.pdf'),metadata={'CreationDate':None})
    plt.close()
def pct(x): return str(Decimal(str(x*100)).quantize(Decimal('.1'),rounding=ROUND_HALF_UP))+'%'
d=pd.read_csv(T/'figure_ocr.csv')
r=pd.read_csv(T/'figure_review.csv')
t=pd.read_csv(T/'figure_training.csv',float_precision='round_trip').set_index(['set','model'])
books=['Butler','Reeve']
q=d.query("book=='Butler' and cer<0.005")
s=r.query("strategy=='rq4_flag'")
u=t.loc['p0_test_cuvier','pass1']
f=plt.figure(figsize=(7.4,1.4))
for i,lines in enumerate([
('A   Select OCR','Exploratory  /  Butler',f'{len(q)} systems below 0.5%','median page CER',f'{q.intact.min()/q.total.iloc[0]:.0%}–{q.intact.max()/q.total.iloc[0]:.0%} intact',f'{q.total.iloc[0]} taxon mentions, exact'),
('B   Skip review','Pre-registered  /  Legacy OCR',' / '.join(pct(a/(a+b)) for a,b in zip(s.accepted,s.referred)),'flagged in Butler / Reeve',' / '.join(pct(e/a) for e,a in zip(s.errors_accepted,s.accepted)),'wrong among flagged records'),
('C   Evaluate repair','Locked test  /  Unseen book',pct(u.base)+' → '+pct(u.grpo_s1),'pass@1, base to GRPO (seed 1)',pct(u['copy'])+' by copying','same lines, no edits')]):
    x=.008+i*.335
    for j,(y,txt) in enumerate(zip([.84,.685,.485,.345,.14,.015],lines)):
        f.text(x,y,txt,fontsize=[11,9,12,9,12,9][j],weight='bold' if j%2==0 else 'normal',color=[K,G,B,K,O,K][j])
    f.add_artist(plt.Line2D([x,x+.308],[.626]*2,color='#a5b6bf',lw=.7))
save('overview')
f=plt.figure(figsize=(7.4,1.65))
manifest=pd.read_csv(ROOT/'data/level3/pages.csv').set_index('PageID')
cache=Path(os.environ.get('SCAN_CACHE','/tmp/scan_cache'));cache.mkdir(exist_ok=True)
for i,(pid,correct,wrong) in enumerate(json.load(open(T/'figure_cases.json'))):
    p=cache/f'{pid}.webp';row=manifest.loc[pid]
    if not p.exists():subprocess.run(['curl','-fsSL','https://huggingface.co/datasets/finebooks/bhl-impact-gt/resolve/main/'+row.file_name,'-o',str(p)],check=True)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row.webp_sha256
    crop=Image.open(p).crop([(815,1751,1154,1831),(742,737,1327,830)][i])
    x=.01+i*.51
    f.text(x,.89,['A   Shared OCR error','B   Transcription error'][i],weight='bold',fontsize=11)
    f.text(x,.75,'Butler (1907)   /   BHL '+str(pid),color=G)
    ax=f.add_axes([x,.398,.46,.324]);ax.imshow(crop);ax.axis('off')
    f.text(x,.25,['Printed','Scan + OCR'][i],color=G);f.text(x+.158,.25,correct,color=B,weight='bold')
    f.text(x,.09,['Both models','Reference'][i],color=G);f.text(x+.158,.09,wrong,color=O,weight='bold')
save('cases')
f,axs=plt.subplots(2,2,figsize=(7.4,3.85),sharey=True)
f.subplots_adjust(left=.097,right=.98,top=.91,bottom=.155,hspace=.56,wspace=.14)
for j,book in enumerate(books):
    b=d[d.book==book]
    for i,col in enumerate(['cer','survival']):
        a=axs[i,j];a.grid(color='#e0e7ed',lw=.55)
        g=b.groupby([col,'f1']).size().reset_index(name='n')
        a.axvline([.5,90][i],ls='--',lw=1,color=G)
        a.scatter(100*g[col],g.f1,s=22*g.n,c=[O,B][i],alpha=.78,edgecolors='white',linewidths=.45)
        rho=spearmanr(b[col],b.f1).statistic
        a.text(.97 if i==0 else .04,.08 if i==1 else .83,f'ρ = {rho:+.2f}',ha='right' if i==0 else 'left',transform=a.transAxes,bbox=dict(facecolor='white',edgecolor='none',pad=.4))
        if i==0:a.set_title(book,fontsize=11,weight='bold')
        if not j:a.set_ylabel('Extraction F1')
        a.set(ylim=(.55,1.02),xlim=[(0,9.2),(54,101)][i],xlabel=['Median page CER (%)','Exact mention survival (%)'][i])
save('ocr')
f,axs=plt.subplots(1,2,figsize=(7.4,2.72),sharey=True)
f.subplots_adjust(left=.09,bottom=.36,right=.98,top=.88,wspace=.13)
for j,b in enumerate(books):
    a=axs[j];g=r[r.book==b];a.grid(color='#e0e7ed',lw=.5)
    a.set(xlim=(-4,71),ylim=(-4,84),xticks=[0,20,40,60],xlabel='Records sent to review')
    if not j:a.set_ylabel('Errors accepted')
    a.set_title(b,fontsize=11,weight='bold')
    z=g.iloc[0];a.plot([0,70],[z.errors_accepted,z.errors_accepted*(1-70/z.accepted)],'--',lw=1,color=G)
    for k,(_,v) in enumerate(g.iterrows()):
        a.scatter(v.referred,v.errors_accepted,marker='os^Dpv'[k],s=32,color=O if k<3 else B,edgecolors='white',lw=.45)
    for x,y,l in [[(0,61,'1–3'),(32,18,'4–6')],[(10,77,'1–3'),(48,25,'4–6')]][j]:a.text(x,y,l,weight='bold',fontsize=9)
for i,n in enumerate(['Accept all','Agreement flag','Model, legacy OCR','Lookup, modern OCR','Model, modern OCR','Model, scan']):
    f.text([.055,.377,.715][i%3],.117-(i//3)*.091,f'{i+1}  {n}',fontsize=10,color=O if i<3 else B)
save('review')
f,axs=plt.subplots(1,4,figsize=(7.4,2.03),sharey=True)
f.subplots_adjust(left=.201,bottom=.19,right=.98,top=.77,wspace=.26)
for j,a in enumerate(axs):
    v=t.loc[['p0_test_inbook','p0_test_cuvier'][j==1],['pass1','pass1','repair_rate','name_recovery'][j]]
    a.axvline(v['copy'],color=G,lw=1.25,ls='--')
    a.set(xlim=(.29,.86) if j<2 else (-.04,.55),ylim=(4.55,-.55),xticks=[.3,.5,.7] if j<2 else [0,.2,.4])
    a.set_title(['Pass@1\nin-book','Pass@1\nunseen','Repair\nall words','Repair\nname words'][j],fontsize=10,weight='bold')
    a.set_yticks(range(5),['Copy input','Base','GRPO from base','SFT','SFT then GRPO'])
    a.grid(axis='y',lw=.55,color='#d6dfe3')
    for i,m in enumerate(['copy','base','grpo','sft','sft_grpo']):
        c=O if i==2 else B
        if i<2:a.scatter(v[m],i,marker='s',s=23,c=K,zorder=3)
        else:
            for k in [1,2]:a.scatter(v[m+'_s'+str(k)],i+(k-1.5)*.36,s=26,facecolor=c if k==1 else 'white',edgecolor=c,zorder=3)
save('training')
