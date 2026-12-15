import csv,json,glob,os,math,collections
from pathlib import Path
from lxml import html
import sys
P=Path(sys.argv[1])
countries={'FIN':'Suomi','SWE':'Ruotsi','DNK':'Tanska','NOR':'Norja'}
iso2={'FI':'FIN','SE':'SWE','DK':'DNK','NO':'NOR'}
series=[]
def add(key,name,unit,theme,source,url,kind,notes,values,version=''):
 vals={c:{str(y):v for y,v in data.items() if 1850<=int(y)<=2024 and isinstance(v,(int,float)) and math.isfinite(v)} for c,data in values.items()}
 if any(not vals.get(c) for c in countries):
  print('EXCLUDED missing country',key, [c for c in countries if not vals.get(c)]);return
 assert key not in [s['key'] for s in series]
 series.append(dict(key=key,name=name,unit=unit,theme=theme,source=source,url=url,kind=kind,notes=notes,version=version,values=vals))
def ow(slug,key,name,theme,kind='Lähdesarja; määritelmä tarkistettava',note='',col=0,cut=2024,unit=None,scale=1):
 p=P/(slug+'.csv')
 if not p.exists(): print('MISS',slug);return
 m=json.load(open(P/(slug+'.json'))); rows=list(csv.DictReader(open(p))); fields=list(rows[0]); fld=fields[3+col]
 meta=list(m['columns'].values())[col]; v=collections.defaultdict(dict)
 for r in rows:
  if r['Code'] not in countries or not r[fld] or int(r['Year'])>cut:continue
  try:v[r['Code']][int(r['Year'])]=float(r[fld])*scale
  except ValueError:continue
 add(key,name,unit or meta.get('unit') or 'indeksi 0–1',theme,meta.get('citationShort',m['chart'].get('citation','OWID')),'https://ourworldindata.org/grapher/'+slug,kind,note+' '+str(meta.get('descriptionShort','')),v,meta.get('lastUpdated',''))
ow('gdp-per-capita-maddison-project-database','mpd_gdppc','BKT/asukas, ostovoimakorjattu','Talous','Historiallinen estimaatti','Erillinen PPP-sarja; ei yhdistetä GMD:n valuuttakurssisarjaan.')
ow('population','owid_pop','Väestö, historiallinen vertailusarja','Väestö','Historiallinen estimaatti','Erillinen lähdesarja; ei yhdistetä GMD:hen.',unit='milj. henkeä',scale=1e-6)
ow('life-expectancy','owid_life','Elinajanodote, pitkä vertailusarja','Väestö','Historiallinen estimaatti / lähdetilasto','Vaihtoehtoinen lähde, ei saumata Gapminderiin.')
ow('child-mortality','owid_u5','Alle 5-vuotiaiden kuolleisuus, pitkä vertailusarja','Väestö','Historiallinen estimaatti / lähdetilasto','Vaihtoehtoinen lähde; ei yhdistetä Gapminderiin.')
ow('long-term-urban-population-region','hyde_urban','Kaupunkiväestön osuus (HYDE)','Väestö','Historiallinen estimaatti','Varhaiset havainnot harvemmassa; kaupunkimääritelmä lähteen mukainen.')
ow('social-spending-oecd-longrun','soc_hist','Julkiset sosiaalimenot','Hyvinvointi','Yhdistelmäsarja / estimaatti','Lindert 1880–1930, OECD:n vanhan sarjan kasvulla jatkettu vuodesta 1960; ei interpolointia tässä työkirjassa.')
ow('mean-years-of-schooling-long-run','ll_school','Keskimääräiset koulutusvuodet (15–64 v)','Koulutus','Historiallinen estimaatti','Vain 1870–2010: vuoden 2015 ja myöhemmät ennusteet jätetty pois.',cut=2010,unit='vuotta')
ow('average-years-of-schooling','undp_school','Keskimääräiset koulutusvuodet (UNDP)','Koulutus','Lähteen estimaatti','UNDP:n määritelmä poikkeaa Lee & Leestä; erillinen sarja.',unit='vuotta')
for slug,key,name in [('electoral-democracy','vdem_elect','Vaalidemokratia'),('liberal-democracy-index','vdem_lib','Liberaali demokratia'),('civil-society-participation-index','vdem_civil','Kansalaisyhteiskunnan osallistuminen'),('political-corruption-index','vdem_corr','Poliittinen korruptio'),('individual-liberties-and-equality-before-the-law-index','vdem_rights','Yksilönvapaudet ja yhdenvertaisuus lain edessä')]:
 ow(slug,key,name,'Instituutiot','Asiantuntija-arvio / mallinnettu indeksi','Arvio, ei suora havainto; V-Dem historiallinen kattavuus vaihtelee.',unit='indeksi 0–1')
