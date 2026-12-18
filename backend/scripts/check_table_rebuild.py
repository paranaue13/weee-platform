"""Έλεγχος «αναδημιουργίας» πινάκων (flicker): τρέξε μετά από ΚΑΘΕ αλλαγή που αγγίζει πίνακα/φόρτωση δεδομένων:
  python backend/scripts/check_table_rebuild.py [http://127.0.0.1:8000]
Σε κάθε οθόνη/καρτέλα ξαναφορτώνει τα ΙΔΙΑ δεδομένα με δύο τρόπους (αυτόματη ανανέωση + φόρτωση όπως μετά από αλλαγή κατάστασης) και μετρά
πόσα στοιχεία πίνακα (TABLE/TBODY/THEAD/TFOOT/TR/TD/TH) ΑΦΑΙΡΕΘΗΚΑΝ και ξαναδημιουργήθηκαν. Σωστό = 0 (επιτόπια ενημέρωση). Τυπώνει ΜΟΝΟ προβλήματα.
ΚΑΝΟΝΑΣ: ο πίνακας δεν αναδημιουργείται ποτέ — ούτε με νέα δεδομένα, ούτε με αλλαγή κατάστασης, ούτε σε διαγραφή· ενημερώνονται μόνο όσα άλλαξαν.
Μόνο ανάγνωση· ΔΟΚΙΜΕΣ ΜΟΝΟ σε αντίγραφο βάσης."""
import sys
from playwright.sync_api import sync_playwright
from _browser import launch
sys.stdout.reconfigure(encoding='utf-8')
B = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
OBS = """()=>{window.__rm={};window.__sm={};window.__mo&&window.__mo.disconnect();
const T=/^(TABLE|TBODY|THEAD|TFOOT|TR|TD|TH)$/;
window.__mo=new MutationObserver(ms=>{for(const m of ms)for(const n of m.removedNodes){if(n.nodeType!==1)continue;
 const t=m.target;if(t.isConnected&&t.getClientRects().length&&!(t.closest&&t.closest('tr.tFill'))&&!(n.classList&&n.classList.contains('tFill'))&&!(n.tagName==='TD'&&t.classList&&t.classList.contains('tFill'))&&!(t.closest&&t.closest('.pvPop,.comboMenu,.toast')))
 {let c=0;if(T.test(n.tagName))c=1+(n.querySelectorAll?n.querySelectorAll('tr').length:0);else if(n.querySelectorAll)c=n.querySelectorAll('tr').length;
  if(c){const k=(t.closest&&t.closest('table')&&(t.closest('table').id||t.closest('table').className))||(t.id||t.className||t.tagName);window.__rm[k]=(window.__rm[k]||0)+c;window.__sm=window.__sm||{};if(!window.__sm[k])window.__sm[k]=(t.tagName+'#'+t.id+' rm '+n.tagName+' '+(n.outerHTML||'').slice(0,90))}}}});
window.__mo.observe(document.body,{childList:true,subtree:true})}"""
RES = "()=>{window.__mo.disconnect();return window.__rm}"
LOADERS = {'dashboard':'loadDashboard','receipts':'loadReceiptsV2','sortingReview':'loadSortingReview','weee':'loadWeee','ready':'loadReady','loading':'loadLoading','inventory':'loadInventoryCount','galaxy':'loadGalaxy','reports':'loadReports','visitorLog':'loadVisitorLog','master':'loadMaster','production':'loadProduction'}
total = 0
with sync_playwright() as p:
    b = launch(p)
    try:
        pg = b.new_page(viewport={'width': 1600, 'height': 900})
        pg.goto(B + '/', wait_until='networkidle'); pg.wait_for_selector('#loginBtn', state='visible', timeout=20000); pg.click('#loginBtn'); pg.wait_for_selector('#app:not(.hidden)', timeout=20000)
        for v in pg.evaluate("[...document.querySelectorAll('.nav button')].map(b=>b.dataset.view)"):
            pg.evaluate(f"show('{v}')"); pg.wait_for_timeout(2000)
            sel = f"#{v} .tab,#{v} .mtab,#{v} .productionTab,#{v} .weeeTabBtn,#{v} .readyGroupTab,#{v} .receiptMode,#{v} .profileTabBtn"
            n = max(pg.evaluate(f"[...document.querySelectorAll('{sel}')].filter(b=>b.offsetParent).length"), 1)
            for i in range(n):
                if n > 1 or pg.evaluate(f"document.querySelectorAll('{sel}').length"):
                    pg.evaluate(f"(()=>{{let l=[...document.querySelectorAll('{sel}')].filter(b=>b.offsetParent);if(l[{i}])l[{i}].click()}})()"); pg.wait_for_timeout(3500)
                for mode in ('auto', 'user'):
                    pg.evaluate(OBS)
                    if mode == 'auto': pg.evaluate("()=>{try{liveRefreshAll(null)}catch(e){}}")
                    else:
                        fn = LOADERS.get(v)
                        pg.evaluate("async f=>{try{clearApiCache();if(f&&window[f])await window[f]()}catch(e){}}", fn)
                    pg.wait_for_timeout(3000)
                    for k, c in pg.evaluate(RES).items():
                        total += 1; print(f'[{v} / καρτέλα {i} / {mode}] {k}: αναδημιουργήθηκαν {c} στοιχεία πίνακα', pg.evaluate('k=>(window.__sm||{})[k]', k))
        # παράθυρο Ταξινόμησης: ξανάνοιγμα της ίδιας εντολής + ζωντανή ενημέρωση (ίδια δεδομένα) δεν αναδημιουργεί τους πίνακες
        lid = pg.evaluate("(async()=>{try{await loadSortingReview();const r=(sortingReviewRows||[]).find(x=>String(x.status||'').toUpperCase()!=='CLOSED')||(sortingReviewRows||[])[0];return r&&(r.load_id||r.id)}catch(e){return null}})()")
        if lid:
            pg.evaluate(f"openSortingDetail('{lid}')"); pg.wait_for_timeout(3500)
            for mode, js in (('reopen', f"async()=>{{await openSortingDetail('{lid}')}}"), ('live', "async()=>{try{await window.sfLiveTick()}catch(e){}}")):
                pg.evaluate(OBS); pg.evaluate(js); pg.wait_for_timeout(3000)
                for k, c in pg.evaluate(RES).items():
                    total += 1; print(f'[παράθυρο Ταξινόμησης / {mode}] {k}: αναδημιουργήθηκαν {c} στοιχεία πίνακα')
    finally:
        b.close()
print('ΠΡΟΒΛΗΜΑΤΑ ΑΝΑΔΗΜΙΟΥΡΓΙΑΣ:', total)
