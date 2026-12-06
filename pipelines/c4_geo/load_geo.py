import csv, json, math
from pathlib import Path
import pandas as pd
from shapely import wkb
from shapely.geometry import shape, mapping
from shapely.validation import explain_validity
from api.app.config import DATASETS_ROOT, PROCESSED_ROOT, STATE_GEO_ID

OUT = PROCESSED_ROOT / 'c4'

def spherical_area_sqkm(geom):
    # Chamberlain-Duquette spherical area, adequate for small admin polygons; pyproj is absent.
    R=6371.0088
    def ring_area(coords):
        if len(coords)<3: return 0.0
        total=0.0
        for (x1,y1),(x2,y2) in zip(coords,coords[1:]):
            x1,y1,x2,y2=map(math.radians,[x1,y1,x2,y2])
            total += (x2-x1)*(2+math.sin(y1)+math.sin(y2))
        return abs(total)*R*R/2
    def one(g):
        if g.geom_type=='Polygon': return ring_area(list(g.exterior.coords))-sum(ring_area(list(r.coords)) for r in g.interiors)
        if g.geom_type=='MultiPolygon': return sum(one(p) for p in g.geoms)
        return 0.0
    return one(geom)

def feat(geom, props):
    return {'type':'Feature','geometry':mapping(geom),'properties':props}

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    src=DATASETS_ROOT/'Datasets_Separated'/'03_AP_Boundaries'/'ap_districts_13_2011.geojson'
    data=json.loads(src.read_text(encoding='utf-8'))
    full=[]; web=[]; aliases=[]
    invalid=[]
    for f in data['features']:
        p=f['properties']; g=shape(f['geometry'])
        if not g.is_valid: invalid.append((p['dtname'],explain_validity(g)))
        gid='AP-D-'+str(p['dtcode11'])
        area=spherical_area_sqkm(g)
        props={'geo_id':gid,'name':p['dtname'],'level':'district','parent_geo_id':STATE_GEO_ID,'vintage_epoch':'2014-13dist','area_sqkm':round(area,3)}
        full.append(feat(g,props)); web.append(feat(g.simplify(0.0005,preserve_topology=True),props))
    if invalid: raise ValueError(f'invalid geometries: {invalid}')
    (OUT/'geo_unit.geojson').write_text(json.dumps({'type':'FeatureCollection','features':full},separators=(',',':')),encoding='utf-8')
    (OUT/'geo_unit_web.geojson').write_text(json.dumps({'type':'FeatureCollection','features':web},separators=(',',':')),encoding='utf-8')
    # aliases: every raw variant, plus canonical 2022/2026 spellings. Parent only when unambiguous.
    hp=DATASETS_ROOT/'dataset_evaluation'/'05_district_name_harmonization.csv'
    counts={}
    rows=list(csv.DictReader(hp.open(encoding='utf-8')))
    for r in rows:
        key=(r.get('canonical_2022_26dist') or r.get('raw_district_name') or '').strip().lower()
        par=(r.get('canonical_2011_parent') or '').strip()
        counts.setdefault(key,set()).add(par)
    name_to_gid={f['properties']['name']:f['properties']['geo_id'] for f in full}
    for r in rows:
        variants={r.get('raw_district_name',''),r.get('canonical_2022_26dist',''),r.get('canonical_2026_28dist',''),r.get('canonical_2011_parent','')}
        parents={x for x in (r.get('canonical_2011_parent') or '').split('/') if x}
        parent=name_to_gid.get(next(iter(parents),''),'') if len(parents)==1 else ''
        for v in variants:
            if v: aliases.append({'alias':v,'canonical_name':r.get('canonical_2011_parent') or v,'geo_id':parent,'parent_geo_id':parent,'vintage_epoch':r.get('vintage_epoch',''),'source_datasets':r.get('source_datasets','')})
    with (OUT/'geo_alias.csv').open('w',newline='',encoding='utf-8') as fh:
        w=csv.DictWriter(fh,fieldnames=list(aliases[0].keys())); w.writeheader(); w.writerows(aliases)
    # mandals, preserving parent district geo_id.
    mp=DATASETS_ROOT/'Datasets_Separated'/'03_AP_Boundaries'/'ap_mandals_2011.parquet'
    mdf=pd.read_parquet(mp); mf=[]
    bad=0
    for r in mdf.itertuples():
        try: g=wkb.loads(bytes(r.geometry)).simplify(0.0002,preserve_topology=True)
        except Exception: bad+=1; continue
        if not g.is_valid: bad+=1; continue
        mf.append(feat(g,{'geo_id':'AP-M-'+str(r.sdtcode11),'name':r.sdtname,'level':'mandal','parent_geo_id':'AP-D-'+str(r.dtcode11),'vintage_epoch':'2014-13dist'}))
    if bad: raise ValueError(f'{bad} invalid/unreadable mandal geometries')
    (OUT/'mandals_web.geojson').write_text(json.dumps({'type':'FeatureCollection','features':mf},separators=(',',':')),encoding='utf-8')
    size=(OUT/'geo_unit_web.geojson').stat().st_size
    print({'districts':len(full),'mandals':len(mf),'aliases':len(aliases),'web_bytes':size,'area_method':'spherical Chamberlain-Duquette, WGS84 radius 6371.0088km'})
if __name__=='__main__': run()
