"""Pulls search and visitor data for every site in sites.json into data/<site>/<date>.json.
Runs in GitHub Actions. Uses only Python and openssl. A failing source is recorded, never hidden."""
import base64,datetime as dt,json,os,subprocess,sys,tempfile,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent
G=os.environ.get('GOOGLE_API','https://www.googleapis.com'); GT=os.environ.get('GOOGLE_TOKEN','https://oauth2.googleapis.com/token')
CF=os.environ.get('CLOUDFLARE_API','https://api.cloudflare.com/client/v4/graphql')
def call(url,body=None,token=None,form=False,method=None):
    h={'User-Agent':'mig-site-reports'}
    if token: h['Authorization']='Bearer '+token
    data=None
    if body is not None:
        data=(urllib.parse.urlencode(body) if form else json.dumps(body)).encode(); h['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(url,data,h,method=method),timeout=60).read() or b'{}')
    except urllib.error.HTTPError as e:
        try: m=json.loads(e.read()); m=m.get('error_description') or (m.get('error') or {}).get('message') if isinstance(m.get('error'),dict) or 'error_description' in m else str(m)[:200]
        except Exception: m=''
        raise RuntimeError(f'{e.code} {m}'.strip()) from None
b64=lambda b:base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def google_token(scope='webmasters.readonly'):
    raw=os.environ.get('GOOGLE_SERVICE_ACCOUNT','')
    if not raw: raise RuntimeError('GOOGLE_SERVICE_ACCOUNT secret is missing')
    k=json.loads(raw); now=int(time.time())
    msg=b64(b'{"alg":"RS256","typ":"JWT"}')+'.'+b64(json.dumps(dict(iss=k['client_email'],scope='https://www.googleapis.com/auth/'+scope,aud='https://oauth2.googleapis.com/token',iat=now,exp=now+3000)).encode())
    with tempfile.NamedTemporaryFile('w') as f:
        os.chmod(f.name,0o600); f.write(k['private_key']); f.flush()
        sig=subprocess.run(['openssl','dgst','-sha256','-sign',f.name],input=msg.encode(),capture_output=True,check=True).stdout
    return call(GT,dict(grant_type='urn:ietf:params:oauth:grant-type:jwt-bearer',assertion=msg+'.'+b64(sig)),form=True)['access_token']
def search(site,tok,end):
    base=f'{G}/webmasters/v3/sites/{urllib.parse.quote("sc-domain:"+site["domain"],safe="")}'
    def q(days_from,days_to,dims,limit=1000,**x):
        r=call(base+'/searchAnalytics/query',dict(startDate=str(end-dt.timedelta(days_from)),endDate=str(end-dt.timedelta(days_to)),dimensions=dims,rowLimit=limit,**x),tok).get('rows',[])
        return [dict(zip(dims,i.get('keys',[])),clicks=i['clicks'],impressions=i['impressions'],position=round(i['position'],1)) for i in r]
    out={}
    for name,a,b in(('last_7',6,0),('prior_7',13,7),('last_28',27,0),('prior_28',55,28)):
        t=q(a,b,[]); out[name]=dict(total=t[0] if t else dict(clicks=0,impressions=0,position=None),queries=q(a,b,['query']),pages=q(a,b,['page']))
    out['daily']=q(55,0,['date']); out['query_pages']=q(27,0,['query','page'])
    seen={x['query']:x for x in out['last_28']['queries']}; was={x['query']:x for x in out['prior_28']['queries']}
    out['keywords']=[dict(keyword=w,position=seen.get(w,{}).get('position'),previous=was.get(w,{}).get('position'),impressions=seen.get(w,{}).get('impressions',0),clicks=seen.get(w,{}).get('clicks',0)) for w in site['keywords']]
    out['sitemaps']=[{k:s.get(k) for k in('path','lastDownloaded','isPending','errors','warnings','contents')} for s in call(base+'/sitemaps',token=tok).get('sitemap',[])]
    return out
def visits(site,end):
    tok,acc=os.environ.get('CLOUDFLARE_API_TOKEN',''),os.environ.get('CLOUDFLARE_ACCOUNT_ID','')
    if not(tok and acc): raise RuntimeError('CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID is missing')
    hosts=[site['domain'],'www.'+site['domain']]
    def part(n,dim,a,b,limit): return f'{n}: rumPageloadEventsAdaptiveGroups(limit:{limit},orderBy:[count_DESC],filter:{{date_geq:"{end-dt.timedelta(a)}",date_leq:"{end-dt.timedelta(b)}",bot:0,requestHost_in:{json.dumps(hosts)}}}){{count sum{{visits}} {f"dimensions{{v:{dim}}}" if dim else ""}}}'
    out={}
    for name,a,b in(('last_7',6,0),('prior_7',13,7),('last_28',27,0),('prior_28',55,28)):
        r=call(CF,dict(query='query($a:string!){viewer{accounts(filter:{accountTag:$a}){'+' '.join([part('total','',a,b,1),part('pages','requestPath',a,b,50),part('sources','refererHost',a,b,30),part('devices','deviceType',a,b,5)])+'}}}',variables=dict(a=acc)),tok)
        if r.get('errors'): raise RuntimeError(r['errors'][0]['message'][:300])
        d=r['data']['viewer']['accounts'][0]; g=lambda l:[dict(name=x['dimensions']['v'] or '(direct)',views=x['count'],visits=x['sum']['visits']) for x in l]
        t=d['total']; out[name]=dict(views=t[0]['count'] if t else 0,visits=t[0]['sum']['visits'] if t else 0,pages=g(d['pages']),sources=g(d['sources']),devices=g(d['devices']))
    return out
def health(site):
    out={}
    for p in('/','/sitemap.xml','/robots.txt','/get-a-quote/'):
        t=time.time()
        try:
            r=urllib.request.urlopen(urllib.request.Request(os.environ.get('SITE_BASE','https://'+site['domain'])+p,headers={'User-Agent':'mig-site-reports'}),timeout=30); x=r.read().decode('utf8','replace')
            out[p]=dict(status=r.status,seconds=round(time.time()-t,2),landed_on=r.url,hidden_from_google='noindex' in (r.headers.get('X-Robots-Tag') or '') or 'name="robots" content="noindex"' in x)
        except Exception as e: out[p]=dict(error=str(e)[:200])
    return out
if __name__=='__main__':
    today=dt.date.today(); bad=[]
    try: tok=google_token()
    except Exception as e: tok=None; terr=str(e)
    for s in json.loads((R/'sites.json').read_text()):
        rec=dict(site=s['id'],name=s['name'],domain=s['domain'],collected=str(today),errors={})
        # Google's data runs about three days behind, so its windows end three days ago
        for name,fn in(('search',lambda:search(s,tok,today-dt.timedelta(3))),('visits',lambda:visits(s,today-dt.timedelta(1))),('health',lambda:health(s))):
            try:
                if name=='search' and not tok: raise RuntimeError(terr)
                rec[name]=fn()
            except Exception as e: rec['errors'][name]=str(e)[:300]; bad.append(f'{s["id"]} {name}: {str(e)[:300]}')
        d=R/'data'/s['id']; d.mkdir(parents=True,exist_ok=True); t=json.dumps(rec,indent=1); (d/f'{today}.json').write_text(t); (d/'latest.json').write_text(t)
        print(s['id'],'ok:',[k for k in('search','visits','health') if k in rec])
    if bad: print('PROBLEMS\n'+'\n'.join(bad)); sys.exit(2)
