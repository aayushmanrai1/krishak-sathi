"""Saves your Gmail sending details in 1_backend_server/.env and sends a test email. The app password is typed hidden and never shown.

Run (in the backend folder):   .venv/bin/python -m app.scripts.set_email            (questions in the Terminal)
                               .venv/bin/python -m app.scripts.set_email --dialog   (small Mac pop-up windows instead)

The test email goes out through the same code the app uses for real codes (app/notify.py: sender name
"Krishak Sathi", checked TLS certificate, English + Nepali email), so if the test arrives, the app's emails work too.
Nothing is saved unless the test email was sent. Restart the app afterwards so it reads the new settings.
"""
import getpass
import re
import smtplib
import subprocess
import sys
from pathlib import Path

from app.config import Settings
from app.notify import code_email, deliver_email, failure_reason

ENV = Path(__file__).resolve().parents[2] / ".env"
KEYS = ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM"]
APP_PASSWORDS_PAGE = "https://myaccount.google.com/apppasswords"
TITLE = "Krishak Sathi email set-up"


def check_address(address: str) -> str | None:
    if not re.fullmatch(r"[^@\s]+@gmail\.com", address):
        return "Please enter a full Gmail address ending with @gmail.com."
    return None


INVISIBLE = {"​", "‌", "‍", "⁠", "﻿"}  # zero-width characters a web page copy can carry


def clean_password(password: str) -> str:
    """Removes every kind of space: Google shows the app password as 'abcd efgh ijkl mnop', and a copy from the page can
    carry non-breaking or zero-width spaces between the groups, not only normal ones."""
    return "".join(ch for ch in password if not ch.isspace() and ch not in INVISIBLE)


def check_password(password: str) -> str | None:
    """None when it looks like a Gmail app password. Otherwise a hint about what was pasted (never the text itself)."""
    if len(password) == 16 and password.isalpha():
        return None
    if not password:
        hint = "Nothing was pasted. In Google's box, select the 16 letters, press Cmd+C, then click in the box here and press Cmd+V."
    elif "@" in password:
        hint = "What you pasted looks like an email address, not the app password. Copy the 16 letters from Google's box."
    elif len(password) == 16:
        hint = "It has 16 characters, but not all are letters. Copy the 16 letters from Google's box again."
    else:
        hint = f"What you pasted has {len(password)} characters (spaces left out); it must be 16 letters."
    return (hint + "\n\nA Gmail app password is exactly 16 letters (Google makes it, you cannot choose it). "
            "If Google's box is already closed, make a new one at myaccount.google.com/apppasswords.")


def test_and_save(address: str, password: str, to: str) -> str | None:
    """Sends the test email; saves the settings only if it went out. Returns None when done, else the problem."""
    settings = Settings(_env_file=None, smtp_host="smtp.gmail.com", smtp_port=587, smtp_user=address,
                        smtp_password=password, smtp_from=address)
    _, text, page = code_email("000000", "login")
    note = "TEST from Krishak Sathi set-up: your email sending works. Users' code emails will look like this (000000 is only a sample).\n\n"
    try:
        deliver_email(settings, to, "Krishak Sathi test", note + text, page)
    except smtplib.SMTPAuthenticationError:
        return ("Gmail refused the login. Check: 2-Step Verification is ON for this Gmail, and you copied the 16-letter "
                "app password (not your normal Gmail password). Nothing was saved.")
    except Exception as error:
        return f"Could not send: {failure_reason(error)} ({type(error).__name__}). Nothing was saved."

    lines = ENV.read_text().splitlines() if ENV.exists() else []
    lines = [l for l in lines if l.split("=", 1)[0].strip() not in KEYS]
    lines += ["SMTP_HOST=smtp.gmail.com", "SMTP_PORT=587", f"SMTP_USER={address}", f"SMTP_PASSWORD={password}", f"SMTP_FROM={address}"]
    ENV.write_text("\n".join(lines) + "\n")
    return None


# ---------- questions in the Terminal ----------

def terminal() -> None:
    address = input("Gmail address to send from (for example yourname@gmail.com): ").strip().lower()
    if problem := check_address(address):
        sys.exit(problem)
    password = clean_password(getpass.getpass("16-letter app password (typing is hidden, spaces are fine): "))
    if problem := check_password(password):
        sys.exit(problem)
    to = input("Send a test email to which address? (press Enter to use the same Gmail): ").strip() or address
    if problem := test_and_save(address, password, to):
        sys.exit(problem)
    root = ENV.parents[1]
    print(f"\nDone. A test email was sent to {to} (check Spam too). Settings saved in 1_backend_server/.env.")
    print("Now restart the app so it reads them:")
    print(f"  bash \"{root}/stop_krishak.sh\" && bash \"{root}/start_krishak.sh\"")


