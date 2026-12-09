"""Sends one-time codes. STATUS: PROPOSED.

OTP_DELIVERY (in 1_backend_server/.env) decides what happens to codes for PHONE numbers:
  console  (default, for development)  the code is written to the backend log. Nothing is sent to anyone.
  sparrow  SMS by Sparrow SMS (Nepal): SMS_TOKEN and SMS_SENDER.
  aakash   SMS by Aakash SMS (Nepal): SMS_TOKEN.
Codes for EMAIL addresses (sign-up, every login, forgot password, change number, add email) are sent by SMTP
(for example a Gmail app password, set with app.scripts.set_email) when SMTP_HOST and SMTP_FROM are set.
Without them, and with OTP_DELIVERY=console, the email code is written to the backend log instead.
The email is in English and Nepali (the Nepali is a first draft: a Nepali speaker must check it).
The SMS parts are written from each provider's public documentation and are NOT yet tried with a real account.
"""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from fastapi import HTTPException

from app.config import get_settings
from app.otp import CODE_TTL_MINUTES, mask_target

log = logging.getLogger("krishak_sathi")

PURPOSE_TEXT = {"register": "verify your email", "reset": "reset your password", "change_phone": "change your phone number", "login": "log in", "add_email": "add this email to your account"}
# Nepali: first draft, needs a Nepali speaker to check.
PURPOSE_TEXT_NE = {"register": "आफ्नो इमेल पुष्टि गर्न", "reset": "पासवर्ड नयाँ बनाउन", "change_phone": "फोन नम्बर बदल्न", "login": "लग इन गर्न", "add_email": "यो इमेल आफ्नो खातामा थप्न"}
NEPALI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")


SMS_URLS = {
    "sparrow": "http://api.sparrowsms.com/sms/",  # as written in docs.sparrowsms.com; change with SMS_URL if they offer https
    "aakash": "https://sms.aakashsms.com/sms/v3/send",
}


def local_number(phone: str) -> str:
    """'+9779812345678' -> '9812345678' (the Nepal SMS gateways want the 10-digit number)."""
    return phone[4:] if phone.startswith("+977") else phone


def build_sms_request(provider: str, phone: str, text: str, token: str, sender: str, url: str = "") -> tuple[str, dict]:
    """The address and form fields for the chosen provider (kept separate so it can be tested without the network)."""
    to = local_number(phone)
    if provider == "sparrow":
        return url or SMS_URLS["sparrow"], {"token": token, "from": sender, "to": to, "text": text}
    return url or SMS_URLS["aakash"], {"auth_token": token, "to": to, "text": text}


def sms_accepted(provider: str, status_code: int, body) -> bool:
    """True when the gateway says the message was queued."""
    if not isinstance(body, dict):
        return False
    if provider == "sparrow":
        return status_code == 200 and body.get("response_code") == 200
    return status_code == 200 and body.get("error") is False


def send_sms(phone: str, text: str) -> None:
    s = get_settings()
    provider = s.otp_delivery
    if provider not in SMS_URLS or not s.sms_token or (provider == "sparrow" and not s.sms_sender):
        raise HTTPException(status_code=503, detail="SMS sending is not set up on the server.")
    url, fields = build_sms_request(provider, phone, text, s.sms_token, s.sms_sender, s.sms_url)
    try:
        import httpx

        response = httpx.post(url, data=fields, timeout=15)
        try:
            body = response.json()
        except ValueError:
            body = None
    except Exception as error:  # never print the token or the message (it holds the code)
        log.warning("SMS could not be sent: %s", type(error).__name__)
        raise HTTPException(status_code=503, detail="The code could not be sent. Please try again later.")
    if not sms_accepted(provider, response.status_code, body):
        reason = body.get("response") or body.get("message") if isinstance(body, dict) else None
        log.warning("SMS gateway refused the message (HTTP %s): %s", response.status_code, reason)
        raise HTTPException(status_code=503, detail="The code could not be sent. Please try again later.")


EMAIL_SUBJECT = "Krishak Sathi code / कृषक साथी कोड"


def code_email(code: str, purpose: str) -> tuple[str, str, str]:
    """(subject, plain text, html) of the code email, in English then Nepali. The code is not put in the subject,
    so it does not show on a locked phone screen."""
    en = PURPOSE_TEXT.get(purpose, "continue")
    ne = PURPOSE_TEXT_NE.get(purpose, "अगाडि बढ्न")
    minutes_ne = str(CODE_TTL_MINUTES).translate(NEPALI_DIGITS)
    text = (
        f"Krishak Sathi\n\nYour code to {en} is: {code}\n"
        f"It works for {CODE_TTL_MINUTES} minutes and only once. Never share it with anyone, not even someone who says they are from Krishak Sathi.\n"
        "If you did not ask for this code, you can ignore this email. Your account stays safe.\n\n"
        f"कृषक साथी\n\n{ne} तपाईंको कोड: {code}\n"
        f"यो कोड {minutes_ne} मिनेटसम्म र एक पटक मात्र चल्छ। यो कोड कसैलाई नदिनुहोस्, कृषक साथीबाट भनेर सोध्नेलाई पनि।\n"
        "तपाईंले यो कोड मागेको होइन भने यो इमेल बेवास्ता गर्नुहोस्। तपाईंको खाता सुरक्षित छ।\n"
    )
    c = html.escape(code)
    page = f"""<!doctype html>
<html><body style="margin:0;padding:16px;background:#f4f7f2;font-family:Arial,Helvetica,sans-serif;color:#1f2d1f">
<div style="max-width:480px;margin:0 auto;background:#ffffff;border-radius:12px;padding:24px">
<p style="margin:0 0 4px;font-size:20px;font-weight:bold;color:#2e7d32">Krishak Sathi</p>
<p style="margin:16px 0 8px">Your code to {html.escape(en)} is:</p>
<p style="margin:0 0 16px;font-size:32px;font-weight:bold;letter-spacing:6px">{c}</p>
<p style="margin:0 0 8px">It works for {CODE_TTL_MINUTES} minutes and only once. Never share it with anyone, not even someone who says they are from Krishak Sathi.</p>
<p style="margin:0 0 24px;color:#5f6f5f">If you did not ask for this code, you can ignore this email. Your account stays safe.</p>
<hr style="border:none;border-top:1px solid #dde5da;margin:0 0 24px">
<p style="margin:0 0 4px;font-size:20px;font-weight:bold;color:#2e7d32">कृषक साथी</p>
<p style="margin:16px 0 8px">{html.escape(ne)} तपाईंको कोड:</p>
<p style="margin:0 0 16px;font-size:32px;font-weight:bold;letter-spacing:6px">{c}</p>
<p style="margin:0 0 8px">यो कोड {minutes_ne} मिनेटसम्म र एक पटक मात्र चल्छ। यो कोड कसैलाई नदिनुहोस्, कृषक साथीबाट भनेर सोध्नेलाई पनि।</p>
<p style="margin:0;color:#5f6f5f">तपाईंले यो कोड मागेको होइन भने यो इमेल बेवास्ता गर्नुहोस्। तपाईंको खाता सुरक्षित छ।</p>
</div></body></html>
"""
    return EMAIL_SUBJECT, text, page


