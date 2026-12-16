import smtplib
from email.message import EmailMessage

from aibi.setting import Settings

TYPES = {"pdf": ("application", "pdf"), "xlsx": ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")}


def is_configured() -> bool:
    return bool(Settings.SMTP_HOST and Settings.REPORT_TO)


def send_report(data: bytes, fmt: str = "pdf", name: str = "sales") -> bool:
    """Email a report to REPORT_TO. Returns False when email is not set up."""
    if not is_configured():
        return False
    msg = EmailMessage()
    msg["Subject"] = f"AIBI {name} report"
    msg["From"] = Settings.SMTP_FROM or Settings.SMTP_USER or Settings.REPORT_TO
    msg["To"] = Settings.REPORT_TO
    msg.set_content(f"The {name} report is attached.")
    maintype, subtype = TYPES[fmt]
    msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=f"{name}.{fmt}")
    smtp = smtplib.SMTP_SSL if Settings.SMTP_PORT == 465 else smtplib.SMTP
    with smtp(Settings.SMTP_HOST, Settings.SMTP_PORT, timeout=30) as server:
        if Settings.SMTP_PORT != 465 and Settings.SMTP_TLS:
            server.starttls()
        if Settings.SMTP_USER and Settings.SMTP_PASSWORD:
            server.login(Settings.SMTP_USER, Settings.SMTP_PASSWORD)
        server.send_message(msg)
    return True
