"""Retrieve only public original source endpoints; no dataset committed to GitHub."""
import concurrent.futures, json, pathlib, subprocess, sys
m=json.loads(pathlib.Path(sys.argv[1]).read_text())
p=pathlib.Path(sys.argv[2]);p.mkdir(parents=True,exist_ok=True)
sources=set()
for s in m['series']:
    url=s['url']
    if 'ourworldindata.org/grapher/' in url:
        slug=url.rsplit('/',1)[1]
        sources.add((slug+'.csv',url+'.csv','raw'))
        sources.add((slug+'.json',url+'.metadata.json','raw'))
    elif 'data.worldbank.org/indicator/' in url:
        c=url.rsplit('/',1)[1]
        sources.add(('wb_'+c+'.json','https://api.worldbank.org/v2/country/FIN;SWE;DNK;NOR/indicator/'+c+'?format=json&per_page=1000&date=1960:2024','wb'))
    elif 'criminalstatistics.fi/comparison/' in url:
        sources.add(('comparison.html',url,'raw'))
base='https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
geo='&geo=FI&geo=SE&geo=DK&geo=NO'
queries={
'cofog':('gov_10a_exp','&unit=PC_GDP&sector=S13&na_item=TE'),
'tax':('gov_10a_taxag','&unit=PC_GDP&sector=S13'),
'employment':('lfsi_emp_a','&sex=T&age=Y20-64&unit=PC_POP'),
'longunemp':('une_ltu_a','&sex=T&age=Y15-74&unit=PC_UNE'),
'oldage':('demo_pjanind',''),
'sector_gva':('nama_10_a10','&unit=CP_MEUR&na_item=B1G'),
'sector_emp':('nama_10_a10_e','&unit=THS_PER&na_item=EMP_DC'),
'ltc':('hlth_sha11_hc','&unit=PC_GDP&icha11_hc=HC3'),
}
for n,(ds,q) in queries.items():sources.add(('euro_'+n+'.json',base+ds+'?lang=en'+geo+q,'raw'))
def get(s):
    name,url,kind=s
    response=subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','3','--retry-delay','2','--max-time','90',url],check=True,capture_output=True).stdout
    if kind=='wb':
        d=json.loads(response)
        response=json.dumps([r for r in d[1] if r['value'] is not None]).encode()
    if not response:raise ValueError('Empty source: '+name)
    (p/name).write_bytes(response)
    return name
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for n in pool.map(get,sorted(sources)): print('Fetched',n,flush=True)
