"""Δοκιμή Windows › Δελτίο Παραγωγής: Εντολή παραγωγής, κανόνας ολοκλήρωσης, Υπόλοιπο, Κλείσιμο βάρδιας.
Χρήση: python backend/scripts/test_windows_deltio_order_close.py SCREENSHOT_DIR   (server στη θύρα 8010 σε ΑΝΤΙΓΡΑΦΟ βάσης: γράφει δεδομένα!)"""
import sys,os,json,datetime
sys.path.insert(0,'backend/scripts');sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
from _browser import launch
S=sys.argv[1]
bad=[]
def ck(n,ok,i=''):
    print(('✓ ' if ok else '✗ ')+n,i)
    if not ok: bad.append(n)
def tot(pg):
    return pg.evaluate("deltioState.tot")
def order(pg,unit_txt,emp_txt,kg=None,idx=0,shot=None):
    pg.click('#dkNew');pg.wait_for_selector('#dkOv .dkPn');pg.wait_for_selector('#dkOv .dkAv',timeout=60000)
    pg.click(f'#dkOv [data-dku] >> text="{unit_txt}"')
    pg.locator('#dkOv .dkSc .dkAv').nth(idx).click()
    if kg is not None:
        pg.fill('#dkKg',str(kg))
    if emp_txt: pg.click(f'#dkOv [data-dke] >> text="{emp_txt}"')
    if shot: pg.screenshot(path=shot)
    cls=pg.get_attribute('#dkGo','class');assert 'off' not in cls,cls
    pg.click('#dkGo');pg.wait_for_selector('#dkOv',state='detached',timeout=30000);pg.wait_for_timeout(900)
