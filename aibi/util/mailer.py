import smtplib
from email.message import EmailMessage

from aibi.setting import Settings


def send_report(pdf: bytes) -> bool:
    if not (Settings.SMTP_HOST and Settings.REPORT_TO):
        return False
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = "AIBI sales report", Settings.SMTP_USER, Settings.REPORT_TO
    msg.set_content("The scheduled sales report is attached.")
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="sales.pdf")
    with smtplib.SMTP(Settings.SMTP_HOST, Settings.SMTP_PORT, timeout=30) as server:
        server.starttls()
        server.login(Settings.SMTP_USER, Settings.SMTP_PASSWORD)
        server.send_message(msg)
    return True
