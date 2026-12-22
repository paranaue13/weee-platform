"""Κατηγοριοποίηση ΑΗΗΕ από 1/1/2027 (29 υποκατηγορίες αντί 65) -- συνυπάρχει με την παλιά.

Οι εγγραφές (ταξινόμηση, απόθεμα, παραγωγή) ΔΕΝ αλλάζουν ποτέ: κρατούν τον κωδικό με τον οποίο καταχωρήθηκαν.
Όταν ένα αίτημα αφορά ημερομηνία από την έναρξη και μετά, οι κατηγορίες «διαβάζονται» αλλιώς (μόνο στη μνήμη):
  * οι 29 που μένουν παίρνουν τη νέα περιγραφή / μέσο βάρος / δική μας περιγραφή (desc_2027 / avg_2027 / her_2027),
  * οι 36 που καταργούνται φαίνονται ως υποκατηγορίες του νέου κωδικού (succ_code) και δεν προσφέρονται σε νέες καταχωρήσεις,
  * οι δικές μας υποκατηγορίες καταργημένου γονέα ανήκουν στον νέο κωδικό.
Πριν από την ημερομηνία έναρξης (ρύθμιση weee.scheme2.start, αρχικά 2027-01-01) δεν αλλάζει τίποτα.
"""
import re, calendar, logging
from datetime import date
from decimal import Decimal
from sqlalchemy import event, text, inspect, select
from sqlalchemy.orm import attributes
from .models import WEEECategory, AppSetting

