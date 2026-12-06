import csv,json
import xml.etree.ElementTree as ET
from api.app.config import DATASETS_ROOT,PROCESSED_ROOT

def write_crosswalk():
 rows=[]
 def add(product,entries):
  for code,label,h,rel,note in entries: rows.append({'product':product,'product_class':str(code),'product_class_label':label,'harmonised_class':h,'relation':rel,'notes':note})
 add('esri_io_lulc_v02',[(1,'water','water','exact','Land cover.'),(2,'trees','trees','exact','Land cover.'),(4,'flooded_vegetation','rangeland_other','partial','Seasonal vegetation, no exact DES class.'),(5,'crops','crops','exact','Land cover.'),(7,'built','built','exact','Land cover.'),(8,'bare','bare','exact','Land cover.'),(9,'snow_ice','bare','partial','Rare in AP; not equivalent to barren land use.'),(10,'clouds','','none','Excluded/no observation.'),(11,'rangeland','rangeland_other','exact','Land cover.')])
 add('esa_worldcover_v200',[(10,'tree','trees','exact','Land cover.'),(20,'shrubland','rangeland_other','partial','Mixed natural vegetation.'),(30,'grassland','rangeland_other','partial','Natural grass does not equal pasture land use.'),(40,'cropland','crops','exact','Land cover.'),(50,'built','built','exact','Land cover.'),(60,'bare_sparse','bare','exact','Land cover.'),(70,'snow_ice','bare','partial','Rare in AP.'),(80,'water','water','exact','Land cover.'),(90,'herbaceous_wetland','rangeland_other','partial','Wetland vegetation.'),(95,'mangroves','trees','partial','Woody wetland subset.'),(100,'moss_lichen','rangeland_other','partial','Natural cover.')])
 for x,h in [('forests','trees'),('non_agricultural_uses','built'),('net_area_sown','crops'),('fallow_total','crops'),('barren_unculturable','bare'),('permanent_pasture_grazing','rangeland_other'),('culturable_waste','rangeland_other'),('misc_tree_crops_groves','trees')]:
  rows.append({'product':'des_nine_fold_land_use','product_class':x,'product_class_label':x,'harmonised_class':h,'relation':'partial','notes':'DES is land use/legal-administrative classification; satellite products are land cover. Relation is conceptual and partial.'})
 for label,h in [('Forest classes','trees'),('Built-up/NUIS','built'),('Wasteland/barren','bare'),('Grass/Grazing','rangeland_other'),('Orchards','trees'),('Fallow','crops'),('Cropland','crops')]:
  rows.append({'product':'bhuvan_lulc50k_theme','product_class':label,'product_class_label':label,'harmonised_class':h,'relation':'partial','notes':'Bhuvan theme mapped from 06_taxonomy_mapping.csv; land cover/use relation remains partial.'})
 out=PROCESSED_ROOT/'c4'/'crosswalk.csv';out.parent.mkdir(parents=True,exist_ok=True)
 with out.open('w',newline='',encoding='utf-8') as f: w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 return len(rows)

def write_wms():
 base=DATASETS_ROOT/'Datasets_Separated'/'02_Extra_Research_Datasets'/'bhuvan';items=[]
 for xmlf,url,kind,prefix in [('bhuvan_vec2_lulc_wms_capabilities.xml','https://bhuvan-vec2.nrsc.gov.in/bhuvan/lulc/wms','land_cover','AP_LULC50K'),('bhuvan_vec2_wasteland_wms_capabilities.xml','https://bhuvan-vec2.nrsc.gov.in/bhuvan/wasteland/wms','wasteland','AP_WL50K')]:
  root=ET.parse(base/xmlf).getroot()
  wanted={prefix+'_0506',prefix+'_1112',prefix+'_1516',prefix+'_0809'}
  for l in root.findall('.//Layer'):
   n=l.findtext('Name') or ''
   if n in wanted:
    bb=l.find('LatLonBoundingBox');box=[float(bb.attrib[x]) for x in ['minx','miny','maxx','maxy']]
    yy=n[-4:];epoch='20'+yy[:2]+'-'+yy[2:]
    items.append({'layer_id':'bhuvan_'+n.lower(),'title':('AP LULC 1:50,000' if kind=='land_cover' else 'AP wasteland 1:50,000')+' ('+epoch+')','wms_url':url,'wms_layer':n,'epoch':epoch,'kind':kind,'bbox':box,'attribution':'NRSC/ISRO Bhuvan','access_note':'online view only; conditions depend on the dataset'})
 out=PROCESSED_ROOT/'c4'/'wms_layers.json';out.write_text(json.dumps(items,indent=2),encoding='utf-8')
 return len(items)
def run(): print({'crosswalk_rows':write_crosswalk(),'wms_layers':write_wms()})
if __name__=='__main__':run()
