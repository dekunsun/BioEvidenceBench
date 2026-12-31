"""Rebuild the inputs of the redrawn figures (tables/figure_*.csv, figure_cases.json) from frozen score records
and locked answer archives. Run from anywhere: python studies/proxy-validity-audit/scripts/figures_data.py"""
import sys, gzip, json
from collections import Counter
from pathlib import Path
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parents[3]
S=R/'studies/proxy-validity-audit'
T=S/'tables'
sys.path[:0]=[str(S/'scripts'),str(R/'src'),str(R/'rl/training')]
import ocr_ladder_intervals as ladder
import score
import analyze_test_7b as rl
def read(p):
    return pd.read_csv(R/p)
def primary(df):
    return df[df.field.isin(score.PRIMARY_FIELDS)]
def ocr():
    ladder.rebuild_mistral_texts()
    counts=ladder.per_page_counts()
    m=primary(read('results/ocr_ladder/mentions.csv').query("split=='test'"))
    pages=read('results/ocr_ladder/pages.csv').query("split=='test'")
    d=counts.merge(pages,on=['ocr','book','page_id'],validate='1:1')
    assert len(d)==384
    keys=['book','ocr']
    out=d.groupby(keys).agg(tp=('tp','sum'),fp=('fp','sum'),fn=('fn','sum'),cer=('page_cer','median'))
    out['f1']=2*out.tp/(2*out.tp+out.fp+out.fn)
    out['survival']=m.groupby(keys).preserved.mean()
    out[['intact','total']]=m[m.field=='taxon'].groupby(keys).preserved.agg(['sum','size'])
    assert not out.isna().any().any()
    out.to_csv(T/'figure_ocr.csv')
def match(p,s):
    pool=Counter((r.page_id,r.field,score.norm_value(str(r.value))) for r in s.dropna(subset=['value']).itertuples())
    for r in p.fillna({'value':''}).itertuples():
        k=r.page_id,r.field,score.norm_value(str(r.value))
        ok=bool(k[-1]) and pool[k]>0
        if ok: pool[k]-=1
        yield ok
def review():
    p=primary(read('results/analysis_test_main/rq4_flags.csv')).query("condition=='G1' and version=='legacy'").sort_values(['page_id','i'])
    s=primary(read('results/20261119-2052_gemini-4-carbon_test_sync/test_mentions.csv')).query("condition=='G1'")
    img=primary(read('results/20261120-0729_explore_V1_gemini-4-carbon/test_mentions.csv'))
    gate=p.clean&p.type_ok
    def lookup(r):
        v=score.norm_value(str(r.value)) if pd.notna(r.value) else ''
        return bool(v) and v in score.norm_value(score.page_text('modern_dots-mocr',r.page_id))
    choices=dict(direct=p.index.notna(),rq4_flag=p.flagged,second_same=gate&np.array(list(match(p,s[s.version=='legacy']))),
        lookup_modern=gate&p.apply(lookup,axis=1),second_modern=gate&np.array(list(match(p,s[s.version=='modern_dots-mocr']))),
        second_image=gate&np.array(list(match(p,img))))
    rows=[]
    for b in ['Butler','Reeve']:
        for key,mask in choices.items():
            a=p[(p.book==b)&mask]
            rows.append([b,key,len(a),(a.outcome!='tp_value').sum(),(p.book==b).sum()-len(a)])
    pd.DataFrame(rows,columns=['book','strategy','accepted','errors_accepted','referred']).to_csv(T/'figure_review.csv',index=False)
    a=p.query("page_id==8992379 and gold_text=='M. minuta'").iloc[0]
    assert a.flagged and a.outcome=='fp_value_wrong' and a.value in set(s.query("page_id==8992379 and field=='taxon' and version=='legacy'").value)
    gold=read('gold/gold_mentions_gloria_test.csv')
    b=gold.query("page_id==8992489 and field=='taxon' and start==81").iloc[0]
    assert b.scan_text in score.page_text('modern_dots-mocr',8992489)
    (T/'figure_cases.json').write_text(json.dumps([[8992379,a.gold_text,a.value],[8992489,b.scan_text,b.text]],indent=2))
def training():
    out=[]
    for st in ['p0_test_inbook','p0_test_cuvier']:
        items={x['item_id']:x for x in rl.C.load_items(rl.DATA/(st+'.jsonl'))}
        for model in ['copy','base','grpo_s1','grpo_s2','sft_s1','sft_s2','sft_grpo_s1','sft_grpo_s2']:
            if model=='copy': tab=rl.copy_table(items)
            else:
                f=R/'rl/training/runs/20261121-2112_test4'/f'{model}_{st}_answers.jsonl.gz'
                with gzip.open(f,'rt') as z: rows=[json.loads(x) for x in z]
                assert {(r['item_id'],r['sample']) for r in rows if r['sample']<4}=={(i,k) for i in items for k in range(4)}
                tab=rl.answer_table(rows,items)
            assert len(tab)==500
            v=rl.metrics(tab)
            out.append([st,model,v['pass1'],v['repair_rate'],v['name_recovery']])
    pd.DataFrame(out,columns=['set','model','pass1','repair_rate','name_recovery']).to_csv(T/'figure_training.csv',index=False)
if __name__=='__main__':
    ocr()
    review()
    training()