# (νέος κωδικός, νέα περιγραφή, κωδικοί που καταργούνται και περνούν σε αυτόν) -- από το «Νέες κατηγορίες_operational.xlsx»
SCHEME=[
    ('1Α1100','ΨΥΓΕΙΑ-ΚΑΤΑΨΥΚΤΕΣ ΟΙΚΙΑΚΟΥ/ΜΗ ΟΙΚΙΑΚΟΥ ΤΥΠΟΥ FULL (UNΚNOWN ΙNSULΑTΙON)',['1Α2100', '1Α3000']),
    ('1Α1200','ΨΥΓΕΙΑ-ΚΑΤΑΨΥΚΤΕΣ ΟΙΚΙΑΚΟΥ/ΜΗ ΟΙΚΙΑΚΟΥ ΤΥΠΟΥ NO (UNΚNOWN ΙNSULΑTΙON)',['1Α2200']),
    ('1Β1100','ΚΛΙΜΑΤΙΣΤΙΚΑ ΟΙΚΙΑΚΟΥ ΚΑΙ ΦΟΡHΤΟΥ ΤΥΠΟΥ (ΕΣΩΤΕΡΙΚΕΣ ΜΟΝΑΔΕΣ)',[]),
    ('1Β1210','ΚΛΙΜΑΤΙΣΤΙΚΑ ΟΙΚΙΑΚΟΥ/ΜΗ ΟΙΚΙΑΚΟΥ ΦΟΡHΤΟΥ ΤΥΠΟΥ ΚΑΙ ΑΥΤΟΝΟΜΕΣ ΜΟΝΑΔΕΣ FULL',['1Β1300', '1Β2100', '1Β2200', '1Ε0000', '1Ζ0000']),
    ('1Β1220','ΚΛΙΜΑΤΙΣΤΙΚΑ ΟΙΚΙΑΚΟΥ/ΜΗ ΟΙΚΙΑΚΟΥ ΦΟΡHΤΟΥ ΤΥΠΟΥ ΚΑΙ ΑΥΤΟΝΟΜΕΣ ΜΟΝΑΔΕΣ ΝΟ',[]),
    ('1Γ0000','ΕΞΟΠΛΙΣΜΟΣ ΠΟΥ ΠΕΡΙΕΧΕΙ ΕΛΑΙΑ',[]),
    ('1Δ0000','ΔΙΑΝΟΜΕΙΣ ΜΕ ΨΥΞH - ΚΑΤΑΨΥΞH (UNKNOWN INSULATION)',[]),
    ('2Α1110','ΟΘΟΝΕΣ (ΤΗΛΕΟΡΑΣΕΙΣ/MONITOR) FPD',['2Α1120', '2Α1210', '2Α1220']),
    ('2Α2110','ΟΘΟΝΕΣ (ΤΗΛΕΟΡΑΣΕΙΣ/MONITOR) CRT',['2Α2120', '2Α2210', '2Α2220']),
    ('2Β1000','LΑPTOPS/NOTΕΒOOΚS/TABLETS',['2Β2000']),
    ('2Β3000','ΠΑΙΧΝΙΔΟΜHΧΑΝΕΣ ΜΕ ΟΘΟΝH',['2Β4000']),
    ('3Α0000','ΛΑΜΠΤHΡΕΣ ΕΚΚΕΝΩΣHΣ ΑΕΡΙΩΝ (UNKNOWN TYPE)',[]),
    ('3Β0000','ΛΑΜΠΤHΡΕΣ LΕD',[]),
    ('4Α1000','ΟΙΚΙΑΚΕΣ K1 (ΠΛΥΝΤΗΡΙΑ/ΚΟΥΖΙΝΕΣ/ΘΕΡΜΟΣΙΦΩΝΕΣ OTHER)',['4Α2110', '4Α2120', '4Α2200', '4Α3100']),
    ('4Α3200','ΘΕΡΜΟΣΙΦΩΝΕΣ PU',[]),
    ('4Γ0000','PV PANELS (unknown type)',[]),
    ('4Β0000','ΟΙΚΙΑΚΕΣ/ΗΧΟΣ-ΕΙΚΟΝΑ/ΕΡΓΑΛΕΙΑ/ΠΑΙΧΝΙΔΙΑ/ΙΑΤΡΙΚΑ/ΠΑΡΑΚΟΛΟΥΘΗΣΗ-ΕΛΕΓΧΟΣ',['4Δ0000', '4Ζ0000', '4Η0000', '4Θ0000', '4Ι0000']),
    ('4Ε0000','ΦΩΤΙΣΤΙΚΑ ΕΙΔH',[]),
    ('4Κ1000','ΑΥΤΟΜΑΤΟΙ ΔΙΑΝΟΜΕΙΣ (ΑΤΜ/OTHER)',['4Κ2000']),
    ('4Λ0000','ΕΞΟΠΛΙΣΜΟΣ ΙT (UNKNOWN TYPE)',[]),
    ('5Α0000','ΟΙΚΙΑΚΕΣ K1 (ΦΟΥΡΝΑΚΙΑ/ΦΟΥΡΝΟΣ ΜΙΚΡΟΚΥΜΑΤΩΝ/ΑΠΟΡΡΟΦΗΤΗΡΕΣ Κ.ΛΠ.)',[]),
    ('5Γ0000','PV Panels (unknown type)',[]),
    ('5Β0000','ΟΙΚΙΑΚΕΣ/ΗΧΟΣ-ΕΙΚΟΝΑ/ΕΡΓΑΛΕΙΑ/ΠΑΙΧΝΙΔΙΑ/ΙΑΤΡΙΚΑ/ΠΑΡΑΚΟΛΟΥΘΗΣΗ-ΕΛΕΓΧΟΣ',['5Δ0000', '5Ζ0000', '5Η0000', '5Θ0000', '5Ι1200', '5Ι2000', '5Κ0000']),
    ('5Β1000','ΗΛΕΚΤΡΟΝΙΚΑ ΤΣΙΓΑΡΑ',[]),
    ('5Ε0000','ΦΩΤΙΣΤΙΚΑ ΕΙΔH',[]),
    ('5Ι1100','ΑΝΙΧΝΕΥΤΕΣ ΚΑΠΝΟΥ ΡΑΔΙΕΝΕΡΓΟΙ',[]),
    ('6Α0000','ΕΞΟΠΛΙΣΜΟΣ ΙΤ (UNKNOWN TYPE)/ΠΑΙΧΝΙΔΟΜΗΧΑΝΕΣ (ΚΟΝΣΟΛΕΣ)/ΚΑΛΩΔΙΑ',['6Β0000', '6Ε0000']),
    ('6Γ0000','ΚΙΝΗΤΑ ΤΗΛΕΦΩΝΑ',[]),
    ('6Δ1000','ΤΟΝΕΡ/ΜΕΛΑΝΙΑ (UNKNOWN TYPE)',['6Δ2000'])
]
# Δικές μας υποκατηγορίες από 1/1/2027, όπως στο «ΠΡΟΤΥΠΟ ΑΠΟΘΕΜΑ ΤΡΕΧΟΝ - ΕΝΤΥΠΟ 9 2027» (καρτέλα Απόθεμα): (κωδικός, τίτλος, παλιοί κωδικοί που μετρούν εκεί).
# Είναι πραγματικές υποκατηγορίες (κωδικός «S27-…»): ισχύουν μόνο στη νέα κατηγοριοποίηση, ενώ οι παλιές δικές μας υποκατηγορίες ισχύουν μόνο στην παλιά.
# Η πρώτη κάθε κατηγορίας παίρνει και ό,τι δεν ανήκει σε άλλη. Οι υπόλοιπες κατηγορίες δεν έχουν υποκατηγορίες (ο χρήστης μπορεί να προσθέσει από το Προφίλ ΑΗΗΕ).
P27='S27-'
SUBS27={
 '4Α1000':[('S27-4A1000-1','Κουζίνες - Πλυντήρια',[]),('S27-4A1000-2','Θερμοσίφωνες Other',['4Α3100'])],
 '5Β0000':[('S27-5B0000-1','Σκούπες - Σίδερα - Πιστολάκια - Καφετιέρες',[]),('S27-5B0000-2','Εικόνα - Ήχος',['5Δ0000','INT-5D-AV','INT-5D-SPEAK','INT-5D-PROJ']),('S27-5B0000-3','Ups',['INT-5I2-UPS'])],
 '6Α0000':[('S27-6A0000-1','Η/Υ - Server',['INT-6A-PCSERVER']),('S27-6A0000-2','Εκτυπωτές',['INT-6A-PRINT']),('S27-6A0000-3','Τηλεπικοινωνίες - Κονσόλες',['INT-6A-TELCO','INT-6A-MODEM','6Β0000'])],
}
OLD_TO_27={o:c for subs in SUBS27.values() for c,_,olds in subs for o in olds}
K_SUBS='weee.scheme2.subs_seeded'

