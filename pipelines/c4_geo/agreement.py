import json
import pandas as pd
from api.app.config import PROCESSED_ROOT

def weighted_metrics(rows):
    # rows: product_a/product_b/harmonised classes plus weight (stratum-corrected sample weight)
    df=pd.DataFrame(rows)
    total=df.weight.sum()
    p=df.groupby(['a','b']).weight.sum().unstack(fill_value=0)/total
    oa=sum(p.loc[c,c] for c in p.index if c in p.columns)
    qa=0.5*sum(abs(p.sum(axis=0).reindex(p.index,fill_value=0)-p.sum(axis=1)))/1.0
    # General orientation-independent quantity disagreement using marginal vectors.
    marg_a=p.sum(axis=1); marg_b=p.sum(axis=0)
    allc=sorted(set(marg_a.index)|set(marg_b.index))
    q=0.5*sum(abs(marg_a.reindex(allc,fill_value=0)-marg_b.reindex(allc,fill_value=0)))
    a=(1-oa)-q
    pc={}
    for c in allc:
        denom_user=marg_a.reindex(allc,fill_value=0)[c]; denom_prod=marg_b.reindex(allc,fill_value=0)[c]
        diag=p.loc[c,c] if c in p.index and c in p.columns else 0
        pc[c]={'user_agreement':float(diag/denom_user) if denom_user else None,'producer_agreement':float(diag/denom_prod) if denom_prod else None}
    return {'overall_agreement':float(oa),'quantity_disagreement':float(q),'allocation_disagreement':float(a),'per_class':pc}

def run():
    path=PROCESSED_ROOT/'lulc'/'agreement_samples.parquet'
    if not path.exists():
        print('agreement samples absent; no output')
        return
    df=pd.read_parquet(path); out=[]
    for geo,g in df.groupby('geo_id'):
        # Expansion weight: stratum area / sample count in stratum.
        n=g.groupby('a').size().rename('n'); areas=g.groupby('a').stratum_area_sqkm.first()
        g=g.join((areas/n).rename('weight'),on='a')
        m=weighted_metrics(g.rename(columns={'a':'a','b':'b'}).to_dict('records'))
        out.append({'geo_id':geo,'product_a':'esri_io_lulc_v02','product_b':'esa_worldcover_v200','year':2021,'n_samples':len(g),'sampling_design':'stratified random by product_a class',**m,'reference_is_ground_truth':False})
    (PROCESSED_ROOT/'c4'/'lulc_agreement.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    print({'agreement_rows':len(out)})
if __name__=='__main__': run()
