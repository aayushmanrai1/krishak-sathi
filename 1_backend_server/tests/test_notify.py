import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pydantic_settings")

from app.notify import build_sms_request, local_number, sms_accepted


def test_local_number():
    assert local_number("+9779812345678") == "9812345678"
    assert local_number("9812345678") == "9812345678"


def test_sparrow_request():
    url, f = build_sms_request("sparrow", "+9779812345678", "hello", "TOK", "SENDER")
    assert url.startswith("http") and "sparrowsms" in url
    assert f == {"token": "TOK", "from": "SENDER", "to": "9812345678", "text": "hello"}


def test_aakash_request():
    url, f = build_sms_request("aakash", "+9779812345678", "hello", "TOK", "")
    assert url == "https://sms.aakashsms.com/sms/v3/send"
    assert f == {"auth_token": "TOK", "to": "9812345678", "text": "hello"}


def test_url_can_be_replaced():
    url, _ = build_sms_request("sparrow", "+9779812345678", "x", "T", "S", url="https://example.test/sms/")
    assert url == "https://example.test/sms/"


@pytest.mark.parametrize("provider,status,body,ok", [
    ("sparrow", 200, {"count": 1, "response_code": 200, "response": "1 messages have been queued for delivery"}, True),
    ("sparrow", 403, {"response_code": 1002, "response": "Invalid Token"}, False),
    ("sparrow", 200, {"response_code": 1012}, False),
    ("aakash", 200, {"error": False, "message": "1 queued", "data": {"valid": [], "invalid": []}}, True),
    ("aakash", 200, {"error": True, "message": "Not enough balance.", "data": []}, False),
    ("aakash", 500, None, False),
    ("sparrow", 200, "text", False),
])
def test_gateway_answers(provider, status, body, ok):
    assert sms_accepted(provider, status, body) is ok


def test_email_code_goes_by_smtp_when_set_up(monkeypatch):
    from types import SimpleNamespace

    from app import notify

    sent = []
    monkeypatch.setattr(notify, "get_settings", lambda: SimpleNamespace(smtp_host="smtp.x", smtp_from="a@x", otp_delivery="console"))
    monkeypatch.setattr(notify, "_send_email", lambda to, code, purpose: sent.append((to, code, purpose)))
    notify.send_code("email", "ram@mail.com", "123456", "register")
    assert sent == [("ram@mail.com", "123456", "register")]


def test_email_code_is_logged_when_smtp_not_set_up(monkeypatch, caplog):
    from types import SimpleNamespace

    from app import notify

    monkeypatch.setattr(notify, "get_settings", lambda: SimpleNamespace(smtp_host="", smtp_from="", otp_delivery="console"))
    with caplog.at_level("WARNING"):
        notify.send_code("email", "ram@mail.com", "654321", "reset")
    assert "654321" in caplog.text


def test_test_domain_is_never_emailed(monkeypatch):
    from types import SimpleNamespace

    from app import notify

    monkeypatch.setattr(notify, "get_settings", lambda: SimpleNamespace(smtp_host="smtp.x", smtp_from="a@x", otp_delivery="console"))
    monkeypatch.setattr(notify, "_send_email", lambda *a: pytest.fail("must not send"))
    notify.send_code("email", "smoke1@example.test", "123456", "register")


def test_email_refused_clearly_when_nothing_is_set_up(monkeypatch):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app import notify

    monkeypatch.setattr(notify, "get_settings", lambda: SimpleNamespace(smtp_host="", smtp_from="", otp_delivery="sparrow"))
    with pytest.raises(HTTPException) as e:
        notify.send_code("email", "ram@mail.com", "123456", "register")
    assert e.value.status_code == 503


def test_settings_have_the_sms_fields():
    """notify.send_sms reads these; without them OTP_DELIVERY=sparrow crashed with AttributeError."""
    from app.config import Settings

    s = Settings(_env_file=None, otp_delivery="sparrow", sms_token="TOK", sms_sender="S", sms_url="https://example.test/sms/")
    assert (s.sms_token, s.sms_sender, s.sms_url) == ("TOK", "S", "https://example.test/sms/")
    assert Settings(_env_file=None).sms_url == ""


def test_sms_not_set_up_is_a_clear_503_with_real_settings(monkeypatch):
    from fastapi import HTTPException

    from app import notify
    from app.config import Settings

    monkeypatch.setattr(notify, "get_settings", lambda: Settings(_env_file=None, otp_delivery="sparrow"))
    with pytest.raises(HTTPException) as e:
        notify.send_code("phone", "+9779812345678", "123456", "register")
    assert e.value.status_code == 503


# ---------- real email sending (2 Dec 2026), checked with a pretend mail server: nothing leaves this Mac ----------

def _mail_settings(**change):
    from app.config import Settings

    base = dict(_env_file=None, smtp_host="smtp.gmail.com", smtp_port=587, smtp_user="sender@gmail.com",
                smtp_password="abcdabcdabcdabcd", smtp_from="sender@gmail.com")
    base.update(change)
    return Settings(**base)


class FakeSMTP:
    """Records what the app does with the mail server. fail= an error to raise when the email is handed over."""
    made = []

    def __init__(self, host, port, timeout=None, context=None, fail=None):
        self.host, self.port, self.timeout, self.ssl_context = host, port, timeout, context
        self.tls_context, self.logged_in, self.sent, self.fail = None, None, [], fail
        FakeSMTP.made.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, context=None):
        self.tls_context = context

    def login(self, user, password):
        self.logged_in = (user, password)

    def send_message(self, message):
        if self.fail:
            raise self.fail
        self.sent.append(message)