def group_stock_rows(rows, official_codes):
    """Αποθήκη ΑΗΗΕ στη νέα κατηγοριοποίηση: γραμμές υποκατηγοριών είναι ΜΟΝΟ οι υποκατηγορίες του 2027 (S27-…)· όλα τα άλλα (καταργημένοι κωδικοί, παλιές δικές μας) μετρούν μέσα τους ή στην κατηγορία τους."""
    K=('classification_period','classification_month','processed_period','processed_month','processed_month_hermes','outgoing_period','outgoing_month')
    par={r['official_code']:r for r in rows if r['internal_code']==r['official_code']}
    out=[]; fam={}
    for r in rows:
        p=par.get(r['official_code'])
        if p is None or r is p: out.append(r)
        else: fam.setdefault(r['official_code'],[]).append(r)
    for code,members in fam.items():
        p=par[code]
        subs=sorted([m for m in members if str(m['internal_code']).startswith(P27)],key=lambda m:(m['sort_order'] if m['sort_order'] is not None else 999,m['internal_code']))
        if not subs:
            for m in members:
                for k in K: p[k]=round(p[k]+m[k],3)
            continue
        by={m['internal_code']:m for m in subs}; d=subs[0]; tot={k:sum(m[k] for m in [p]+members) for k in K}
        for m in members:
            if m in subs: continue
            t=by.get(OLD_TO_27.get(m['internal_code']))
            if t is None or t is d: continue          # ό,τι δεν έχει δική του θέση πάει στην πρώτη (υπόλοιπο, πιο κάτω)
            for k in K: t[k]=round(t[k]+m[k],3)
            t['own_previous_stock']=round(t['own_previous_stock']+m['own_previous_stock'],3); t['own_current_stock']=round(t['own_current_stock']+m['own_current_stock'],3)
        n=0
        for g in subs:
            while True:
                n+=1; sc=f'{code[:3]}{n:03d}'
                if sc not in official_codes: break
            g['sub_code']=sc; g['sort_index']=p['sort_index']+n/1000
        for k in K: d[k]=round(tot[k]-sum(g[k] for g in subs[1:]),3); p[k]=0.0      # η πρώτη παίρνει το υπόλοιπο, ώστε υποκατηγορίες = σύνολο κατηγορίας
        d['own_previous_stock']=round((p['previous_stock'] or 0)-sum(g['own_previous_stock'] for g in subs[1:]),3)
        d['own_current_stock']=round((p['current_stock'] or 0)-sum(g['own_current_stock'] for g in subs[1:]),3)
        out+=subs
    return out

