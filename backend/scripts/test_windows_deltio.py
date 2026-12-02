"""Δοκιμή Windows › Παραγωγή › Δελτίο Παραγωγής (κάρτες σε μία σειρά, βελάκι/πάνελ, διακόπτης, λίστα συσκευών).
Χρήση: python backend/scripts/test_windows_deltio.py http://127.0.0.1:PORT [screenshot.png]   (server σε ΑΝΤΙΓΡΑΦΟ βάσης: γράφει τμήματα!)"""
import sys, os, re, datetime
sys.path.insert(0, os.path.dirname(__file__))
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
from _browser import launch
B = sys.argv[1]
bad = []
def ck(name, ok, info=''):
    print(('✓ ' if ok else '✗ ') + name, info)
    if not ok: bad.append(name)
DAY = datetime.date.today().isoformat()
with sync_playwright() as p:
    b = launch(p); errs = []
    pg = b.new_page(viewport={'width': 1300, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '/', wait_until='networkidle'); pg.wait_for_selector('#loginBtn', state='visible'); pg.click('#loginBtn'); pg.wait_for_selector('#metrics .card', timeout=20000); pg.wait_for_timeout(1200)
    pg.click('.nav button[data-view="production"]'); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelectorAll('.productionTab').forEach(b=>{if(/Δελτίο/.test(b.textContent))b.click()})")
    pg.wait_for_selector('.dcard', timeout=15000); pg.wait_for_timeout(800)
    units = pg.evaluate("prodState.units.filter(u=>u.active!==false)")
    nprod = len([u for u in units if u['profile'] not in ('SUPPORT', 'MANAGEMENT')]); nsup = len([u for u in units if u['profile'] == 'SUPPORT'])
    cards = pg.locator('.dcard')
    ck('μία κάρτα ανά τμήμα παραγωγής + ΜΙΑ ενιαία «Θέσεις υποστήριξης» (τελευταία)', cards.count() == nprod + (1 if nsup else 0) and (not nsup or 'Θέσεις υποστήριξης' in cards.last.inner_text()), f'{cards.count()} κάρτες, {nprod} παραγωγής')
    ck('τμήματα σε δύο στήλες (όπως στο σχέδιο)', pg.evaluate("(()=>{const c=[...document.querySelectorAll('#deltioDepts>.dcard')].slice(0,3).map(e=>Math.round(e.getBoundingClientRect().top));return c[0]===c[1]&&c[2]>c[0]})()"))
    ck('η κάρτα υποστήριξης ΔΕΝ έχει λίστα συσκευών', not nsup or 'ΣΥΣΚΕΥΕΣ' not in cards.last.inner_text())
    ck('οι κάρτες παραγωγής έχουν «Σύνολο παραγωγής», πίνακα και λίστα συσκευών', all(x in cards.first.inner_text() for x in ('ΣΥΝΟΛΟ ΠΑΡΑΓΩΓΗΣ','ΕΡΓΑΖΟΜΕΝΟΣ','Συγκεντρωτικά τμήματος','ΣΥΣΚΕΥΕΣ ΠΟΥ ΜΠΗΚΑΝ ΣΤΟ ΤΜΗΜΑ')))
    ck('ΔΕΝ υπάρχει κουμπί ρολόι', pg.query_selector('.deltioIntervalBtn') is None)
    ck('ώρες σε μορφή «8ω» / «7ω 30λ»', all(re.match(r'(\d+ω( \d\dλ)?|—)', x) for x in pg.locator('#deltioDepts .kr.emp .hr').all_inner_texts()))
    ck('τμήματα Διοίκησης χωρίς κάρτα', not any(pg.query_selector(f'.dcard[data-unit="{u["id"]}"]') for u in units if u['profile'] == 'MANAGEMENT'))
    ck('ο διακόπτης «Μόνο ενεργά» είναι μέσα στην «Προβολή»', pg.evaluate("!!document.querySelector('#productionDeltioPanel .pvPop #deltioOnly')"))
    n_all = cards.count()
    def arrow(u):
        pg.evaluate("(()=>{deltioState.ex={};deltioState.open=null;renderDeltio()})()"); pg.wait_for_timeout(200)
        pg.locator(f'.dcard[data-unit="{u}"] .kr.emp[data-emp="{e[0]}"]').click(); pg.wait_for_timeout(300)
        pg.locator(f'.dcard[data-unit="{u}"] .dcArrow[data-emp="{e[0]}"]').click(); pg.wait_for_timeout(300)
    # μεταφορά δοκιμή
    emps = pg.evaluate("prodState.employees.filter(e=>e.active!==false&&(e.org_unit_ids||[]).length===1).map(e=>[e.id,e.org_unit_ids[0]])")
    prodids = [u['id'] for u in units if u['profile'] not in ('SUPPORT', 'MANAGEMENT')]
    e = next(x for x in emps if x[1] in prodids)
    key = e[1]
    arrow(key)
    ck('γραμμή → λεπτομέρεια → «Αλλαγή τμήματος»', pg.locator('#deltioDepts .kr.emp.sel').count() >= 1 and pg.locator('#deltioDepts .dcPanel').count() == 1)
    ck('πάνελ «<όνομα> · διάλεξε τμήμα»', 'διάλεξε τμήμα' in pg.locator('.dcPanel .dpT').inner_text())
    ck('κάθε γραμμή έχει «Μεταφορά» και «Εργασία»', pg.locator('.dcPanel .dpR').count() > 0 and pg.locator('.dcPanel .dpR button').count() == 2 * pg.locator('.dcPanel .dpR').count())
    ck('ομάδα «ΘΕΣΕΙΣ ΥΠΟΣΤΗΡΙΞΗΣ» κάτω από τα τμήματα παραγωγής', (not nsup) or pg.locator('.dcPanel .dpG').count() == 1)
    ck('ΧΩΡΙΣ «Αφαίρεση» με 1 τμήμα', pg.locator('.dcPanel .rm').count() == 0)
    if len(sys.argv) > 2: pg.screenshot(path=sys.argv[2])
    to = pg.locator('.dcPanel button[data-k="add"]').first.get_attribute('data-to')
    pg.locator('.dcPanel button[data-k="add"]').first.click(); pg.wait_for_timeout(1800)
    ck('«Εργασία»: εμφανίζεται και στα 2 τμήματα, με «και <άλλο τμήμα>»', pg.locator(f'#deltioDepts .kr.emp[data-emp="{e[0]}"]').count() == 2 and 'και ' in pg.locator(f'.dcard[data-unit="{key}"] .kr.emp[data-emp="{e[0]}"]').inner_text())
    arrow(key)
    ck('με 2 τμήματα: υπάρχει κόκκινη «Αφαίρεση από αυτό το τμήμα»', pg.locator('.dcPanel .rm').count() == 1)
    pg.locator('.dcPanel .rm').click(); pg.wait_for_timeout(1800)
    ck('«Αφαίρεση»: μένει μόνο στο άλλο τμήμα', pg.locator(f'#deltioDepts .kr.emp[data-emp="{e[0]}"]').count() == 1 and pg.locator(f'.dcard[data-unit="{to}"] .kr.emp[data-emp="{e[0]}"]').count() == 1)
    arrow(to)
    pg.locator(f'.dcPanel button[data-k="move"][data-to="{key}"]').click(); pg.wait_for_timeout(1800)
    ck('«Μεταφορά»: γυρνά πίσω και φεύγει από το άλλο', pg.locator(f'#deltioDepts .kr.emp[data-emp="{e[0]}"]').count() == 1 and pg.locator(f'.dcard[data-unit="{key}"] .kr.emp[data-emp="{e[0]}"]').count() == 1)
    ck('σφάλματα σελίδας', not errs, str(errs[:2]))
    b.close()
print('ΑΠΟΤΥΧΙΕΣ:', bad)
sys.exit(1 if bad else 0)