for slug,key,name in [('energy-intensity','owid_eint','Energiaintensiteetti'),('fossil-fuels-share-energy','owid_fossil','Fossiilisten osuus energiansaannista'),('hydro-share-energy','owid_hydro','Vesivoiman osuus energiansaannista'),('renewable-share-energy','owid_renew','Uusiutuvien osuus energiansaannista'),('renewable-electricity-per-capita','owid_renewel','Uusiutuva sähkö asukasta kohden')]:
 ow(slug,key,name,'Energia','Lähdetilasto / laskettu')
ow('homicide-rate-unodc','unodc_homicide','Henkirikosten määrä / 100 000','Turvallisuus','Lähdetilasto','Määritelmät ja tilastointi vaihtelevat.')
# WDI official series with exact unit labels, no duplicates with longer equivalents
wbmap={
'SL.AGR.EMPL.ZS':('emp_agr','Maatalouden osuus työllisistä','% työllisistä','Tuotanto'),
'SL.IND.EMPL.ZS':('emp_ind','Teollisuuden osuus työllisistä','% työllisistä','Tuotanto'),
'SL.SRV.EMPL.ZS':('emp_srv','Palveluiden osuus työllisistä','% työllisistä','Tuotanto'),
'NV.AGR.TOTL.ZS':('gva_agr','Maa-, metsä- ja kalatalouden arvonlisä','% BKT:sta','Tuotanto'),
'NV.IND.TOTL.ZS':('gva_ind','Teollisuus ja rakentaminen, arvonlisä','% BKT:sta','Tuotanto'),
'NV.IND.MANF.ZS':('gva_man','Valmistavan teollisuuden arvonlisä','% BKT:sta','Tuotanto'),
'NV.SRV.TOTL.ZS':('gva_srv','Palveluiden arvonlisä','% BKT:sta','Tuotanto'),
'SL.TLF.CACT.FE.ZS':('lf_female','Naisten työvoimaosuus, 15+','%','Työ'),
'SL.TLF.CACT.MA.ZS':('lf_male','Miesten työvoimaosuus, 15+','%','Työ'),
'SL.EMP.TOTL.SP.ZS':('emp_15','Työllisyysaste, 15+','%','Työ'),
'GB.XPD.RSDV.GD.ZS':('rd_gdp','T&K-menot','% BKT:sta','Osaaminen'),
'IP.PAT.RESD':('pat_res','Kotimaisten hakijoiden patenttihakemukset','hakemusta','Osaaminen'),
'IP.PAT.NRES':('pat_nonres','Ulkomaisten hakijoiden patenttihakemukset','hakemusta','Osaaminen'),
'SE.XPD.TOTL.GD.ZS':('edu_gdp','Julkiset koulutusmenot','% BKT:sta','Koulutus'),
'SE.PRM.ENRR':('school_prim','Perusasteen brutto-osallistumisaste','%','Koulutus'),
'SE.SEC.ENRR':('school_sec','Toisen asteen brutto-osallistumisaste','%','Koulutus'),
'SE.TER.ENRR':('school_tert','Korkea-asteen brutto-osallistumisaste','%','Koulutus'),
'SH.XPD.CHEX.GD.ZS':('health_gdp','Terveydenhuollon kokonaismenot','% BKT:sta','Hyvinvointi'),
'SH.XPD.GHED.GD.ZS':('health_pub','Julkiset terveydenhuoltomenot','% BKT:sta','Hyvinvointi'),
'SH.MED.BEDS.ZS':('beds','Sairaalapaikat','/ 1 000 asukasta','Hyvinvointi'),
'SH.MED.PHYS.ZS':('phys','Lääkärit','/ 1 000 asukasta','Hyvinvointi'),
'SI.POV.GINI':('gini','Gini-indeksi','0–100','Tulonjako'),
'SP.DYN.CBRT.IN':('birth_rate','Syntyvyys','/ 1 000 asukasta','Väestö'),
'SP.DYN.CDRT.IN':('death_rate','Kuolleisuus','/ 1 000 asukasta','Väestö'),
'SP.DYN.IMRT.IN':('infant','Imeväiskuolleisuus','/ 1 000 elävänä syntynyttä','Väestö'),
'SP.POP.0014.TO.ZS':('age014','0–14-vuotiaiden osuus','% väestöstä','Väestö'),
'SP.POP.1564.TO.ZS':('age1564','15–64-vuotiaiden osuus','% väestöstä','Väestö'),
'SP.URB.TOTL.IN.ZS':('urban_wdi','Kaupunkiväestön osuus (WDI)','%','Väestö'),
'IT.CEL.SETS.P2':('mobile','Matkapuhelinliittymät','/ 100 asukasta','Teknologia'),
'IT.NET.USER.ZS':('internet','Internetin käyttäjät','% väestöstä','Teknologia'),
'NE.GDI.FTOT.ZS':('fixed_inv','Kiinteän pääoman bruttomuodostus','% BKT:sta','Tuotanto'),
'BM.KLT.DINV.WD.GD.ZS':('fdi_out','Suorat ulkomaiset sijoitukset, nettoulosvirta','% BKT:sta','Tuotanto'),
'BX.KLT.DINV.WD.GD.ZS':('fdi_in','Suorat ulkomaiset sijoitukset, nettosisäänvirta','% BKT:sta','Tuotanto'),
'EG.ELC.HYRO.ZS':('el_hydro','Vesivoiman osuus sähköntuotannosta','%','Energia'),
'EG.ELC.NUCL.ZS':('el_nuclear','Ydinvoiman osuus sähköntuotannosta','%','Energia'),
'EG.ELC.RNEW.ZS':('el_renew','Uusiutuvien osuus sähköntuotannosta','%','Energia'),
'EG.FEC.RNEW.ZS':('final_renew','Uusiutuvien osuus energian loppukulutuksesta','%','Energia'),
'GC.TAX.YPKG.RV.ZS':('tax_income_rev','Tulo-, voitto- ja myyntivoittoverot','% julkisista tuloista','Verotus'),
'GC.TAX.GSRV.RV.ZS':('tax_goods_rev','Tavara- ja palveluverot','% julkisista tuloista','Verotus'),
'GC.REV.SOCL.ZS':('social_rev','Sosiaaliturvamaksut','% julkisista tuloista','Verotus'),
}
for code,(key,name,unit,theme) in wbmap.items():
 p=P/('wb_'+code+'.json')
 if not p.exists():print('MISS WDI',code);continue
 rows=json.load(open(p)); vals=collections.defaultdict(dict)
 for r in rows:vals[r['countryiso3code']][int(r['date'])]=r['value']
 kind='ILO-mallinnettu estimaatti' if code.startswith('SL.') else 'Lähdetilasto / koottu estimaatti'
 note=rows[0]['indicator']['value']+'. '+('Brutto-osallistumisaste voi ylittää 100 %.' if 'ENRR' in code else '')
 add('wdi_'+key,name,unit,theme,'World Bank – World Development Indicators',f'https://data.worldbank.org/indicator/{code}',kind,note,vals,'2026-12-15')