# ---------- the same questions as Mac pop-up windows (osascript) ----------
# The text is passed to AppleScript as arguments (never pasted into the script), and what the person types comes back
# to this program only; the password is never printed.

def _osa(lines: list[str], *args: str) -> str | None:
    """Runs a small AppleScript 'on run argv' block. Returns what it gives back, or None if the person pressed Cancel."""
    cmd = ["osascript"]
    # the window waits up to an hour for an answer (AppleScript would otherwise give up after 2 minutes)
    for line in ["on run argv", "with timeout of 3600 seconds", *lines, "end timeout", "end run"]:
        cmd += ["-e", line]
    done = subprocess.run(cmd + ["--", *args], capture_output=True, text=True)
    if done.returncode != 0:
        if "-128" in done.stderr:
            print("The Cancel button was pressed.")
        else:  # the window closed for another reason; say which (the error never holds what was typed)
            print("The window closed by itself:", done.stderr.strip()[-200:])
        return None
    return done.stdout.rstrip("\n")


def ask_button(message: str, buttons: list[str]) -> str | None:
    quoted = ", ".join(f"item {i + 2} of argv" for i in range(len(buttons)))
    return _osa([f'button returned of (display dialog (item 1 of argv) with title "{TITLE}" buttons {{{quoted}}} '
                 f'default button {len(buttons)})'], message, *buttons)


def ask_text(message: str, hidden: bool = False, default: str = "") -> str | None:
    hide = " with hidden answer" if hidden else ""
    return _osa([f'text returned of (display dialog (item 1 of argv) with title "{TITLE}" default answer (item 2 of argv)'
                 f'{hide} buttons {{"Cancel", "OK"}} default button "OK")'], message, default)


def tell(message: str, ok: bool = True) -> None:
    icon = "note" if ok else "caution"
    _osa([f'display dialog (item 1 of argv) with title "{TITLE}" buttons {{"OK"}} default button "OK" with icon {icon}'], message)


def dialog() -> None:
    while True:
        choice = ask_button(
            "Krishak Sathi needs a Gmail account to send codes to users' email.\n\n"
            "Step 1: get a 16-letter 'app password' from Google.\n"
            "Press 'Open Google page', sign in to the Gmail you want to send from, type the name Krishak Sathi, "
            "press Create and copy the 16 letters.\n\n"
            "(If Google says the page is not available, turn on 2-Step Verification first: Google Account -> Security.)\n\n"
            "When you have copied the 16 letters, press 'I have the 16 letters'.",
            ["Cancel", "Open Google page", "I have the 16 letters"])
        if choice is None or choice == "Cancel":
            print("Cancelled. Nothing was saved.")
            return
        if choice == "Open Google page":
            subprocess.run(["open", APP_PASSWORDS_PAGE])
            continue
        break

    address = ""
    while True:
        address = ask_text("Step 2: the Gmail address you just made the app password for (for example yourname@gmail.com):",
                           default=address)
        if address is None:
            print("Cancelled. Nothing was saved.")
            return
        address = address.strip().lower()
        if not (problem := check_address(address)):
            break
        tell(problem, ok=False)

    while True:
        password = ask_text("Step 3: paste the 16-letter app password here (it stays hidden). Spaces are fine.", hidden=True)
        if password is None:
            print("Cancelled. Nothing was saved.")
            return
        password = clean_password(password)
        if not (problem := check_password(password)):
            break
        tell(problem, ok=False)

    if problem := test_and_save(address, password, address):
        tell(problem + "\n\nYou can run the set-up again.", ok=False)
        print(problem)
        sys.exit(1)
    tell(f"Done! A test email was sent to {address}.\n\nLook in that inbox (and in Spam) for 'Krishak Sathi test'.\n\n"
         "The settings are saved. Claude will now restart the app so users get their codes by email.")
    print(f"Done. A test email was sent to {address[:1]}***@gmail.com. Settings saved in 1_backend_server/.env.")


if __name__ == "__main__":
    dialog() if "--dialog" in sys.argv else terminal()