AVG_2027={'4Α1000':Decimal('56.147')}     # χύμα οικιακές Κ1: 21% × 40,9 kg + 79% × 60,2 kg
BULK_MIX_4A1000=(('ΚΟΥΖΙΝΕΣ',Decimal('0.21')*Decimal('40.9')),('ΠΛΥΝΤΗΡΙΑ',Decimal('0.79')*Decimal('60.2')))   # μερίδιο βάρους ανά υλικό στο χύμα προς παραγωγή
K_START='weee.scheme2.start'; K_SEEDED='weee.scheme2.seeded'
STATE={'start':date(2027,1,1),'succ':{},'new':{}}
_log=logging.getLogger('weee')

def _iso(v):
    m=re.match(r'^(\d{4})-(\d{2})-(\d{2})',str(v or ''))
    try: return date(int(m[1]),int(m[2]),int(m[3])) if m else None
    except ValueError: return None

def ensure(db, engine):
    """Εκκίνηση: νέες στήλες, μία φορά η αντιστοίχιση, φόρτωμα στη μνήμη."""
    cols={c['name'] for c in inspect(engine).get_columns('weee_categories')}
    with engine.begin() as conn:
        for c,t in (('succ_code','VARCHAR(30)'),('desc_2027','VARCHAR(300)'),('avg_2027','NUMERIC(14,3)'),('her_2027','VARCHAR(300)')):
            if c not in cols: conn.execute(text(f'ALTER TABLE weee_categories ADD COLUMN {c} {t}'))
    if not db.scalar(select(AppSetting).where(AppSetting.key==K_START)): db.add(AppSetting(key=K_START,value='2027-01-01'))
    if not db.scalar(select(AppSetting).where(AppSetting.key==K_SEEDED)):
        by={c.code:c for c in db.scalars(select(WEEECategory)).all()}
        for new,desc,olds in SCHEME:
            c=by.get(new)
            if c: c.desc_2027=desc; c.avg_2027=AVG_2027.get(new,c.average_weight); c.her_2027=(None if olds else c.her_description)      # όπου ο κωδικός απορροφά άλλους, η παλιά δική μας περιγραφή (π.χ. «Κουζίνες») δεν ισχύει πια
            for o in olds:
                if o in by: by[o].succ_code=new
        db.add(AppSetting(key=K_SEEDED,value='1'))
    if not db.scalar(select(AppSetting).where(AppSetting.key==K_SUBS)):      # μία φορά: οι δικές μας υποκατηγορίες του 2027 (μετά τις διαχειρίζεται ο χρήστης από το Προφίλ ΑΗΗΕ)
        have={c.code:c for c in db.scalars(select(WEEECategory)).all()}
        for parent,subs in SUBS27.items():
            for n,(code,title,_o) in enumerate(subs,1):
                if code not in have and parent in have: db.add(WEEECategory(code=code,description_el=title,parent_code=parent,is_internal_subcategory=True,average_weight=have[parent].avg_2027 if have[parent].avg_2027 is not None else have[parent].average_weight,active=True,sort_order=n,processable=have[parent].processable))
        db.add(AppSetting(key=K_SUBS,value='1'))
    db.commit(); reload(db)

