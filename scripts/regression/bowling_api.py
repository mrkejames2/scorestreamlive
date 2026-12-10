"""Local HTTP integration against disposable M15E accounts; no external dependencies."""
import json, subprocess, urllib.request, urllib.error, http.cookiejar, uuid, sys
BASE='http://localhost:8000'
DOCKER=['docker','compose','exec','-T']
PATH='/api/bowling/matches'
created=[]
def run(args, **kw):
    return subprocess.run(args,check=True,text=True,timeout=60,**kw)
def client():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),urllib.request.ProxyHandler({}))
def req(c,method,path,expected,data=None,origin=BASE):
    headers={'Origin':origin,'Content-Type':'application/json'}
    q=urllib.request.Request(BASE+path,data=None if data is None else json.dumps(data).encode(),headers=headers,method=method)
    try:
        with c.open(q,timeout=15) as r: code,body=r.status,r.read()
    except urllib.error.HTTPError as r: code,body=r.code,r.read()
    if code!=expected: raise RuntimeError(f'{method} {path}: expected {expected}, got {code}')
    return json.loads(body) if body else None
def check(condition,label):
    if not condition: raise RuntimeError(label)
    print('PASS',label,flush=True)
def main():
    fixture=run(DOCKER+['app','python','-m','app.cli.m15e_release_fixture','setup'],capture_output=True)
    f=next(json.loads(line) for line in reversed(fixture.stdout.splitlines()) if line.startswith('{') and 'director_a_email' in line)
    def login(role):
        c=client(); req(c,'POST','/api/auth/login',200,{'email':f[role+'_email'],'password':f['password']}); return c
    a,b,m,o=[login(role) for role in ('director_a','director_b','manager_a','operator_a')]
    anon=client(); req(anon,'GET',PATH,401); req(o,'GET',PATH,403)
    tag='B01 test '+str(uuid.uuid4()); data={'home':tag,'away':'Disposable away'}
    req(a,'POST',PATH,403,data,origin='https://invalid.example')
    r=req(a,'POST',PATH,201,data); mid=str(uuid.UUID(r['id'])); created.append(mid); p=PATH+'/'+mid
    r=req(a,'GET',p,200); check(r['version']==1 and len(r['games'])==4,'match creation and four games')
    check(any(x['id']==mid for x in req(m,'GET',PATH,200)),'same-club manager visibility')
    check(all(x['id']!=mid for x in req(b,'GET',PATH,200)),'cross-club collection isolation')
    req(b,'GET',p,404); req(o,'GET',p,403)
    def patch(game='baker1',side='home',slot=0,action='roll',expected=200,who=a,**extra):
        nonlocal r
        result=req(who,'PATCH',p,expected,dict(expected_version=r['version'],game=game,side=side,slot=slot,action=action,**extra))
        if expected==200:
            check(result['version']==r['version']+1,'version increment'); r=result
        return result
    patch(who=b,pins=10,expected=404); patch(who=o,pins=10,expected=403)
    patch(action='lineup',name='Test bowler'); patch(pins=10,who=m); patch(pins=3); patch(pins=4)
    check(r['scorecards']['baker1']['home'][0]['total']==24,'strike bonus and open frame')
    patch(action='correct',index=2,pins=7); patch(pins=5)
    check(r['scorecards']['baker1']['home'][0]['total']==35,'spare bonus after correction')
    patch(action='undo'); patch(pins=11,expected=422)
    req(a,'PATCH',p,409,dict(expected_version=r['version']-1,game='baker1',slot=0,action='roll',pins=0))
    for _ in range(12): patch(side='away',pins=10)
    check(r['scorecards']['baker1']['away'][0]['total']==300 and r['scorecards']['baker1']['away'][0]['complete'],'perfect Baker including tenth frame')
    patch(side='away',pins=0,expected=422)
    for slot in range(5):
        patch(game='peterson1',slot=slot,pins=9); patch(game='peterson1',slot=slot,pins=0)
        patch(game='peterson1',slot=slot,action='opponent',pins=100+slot)
    check(r['games']['peterson1']['opponent']==list(range(100,105)),'five opponent final scores')
    check(all(x['total']==9 for x in r['scorecards']['peterson1']['home']),'five independent Peterson scorecards')
    patch(game='peterson1',action='opponent',pins=301,expected=422)
    check(req(a,'GET',p,200)==r,'fresh HTTP read preserves committed state and rejected writes')
    # Manager create permission is also tested independently.
    q=req(m,'POST',PATH,201,{'home':tag,'away':'Manager test'}); created.append(str(uuid.UUID(q['id'])))
    print('PASS all bowling HTTP integration assertions')
if __name__=='__main__':
    ok=False
    try:
        main(); ok=True
    finally:
        # Delete only exact UUIDs returned by successful test creates, before fixture cleanup.
        for mid in created:
            run(DOCKER+['postgres','sh','-c','psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"','sh',f"DELETE FROM bowling_matches WHERE id = '{mid}'"])
        run(DOCKER+['app','python','-m','app.cli.m15e_release_fixture','cleanup'])
    sys.exit(0 if ok else 1)
