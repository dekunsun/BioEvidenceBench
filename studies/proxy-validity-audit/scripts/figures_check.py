"""Independent checks using published tables, CSV arithmetic and archived answer rows."""
from pathlib import Path
from csv import DictReader
from statistics import median
from collections import Counter
import json,gzip,math
from scipy.stats import rankdata
import numpy as np
R=Path(__file__).resolve().parents[3]
T=R/'studies/proxy-validity-audit/tables'
def rows(p):
    with open(p,encoding='utf-8-sig') as f:return list(DictReader(f))
def close(a,b,tol=1e-10):
    assert abs(float(a)-float(b))<=tol,(a,b)
d=rows(T/'figure_ocr.csv')
pages=rows(T/'ocr_ladder_per_page.csv')
m=Counter()
for x in rows(R/'results/ocr_ladder/mentions.csv'):
    if x['split']=='test' and x['field']=='taxon':m[x['ocr'],x['book'],x['preserved']]+=1
assert len(d)==48 and len(pages)==384
for x in d:
    p=[y for y in pages if (y['book'],y['ocr'])==(x['book'],x['ocr'])]
    assert len(p)==dict(Butler=7,Reeve=9)[x['book']]
    def total(k):return sum(int(y[k]) for y in p)
    for k in ['tp','fp','fn']:close(x[k],total(k))
    close(x['cer'],median(float(y['page_cer']) for y in p))
    close(x['f1'],2*total('tp')/(2*total('tp')+total('fp')+total('fn')))
    close(x['survival'],total('pres_num')/total('pres_den'))
    close(x['intact'],m[x['ocr'],x['book'],'True'])
    close(x['total'],sum(m[x['ocr'],x['book'],v] for v in ('True','False')))
for b in ('Butler','Reeve'):
    def rank(k):return rankdata([float(x[k]) for x in d if x['book']==b])
    for k,stat,sign in [('cer','rho(F1, -page CER)',-1),('survival','rho(F1, preservation)',1)]:
        v=np.corrcoef(rank(k),rank('f1'))[0,1]
        ref=next(z for z in rows(T/'ocr_ladder_intervals.csv') if z['book']==b and z['statistic']==stat)
        print(b,k,v)
        close(sign*v,ref['point'],.000051)
a=rows(T/'figure_review.csv')
assert len(a)==12
for x in a:
    y=next(z for z in rows(T/'cross_representation.csv') if z['primary_text']=='legacy' and z['strategy']==x['strategy'] and z['book']==x['book'])
    assert all(y[k]==x[k] for k in x)
    assert int(y['referred'])==int(y['errors_referred'])
L=R/'rl/training'
t=rows(T/'figure_training.csv')
assert len(t)==16
for x in t:
    st,model=x['set'],x['model']
    ref=next(y for y in rows(L/'results_test/metrics.csv') if y['set']==st and y['model']==model)
    for k in ['pass1','repair_rate','name_recovery']:close(x[k],ref[k],.000051)
    if model=='copy':continue
    data=[json.loads(z) for z in open(L/'data'/(st+'.jsonl'))]
    with gzip.open(L/'runs/20261121-2112_test4'/f'{model}_{st}_answers.jsonl.gz','rt') as f:
        ans=[z for z in map(json.loads,f) if z['sample'] in range(4)]
    assert len(ans)==2000 and len({(z['item_id'],z['sample']) for z in ans})==2000
    close(x['pass1'],sum(z['reward']==1 for z in ans)/2000)
    for k,r,n in [('repair_rate','repaired','n_damaged'),('name_recovery','name_repaired','n_name_damaged')]:
        close(x[k],sum(z[r] for z in ans)/(4*sum(z[n] or 0 for z in data)))
print('PASS: 48 OCR rows, 4 correlations, 12 decisions, 16 training rows and 28000 sampled answers')