# Eurostat JSON-stat dimension decoding
edatasets={'tax':'gov_10a_taxag','cofog':'gov_10a_exp','oldage':'demo_pjanind','employment':'lfsi_emp_a','longunemp':'une_ltu_a','sector_emp':'nama_10_a10_e','sector_gva':'nama_10_a10','ltc':'hlth_sha11_hc'}
def euro_extract(ds,filters):
 d=json.load(open(P/('euro_'+ds+'.json')));dims=d['id'];indexes={k:d['dimension'][k]['category']['index'] for k in dims}; out=collections.defaultdict(dict)
 for c,iso in iso2.items():
  for y in indexes['time']:
   if not y.isdigit():continue
   q={**filters,'geo':c,'time':y}
   idx=0
   for k,n in zip(dims,d['size']):
    ix=q.get(k)
    if ix is None:
     assert len(indexes[k])==1,(ds,k)
     ix=next(iter(indexes[k]))
    idx=idx*n+indexes[k][ix]
   v=d['value'].get(str(idx))
   if isinstance(v,(float,int)):out[iso][int(y)]=v
 return d,out
def euro(ds,dim,code,key,name,unit,theme,note=''):
 d,v=euro_extract(ds,{dim:code} if dim else {})
 label=d['dimension'][dim]['category']['label'][code] if dim else d['label']
 add('estat_'+key,name,unit,theme,'Eurostat – '+edatasets[ds],f'https://ec.europa.eu/eurostat/databrowser/view/{edatasets[ds]}/default/table','Virallinen lähdetilasto (voi sisältää ennakkotietoja/arvioita)',label+'. '+note,v,d.get('updated',''))