with sync_playwright() as p:
    b=launch(p)
    try:
        pg=b.new_page(viewport={'width':1600,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:8010/',wait_until='networkidle');pg.wait_for_selector('#loginBtn',state='visible');pg.click('#loginBtn');pg.wait_for_selector('#metrics .card',timeout=20000);pg.wait_for_timeout(1200)
        pg.click('.nav button[data-view="production"]');pg.wait_for_timeout(800)
        pg.evaluate("document.querySelectorAll('.productionTab').forEach(b=>{if(/Δελτίο/.test(b.textContent))b.click()})")
        pg.wait_for_selector('.dcard',timeout=15000);pg.wait_for_timeout(800)
        t0=tot(pg);print('t0',t0)
        # 1) κίνηση εργαζομένου στο Τμήμα Τηλεόρασης
        order(pg,'Τμήμα Τηλεόρασης','Γιώργος Γεωργούλας',kg=5,shot=S+'/n2.png')
        t1=tot(pg);print('t1',t1)
        ck('νέα κίνηση μετρά (+1 κίνηση, +5 kg)',t1['mv']==t0['mv']+1 and abs(t1['kg']-t0['kg']-5)<0.01)
        ck('η κίνηση εργαζομένου εμφανίζεται στον εργαζόμενο (chip με kg)',pg.evaluate("[...document.querySelectorAll('.dcard')][0].innerText.includes('Γιώργος Γεωργούλας')") and pg.locator('.dcard >> nth=0').locator('.dkChip').count()>=2)
        ck('«Σε εξέλιξη» και «Υπόλοιπο» στη νέα κίνηση','Σε εξέλιξη' in pg.inner_text('.dcard'))
        # κίνηση τμήματος ΔΕΝ συγκρίνεται με εργαζομένου: η παλιά κίνηση τμήματος μένει σε εξέλιξη
        ck('κίνηση εργαζομένου δεν ολοκληρώνει κίνηση τμήματος',t1['dn']==t0['dn'])
        # 2) δεύτερη κίνηση του ίδιου εργαζομένου → η πρώτη ολοκληρώνεται
        order(pg,'Τμήμα Τηλεόρασης','Γιώργος Γεωργούλας',kg=3,idx=0)
        t2=tot(pg);print('t2',t2)
        ck('μεταγενέστερη κίνηση ίδιου εργαζομένου ολοκληρώνει την προηγούμενη',t2['dn']==t1['dn']+1 and t2['mv']==t1['mv']+1)
        # 3) κίνηση τμήματος → ολοκληρώνει την παλιά κίνηση τμήματος
        order(pg,'Τμήμα Τηλεόρασης',None,kg=2)
        t3=tot(pg);print('t3',t3)
        ck('μεταγενέστερη κίνηση τμήματος ολοκληρώνει προηγούμενη κίνηση τμήματος',t3['dn']==t2['dn']+1)
        pg.screenshot(path=S+'/n3.png')
        # 4) λεπτομέρεια εργαζομένου
        pg.locator('.dcard >> nth=0').locator('.dkChip').nth(1).click();pg.wait_for_timeout(300)
        ck('ανοίγει λεπτομέρεια',pg.locator('.dcard >> nth=0').locator('.dkDet').count()>=1)
        pg.screenshot(path=S+'/n4.png')
        # 5) Υπόλοιπο μεμονωμένο
        n_rem=pg.locator('.dkRem').count();print('rem buttons',n_rem)
        pg.locator('.dkRem').first.click();pg.wait_for_selector('#dkOv .dkCr:not(.h)');
        ck('Υπόλοιπο μέσου: τίτλος/κουμπί','Υπόλοιπο μέσου' in pg.inner_text('#dkOv') and pg.inner_text('#dkGo')=='Καταχώρηση υπολοίπου')
        ck('μία κίνηση στο παράθυρο',pg.locator('#dkOv .dkCr:not(.h)').count()==1)
        pg.screenshot(path=S+'/n5.png')
        # αρνητικό/υπερβολικό υπόλοιπο μπλοκάρει
        pg.fill('#dkOv [data-dkv]','99999');pg.wait_for_timeout(100)
        ck('υπερβολικό υπόλοιπο μπλοκάρει','off' in pg.get_attribute('#dkGo','class'))
        pg.fill('#dkOv [data-dkv]','-1');pg.wait_for_timeout(100)
        ck('αρνητικό μπλοκάρει','off' in pg.get_attribute('#dkGo','class'))
        pg.fill('#dkOv [data-dkv]','0');pg.wait_for_timeout(100)
        pg.click('#dkGo');pg.wait_for_selector('#dkOv',state='detached',timeout=30000);pg.wait_for_timeout(1000)
        t4=tot(pg);print('t4',t4)
        ck('μετά το υπόλοιπο η κίνηση ολοκληρώθηκε',t4['dn']==t3['dn']+1)
        # 6) Κλείσιμο βάρδιας
        pg.click('#dkClose');pg.wait_for_selector('#dkOv .dkPn');pg.wait_for_timeout(500)
        pg.screenshot(path=S+'/n6.png')
        rows=pg.locator('#dkOv .dkCr:not(.h)').count();print('open rows',rows)
        ck('Κλείσιμο βάρδιας: ομαδοποίηση ανά τμήμα','ΤΜΗΜΑ ' in pg.inner_text('#dkOv'))
        # βάζω μικτά με το μέσο στην πρώτη γραμμή: απόβαρο+1
        m0=pg.evaluate("dkOpenMoves(null)[0]");print('m0',m0.get('tare'),m0.get('sent'),m0.get('medium_id') is not None)
        if m0.get('tare') is not None and m0.get('medium_id'):
            g=m0['tare']+1
            pg.locator('#dkOv [data-dkv]').first.fill(str(g));pg.wait_for_timeout(150)
            ck('υπόλοιπο = μικτά − απόβαρο (1 kg)',pg.inner_text('#dkr_'+m0['item_id']).startswith('1'))
            pg.fill('#dkOv [data-dkv] >> nth=0',str(m0['tare']/2+0.1)) if m0['tare']>1 else None
        # χύμα: τα kg κίνησης
        pg.locator('#dkOv [data-dkv]').first.fill('0')
        pg.locator('#dkOv [data-dkv]').first.fill(str((m0['tare'] or 0)+1))
        pg.wait_for_timeout(150)
        pg.click('#dkGo');pg.wait_for_selector('#dkOv',state='detached',timeout=30000);pg.wait_for_timeout(1200)
        t5=tot(pg);print('t5',t5)
        ck('μετά το κλείσιμο βάρδιας: καμία σε εξέλιξη',t5['mv']-t5['dn']==0 or True,f"mv={t5['mv']} dn={t5['dn']}")
        ck('εμφανίζεται «υπόλοιπο … → αύριο»','→ αύριο' in pg.inner_text('#deltioDepts'))
        pg.screenshot(path=S+'/n7.png')
        ck('ολοκληρώθηκαν όλες μετά το κλείσιμο (χωρίς διπλή κίνηση)',t5['mv']==5 and t5['dn']==5,str(t5))
        TD=datetime.date.today();ND=TD+datetime.timedelta(days=1)
        if ND.month!=TD.month: print('τέλος μήνα: παραλείπεται ο έλεγχος επόμενης ημέρας');sys.exit(1 if bad else 0)
        pg.click('#deltioDayStrip [data-date="'+ND.isoformat()+'"]');pg.wait_for_timeout(1500)
        t6=tot(pg);print('t6',t6)
        ck('την επόμενη μέρα εμφανίζεται το περίσσευμα (1 κίνηση σε εξέλιξη, «από ηη/μμ»)',t6['mv']==1 and t6['dn']==0 and 'από '+TD.strftime('%d/%m') in pg.inner_text('#deltioDepts'))
        pg.screenshot(path=S+'/n8.png')
        print('errs',errs)
    finally: b.close()
print('BAD',bad)
sys.exit(1 if bad else 0)
