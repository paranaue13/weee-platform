"""Δοκιμή: η Ζωντανή ροή (Παραλαβές/Φορτώσεις) κρύβεται όταν ο συγχρονισμός είναι σωστός και δεν υπάρχουν εντολές· το refresh πάνω κάνει force sync. Server 8010 σε ΑΝΤΙΓΡΑΦΟ."""
import sys,json,datetime
sys.path.insert(0,'backend/scripts');sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
from _browser import launch
bad=[]
def ck(n,ok,i=''):
    print(('✓ ' if ok else '✗ ')+n,i)
    if not ok: bad.append(n)
MODE={'m':'ok_empty'}
posts=[]
def handler(route):
    req=route.request
    if req.method=='POST': posts.append(req.url);route.fulfill(status=200,content_type='application/json',body='{"ok":true}');return
    now=datetime.datetime.utcnow().isoformat()
    m=MODE['m']
    st={'ok':m!='err','last_success_at':now,'sync_minutes':5,'message':'Σφάλμα'}
    orders=[] if m!='orders' else [{'order_no':'1','sender':'ΤΕΣΤ','pickup_point':'x','city':'y','carrier':'z','collection_medium':'w'}]
    route.fulfill(status=200,content_type='application/json',body=json.dumps({'status':st,'server_now':now,'orders':orders}))
with sync_playwright() as p:
    b=launch(p)
    try:
        pg=b.new_page(viewport={'width':1600,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.route('**/integrations/electrocycle/**',handler)
        pg.goto('http://127.0.0.1:8010/',wait_until='networkidle');pg.wait_for_selector('#loginBtn',state='visible');pg.click('#loginBtn');pg.wait_for_selector('#metrics .card',timeout=20000);pg.wait_for_timeout(1500)
        pg.click('.nav button[data-view="receipts"]');pg.wait_for_timeout(2500)
        vis=lambda i:pg.evaluate(f"(()=>{{let c=document.getElementById('{i}');return !!c&&c.offsetParent!==null}})()")
        ck('Παραλαβές: συγχρονισμός ΟΚ + καμία εντολή → κρυμμένη',not vis('electrocycleCard'))
        MODE['m']='orders';pg.evaluate("clearApiCache();loadElectrocycle()");pg.wait_for_timeout(800)
        ck('με εντολές → φαίνεται',vis('electrocycleCard'))
        MODE['m']='err';pg.evaluate("clearApiCache();loadElectrocycle()");pg.wait_for_timeout(800)
        ck('σφάλμα συγχρονισμού → φαίνεται',vis('electrocycleCard'))
        MODE['m']='ok_empty';pg.evaluate("clearApiCache();loadElectrocycle()");pg.wait_for_timeout(800)
        ck('ξανά ΟΚ+κενό → κρυμμένη',not vis('electrocycleCard'))
        pg.click('.nav button[data-view="loading"]');pg.wait_for_timeout(1500)
        ck('Φορτώσεις: ΟΚ+κενό → κρυμμένη',not vis('loadingEcCard'))
        MODE['m']='err';pg.evaluate("clearApiCache();loadElectrocycle()");pg.wait_for_timeout(800)
        ck('Φορτώσεις: σφάλμα → φαίνεται',vis('loadingEcCard'))
        # refresh από άλλη καρτέλα
        pg.click('.nav button[data-view="dashboard"]');pg.wait_for_timeout(800);MODE['m']='ok_empty';posts.clear()
        pg.click('#refresh');pg.wait_for_timeout(1500)
        ck('refresh από Αρχική κάνει POST συγχρονισμό',any('/electrocycle/sync' in u for u in posts),str(posts))
        print('errs',errs)
    finally:b.close()
sys.exit(1 if bad else 0)
