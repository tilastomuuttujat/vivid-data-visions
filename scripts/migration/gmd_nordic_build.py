from pathlib import Path
import csv,zipfile,io,json,gzip,hashlib,decimal,collections,sys
ZIP=Path(sys.argv[1]); OUT=Path(sys.argv[2])
countries={'FIN':'FI','SWE':'SE','DNK':'DK','NOR':'NO'}
base={'nGDP':'Nimellinen BKT','rGDP':'Reaalinen BKT','rGDP_pc':'Reaalinen BKT asukasta kohden','deflator':'BKT-deflaattori','cons':'Kokonaiskulutus','hcons':'Kotitalouksien kulutus','gcons':'Julkinen kulutus','inv':'Bruttoinvestoinnit','finv':'Kiinteän pääoman bruttomuodostus','exports':'Vienti','imports':'Tuonti','CA':'Vaihtotase','USDfx':'Valuuttakurssi suhteessa Yhdysvaltain dollariin','REER':'Reaalinen efektiivinen valuuttakurssi','govexp':'Julkiset menot','govrev':'Julkiset tulot','govtax':'Verotulot','govdebt':'Julkinen velka','govdef':'Julkisen talouden rahoitusjäämä','HPI':'Asuntohintaindeksi','rHPI':'Reaalinen asuntohintaindeksi','CPI':'Kuluttajahintaindeksi','infl':'Inflaatio','pop':'Väestö','unemp':'Työttömyysaste','strate':'Lyhyt korko','ltrate':'Pitkä korko','cbrate':'Keskuspankin ohjauskorko','M0':'Rahamäärä M0','M1':'Rahamäärä M1','M2':'Rahamäärä M2','M3':'Rahamäärä M3','M4':'Rahamäärä M4','SovDebtCrisis':'Valtion velkakriisi','CurrencyCrisis':'Valuuttakriisi','BankingCrisis':'Pankkikriisi'}
def desc(c):
    k=c; suffix=''
    if c.endswith('_GDP'): k=c[:-4];suffix=' / BKT'
    elif c.endswith('_USD'): k=c[:-4];suffix=' (USD)'
    scope=''
    if k.startswith('gen_'):k=k[4:];scope=' – julkisyhteisöt'
    elif k.startswith('cgov'):k=k[1:];scope=' – valtio'
    elif k.startswith('gov'):scope=' – yhdistetty julkinen sektori (GMD)'
    if c.endswith('_GDP'):unit='% BKT:sta'
    elif c in ['CPI','HPI','rHPI','REER','deflator']:unit='indeksi, 2015=100'
    elif c=='pop':unit='miljoonaa henkilöä'
    elif c in ['unemp','infl','strate','ltrate','cbrate']:unit='%'
    elif c=='USDfx':unit='paikallista valuuttaa / USD'
    elif c.endswith('Crisis'):unit='0/1'
    elif k=='rGDP_pc':unit='2015 USD / henkilö' if c.endswith('_USD') else '2015 paikallisvaluutta / henkilö'
    elif c.endswith('_USD'):unit='milj. USD, 2015 hinnoin' if k=='rGDP' else 'milj. USD, käyvin hinnoin'
    elif k=='rGDP':unit='milj. paikallisvaluuttaa, 2015 hinnoin'
    else:unit='milj. paikallisvaluuttaa, GMD:n yksikkö'
    theme='Talous'
    if 'gov' in k or k=='gcons':theme='Julkinen talous'
    elif k in ['unemp']:theme='Työmarkkinat'
    elif k=='pop':theme='Väestö'
    elif k in ['M0','M1','M2','M3','M4','strate','ltrate','cbrate','USDfx','REER'] or c.endswith('Crisis'):theme='Rahoitus'
    elif k in ['CPI','HPI','rHPI','deflator','infl']:theme='Hinnat ja asuminen'
    return base[k]+scope+suffix,unit,theme
with zipfile.ZipFile(ZIP) as z:
    r=csv.DictReader(io.TextIOWrapper(z.open('GMD.csv'),encoding='utf-8-sig'))
    cols=[k for k in r.fieldnames[4:] if not k.startswith('forecast_') and k!='income_group']
    out={k:[] for k in cols}; seen=set(); forecasts=0
    for row in r:
        if row['ISO3'] not in countries:continue
        y=int(row['year']); group=countries[row['ISO3']]
        if (group,y) in seen:raise ValueError('Duplicate country/year')
        seen.add((group,y))
        for k in cols:
            v=row[k]
            if v in ('','NA','NaN','.'):continue
            if row.get('forecast_'+k)=='1' or y>2025:
                forecasts+=1;continue
            if 'forecast_'+k in row and row['forecast_'+k]!='0':raise ValueError('Unknown forecast flag for '+k)
            if not decimal.Decimal(v).is_finite():raise ValueError('Nonfinite')
            out[k].append([y,group,v])
    series=[]
    for k,vs in out.items():
        if not vs:continue
        title,unit,theme=desc(k)
        vs.sort(key=lambda x:(x[0],x[1]));series.append(dict(variable=k,title=title,unit=unit,theme=theme,values=vs))
    result=dict(version='2026_09',source_sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),license='CC BY-NC-SA 4.0',series=series,excluded_forecasts=forecasts)
    raw=json.dumps(result,ensure_ascii=False,separators=(',',':')).encode();OUT.write_bytes(gzip.compress(raw,mtime=0))
    print('series',len(series),'observations',sum(len(s['values']) for s in series),'forecast cells excluded',forecasts)
    print('per country',dict(collections.Counter(v[1] for s in series for v in s['values'])))
    print('range',min(v[0] for s in series for v in s['values']),max(v[0] for s in series for v in s['values']),'bytes',OUT.stat().st_size)