@pytest.fixture
def mail(monkeypatch):
    from app import notify

    FakeSMTP.made = []
    state = {"settings": _mail_settings(), "fail": None}
    monkeypatch.setattr(notify, "get_settings", lambda: state["settings"])
    monkeypatch.setattr(notify.smtplib, "SMTP", lambda h, p, timeout=None: FakeSMTP(h, p, timeout, fail=state["fail"]))
    monkeypatch.setattr(notify.smtplib, "SMTP_SSL", lambda h, p, timeout=None, context=None: FakeSMTP(h, p, timeout, context, fail=state["fail"]))
    return state


def test_code_email_has_the_code_in_english_and_nepali():
    from app.notify import code_email

    subject, text, page = code_email("482913", "login")
    assert "482913" not in subject  # not shown on a locked phone screen
    assert "Krishak Sathi" in subject and "कृषक साथी" in subject
    assert text.count("482913") == 2 and page.count("482913") == 2
    assert "log in" in text and "लग इन गर्न" in text and "10 minutes" in text and "१० मिनेट" in text
    assert "Never share it" in page and "<html>" in page


def test_every_purpose_has_english_and_nepali_text():
    from app import notify, otp

    for purpose in otp.PURPOSES:
        assert purpose in notify.PURPOSE_TEXT and purpose in notify.PURPOSE_TEXT_NE


def test_email_goes_out_over_checked_tls_with_the_sender_name(mail):
    import ssl

    from app import notify

    notify.send_code("email", "ram@mail.com", "123456", "register")
    smtp = FakeSMTP.made[0]
    assert (smtp.host, smtp.port) == ("smtp.gmail.com", 587)
    assert isinstance(smtp.tls_context, ssl.SSLContext) and smtp.tls_context.verify_mode == ssl.CERT_REQUIRED
    assert smtp.tls_context.check_hostname is True
    assert smtp.logged_in == ("sender@gmail.com", "abcdabcdabcdabcd")
    message = smtp.sent[0]
    assert message["To"] == "ram@mail.com"
    assert message["From"] == "Krishak Sathi <sender@gmail.com>"
    assert message["Date"] and message["Message-ID"].endswith("@gmail.com>")
    assert message["Auto-Submitted"] == "auto-generated"
    assert message.get_body(("plain",)).get_content().count("123456") == 2
    assert "123456" in message.get_body(("html",)).get_content()


def test_port_465_uses_tls_from_the_start(mail):
    import ssl

    from app import notify

    mail["settings"] = _mail_settings(smtp_port=465, smtp_from_name="Krishak Sathi Ilam")
    notify.send_code("email", "ram@mail.com", "123456", "login")
    smtp = FakeSMTP.made[0]
    assert isinstance(smtp.ssl_context, ssl.SSLContext) and smtp.tls_context is None
    assert smtp.sent[0]["From"] == "Krishak Sathi Ilam <sender@gmail.com>"


def test_no_login_when_no_smtp_user(mail):
    from app import notify

    mail["settings"] = _mail_settings(smtp_user="", smtp_password="")
    notify.send_code("email", "ram@mail.com", "123456", "login")
    assert FakeSMTP.made[0].logged_in is None and FakeSMTP.made[0].sent


def test_success_is_logged_without_the_code(mail, caplog):
    from app import notify

    with caplog.at_level("WARNING"):
        notify.send_code("email", "ram@mail.com", "123456", "login")
    assert "Email code sent to r***@mail.com [login]" in caplog.text
    assert "123456" not in caplog.text and "ram@mail.com" not in caplog.text


def test_wrong_app_password_is_a_503_with_a_clear_log(mail, caplog):
    import smtplib

    from fastapi import HTTPException

    from app import notify

    mail["fail"] = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
    with caplog.at_level("WARNING"), pytest.raises(HTTPException) as e:
        notify.send_code("email", "ram@mail.com", "123456", "login")
    assert e.value.status_code == 503
    assert "refused the login" in caplog.text
    assert "123456" not in caplog.text and "abcdabcdabcdabcd" not in caplog.text


def test_refused_address_tells_the_user_to_check_it(mail):
    import smtplib

    from fastapi import HTTPException

    from app import notify

    mail["fail"] = smtplib.SMTPRecipientsRefused({"x@bad": (550, b"no such user")})
    with pytest.raises(HTTPException) as e:
        notify.send_code("email", "x@bad.example", "123456", "register")
    assert e.value.status_code == 400 and "check it" in e.value.detail


@pytest.mark.parametrize("error,words", [
    (TimeoutError(), "did not answer in time"),
    (ConnectionRefusedError(), "could not reach the mail server"),
    (__import__("smtplib").SMTPServerDisconnected("gone"), "answered with an error"),
    (__import__("smtplib").SMTPSenderRefused(553, b"no", "a@b"), "sending address"),
    (__import__("ssl").SSLCertVerificationError("bad cert"), "Install Certificates"),
])
def test_failure_reasons(error, words):
    from app.notify import failure_reason

    assert words in failure_reason(error)


def test_settings_have_the_sender_name():
    from app.config import Settings

    assert Settings(_env_file=None).smtp_from_name == "Krishak Sathi"
