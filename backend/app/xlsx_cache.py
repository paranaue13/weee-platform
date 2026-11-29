"""Αποθηκεύει στο αρχείο .xlsx τα ΑΠΟΤΕΛΕΣΜΑΤΑ των τύπων (cached values), ώστε να φαίνονται οι αριθμοί και σε
«Προστατευμένη προβολή» (αρχεία που κατεβαίνουν από το Internet), πριν το Excel κάνει επανυπολογισμό."""
import re
import zipfile
import os
from xml.sax.saxutils import escape

from openpyxl import load_workbook


def add_cached_values(path: str) -> None:
    from .xlsx_pdf import _Eval
    try:
        wb = load_workbook(path)
        ev = _Eval(wb)
        vals = []                                   # ανά φύλλο: {"D6": τιμή}
        for ws in wb.worksheets:
            m = {}
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        try:
                            v = ev.value(ws, c.row, c.column)
                        except Exception:
                            v = None
                        m[c.coordinate] = v
            vals.append(m)
        tmp = path + ".tmp"
        pat = re.compile(r'<c r="([A-Z]+\d+)"([^>]*)><f>(.*?)</f><v\s*/></c>', re.S)
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", item.filename)
                if m and int(m.group(1)) <= len(vals):
                    cv = vals[int(m.group(1)) - 1]

                    def sub(mm):
                        v = cv.get(mm.group(1))
                        attrs = re.sub(r'\st="[^"]*"', "", mm.group(2))
                        if v is None or v == "":
                            return mm.group(0)
                        if isinstance(v, bool):
                            return f'<c r="{mm.group(1)}"{attrs} t="b"><f>{mm.group(3)}</f><v>{int(v)}</v></c>'
                        if isinstance(v, (int, float)):
                            return f'<c r="{mm.group(1)}"{attrs}><f>{mm.group(3)}</f><v>{repr(float(v)) if isinstance(v, float) and v != int(v) else int(v)}</v></c>'
                        return f'<c r="{mm.group(1)}"{attrs} t="str"><f>{mm.group(3)}</f><v>{escape(str(v))}</v></c>'

                    data = pat.sub(sub, data.decode("utf-8")).encode("utf-8")
                zout.writestr(item, data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(path + ".tmp")
        except Exception:
            pass
