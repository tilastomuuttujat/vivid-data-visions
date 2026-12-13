"""Read-only validation by default; insert-only GMD source variants on --apply."""
import argparse, collections, decimal, gzip, hashlib, json, sys
from pathlib import Path
from turso_pilot import Turso, stmt
from turso_indicators import transform, names, arg, decode, canonical

URL='https://www.globalmacrodata.com/data.html'
LIC='https://creativecommons.org/licenses/by-nc-sa/4.0/'
CITE='Müller, K., Xu, C., Lehbib, M., and Chen, Z. (2025). The Global Macro Database: A New International Macroeconomic Dataset. NBER Working Paper 33714. GMD v2026_09.'
PREFIX='gmd.2026_09.nordic.'
LABELS={'FI':'Suomi','SE':'Ruotsi','NO':'Norja','DK':'Tanska'}
def load(path):
    data=json.loads(gzip.decompress(path.read_bytes()))
    if data['version']!='2026_09' or len(data['series'])!=79 or data['license']!='CC BY-NC-SA 4.0':raise ValueError('Unexpected source manifest')
    keys=set(); counts=collections.Counter()
    for s in data['series']:
        k=s['variable'].lower()
        if k in keys or not s['values']:raise ValueError('Duplicate or empty series')
        keys.add(k); coord=set()
        for y,g,v in s['values']:
            if type(y)!=int or not 1000<=y<=2025 or g not in LABELS or (y,g) in coord or not decimal.Decimal(v).is_finite():raise ValueError('Invalid coordinate/value')
            coord.add((y,g));counts[g]+=1
    if dict(counts)!={'SE':20621,'DK':13845,'NO':12894,'FI':11006}:raise ValueError('Unexpected coverage')
    return data,counts

def records(s, data):
    key=PREFIX+s['variable'].lower()
    meta={'gmd_version':data['version'],'gmd_variable':s['variable'],'source_zip_sha256':data['source_sha256'],
          'license':'CC BY-NC-SA 4.0','license_url':LIC,'citation':CITE,'forecast_excluded':True,
          'source_variant':True,'country_groups':LABELS,'calendar_year':True,
          'note':'Harmonisoitu lähdesarja; alkuperäisen havainnon ja historiallisen rekonstruktion erottelu ei sisälly CSV:hen. Kansalliset valuuttatasot eivät ole suoraan vertailukelpoisia. Ei automaattista semanttista deduplikointia.'}
    sr=dict(series_key=key,title=s['title']+' – GMD, Pohjoismaat',description=meta['note'],source=CITE,source_url=URL,unit=s['unit'],geography='Pohjoismaat: FI, SE, NO, DK',frequency='annual',start_year=min(v[0] for v in s['values']),end_year=max(v[0] for v in s['values']),data_class='historical',status='draft',theme=s['theme'],pressure_domain=None,indicator_role=None,lenses=None,interpretation=None,quality={'readiness':'C_model_or_estimate_review','note':'GMD harmonisoitu; auditointi ennen skannerikelpoisuutta'},metadata=meta,published=False,source_project_ref='GMD_2026_09',created_at='2026-12-13T00:00:00Z',updated_at='2026-12-13T00:00:00Z')
    vr=[dict(series_key=key,year=y,group_key=g,group_label=LABELS[g],period=str(y),value=v,value_text=v,value_kind='derived',validation_status='pending',validation_note='GMD:n harmonisoitu arvo; ei ennuste; alkuperäislähteen laatua ei auditoitu.',is_published=False,source_url=URL,source_retrieved_at=None,source_version='2026_09',meta={'gmd_variable':s['variable'],'forecast':False,'license':'CC BY-NC-SA 4.0'},imported_at='2026-12-13T00:00:00Z') for y,g,v in s['values']]
    return transform('indicator_series',sr),[transform('indicator_values',v) for v in vr]

def insert_stmt(table, rows):
    fields=names(table)
    cols=','.join(fields)
    # JSON arrays hold decimal strings as text; SQLite extracts strings unchanged.
    expr=','.join("json_extract(value,'$["+str(i)+"]')" for i in range(len(fields)))
    sql=f"INSERT INTO public__{table} ({cols}) SELECT {expr} FROM json_each(?) WHERE true ON CONFLICT DO NOTHING"
    return stmt(sql,[arg(canonical(rows))])

def select_stmt(table,key):
    order='year,group_key' if table=='indicator_values' else 'series_key'
    return stmt('SELECT '+','.join(names(table))+f' FROM public__{table} WHERE series_key=? ORDER BY '+order,[arg(key)])

def migrate_one(db,s,data):
    sr,vr=records(s,data);key=sr[1]
    try:
        res=db.execute([stmt('BEGIN IMMEDIATE'),insert_stmt('indicator_series',[sr]),insert_stmt('indicator_values',vr),select_stmt('indicator_series',key),select_stmt('indicator_values',key)])
        if decode(res[-2])!=[sr] or decode(res[-1])!=vr:raise ValueError('Existing or inserted values differ: '+key)
        db.execute([stmt('COMMIT')],close=True)
    except Exception:
        if db.baton:
            try:db.execute([stmt('ROLLBACK')],close=True)
            except Exception:pass
        raise
    return len(vr)
def main():
    p=argparse.ArgumentParser();p.add_argument('dataset',type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
    data,counts=load(a.dataset)
    for s in data['series']:records(s,data)
    print('Validated:',len(data['series']),'series,',sum(counts.values()),'values;',dict(counts),flush=True)
    if not a.apply:return
    db=Turso()
    # Never create or change schema, existing rows, or unrelated series.
    before=decode(db.execute([stmt("SELECT count(*) FROM public__indicator_series WHERE series_key LIKE ?",[arg(PREFIX+'%')]),stmt("SELECT count(*) FROM public__indicator_values WHERE series_key LIKE ?",[arg(PREFIX+'%')])],close=True)[0])[0][0]
    print('Existing Nordic GMD series:',before,flush=True)
    n=0
    for i,s in enumerate(data['series']):
        n+=migrate_one(db,s,data)
        if (i+1)%10==0 or i+1==len(data['series']):print('Verified',i+1,'series;',n,'values',flush=True)
    q=db.execute([stmt("SELECT count(*) FROM public__indicator_series WHERE series_key LIKE ?",[arg(PREFIX+'%')]),stmt("SELECT group_key,count(*),min(year),max(year) FROM public__indicator_values WHERE series_key LIKE ? GROUP BY group_key ORDER BY group_key",[arg(PREFIX+'%')]),stmt("SELECT count(*) FROM public__indicator_values v LEFT JOIN public__indicator_series s ON s.series_key=v.series_key WHERE v.series_key LIKE ? AND s.series_key IS NULL",[arg(PREFIX+'%')])],close=True)
    num=decode(q[0])[0][0];actual=decode(q[1]);orphans=decode(q[2])[0][0]
    if num!=79 or {r[0]:r[1] for r in actual}!=dict(counts) or orphans:raise ValueError('Final count/reference mismatch')
    print('PASS persisted:',num,'series;',actual,'orphans',orphans,flush=True)
if __name__=='__main__':main()