for c,k,n in [('D211','vat','Arvonlisäverot'),('D51A_C1','pit','Henkilöiden ja kotitalouksien tuloverot, myös hallussapitovoitot'),('D51B_C2','cit','Yritysten tulosverot, myös hallussapitovoitot'),('D611C','ssc_employer','Työnantajien pakolliset sosiaaliturvamaksut'),('D613C','ssc_household','Kotitalouksien pakolliset sosiaaliturvamaksut'),('D91','capitaltax','Pääomaverot (ESA D91)'),('D29A','propertytax','Maan ja rakennusten tuotantoverot (ESA D29A)'),('D214A','excise','Valmiste- ja kulutusverot')]:
 euro('tax','na_item',c,k,n,'% BKT:sta','Verotus')
for i,n in enumerate(['Yleinen julkishallinto','Puolustus','Yleinen järjestys ja turvallisuus','Elinkeinotoiminta','Ympäristönsuojelu','Asuminen ja yhdyskuntapalvelut','Terveydenhuolto','Vapaa-aika, kulttuuri ja uskonto','Koulutus','Sosiaaliturva'],1):
 euro('cofog','cofog99',f'GF{i:02}',f'cofog{i:02}',f'Julkiset menot: {n}','% BKT:sta','Julkinen talous')
for c,n in [('GF1001','Sairaus ja toimintarajoitteet'),('GF1002','Vanhuus'),('GF1004','Perheet ja lapset'),('GF1005','Työttömyys'),('GF1006','Asuminen')]:
 euro('cofog','cofog99',c,'cofog'+c[2:],f'Sosiaaliturvamenot: {n}','% BKT:sta','Hyvinvointi')
