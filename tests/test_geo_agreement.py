import math
from pipelines.c4_geo.agreement import weighted_metrics

def test_weighted_agreement_hand_computed_3x3():
 # weights matrix: a rows water/crop/built, b cols same
 rows=[]
 mat={('water','water'):50,('water','crops'):10,('crops','water'):5,('crops','crops'):70,('crops','built'):10,('built','built'):15}
 total=sum(mat.values())
 for (a,b),w in mat.items(): rows.append({'a':a,'b':b,'weight':w})
 m=weighted_metrics(rows)
 assert abs(m['overall_agreement']-(50+70+15)/total)<1e-12
 # marginals differ only water/crop/built mass; hand expected Q=.0625, A=.09375 here
 assert abs((m['quantity_disagreement']+m['allocation_disagreement'])-(1-m['overall_agreement']))<1e-12
 assert set(m['per_class'])=={'water','crops','built'}

def test_lu_lc_crosswalk_notes():
 import pandas as pd
 x=pd.read_csv('data/processed/c4/crosswalk.csv')
 des=x[x['product']=='des_nine_fold_land_use']
 assert len(des)==8 and set(des.relation)=={'partial'}
 assert des.notes.str.contains('land use',case=False).all()
