"""Έλεγχος λιστών/μενού μέσα σε παράθυρα (τρέξε μετά από ΚΑΘΕ αλλαγή σε dropdown/μενού· τυπώνει ΜΟΝΟ προβλήματα):
  python backend/scripts/check_menu_scroll.py [http://127.0.0.1:8000]
Σε μικρό παράθυρο ανοίγει τη λίστα «Μέσο» (Φόρμα Ταξινόμησης) και το «Προβολή ▾» και ελέγχει: (1) η λίστα φαίνεται ολόκληρη ή έχει δική της scroll,
(2) ΜΕΤΑ το scroll με τροχό μέσα στη λίστα, η θέση της ΜΕΝΕΙ (δεν γυρίζει στην κορυφή), (3) η λίστα δεν βγαίνει έξω από το παράθυρο.
ΚΑΝΟΝΑΣ: κάθε script που ξαναϋπολογίζει θέση/μέγεθος λίστας σε scroll/resize πρέπει να αγνοεί scroll της ίδιας της λίστας και να κρατά scrollTop.
Μόνο ανάγνωση· ΔΟΚΙΜΕΣ ΜΟΝΟ σε αντίγραφο βάσης (ή αν δεν υπάρχει εντολή, παραλείπεται)."""
import sys
from playwright.sync_api import sync_playwright
from _browser import launch
sys.stdout.reconfigure(encoding='utf-8')
B = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
bad = []
def chk(pg, menu_sel, name):
    pg.wait_for_timeout(400)
    info = pg.evaluate("""s=>{const m=document.querySelector(s);if(!m||m.hidden||m.classList.contains('hidden'))return null;const r=m.getBoundingClientRect();return {top:r.top,bottom:r.bottom,h:m.scrollHeight,c:m.clientHeight,vh:innerHeight}}""", menu_sel)
    if not info: bad.append(name + ': η λίστα δεν άνοιξε'); return
    if info['bottom'] > info['vh'] + 1 or info['top'] < -1: bad.append(name + ': η λίστα βγαίνει έξω από το παράθυρο')
    if info['h'] > info['c'] + 2:
        box = pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}", menu_sel)
        pg.mouse.move(*box); pg.mouse.wheel(0, 120); pg.wait_for_timeout(700)
        st = pg.evaluate("s=>document.querySelector(s).scrollTop", menu_sel)
        if st < 1: bad.append(name + ': scroll μέσα στη λίστα δεν μένει (γυρνά στην κορυφή)')
with sync_playwright() as p:
    b = launch(p)
    try:
        pg = b.new_page(viewport={'width': 1400, 'height': 560})
        pg.goto(B + '/', wait_until='networkidle'); pg.wait_for_selector('#loginBtn', state='visible', timeout=20000); pg.click('#loginBtn'); pg.wait_for_selector('#app:not(.hidden)', timeout=20000)
        pg.wait_for_timeout(1500)
        lid = pg.evaluate("(async()=>{try{await loadSortingReview();const r=(sortingReviewRows||[]).find(x=>String(x.status||'').toUpperCase()!=='CLOSED')||(sortingReviewRows||[])[0];return r&&(r.load_id||r.id)}catch(e){return null}})()")
        if lid:
            pg.evaluate(f"openSortingDetail('{lid}')"); pg.wait_for_timeout(3500)
            if pg.query_selector('#sortingDetail .pvBtn'):
                pg.click('#sortingDetail .pvBtn'); chk(pg, '#sortingDetail .pvPop:not(.hidden)', 'Προβολή'); pg.keyboard.press('Escape')
            pg.evaluate("document.querySelectorAll('#sortingDetail .sfSw input').forEach(i=>{if(i.checked)i.click()})"); pg.wait_for_timeout(800)
            if pg.query_selector('#sortingDetail tr.sfCat') and not pg.evaluate("document.querySelector('#sortingDetail').classList.contains('hidden')"):
                pg.click('#sortingDetail tr.sfCat >> nth=0'); pg.wait_for_timeout(600)
                if pg.query_selector('#sortingDetail .b242SelB'):
                    pg.click('#sortingDetail .b242SelB'); chk(pg, '#sortingDetail .b242Menu:not([hidden])', 'Μέσο')
    finally:
        b.close()
for x in bad: print(x)
print('ΠΡΟΒΛΗΜΑΤΑ ΛΙΣΤΩΝ:', len(bad))
