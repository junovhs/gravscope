from lxml import html
from astropy.coordinates import SkyCoord
from astropy.io import fits
from pathlib import Path
from zipfile import ZipFile
import csv,io,numpy as np,json
C=fits.getdata('1227+2157/beacon_1227p2157_master.fits',1)
dima=[]
Y=html.parse('Dima.html')
for tr in Y.xpath('//table[@id="S4.T2.2"]//tr[td]'):
 p=[' '.join(q.text_content().split()) for q in tr.xpath('./td')]
 if len(p)==8 and p[1]!='RA':dima.append((p[0],float(p[1]),float(p[2]),p[6]))
cc=[]
for r in csv.DictReader(open('COWLS-catalogue.csv')):
 try:cc.append((r['code'],float(r['ra']),float(r['dec']),r['score']))
 except (ValueError,TypeError): pass
lc=[]
for r in csv.DictReader(open('LensCat.csv')):
 try:lc.append((r['name'],float(r['RA [deg]']),float(r['DEC [deg]']),r['grading']))
 except (ValueError,TypeError):pass
with ZipFile('eclipse.zip') as z:
 E=list(csv.DictReader(io.StringIO(z.read('ECLIPSE_object_catalogue/ECLIPSE_object_catalogue.csv').decode('utf-8-sig'))))
print(list(E[0])[:10])
E=[(r["Unique_Identifier"],float(r["RA_obj"]),float(r["DEC_obj"]),r["Expert_Grade"]) for r in E]
out=[]
for n,rows in [('Dima2026',dima),('COWLS',cc),('LensCat',lc),('ECLIPSE-DR1',E)]:
 P=SkyCoord([x[1] for x in rows],[x[2] for x in rows],unit='deg')
 for i in (7343,7808,7986,9760,11414,9759,1079,1158,1375,2795,2868,1130,11487):
  r=C[C['id']==i][0]; d=SkyCoord(float(r['ra']),float(r['dec']),unit='deg').separation(P).arcsec
  j=int(np.argmin(d)); out.append([i,n,len(rows),int(np.sum(d<5)),rows[j][0],d[j],rows[j][3]])
with open('crossmatch.tsv','w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow('beacon_id catalog N matches_within_5arcsec nearest nearest_arcsec grade'.split());w.writerows(out)
