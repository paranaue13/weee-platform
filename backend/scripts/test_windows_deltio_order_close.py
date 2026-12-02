"""Δοκιμή Windows › Δελτίο Παραγωγής (διάταξη σχεδίου): εντολή, λεπτομέρεια, κλείσιμο, Προβολή, αναίρεση ×, σύρσιμο, αλλαγή τμήματος, περίοδος, μεγέθη.
Δεν εξαρτάται από την ημερομηνία (μετρά διαφορές). Χρήση: python backend/scripts/test_windows_deltio_order_close.py ΦΑΚΕΛΟΣ_ΕΙΚΟΝΩΝ   (server στη θύρα 8010 σε ΑΝΤΙΓΡΑΦΟ βάσης: γράφει δεδομένα!)"""
import sys,os,json
sys.path.insert(0,'backend/scripts');sys.stdout.reconfigure(encoding='utf-8')
os.environ['WEEE_SCROLLBARS']='1'
from playwright.sync_api import sync_playwright
from _browser import launch
S=sys.argv[1]
os.makedirs(S,exist_ok=True)
bad=[]
def ck(n,ok,info=''):
    print(('OK  ' if ok else 'FAIL ')+n,info)
    if not ok:bad.append(n)
with sync_playwright() as p:
    b=launch(p)
    try:
        errs=[];pg=b.new_page(viewport={'width':1600,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:8010/',wait_until='networkidle');pg.wait_for_selector('#loginBtn',state='visible');pg.click('#loginBtn');pg.wait_for_selector('#metrics .card',timeout=20000);pg.wait_for_timeout(1500)
        pg.evaluate("window.b12SetPalette&&b12SetPalette('aut')");pg.wait_for_timeout(500)
        pg.evaluate("show('production')");pg.wait_for_timeout(600)
        pg.evaluate("document.querySelector('.productionTab[data-prodtab=deltio]').click()");pg.wait_for_selector('#deltioDepts .dk2',timeout=20000);pg.wait_for_timeout(1500)
        pg.screenshot(path=S+'/d_empty.png')
        tot=lambda:pg.evaluate("deltioState.tot")
        t0=tot();print('t0',t0)
        def order(dept,emp,kg):
            pg.click('#dkNew');pg.wait_for_selector('#dkOv [data-dks]',timeout=30000)
            pg.evaluate("(d)=>[...document.querySelectorAll('#dkOv [data-dku]')].find(b=>b.textContent===d).click()",dept)
            pg.evaluate("()=>{const l=[...document.querySelectorAll('#dkOv .dkSc [data-dks]')];l[0].click()}")
            pg.fill('#dkKg',str(kg))
            if emp:pg.evaluate("(n)=>[...document.querySelectorAll('#dkOv [data-dke]')].find(b=>b.textContent===n).click()",emp)
            if not os.path.exists(S+'/d_new.png') or kg==2:pg.screenshot(path=S+'/d_new.png')
            pg.click('#dkGo');pg.wait_for_selector('#dkOv',state='detached',timeout=30000);pg.wait_for_timeout(1500)
        names=pg.evaluate("[...document.querySelectorAll('#deltioDepts>.dk2:first-of-type .kr.emp, #deltioDepts>.dk2 .kr.emp')].slice(0,2).map(r=>r.dataset.emp)")
        first=pg.evaluate("(()=>{const c=document.querySelector('#deltioDepts>.dk2');return [c.querySelector('h3').textContent,[...c.querySelectorAll('.kr.emp')].map(r=>(prodState.employees.find(e=>e.id===r.dataset.emp)||{}).full_name)]})()")
        print('first',first)
        order(first[0],first[1][0],2);order(first[0],None,1)
        t2=tot();ck('δύο νέες κινήσεις',t2['mv']==t0['mv']+2 and abs(t2["kg"]-t0["kg"]-3)<0.01,str(t2))
        pg.evaluate("document.querySelector('#deltioDepts>.dk2 .kr.all').click()");pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#deltioDepts>.dk2 .kr.emp').click()");pg.wait_for_timeout(600)
        card=pg.inner_text('#deltioDepts>.dk2')
        ck('κάρτα: δύο πλαίσια, πίνακας, συγκεντρωτικά, συσκευές',all(x in card for x in ('ΕΡΓΑΖΟΜΕΝΟΙ','ΣΥΝΟΛΟ ΠΑΡΑΓΩΓΗΣ','ΕΡΓΑΖΟΜΕΝΟΣ','ΥΛΙΚΟ','Συγκεντρωτικά τμήματος','ΣΥΣΚΕΥΕΣ ΠΟΥ ΜΠΗΚΑΝ','Όλο το τμήμα','Σε εξέλιξη','δόθηκαν')))
        pg.screenshot(path=S+'/d_data.png')
        geo=pg.evaluate("(()=>{const w=document.getElementById('deltioDepts'),r=w.getBoundingClientRect(),c=[...w.querySelectorAll(':scope>.dk2')].slice(0,2).map(e=>{const q=e.getBoundingClientRect();return [Math.round(q.left),Math.round(q.top),Math.round(q.width)]});const k=[...document.querySelectorAll('#deltioKpis .kc')].map(e=>[Math.round(e.getBoundingClientRect().height),Math.round(e.getBoundingClientRect().top),e.style.background]);return {l:Math.round(r.left),rg:Math.round(innerWidth-r.right),c,k,sx:w.scrollWidth-w.clientWidth,pool:w.querySelector('.dpPool').innerText.slice(0,120),bars:[...document.querySelectorAll('.b174Bar:not(.off)')].map(b=>[b.className.split(' ')[1],Math.round(b.getBoundingClientRect().left),Math.round(b.getBoundingClientRect().top),Math.round(b.getBoundingClientRect().bottom)])}})()")
        print(json.dumps(geo,ensure_ascii=False))
        ck('τμήματα σε 2 στήλες',len(geo['c'])==2 and geo['c'][0][1]==geo['c'][1][1])
        ck('χωρίς οριζόντια υπερχείλιση',geo['sx']<=0)
        ck('φούσκες ίδιου ύψους και γραμμής',len(set((k[0],k[1]) for k in geo['k']))==1)
        # Κλείσιμο βάρδιας
        pg.click('#dkClose');pg.wait_for_timeout(700);pg.screenshot(path=S+'/d_close.png');ck('κλείσιμο: 2 ανοιχτές κινήσεις',pg.locator('#dkOv [data-dkv]').count()>=2);pg.click('#dkBack');pg.wait_for_timeout(300)
        # Προβολή με τίτλο και Πίσω
        pg.click('#productionDeltioPanel .pvBtn');pg.wait_for_timeout(400);pg.screenshot(path=S+'/d_prov.png')
        pv=pg.inner_text('#productionDeltioPanel .pvPop');ck('Προβολή: Πίσω, τίτλος, Μόνο ενεργά',all(x in pv for x in ('Πίσω','Προβολή','Μόνο ενεργά')),pv.replace(chr(10),' | '))
        pg.click('#productionDeltioPanel .dkPvHd .dkBk');pg.wait_for_timeout(300);ck('Πίσω κλείνει την Προβολή',pg.evaluate("document.querySelector('#productionDeltioPanel .pvPop').classList.contains('hidden')"))
        # αναίρεση κίνησης με ×
        pg.evaluate("document.querySelector('#deltioDepts .dkX').click()");pg.wait_for_timeout(700);pg.screenshot(path=S+'/d_confirm.png')
        pg.evaluate("(()=>{const l=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&/^(ΟΚ|OK|Ναι|Επιβεβαίωση|Συνέχεια)/.test(b.textContent.trim()));l[l.length-1]&&l[l.length-1].click()})()");pg.wait_for_timeout(3500)
        t3=tot();ck('× αναιρεί την κίνηση',t3['mv']==t2['mv']-1,str(t3))
        # σύρσιμο από «Διαθέσιμους» σε τμήμα και πίσω
        nfree=pg.locator('#deltioDepts .dpPool .chip').count();print('free',nfree)
        if nfree:
            eid=pg.evaluate("document.querySelector('#deltioDepts .dpPool .chip').dataset.emp")
            pg.drag_and_drop('#deltioDepts .dpPool .chip >> nth=0','#deltioDepts>.dk2 .kr.hh >> nth=0');pg.wait_for_timeout(4000)
            ck('σύρσιμο σε τμήμα',pg.evaluate(f"!!document.querySelector('#deltioDepts>.dk2 .kr.emp[data-emp=\"{eid}\"]')"))
            pg.drag_and_drop(f'#deltioDepts>.dk2 .kr.emp[data-emp="{eid}"] >> nth=0','#deltioDepts .dpPool>b');pg.wait_for_timeout(4000)
            ck('σύρσιμο πίσω στους Διαθέσιμους',pg.evaluate(f"!!document.querySelector('#deltioDepts .dpPool .chip[data-emp=\"{eid}\"]')"))
        # αλλαγή τμήματος από τη λεπτομέρεια
        pg.evaluate("(()=>{deltioState.ex={};renderDeltio()})()");pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#deltioDepts>.dk2 .kr.emp').click()");pg.wait_for_timeout(300);pg.click('#deltioDepts .dcArrow >> nth=0');pg.wait_for_timeout(400);ck('πάνελ αλλαγής τμήματος',pg.locator('#deltioDepts .dcPanel').count()==1);pg.screenshot(path=S+'/d_panel.png')
        pg.evaluate("(()=>{deltioState.ex={};deltioState.open=null;renderDeltio()})()")
        # παράθυρο περιόδου
        pg.click('#production .perLens >> visible=true');pg.wait_for_timeout(400);tabs=pg.evaluate("[...document.querySelectorAll('.perWin [data-t]')].map(b=>b.textContent)");ck('περίοδος: Μήνας/Τρίμηνο/Έτος',tabs==['Μήνας','Τρίμηνο','Έτος'],str(tabs));pg.screenshot(path=S+'/d_period.png');pg.keyboard.press('Escape')
        top=pg.evaluate("[...document.querySelectorAll('#production .tfBar button')].filter(b=>b.offsetParent&&!b.closest('.tfL,.productionTabs')).map(b=>b.id||b.className.split(' ').pop())");print('πάνω μπάρα',top)
        for w,h,n in ((1100,700,'sm'),(1920,1080,'big')):
            pg.set_viewport_size({'width':w,'height':h});pg.wait_for_timeout(1500);pg.screenshot(path=S+f'/d_{n}.png')
            print(n,pg.evaluate("(()=>{const w=document.getElementById('deltioDepts');return [w.scrollWidth-w.clientWidth,w.scrollHeight-w.clientHeight,[...w.querySelectorAll(':scope>.dk2')].slice(0,2).map(e=>Math.round(e.getBoundingClientRect().width))]})()"))
            pg.click('#dkNew');pg.wait_for_timeout(2500);pg.screenshot(path=S+f'/d_{n}_new.png');pg.keyboard.press('Escape');pg.wait_for_timeout(300)
        ck('χωρίς σφάλματα σελίδας',not errs,str(errs[:5]));print('BAD',bad)
    finally:b.close()
sys.exit(1 if bad else 0)