def reload(db):
    s=db.scalar(select(AppSetting).where(AppSetting.key==K_START))
    STATE['start']=_iso(s.value if s else None) or date(2027,1,1)
    rows=db.execute(text('SELECT code,succ_code,desc_2027,avg_2027,is_internal_subcategory,her_2027 FROM weee_categories')).all()
    STATE['succ']={r[0]:r[1] for r in rows if r[1] and not r[4]}
    STATE['new']={r[0]:(r[2],Decimal(str(r[3])) if r[3] is not None else None,r[5]) for r in rows if not r[1] and not r[4] and r[2]}

def is_new(d=None):
    return (d or date.today())>=STATE['start']

def decide(request, db):
    """True όταν το αίτημα αφορά ημερομηνία από την έναρξη της νέας κατηγοριοποίησης και μετά."""
    try:
        if request is None: return False
        p=request.url.path; q=request.query_params
        if p.startswith('/master/') and request.method!='GET': return False      # το μητρώο γράφεται πάντα «ωμό»
        d=None
        for k in ('scheme_on','end','date','day'):
            d=_iso(q.get(k))
            if d: break
        if d is None and re.match(r'^\d{4}-\d{2}$',q.get('month') or ''):
            y,m=map(int,q['month'].split('-')); d=date(y,m,calendar.monthrange(y,m)[1])
        if d is None and re.match(r'^\d{4}$',q.get('year') or ''): d=date(int(q['year']),12,31)
        if d is None:
            m=re.match(r'^/sorting/entries/([0-9a-fA-F-]{36})',p); lid=q.get('for_load')
            if m:
                d=_iso(db.execute(text('SELECT t.receipt_date FROM sorting_entries e JOIN sorting_sessions s ON s.id=e.session_id JOIN inbound_loads l ON l.id=s.inbound_load_id JOIN inbound_trips t ON t.id=l.trip_id WHERE e.id=:i'),{'i':m[1]}).scalar())
            else:
                m=re.match(r'^/sorting/([0-9a-fA-F-]{36})(/|$)',p)
                if m or lid: d=_iso(db.execute(text('SELECT t.receipt_date FROM inbound_loads l JOIN inbound_trips t ON t.id=l.trip_id WHERE l.id=:i'),{'i':m[1] if m else lid}).scalar())
        return (d or date.today())>=STATE['start']
    except Exception:
        _log.exception('scheme27.decide'); return False

def _patch(target, ses):
    if ses is None: return
    d=target.__dict__; code=d.get('code')
    if code is None: return
    if not ses.info.get('s27'):
        if str(code).startswith(P27): target.retired27=True      # υποκατηγορία του 2027: στην παλιά κατηγοριοποίηση δεν προσφέρεται
        return
    if 'parent_code' not in d or 'is_internal_subcategory' not in d: return
    sv=attributes.set_committed_value       # μόνο στη μνήμη: δεν γράφεται ποτέ στη βάση
    if d['is_internal_subcategory']:
        if not str(code).startswith(P27): target.retired27=True      # παλιά δική μας υποκατηγορία: στη νέα κατηγοριοποίηση δεν προσφέρεται (οι παλιές καταχωρήσεις της μένουν)
        n=STATE['succ'].get(d['parent_code'])
        if n: sv(target,'parent_code',n)
    elif code in STATE['succ']:
        target.retired27=True
        sv(target,'is_internal_subcategory',True); sv(target,'parent_code',STATE['succ'][code])
    elif code in STATE['new']:
        desc,avg,her=STATE['new'][code]
        if 'description_el' in d: sv(target,'description_el',desc)
        if 'average_weight' in d: sv(target,'average_weight',avg)
        if 'her_description' in d: sv(target,'her_description',her)

@event.listens_for(WEEECategory,'load')
def _on_load(target, context): _patch(target, getattr(context,'session',None))

@event.listens_for(WEEECategory,'refresh')
def _on_refresh(target, context, attrs): _patch(target, getattr(context,'session',None))
