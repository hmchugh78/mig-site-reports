"""Gives the service account access to each site's Search Console data by proving domain ownership through DNS.
Works around the Search Console 'email not found' bug. Safe to run every time: sites that already have access are skipped."""
import json,urllib.parse
from collect import G,R,call,google_token
f=R/'verification.json'; out=json.loads(f.read_text()) if f.exists() else {}
try:
    have={s['siteUrl'] for s in call(G+'/webmasters/v3/sites',token=google_token()).get('siteEntry',[]) if s.get('permissionLevel')!='siteUnverifiedUser'}
    for s in json.loads((R/'sites.json').read_text()):
        d,prop=s['domain'],'sc-domain:'+s['domain']
        if prop in have: out[d]=dict(status='connected'); print(d,'connected'); continue
        try:
            t=google_token('siteverification'); site=dict(identifier=d,type='INET_DOMAIN')
            txt=call(G+'/siteVerification/v1/token',dict(verificationMethod='DNS_TXT',site=site),t)['token']
            out[d]=dict(status='waiting for DNS record',type='TXT',name='@',value=txt)
            call(G+'/siteVerification/v1/webResource?verificationMethod=DNS_TXT',dict(site=site),t)
            call(G+'/webmasters/v3/sites/'+urllib.parse.quote(prop,safe=''),token=google_token('webmasters'),method='PUT')
            out[d]=dict(status='connected',value=txt); print(d,'connected')
        except Exception as e: out.setdefault(d,{})['detail']=str(e)[:300]; print(d,out[d].get('status','error'),'|',str(e)[:300])
except Exception as e: out['error']=str(e)[:300]; print('Google access failed:',str(e)[:300])
else: out.pop('error',None)
f.write_text(json.dumps(out,indent=1))
