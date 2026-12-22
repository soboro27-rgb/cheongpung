import logging, smtplib
from email.message import EmailMessage
from datetime import datetime
from . import config

log = logging.getLogger("kss.notify")


def send(to: str, subject: str, body: str):
    """SMTP 설정이 없으면 outbox.log 에만 남긴다 (개발·초기 운영용)."""
    if not to:
        return
    if config.SMTP_HOST:
        try:
            m = EmailMessage()
            m["From"], m["To"], m["Subject"] = config.SMTP_FROM, to, subject
            m.set_content(body)
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as s:
                s.starttls()
                if config.SMTP_USER:
                    s.login(config.SMTP_USER, config.SMTP_PASSWORD)
                s.send_message(m)
            return
        except Exception as e:
            log.warning("smtp failed: %s", e)
    log.info("[mail] to=%s subject=%s", to, subject)
    try:
        with open(config.BASE.parent / "outbox.log", "a", encoding="utf-8") as f:
            f.write(f"--- {datetime.utcnow().isoformat()} to={to}\n{subject}\n{body}\n")
    except OSError:
        pass
