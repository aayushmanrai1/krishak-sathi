"""The Gmail set-up script (app.scripts.set_email): checks, and 'save only after the test email went out'.
Uses a temporary .env file and a pretend sender: the real .env is never touched and no email is sent."""
import smtplib

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pydantic_settings")

from app.scripts import set_email as s  # noqa: E402

APP_PASSWORD = "abcdefghijklmnop"


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("MONGODB_URI=keep-me\nSMTP_HOST=old\n")
    monkeypatch.setattr(s, "ENV", path)
    return path


def test_address_must_be_gmail():
    assert s.check_address("ram@gmail.com") is None
    assert s.check_address("ram@yahoo.com") and s.check_address("ram") and s.check_address("")


def test_app_password_is_16_letters_spaces_allowed():
    assert s.check_password(s.clean_password(" abcd efgh ijkl mnop ")) is None
    assert s.check_password("abcdefgh")  # too short
    assert s.check_password("abcdefghijklmno1")  # a digit: not an app password


def test_saved_only_after_the_test_email_went_out(env_file, monkeypatch):
    sent = []
    monkeypatch.setattr(s, "deliver_email", lambda settings, to, subject, text, page: sent.append((settings, to, subject)))
    assert s.test_and_save("ram@gmail.com", APP_PASSWORD, "ram@gmail.com") is None
    settings, to, subject = sent[0]
    assert (settings.smtp_host, settings.smtp_port, settings.smtp_user, settings.smtp_from) == ("smtp.gmail.com", 587, "ram@gmail.com", "ram@gmail.com")
    assert to == "ram@gmail.com" and subject == "Krishak Sathi test"
    lines = env_file.read_text().splitlines()
    assert "MONGODB_URI=keep-me" in lines  # other settings kept
    assert "SMTP_HOST=old" not in lines and "SMTP_HOST=smtp.gmail.com" in lines
    assert f"SMTP_PASSWORD={APP_PASSWORD}" in lines and "SMTP_FROM=ram@gmail.com" in lines


def test_nothing_saved_when_gmail_refuses(env_file, monkeypatch):
    def refuse(*a):
        raise smtplib.SMTPAuthenticationError(535, b"not accepted")

    monkeypatch.setattr(s, "deliver_email", refuse)
    problem = s.test_and_save("ram@gmail.com", APP_PASSWORD, "ram@gmail.com")
    assert "2-Step Verification" in problem and "Nothing was saved" in problem
    assert env_file.read_text() == "MONGODB_URI=keep-me\nSMTP_HOST=old\n"
    assert APP_PASSWORD not in problem


def test_dialog_cancel_saves_nothing(env_file, monkeypatch):
    monkeypatch.setattr(s, "ask_button", lambda *a: None)
    monkeypatch.setattr(s, "deliver_email", lambda *a: pytest.fail("must not send"))
    s.dialog()
    assert env_file.read_text() == "MONGODB_URI=keep-me\nSMTP_HOST=old\n"


def test_dialog_happy_path(env_file, monkeypatch):
    answers = iter(["ram@gmail.com", "abcd efgh ijkl mnop"])
    told = []
    monkeypatch.setattr(s, "ask_button", lambda *a: "I have the 16 letters")
    monkeypatch.setattr(s, "ask_text", lambda *a, **k: next(answers))
    monkeypatch.setattr(s, "tell", lambda message, ok=True: told.append((message, ok)))
    monkeypatch.setattr(s, "deliver_email", lambda *a: None)
    s.dialog()
    assert told and told[-1][1] is True and "Done" in told[-1][0]
    assert f"SMTP_PASSWORD={APP_PASSWORD}" in env_file.read_text()


def test_spaces_copied_from_a_web_page_are_removed():
    """Google's box shows 'abcd efgh ijkl mnop'; a copy can carry non-breaking or zero-width spaces between the groups."""
    for pasted in ("abcd efgh ijkl mnop", "abcd efgh ijkl mnop\n", "abcd​efgh​ijkl​mnop"):
        assert s.check_password(s.clean_password(pasted)) is None


def test_hints_say_what_went_wrong():
    assert "Nothing was pasted" in s.check_password("")
    assert "email address" in s.check_password("ram@gmail.com")
    assert "has 8 characters" in s.check_password("abcdefgh")
