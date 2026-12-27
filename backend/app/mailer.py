"""B288: αποστολή email από την εφαρμογή.

Ο λογαριασμός αποστολής ορίζεται από την οθόνη Ρυθμίσεις › Email και αποθηκεύεται στο `mail_settings.json`, δίπλα στη βάση
(ΟΧΙ μέσα στη βάση, ώστε να μην μπαίνει στα αντίγραφα ασφαλείας). Ο κωδικός του λογαριασμού κρυπτογραφείται με τα Windows
(DPAPI): διαβάζεται μόνο από τον ίδιο χρήστη Windows στον ίδιο υπολογιστή και δεν επιστρέφεται ποτέ στην οθόνη.
"""
import base64, json, os, re, smtplib, ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, formatdate
from pathlib import Path
from .config import settings

SECURITIES = ("starttls", "ssl", "none")
_LOCAL = ("127.0.0.1", "localhost")
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class MailError(Exception):
    pass


def _file() -> Path:
    url = settings.database_url
    if url.startswith("sqlite:///"):
        base = Path(url[len("sqlite:///"):]).resolve().parent
    else:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "WEEE Platform" / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base / "mail_settings.json"


def _dpapi(data: bytes, enc: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    bi = BLOB(len(data), buf)
    bo = BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if enc else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(bi), None, None, None, None, 0, ctypes.byref(bo)):
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(bo.pbData, bo.cbData)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(bo.pbData, ctypes.c_void_p))


def _enc(pw: str) -> str:
    if os.name == "nt":
        return "dp:" + base64.b64encode(_dpapi(pw.encode("utf-8"), True)).decode("ascii")
    return "b64:" + base64.b64encode(pw.encode("utf-8")).decode("ascii")


def _dec(v: str) -> str:
    try:
        if v.startswith("dp:"):
            return _dpapi(base64.b64decode(v[3:]), False).decode("utf-8")
        if v.startswith("b64:"):
            return base64.b64decode(v[4:]).decode("utf-8")
    except Exception:
        return ""
    return ""


def _load() -> dict:
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def public() -> dict:
    """Οι ρυθμίσεις όπως φαίνονται στην οθόνη (ποτέ ο κωδικός)."""
    c = _load()
    return {"host": c.get("host", ""), "port": int(c.get("port") or 587), "security": c.get("security", "starttls"),
            "username": c.get("username", ""), "from_name": c.get("from_name", ""),
            "has_password": bool(c.get("pw") and _dec(c.get("pw", ""))), "configured": configured()}


def configured() -> bool:
    c = _load()
    return bool(c.get("host") and c.get("username") and (c.get("security") == "none" or _dec(c.get("pw", ""))))


def save(data: dict) -> dict:
    c = _load()
    host = str(data.get("host") or "").strip()
    user = str(data.get("username") or "").strip()
    sec = str(data.get("security") or "starttls")
    try:
        port = int(data.get("port") or 0)
    except (TypeError, ValueError):
        port = 0
    if not host:
        raise MailError("Χρειάζεται ο server αποστολής (SMTP)")
    if not 1 <= port <= 65535:
        raise MailError("Μη έγκυρη θύρα")
    if sec not in SECURITIES:
        raise MailError("Μη έγκυρη ασφάλεια σύνδεσης")
    if sec == "none" and host not in _LOCAL:
        raise MailError("Σύνδεση χωρίς κρυπτογράφηση επιτρέπεται μόνο σε αυτόν τον υπολογιστή")
    if not EMAIL_RE.fullmatch(user):
        raise MailError("Η διεύθυνση email του αποστολέα δεν είναι σωστή")
    c.update({"host": host, "port": port, "security": sec, "username": user,
              "from_name": str(data.get("from_name") or "").strip()})
    pw = data.get("password")
    if pw:
        c["pw"] = _enc(str(pw))
    f = _file()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)
    return public()


def send(to: str, subject: str, text: str, reply_to: str | None = None) -> None:
    """Στέλνει ένα απλό email από τον λογαριασμό της εφαρμογής. Σε αποτυχία σηκώνει MailError με μήνυμα για τον χρήστη."""
    c = _load()
    if not configured():
        raise MailError("Δεν έχει οριστεί λογαριασμός αποστολής email (Ρυθμίσεις › Email)")
    to = str(to or "").strip()
    if not EMAIL_RE.fullmatch(to):
        raise MailError("Η διεύθυνση παραλήπτη δεν είναι σωστή")
    m = EmailMessage()
    m["From"] = formataddr((c.get("from_name") or "", c["username"]))
    m["To"] = to
    m["Subject"] = subject
    m["Date"] = formatdate(localtime=True)
    m["Message-ID"] = make_msgid(domain=c["username"].split("@")[-1])
    if reply_to and EMAIL_RE.fullmatch(reply_to):
        m["Reply-To"] = reply_to
    m.set_content(text)
    host, port, sec = c["host"], int(c.get("port") or 587), c.get("security", "starttls")
    pw = _dec(c.get("pw", ""))
    try:
        if sec == "ssl":
            s = smtplib.SMTP_SSL(host, port, timeout=20, context=ssl.create_default_context())
        else:
            s = smtplib.SMTP(host, port, timeout=20)
        with s:
            if sec == "starttls":
                s.starttls(context=ssl.create_default_context())
            if pw:
                s.login(c["username"], pw)
            s.send_message(m)
    except smtplib.SMTPAuthenticationError:
        raise MailError("Ο λογαριασμός email δεν δέχτηκε τη διεύθυνση ή τον κωδικό")
    except smtplib.SMTPRecipientsRefused:
        raise MailError("Ο server email δεν δέχτηκε τη διεύθυνση του παραλήπτη")
    except smtplib.SMTPException as e:
        raise MailError("Το email δεν στάλθηκε: " + str(e)[:200])
    except (OSError, ssl.SSLError) as e:
        raise MailError("Δεν έγινε σύνδεση με τον server email (έλεγξε server, θύρα, ασφάλεια και ίντερνετ)")
