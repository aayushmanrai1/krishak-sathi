"""Sign-up, login and 'who am I'.

POST /api/auth/register   create a Farmer or Buyer/Shop Owner account (returns a login token)
POST /api/auth/login      phone or email + password (returns a login token)
GET  /api/me              the logged-in user's own details

Sign-up needs a proof token from the one-time-code step (see routers/otp.py). Status: PROPOSED.
SMS delivery of codes is NOT built (no provider chosen); codes go to the backend log in development.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.auth_schemas import AuthOut, LoginIn, LoginOut, RegisterIn, UserOut
from app.avatar_rules import avatar_key
from app.config import get_settings
from app.database import get_db
from app.deps import account_suspended, get_current_user, get_jwt_secret
from app.otp import ProofError  # noqa: F401
from app.security import LoginThrottle, check_password, create_access_token, hash_password
from app.validators import normalize_identifier

router = APIRouter(prefix="/api", tags=["auth"])
throttle = LoginThrottle(max_failures=5, window_seconds=900)

BAD_LOGIN = "Wrong phone/email or password."


def user_out(doc: dict) -> UserOut:
    return UserOut(
        id=str(doc["_id"]),
        role=doc["role"],
        full_name=doc["full_name"],
        phone=doc["phone"],
        email=doc.get("email"),
        language=doc.get("language", "ne"),
        status=doc["status"],
        created_at=doc["created_at"],
        avatar=avatar_key(doc),
    )


def auth_response(doc: dict) -> AuthOut:
    token = create_access_token(
        str(doc["_id"]), doc["role"], get_jwt_secret(), get_settings().access_token_minutes
    )
    return AuthOut(access_token=token, user=user_out(doc))


@router.post("/auth/register", response_model=AuthOut, status_code=201)
def register(payload: RegisterIn, db: Database = Depends(get_db)):
    get_jwt_secret()  # fail early with a clear message if login is not configured
    from app.routers.otp import peek_proof, use_proof  # imported here: otp.py imports this module

    if peek_proof(payload.proof_token, "register")["target"] != payload.email:  # a mismatch must not use the proof up
        raise HTTPException(status_code=400, detail="The verified email does not match. Please start again.")
    use_proof(db, payload.proof_token, "register")
    now = datetime.now(timezone.utc)
    doc = {
        "role": payload.role,
        "full_name": payload.full_name,
        "phone": payload.phone,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "language": payload.language,
        "status": "active",
        "email_verified": True,
        "phone_verified": False,
        "created_at": now,
        "updated_at": now,
    }
    try:
        doc["_id"] = db.users.insert_one(doc).inserted_id
    except DuplicateKeyError as error:
        pattern = (getattr(error, "details", None) or {}).get("keyPattern", {})
        which = "email address" if "email" in pattern else "phone number"
        raise HTTPException(status_code=409, detail=f"This {which} is already registered.")
    return auth_response(doc)


def finish_login(user: dict, db: Database, remember: bool) -> LoginOut:
    result = LoginOut(**auth_response(user).model_dump())
    if remember:
        from app.routers.otp import issue_remember_token

        result.remember_token = issue_remember_token(db, user["_id"])
    return result


def _login(identifier: str, password: str, db: Database, remember: bool = False, allow_code_step: bool = True) -> LoginOut:
    get_jwt_secret()
    try:
        kind, value = normalize_identifier(identifier)
    except ValueError:
        raise HTTPException(status_code=401, detail=BAD_LOGIN)

    key = f"{kind}:{value}"
    if throttle.is_blocked(key):
        raise HTTPException(status_code=429, detail="Too many wrong attempts. Try again in 15 minutes.")

    user = db.users.find_one({kind: value})
    ok = check_password(password, user["password_hash"] if user else None)
    if not user or not ok:
        throttle.record_failure(key)
        raise HTTPException(status_code=401, detail=BAD_LOGIN)
    if user.get("status") == "suspended":
        raise account_suspended(403)
    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="This account is not active.")

    throttle.reset(key)
    # The emailed login code is asked only when LOGIN_EMAIL_CODE is on (off by default since 3 Dec 2026):
    # sign-up, forgot password and change number always need a code; a normal login needs only the right password.
    code_step = bool(user.get("email")) and get_settings().login_email_code
    if code_step and not allow_code_step:
        raise HTTPException(status_code=403, detail="This account needs an emailed code at login. Please log in from the app.")
    if code_step:
        # password is right; now ask for the code that was just emailed (this proves the email is genuine and the person has it)
        from app.otp import create_proof
        from app.routers.otp import issue_code

        sent = issue_code(db, "login", "email", user["email"], user_id=str(user["_id"]))
        challenge = create_proof("login", user["email"], get_jwt_secret(), str(user["_id"]), minutes=10)
        return LoginOut(two_step_required=True, challenge_token=challenge, sent_to=sent.sent_to)
    return finish_login(user, db, remember)


@router.post("/auth/login", response_model=LoginOut)
def login(payload: LoginIn, db: Database = Depends(get_db)):
    """Used by the mobile app (JSON)."""
    return _login(payload.identifier, payload.password, db, payload.remember)


@router.post("/auth/token", include_in_schema=True)
def login_form(form: OAuth2PasswordRequestForm = Depends(), db: Database = Depends(get_db)):
    """Used by the Authorize button on /docs. Put your phone number or email in 'username'."""
    result = _login(form.username, form.password, db, allow_code_step=False)
    if result.two_step_required:
        raise HTTPException(status_code=403, detail="This account needs an emailed code at login. Please log in from the app.")
    return {"access_token": result.access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)):
    return user_out(user)
