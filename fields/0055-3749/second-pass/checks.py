import json,concurrent.futures,urllib.request,urllib.parse,subprocess
from pathlib import Path
root=Path('external');root.mkdir(exist_ok=True)
ra,de=13.889837265014648,-37.82573699951172
p={'service':'Mast.Caom.Filtered.Position','params':{'columns':'*','position':f'{ra}, {de}, 0.020833333333','filters':[{'paramName':'dataproduct_type','values':['spectrum']}]},'format':'json','pagesize':100,'page':1}
ga=f"SELECT source_id,ra,dec,phot_g_mean_mag,parallax,pmra,pmdec FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra},{de},{5/3600}))"
si=f"SELECT TOP 20 b.oid,b.main_id,b.ra,b.dec,b.otype,b.rvz_redshift,b.rvz_bibcode FROM basic AS b WHERE 1=CONTAINS(POINT('ICRS',b.ra,b.dec),CIRCLE('ICRS',{ra},{de},{5/3600}))"
jobs={
'mast-spectrum.json':('https://mast.stsci.edu/api/v0/invoke',{'request':json.dumps(p)}),
'gaia.tsv':('https://gea.esac.esa.int/tap-server/tap/sync',{'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'tsv','QUERY':ga}),
'gaia-cds.tsv':('https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync',{'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'tsv','QUERY':ga.replace('gaiadr3.gaia_source','"I/355/gaiadr3"').replace('source_id,ra,dec,phot_g_mean_mag,parallax,pmra,pmdec','Source,RA_ICRS,DE_ICRS,Gmag,Plx,pmRA,pmDE').replace("POINT('ICRS',ra,dec)","POINT('ICRS',RA_ICRS,DE_ICRS)")}),
'simbad.tsv':('https://simbad.cds.unistra.fr/simbad/sim-tap/sync',{'REQUEST':'doQuery','LANG':'ADQL','FORMAT':'tsv','QUERY':si}),
'dawn.json':('https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urllib.parse.urlencode({'ra':ra,'dec':de,'sep':75,'output':'json'}),None),
'ned.xml':('https://ned.ipac.caltech.edu/cgi-bin/objsearch?'+urllib.parse.urlencode({'search_type':'Near Position Search','in_csys':'Equatorial','in_equinox':'J2000.0','lon':ra,'lat':de,'radius':5/60,'of':'xml_main'}),None)}
def fetch(x):
    name,(url,data)=x
    seq=['curl','-4sSL','--max-time','22','--connect-timeout','7','-w','%{http_code}','-o',str(root/name),url]
    if data:
      for k,v in data.items():seq+=['--data-urlencode',f'{k}={v}']
    t=subprocess.run(seq,capture_output=True,text=True); print(name,t.returncode,t.stdout,t.stderr.strip(),flush=True)
with concurrent.futures.ThreadPoolExecutor() as x: list(x.map(fetch,jobs.items()))
