"""Έλεγχος «αναδημιουργίας» λιστών/πινάκων στο Android (/mobile) — ίδιος κανόνας με Windows (check_table_rebuild.py):
  python backend/scripts/check_mobile_rebuild.py http://127.0.0.1:<θύρα αντιγράφου>
Σε κάθε οθόνη/βήμα του check_mobile.py ξαναφορτώνει τα ΙΔΙΑ δεδομένα (αυτόματη ανανέωση + ξαναπάτημα του ίδιου βήματος) και μετρά πόσα στοιχεία
περιεχομένου (γραμμές/κάρτες/κελιά) αφαιρέθηκαν και ξαναδημιουργήθηκαν. Σωστό = 0 (επιτόπια ενημέρωση). Τυπώνει ΜΟΝΟ προβλήματα.
Μόνο ανάγνωση· ΔΟΚΙΜΕΣ ΜΟΝΟ σε αντίγραφο βάσης."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000').rstrip('/')
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
from _browser import launch
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check_mobile.py'), encoding='utf-8').read()
m = re.search(r'^steps=.*?(?=^total=0)', src, re.S | re.M)
ns = {}; exec(m.group(0), ns); steps = ns['steps']
OBS = """()=>{window.__rm={};window.__sm={};window.__mo&&window.__mo.disconnect();
window.__mo=new MutationObserver(ms=>{for(const m of ms){const t=m.target;if(!t.isConnected||!t.getClientRects().length)continue;
 if(t.closest&&t.closest('.hidden,.toast,#flToast,.obModal,#b4Nav,#clock,#p42Dd'))continue;
 for(const n of m.removedNodes){if(n.nodeType!==1||/^(SCRIPT|STYLE)$/.test(n.tagName))continue;
  const k=(t.id||(t.className+'').split(' ')[0]||t.tagName);window.__rm[k]=(window.__rm[k]||0)+1;if(!window.__sm[k])window.__sm[k]=n.tagName+'.'+(n.className+'').slice(0,30)+' '+(n.outerHTML||'').slice(0,80)}}});
window.__mo.observe(document.getElementById('app'),{childList:true,subtree:true})}"""
total = 0
with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page(viewport={'width': 412, 'height': 800}, is_mobile=True, has_touch=True)
    pg.on('pageerror', lambda e: print('pageerror', str(e)[:200]))
    pg.goto(BASE + '/mobile', wait_until='networkidle'); pg.click('#loginBtn'); pg.wait_for_selector('#app:not(.hidden)'); pg.wait_for_timeout(5000)
    for name, js in steps:
        if js: pg.evaluate(js); pg.wait_for_timeout(3000)
        for mode in ('auto', 'user'):
            if mode == 'user' and not js: continue
            pg.evaluate(OBS)
            pg.evaluate("()=>{try{liveRefreshA(null)}catch(e){}}" if mode == 'auto' else js and "()=>{"+js+"}")
            pg.wait_for_timeout(3000)
            rm = pg.evaluate("()=>{window.__mo.disconnect();return [window.__rm,window.__sm]}")
            for k, c in rm[0].items():
                total += 1; print(f'[{name} / {mode}] {k}: αναδημιουργήθηκαν {c} στοιχεία · π.χ. {rm[1][k]}')
    b.close()
print('ΠΡΟΒΛΗΜΑΤΑ ΑΝΑΔΗΜΙΟΥΡΓΙΑΣ ANDROID:', total)
