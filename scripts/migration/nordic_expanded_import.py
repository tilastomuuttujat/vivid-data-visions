"""Insert-only, draft Nordic research source variants. Fail closed on provenance/count/coordinate mismatch."""
import argparse,collections,hashlib,json,math
from pathlib import Path
from turso_pilot import Turso,stmt
from turso_indicators import transform,names,arg,decode,canonical
from gmd_nordic_import import insert_stmt,select_stmt
PREFIX='nordic.expanded.2026_12_15.'
LABELS={'FI':'Suomi','SE':'Ruotsi','DK':'Tanska','NO':'Norja'}
ISO={'FI':'FIN','SE':'SWE','DK':'DNK','NO':'NOR'}
DATE='2026-12-15T00:00:00Z'
def load(manifest_path,data_path):
    m=json.loads(manifest_path.read_text());data=json.loads(data_path.read_text())
    expected={x['key']:x for x in m['series']};actual={x['key']:x for x in data}
    if len(data)!=106 or len(expected)!=106 or set(actual)!=set(expected):raise ValueError('Series keys differ')
    records=[]; counts=collections.Counter()
    for key,s in expected.items():
        v=actual[key]['values']; raw=[]; digest_rows=[]
        for g,iso in ISO.items():
            if not v.get(iso):raise ValueError('Country coverage missing: '+key)
            for y,value in v[iso].items():
                y=int(y)
                if not 1850<=y<=2024 or type(value) not in (int,float) or not math.isfinite(value):raise ValueError('Invalid observation: '+key)
                raw.append((y,g,format(value,'.15g')))
                digest_rows.append([y,g,format(value,'.12g')]);counts[g]+=1
        digest=hashlib.sha256(json.dumps(sorted(digest_rows),separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
        if len(raw)!=s['count'] or digest!=s['sha256']:raise ValueError('Workbook source data changed: '+key)
        full=PREFIX+key; description=s['notes']
        # All are source variants; not independent corroboration of existing series.
        meta={'workbook_sha256':m['workbook_sha256'],'observation_digest_12sig':digest,'source_key':key,'source_version':s['version'],'source_kind':s['kind'],'source_variant':True,'license_review':'pending; research only, no public export','forecast_excluded':True,'country_groups':LABELS}
        sr=dict(series_key=full,title=s['name']+' – Pohjoismaat',description=description,source=s['source'],source_url=s['url'],unit=s['unit'],geography='Pohjoismaat: FI, SE, DK, NO',frequency='annual',start_year=min(x[0] for x in raw),end_year=max(x[0] for x in raw),data_class='historical',status='draft',theme=s['theme'],pressure_domain=None,indicator_role=None,lenses=None,interpretation=None,quality={'readiness':'pending_source_audit','note':'Lähdesarja; arvioita ja johdettuja arvoja ei tulkita automaattisesti riippumattomaksi näytöksi.'},metadata=meta,published=False,source_project_ref='nordic_expanded_workbook_2026_12_15',created_at=DATE,updated_at=DATE)
        kind='derived' if 'Johdettu' in s['kind'] else 'estimate' if any(x in s['kind'].lower() for x in ('estimaatti','arvio','mallinnettu')) else 'observed'
        # Source status is at series level, not observation level; mixed source series conservatively derived.
        if ' / ' in s['kind'] or 'voi sisältää' in s['kind'] or 'tarkistettava' in s['kind']:kind='derived'
        vr=[dict(series_key=full,year=y,group_key=g,group_label=LABELS[g],period=str(y),value=value,value_text=value,value_kind=kind,validation_status='pending',validation_note=s['kind']+'; ei ennuste; lähdeauditointi avoin',is_published=False,source_url=s['url'],source_retrieved_at=None,source_version=s['version'],meta={'source_key':key,'source_kind':s['kind'],'forecast':False},imported_at=DATE) for y,g,value in sorted(raw)]
        records.append((transform('indicator_series',sr),[transform('indicator_values',v) for v in vr]))
    if counts!=collections.Counter({'FI':5648,'SE':5523,'DK':5508,'NO':5808}):raise ValueError('Country totals differ')
    return records,counts
def migrate_one(db,sr,vr):
    key=sr[1]
    try:
        results=db.execute([stmt('BEGIN IMMEDIATE'),insert_stmt('indicator_series',[sr]),insert_stmt('indicator_values',vr),select_stmt('indicator_series',key),select_stmt('indicator_values',key)])
        if decode(results[-2])!=[sr] or decode(results[-1])!=vr:raise ValueError('Existing row differs: '+key)
        db.execute([stmt('COMMIT')],close=True)
    except Exception:
        if db.baton:
            try:db.execute([stmt('ROLLBACK')],close=True)
            except Exception:pass
        raise
def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('data',type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
    records,counts=load(a.manifest,a.data)
    print('PASS validated workbook-equivalent source data:',len(records),sum(counts.values()),dict(counts),flush=True)
    if not a.apply:return
    db=Turso()
    for i,(sr,vr) in enumerate(records,1):
        migrate_one(db,sr,vr)
        if i%10==0 or i==len(records):print('Committed and verified:',i,flush=True)
    q=db.execute([stmt("SELECT count(*) FROM public__indicator_series WHERE series_key LIKE ?",[arg(PREFIX+'%')]),stmt("SELECT group_key,count(*),min(year),max(year) FROM public__indicator_values WHERE series_key LIKE ? GROUP BY group_key ORDER BY group_key",[arg(PREFIX+'%')]),stmt("SELECT count(*) FROM public__indicator_values v LEFT JOIN public__indicator_series s ON s.series_key=v.series_key WHERE v.series_key LIKE ? AND (s.series_key IS NULL OR s.published!=0 OR v.is_published!=0)",[arg(PREFIX+'%')])],close=True)
    n=decode(q[0])[0][0]; per=decode(q[1]); bad=decode(q[2])[0][0]
    if n!=len(records) or {r[0]:r[1] for r in per}!=dict(counts) or bad:raise ValueError('Final count, orphan or publication flags mismatch')
    print('PASS persisted:',n,'series;',per,'bad rows:',bad,flush=True)
if __name__=='__main__':main()
