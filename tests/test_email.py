import smtplib
from email import message_from_bytes

import pytest
from fastapi.testclient import TestClient

from aibi.main import app
from aibi.repo import user_repo
from aibi.setting import Settings
from aibi.util import mailer

client = TestClient(app)


class FakeSMTP:
    sent, steps = [], []

    def __init__(self, host, port, timeout=0):
        FakeSMTP.steps.append(("connect", host, port))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        FakeSMTP.steps.append("starttls")

    def login(self, user, password):
        FakeSMTP.steps.append(("login", user))

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


@pytest.fixture
def mail(monkeypatch):
    FakeSMTP.sent, FakeSMTP.steps = [], []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    for name, value in {"SMTP_HOST": "smtp.test", "SMTP_PORT": 587, "SMTP_USER": "bot@test",
                        "SMTP_PASSWORD": "secret", "REPORT_TO": "boss@test", "SMTP_FROM": "",
                        "SMTP_TLS": True}.items():
        monkeypatch.setattr(Settings, name, value)


def test_report_is_attached_to_the_email(mail):
    assert mailer.send_report(b"%PDF-data", "pdf", "sales") is True
    msg = FakeSMTP.sent[0]
    assert (msg["To"], msg["From"]) == ("boss@test", "bot@test")
    assert "starttls" in FakeSMTP.steps and ("login", "bot@test") in FakeSMTP.steps
    attachment = next(msg.iter_attachments())
    assert attachment.get_filename() == "sales.pdf" and attachment.get_content() == b"%PDF-data"


def test_nothing_is_sent_when_email_is_not_set_up(monkeypatch):
    monkeypatch.setattr(Settings, "SMTP_HOST", "")
    assert mailer.send_report(b"x") is False


def test_only_admins_can_email_reports(mail, monkeypatch):
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", True)
    user_repo.create("boss", "admin-pass-1", "admin")
    user_repo.create("east", "viewer-pass-1", "viewer", "East")

    def bearer(user, password, role):
        r = client.post("/login", json={"username": user, "password": password, "role": role})
        return {"Authorization": f"Bearer {r.json()['token']}"}

    assert client.post("/report/email", json={}, headers=bearer("east", "viewer-pass-1", "viewer")).status_code == 403
    assert FakeSMTP.sent == []
    assert client.post("/report/email", json={}, headers=bearer("boss", "admin-pass-1", "admin")).json()["sent"] is True
    assert len(FakeSMTP.sent) == 1


def test_email_not_configured_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(Settings, "SMTP_HOST", "")
    r = client.post("/report/email", json={})
    assert r.status_code == 400 and "SMTP_HOST" in r.json()["error"]
