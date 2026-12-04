import concurrent.futures as ex, subprocess, urllib.parse, pathlib, json
P=[('DIMA-COSMOS',149.794040,2.008240),('DIMA-CEERS56193',214.888879,52.883553),('DIMA-GS14262',53.100356,-27.870796),('DIMA-PC8436',150.092521,2.202988),('DIMA-PU50243',34.275995,-5.221575),('DIMA-PU753',34.340047,-5.316749),('DIMA-PU49028',34.404784,-5.224862),('PEARLS-J172238',260.662083333,65.862),('DIMA-PC46427',150.100094,2.297128),('DIMA-COSJ095912',149.801604,2.130819)]
P[-3]=('PEARLS-J172238',260.662416666667,65.861988888889)
def get(task):
 name,ra,dec,output=task
 url='https://grizli-cutout.herokuapp.com/thumb?'+urllib.parse.urlencode(dict(ra=ra,dec=dec,size=4,filters='f115w-clear,f150w-clear,f277w-clear,f444w-clear',output=output))
 path=f'djacontrol/{name}-{output}.fits'
 r=subprocess.run(['curl','-4sSL','--max-time','45',url,'-o',path,'-w','%{http_code} %{size_download}'],capture_output=True,text=True)
 return dict(id=name,ra=ra,dec=dec,output=output,url=url,path=path,response=r.stdout,exit=r.returncode)
with ex.ThreadPoolExecutor(6) as e:
 out=list(e.map(get,[(*p,o) for p in P for o in ['fits','fits_weight']]))
 print(json.dumps(out,indent=2))