def tls_context() -> ssl.SSLContext:
    """Checks the mail server's certificate (never switched off). Uses certifi's list when it is installed, because
    python.org Python on a Mac has no certificate list until 'Install Certificates.command' is run."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def failure_reason(error: Exception) -> str:
    """A plain-English reason for the log. Never contains the code or the password."""
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return "the mail server refused the login (check SMTP_USER and the app password; run app.scripts.set_email again)"
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return "the mail server refused the receiving address"
    if isinstance(error, smtplib.SMTPSenderRefused):
        return "the mail server refused the sending address (SMTP_FROM)"
    if isinstance(error, ssl.SSLCertVerificationError):
        return "the mail server's certificate could not be checked (run Python's 'Install Certificates.command')"
    if isinstance(error, smtplib.SMTPException):  # must come before OSError: SMTPException is a kind of OSError
        return "the mail server answered with an error"
    if isinstance(error, TimeoutError):
        return "the mail server did not answer in time"
    if isinstance(error, OSError):
        return "could not reach the mail server (internet connection or SMTP_HOST)"
    return "unexpected error"


def deliver_email(s, to: str, subject: str, text: str, page: str | None = None) -> None:
    """Sends one email with the SMTP settings in s. Raises the smtplib/network error when it fails.
    Port 465 uses TLS from the start; any other port (587 for Gmail) switches to TLS with STARTTLS."""
    message = EmailMessage()
    message["Subject"] = subject
    sender = s.smtp_from if "<" in s.smtp_from else formataddr((getattr(s, "smtp_from_name", "") or "Krishak Sathi", s.smtp_from))
    message["From"] = sender
    message["To"] = to
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid(domain=s.smtp_from.rsplit("@", 1)[-1].strip("> "))
    message["Auto-Submitted"] = "auto-generated"  # asks mail programs not to send automatic replies
    message.set_content(text)
    if page:
        message.add_alternative(page, subtype="html")
    if s.smtp_port == 465:
        smtp = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=15, context=tls_context())
    else:
        smtp = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15)
    with smtp:
        if s.smtp_port != 465:
            smtp.starttls(context=tls_context())
        if s.smtp_user:
            smtp.login(s.smtp_user, s.smtp_password)
        smtp.send_message(message)


def _send_email(address: str, code: str, purpose: str) -> None:
    s = get_settings()
    if not (s.smtp_host and s.smtp_from):
        raise HTTPException(status_code=503, detail="Email sending is not set up on the server.")
    subject, text, page = code_email(code, purpose)
    try:
        deliver_email(s, address, subject, text, page)
    except Exception as error:
        log.warning("Email code for %s [%s] could not be sent: %s (%s)", mask_target(address), purpose,
                    failure_reason(error), type(error).__name__)
        if isinstance(error, smtplib.SMTPRecipientsRefused):
            raise HTTPException(status_code=400, detail="This email address cannot receive mail. Please check it and try again.")
        raise HTTPException(status_code=503, detail="The code could not be sent. Please try again later.")
    # WARNING level so it shows in logs/backend.log (the app has no other log set-up). The code itself is never logged.
    log.warning("Email code sent to %s [%s]", mask_target(address), purpose)


TEST_DOMAINS = ("@example.test",)  # reserved for the automatic test: never emailed


def email_is_set_up() -> bool:
    s = get_settings()
    return bool(s.smtp_host and s.smtp_from)


def send_code(kind: str, target: str, code: str, purpose: str) -> None:
    text = f"Krishak Sathi: your code to {PURPOSE_TEXT.get(purpose, 'continue')} is {code}. It works for {CODE_TTL_MINUTES} minutes. Never share it with anyone."
    if kind == "email":
        if target.endswith(TEST_DOMAINS):
            return
        if email_is_set_up():
            _send_email(target, code, purpose)
            return
        if get_settings().otp_delivery == "console":
            log.warning("DEV MODE (email is not set up) code for %s [%s]: %s", target, purpose, code)
            return
        raise HTTPException(status_code=503, detail="Email sending is not set up on the server.")
    if get_settings().otp_delivery == "console":
        log.warning("DEV MODE (OTP_DELIVERY=console) code for %s [%s]: %s", target, purpose, code)
    else:
        send_sms(target, text)
