"""Εκκίνηση browser για δοκιμές/screenshots — ΜΟΝΟ ο δικός μας browser.

ΚΑΝΟΝΑΣ: ποτέ τερματισμός διεργασιών με όνομα εικόνας (chrome, code, electron, node, python, msedge…) ή με /T (δέντρο).
Ο προσωπικός Chrome του χρήστη δεν πρέπει να αγγίζεται ποτέ.

Το Chromium του Playwright τρέχει με δικό του προσωρινό προφίλ (όχι το προφίλ του χρήστη) και επικοινωνεί με pipe, άρα δεν
μοιράζεται τίποτα με τον Chrome του χρήστη. Εδώ φροντίζουμε να κλείνει ΜΟΝΟ αυτός ο browser, μέσω του handle του
(b.close()), ακόμα και αν το script διακοπεί (Ctrl+C / SIGTERM / τέλος διεργασίας).
"""
import atexit
import os
import signal
import sys


def launch(p, **kw):
    # WEEE_SCROLLBARS=1: ΟΡΑΤΕΣ μπάρες scroll όπως στον πραγματικό Chrome (το headless τις κρύβει και οι μπάρες δεν παίρνουν πλάτος· έτσι δεν φαίνονται λάθη πλάτους)
    import os
    if os.environ.get("WEEE_SCROLLBARS") == "1" and "ignore_default_args" not in kw:
        kw["ignore_default_args"] = ["--hide-scrollbars"]
    b = p.chromium.launch(**kw)

    # WEEE_MENUPOS=top|bottom|left: δοκιμές με συγκεκριμένη «Θέση μενού» (ρύθμιση στο localStorage της δοκιμής)
    # WEEE_TEST_USER / WEEE_TEST_PASS: η οθόνη σύνδεσης δεν έχει πια προσυμπληρωμένα στοιχεία (B291)· οι δοκιμές
    # (πάντα σε ΑΝΤΙΓΡΑΦΟ) συμπληρώνουν από εδώ τα πεδία, ώστε να αρκεί το κλικ στο #loginBtn. Ποτέ κωδικός μέσα σε αρχείο του έργου.
    _mp = os.environ.get("WEEE_MENUPOS")
    _tu, _tp = os.environ.get("WEEE_TEST_USER"), os.environ.get("WEEE_TEST_PASS")
    _js = ""
    if _mp in ("top", "bottom", "left"):
        _js += "try{localStorage.setItem('weee.menupos.last','%s')}catch(e){};" % _mp
    if _tu and _tp:
        import json as _json
        _js += ("(function(){var c=%s;function f(){[['user','pass'],['u','p']].forEach(function(k){var a=document.getElementById(k[0]),b=document.getElementById(k[1]);"
                "if(a&&b&&b.type==='password'){a.value=c[0];b.value=c[1]}})}"
                "document.addEventListener('DOMContentLoaded',f);window.addEventListener('load',f)})();") % _json.dumps([_tu, _tp])
    if _js:
        _nc = b.new_context

        def _new_context(*a, **k):
            c = _nc(*a, **k)
            c.add_init_script(_js)
            return c
        b.new_context = _new_context

        def _new_page(*a, **k):  # τα ορίσματα (viewport κ.λπ.) πάνε στο context
            return _new_context(**k).new_page()
        b.new_page = _new_page

    def _close(*_):
        try:
            b.close()
        except Exception:
            pass

    atexit.register(_close)
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, lambda *a: (_close(), sys.exit(1)))
        except Exception:
            pass
    return b