for c,k,n,u in [('OLDDEP1','olddep','Vanhushuoltosuhde (65+ / 15–64)','%'),('DEPRATIO1','dep','Väestöllinen huoltosuhde','%'),('MEDAGEPOP','medianage','Väestön mediaani-ikä','vuotta'),('PC_Y75_MAX','age75','75 vuotta täyttäneet','% väestöstä'),('PC_Y80_MAX','age80','80 vuotta täyttäneet','% väestöstä'),('PC_Y85_MAX','age85','85 vuotta täyttäneet','% väestöstä')]:
 euro('oldage','indic_de',c,k,n,u,'Väestö')
euro('employment','indic_em','EMP_LFS','emp2064','Työllisyysaste (20–64-vuotiaat)','%','Työ')
euro('employment','indic_em','ACT','act2064','Työvoimaosuus (20–64-vuotiaat)','%','Työ')
euro('longunemp','indic_em','LTU','longunemp','Pitkäaikaistyöttömien osuus työttömistä','%','Työ')
euro('ltc',None,None,'ltc','Pitkäaikaishoivan terveysmenot (SHA HC.3)','% BKT:sta','Hyvinvointi','Ei kata kaikkia sosiaalisen hoivan menoja.')
# Sector shares narrow NACE branches (current prices gva denominator total GVA, not GDP)
for ds,suff,unit,theme in [('sector_emp','emp','% kotimaan työllisistä','Tuotanto'),('sector_gva','gva','% koko talouden arvonlisästä','Tuotanto')]:
 d,tot=euro_extract(ds,{'nace_r2':'TOTAL'})
 for code,key,name in [('C','man','Valmistava teollisuus'),('F','constr','Rakentaminen'),('J','ict','Informaatio ja viestintä'),('K','finance','Rahoitus ja vakuutus'),('M_N','prof','Ammatillinen, tieteellinen ja tekninen toiminta sekä hallinto- ja tukipalvelut'),('O-Q','pub','Julkishallinto, koulutus, terveys ja sosiaalipalvelut')]:
  _,v=euro_extract(ds,{'nace_r2':code}); r={c:{y:100*x/tot[c][y] for y,x in data.items() if tot.get(c,{}).get(y,0)>0} for c,data in v.items()}
  add('estat_'+suff+'_'+key,name+(' – työllisyysosuus' if suff=='emp' else ' – arvonlisäosuus'),unit,theme,'Eurostat – '+edatasets[ds],f'https://ec.europa.eu/eurostat/databrowser/view/{edatasets[ds]}/default/table','Johdettu virallisista lähdehavainnoista',f'NACE {code} / TOTAL × 100; O–Q sisältää myös yksityisen sektorin toimijoita.',r,d.get('updated',''))
# criminal statistics published comparative tables
x=html.parse(str(P/'comparison.html'))
for table,key,name in [('table_2','hcs_prison','Vankiluku vuoden lopussa'),('table_4','hcs_assault','Poliisin tietoon tulleet pahoinpitelyt')]:
 v=collections.defaultdict(dict)
 for r in x.xpath('//table[@id="'+table+'"]//tr'):
  a=[c.text_content().strip() for c in r.xpath('./td|./th')]
  if len(a)!=10 or not a[1].isdigit():continue
  for j,c in enumerate(['DNK','FIN','NOR','SWE'],6):
   try:v[c][int(a[1])]=float(a[j].replace(',',''))
   except ValueError:pass
 add(key,name,'/ 100 000 asukasta','Turvallisuus','Miikka Vuorela, Historical Criminal Statistics of the Nordic Countries v1.2','https://criminalstatistics.fi/comparison/','Historiallinen lähdetilasto','Määritelmät ja rikoslain muutokset huomioitava; lähteen julkaistut suhteelliset arvot.',v,'2025-09-30')
# output
for s in series:
 print(s['theme'],s['key'],sum(len(v) for v in s['values'].values()),' '.join(f"{min(v)}–{max(v)}" for v in s['values'].values()))
json.dump(series,open(P/'series.json','w'),ensure_ascii=False)
print('TOTAL',len(series),sum(len(v) for s in series for v in s['values'].values()))
