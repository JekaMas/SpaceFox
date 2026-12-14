import json, time
from tools.spacefox.cloud import Site, _sha, snapshot_files, journal, delivery_files
from tools.spacefox.publisher import GitState, Publisher
from concurrent.futures import ThreadPoolExecutor
from urllib import request
from itertools import product

root='https://JekaMas.github.io/SpaceFox'
paths=['feed.json','watch.json','feed.json.txt','descriptors/0b81a7f82c27c9e8f220fbf84a1ae385f38c040d6a7e020f85a2cb6692237deb.json']
headers={'Accept':'application/json','Accept-Encoding':'identity','Cache-Control':'no-cache','User-Agent':'SpaceFox/1'}
metadata=('Age','Date','ETag','Content-Length','Content-Range','Last-Modified','X-Cache','X-Served-By','Vary')
variants=[
    ('exact', '', {}),
    ('unique-query', '?spacefox-readback=' + str(time.time_ns()), {}),
    ('freshness-headers','', {'Cache-Control':'no-cache, no-store, max-age=0','Pragma':'no-cache'}),
    ('range','', {'Range':'bytes=0-'}),
    ('unconditional','', {'Cache-Control':''}),
    ('html-accept','', {'Accept':'*/*'}),
    ('escaped-file','', {}),
]
def observe(path, label, query, extra):
    served='/'+path
    if label=='escaped-file':
        served=served.replace('.json','%2Ejson',1)
    try:
        req=request.Request(root+served+query,headers={**headers,**extra})
        with request.build_opener(request.ProxyHandler({})).open(req,timeout=15) as res:
            raw=res.read()
            print(json.dumps({'variant':label,'path':path,'status':res.status,'len':len(raw),'sha':_sha(raw),'headers':{h:res.headers.get(h) for h in metadata}}),flush=True)
    except Exception as e:
        print(json.dumps({'variant':label,'path':path,'failure':repr(e)}),flush=True)
with ThreadPoolExecutor(4) as pool:
    jobs=[pool.submit(observe,path,*variant) for variant,path in product(variants,paths)]
    for job in jobs: job.result()
store=GitState('https://github.com/JekaMas/SpaceFox.git')
try:
    pub=Publisher(store, store.current_code())
    meta=journal(pub)
    print(json.dumps({'authority':pub.head,'generation':pub.ledger['active']['generation'],'complete_files':len(meta['files'])}),flush=True)
    try:
        value=Site(root).observe(pub, meta['files'])
    except ValueError as e:
        print(json.dumps({'exact_observation':str(e)}),flush=True)
    else:
        print(json.dumps({'exact_observation':vars(value)}),flush=True)
finally: store.close()
