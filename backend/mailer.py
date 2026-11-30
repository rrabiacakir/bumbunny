"""İşlemsel e-posta (Resend karşılığı): SMTP ile gönderir; SMTP ayarlı değilse gönderim atlanır."""
import logging
import smtplib
import threading
from email.message import EmailMessage
from html import escape

log = logging.getLogger("bumbunny.mail")

_WRAP = """<div style="font-family:Arial,Helvetica,sans-serif;background:#FBF4E8;padding:24px;color:#2F3A2C">
<div style="max-width:520px;margin:auto;background:#fff;border-radius:18px;overflow:hidden;border:1px solid #EADCC3">
<div style="background:#2F3A2C;color:#FBF4E8;padding:18px 24px;font-size:20px;font-weight:bold">Bum Bunny Coffee</div>
<div style="padding:24px;line-height:1.55">{body}</div>
<div style="background:#EADCC3;padding:12px 24px;font-size:12px">Balatçık, 8911/6. Sk. No: 3/A, 35620 Çiğli/İzmir · @bumbunnycoffee</div>
</div></div>"""


def _deliver(cfg: dict, to: str, subject: str, text: str, html: str):
    if not cfg["SMTP_HOST"]:
        log.info("SMTP not configured; notification skipped.")
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], to, subject
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    try:
        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=15) as s:
            s.starttls()
            if cfg["SMTP_USER"]:
                s.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            s.send_message(msg)
    except Exception:  # e-posta hatası isteği asla düşürmemeli
        log.warning("SMTP notification could not be delivered.")


def send_mail(cfg, to: str, subject: str, lines: list[str]):
    """Arka plan thread'inde gönderir; istek bekletilmez."""
    if not to:
        return
    text = "\n".join(lines)
    html = _WRAP.format(body="".join(f"<p style='margin:0 0 12px'>{escape(l)}</p>" for l in lines))
    snapshot = {k: cfg[k] for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "MAIL_FROM")}
    threading.Thread(target=_deliver, args=(snapshot, to, subject, text, html), daemon=True).start()
