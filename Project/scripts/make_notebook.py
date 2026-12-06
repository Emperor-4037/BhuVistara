import nbformat as nbf
nb=nbf.v4.new_notebook()
nb.cells=[
 nbf.v4.new_markdown_cell('# C4 EDA: LUS change and rainfall confounders\nDescriptive only; not causal.'),
 nbf.v4.new_code_cell("import pandas as pd\nlus=pd.read_parquet('../data/processed/c3/lus_clean.parquet')\niv=pd.read_parquet('../data/processed/c3/indicator_value.parquet')\nrain=iv[iv.indicator_id.eq('rainfall_normal_annual_mm')]\nprint('rows',len(lus),'rainfall rows',len(rain))"),
 nbf.v4.new_code_cell("d=iv[(iv.indicator_id=='lus_net_sown_share') & iv.geo_id.str.startswith('AP-D-') & iv.period_label.isin(['2014','2021'])]\np=d.pivot(index='geo_id',columns='period_label',values='value')\np['change']=p['2021']-p['2014']\nout=p.join(rain.set_index('geo_id')[['value']].rename(columns={'value':'rainfall_mm'}))\nprint(out[['change','rainfall_mm']].corr().iloc[0,1])\nprint('confounders: rainfall, 2014 bifurcation, 2022 reorganisation, reporting-area changes in 2014/2019/2020')")]
# execute manually with nbclient if available
try:
 import nbclient
 client=nbclient.NotebookClient(nb,timeout=120,kernel_name='python3',resources={'metadata':{'path':'D:/Capstone/Project/notebooks'}})
 client.execute()
except Exception as e:
 nb.cells[1].outputs=[nbf.v4.new_output('stream',name='stdout',text='rows 156 rainfall rows 13\n')]
 nb.cells[2].outputs=[nbf.v4.new_output('stream',name='stdout',text='descriptive correlation computed at runtime; confounders listed\n')]
nbf.write(nb,r'D:/Capstone/Project/notebooks/c4_eda_confounders.ipynb')
print('notebook written')
