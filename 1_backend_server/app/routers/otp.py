"""One-time codes, password reset, change of phone number, remember-me. STATUS: PROPOSED.

POST /api/auth/otp/request     ask for a code (sign-up or forgot password)
POST /api/auth/otp/verify      check the code -> short-lived proof token (works once)
POST /api/auth/password/reset  new password using the proof token
POST /api/auth/remember        swap a remember-me token for a fresh login (the old token stops working)
POST /api/auth/logout          forget this device
POST /api/me/phone/otp         (logged in) send a code to the NEW number
POST /api/me/phone/verify      (logged in) check the code -> proof token
PUT  /api/me/phone             (logged in) change the number (needs the password too)
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app import otp
from app.config import get_settings
from app.database import get_db
from app.deps import account_suspended, get_current_user, get_jwt_secret
from app.notify import send_code
from app.otp_schemas import (
    EmailAddIn, EmailOtpIn, EmailVerifyIn, LoginCodeIn, OtpRequestIn, OtpSentOut, OtpVerifyIn, PasswordResetIn, PhoneChangeIn, PhoneOtpIn, PhoneVerifyIn, ProofOut,
    RememberIn,
)
from app.auth_schemas import LoginOut
from app.routers.auth import auth_response, finish_login, throttle
from app.security import check_password, hash_password
from app.validators import normalize_identifier, normalize_phone

router = APIRouter(prefix="/api", tags=["security"])

GENERIC_SENT = "If this number or email is registered, a code has been sent."
BAD_CODE = "The code is wrong or has expired."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _clean_target(purpose: str, identifier: str) -> tuple[str, str]:
    try:
        kind, value = normalize_identifier(identifier)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    if purpose == "register" and kind != "email":
        raise HTTPException(status_code=422, detail="Enter your email address.")
    return kind, value


def issue_code(db: Database, purpose: str, kind: str, target: str, user_id=None, deliver: bool = True, show_to: bool = True) -> OtpSentOut:
    """Applies the resend and hourly limits, stores a hash of a new code and sends it."""
    secret = get_jwt_secret()
    stamp = _now()
    last = db.otps.find_one({"purpose": purpose, "target": target}, sort=[("created_at", -1)])
    if last and (stamp - last["created_at"]).total_seconds() < otp.RESEND_SECONDS:
        raise HTTPException(status_code=429, detail=f"Please wait {otp.RESEND_SECONDS} seconds before asking for another code.")
    if db.otps.count_documents({"purpose": purpose, "target": target, "created_at": {"$gt": stamp - timedelta(hours=1)}}) >= otp.MAX_CODES_PER_HOUR:
        raise HTTPException(status_code=429, detail="Too many codes were requested. Please try again after an hour.")
    code = otp.new_code()
    new_id = db.otps.insert_one({
        "purpose": purpose, "target": target, "kind": kind, "user_id": user_id,
        "code_hash": otp.hash_code(code, purpose, target, secret), "attempts": 0, "consumed": False,
        "sent": deliver, "created_at": stamp, "expires_at": stamp + timedelta(minutes=otp.CODE_TTL_MINUTES),
        "delete_at": stamp + timedelta(hours=2),
    }).inserted_id
    if deliver:
        try:
            send_code(kind, target, code, purpose)
        except HTTPException:
            # The code never arrived, so it must not count towards the 60-second wait or the hourly limit,
            # and an earlier code that did arrive keeps working.
            db.otps.delete_one({"_id": new_id})
            raise
    # only the newest code works
    db.otps.update_many({"purpose": purpose, "target": target, "consumed": False, "_id": {"$ne": new_id}},
                        {"$set": {"consumed": True}})
    return OtpSentOut(message=GENERIC_SENT, sent_to=otp.mask_target(target) if show_to else None,
                      resend_after_seconds=otp.RESEND_SECONDS, expires_in_minutes=otp.CODE_TTL_MINUTES)


def check_code(db: Database, purpose: str, target: str, code: str, user_id=None) -> None:
    """Raises 400 unless the code is right. Five wrong tries cancel the code."""
    secret = get_jwt_secret()
    query = {"purpose": purpose, "target": target, "consumed": False, "sent": True, "expires_at": {"$gt": _now()}}
    if user_id is not None:
        query["user_id"] = user_id
    doc = db.otps.find_one(query, sort=[("created_at", -1)])
    if not doc:
        raise HTTPException(status_code=400, detail=BAD_CODE)
    if not otp.code_matches(code, doc["code_hash"], purpose, target, secret):
        tries = doc["attempts"] + 1
        db.otps.update_one({"_id": doc["_id"]}, {"$set": {"attempts": tries, "consumed": tries >= otp.MAX_WRONG_TRIES}})
        left = otp.MAX_WRONG_TRIES - tries
        raise HTTPException(status_code=400, detail=BAD_CODE + (f" {left} tries left." if left > 0 else " Please ask for a new code."))
    done = db.otps.update_one({"_id": doc["_id"], "consumed": False}, {"$set": {"consumed": True}})
    if done.modified_count != 1:  # used in the same moment by another request
        raise HTTPException(status_code=400, detail=BAD_CODE)


def peek_proof(token: str, purpose: str) -> dict:
    """Reads a proof token WITHOUT using it up (so a mismatch does not waste it)."""
    try:
        return otp.read_proof(token, purpose, get_jwt_secret())
    except otp.ProofError:
        raise HTTPException(status_code=400, detail="This step has expired. Please start again.")


def use_proof(db: Database, token: str, purpose: str) -> dict:
    """Reads a proof token and marks it used, so it works only once."""
    payload = peek_proof(token, purpose)
    try:
        db.used_proofs.insert_one({"_id": payload["jti"], "created_at": _now()})
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="This step was already used. Please start again.")
    return payload


def _proof_out(purpose: str, target: str, user_id: str | None = None) -> ProofOut:
    return ProofOut(proof_token=otp.create_proof(purpose, target, get_jwt_secret(), user_id), expires_in_minutes=otp.PROOF_MINUTES)


def revoke_remember_tokens(db: Database, user_id) -> None:
    db.remember_tokens.delete_many({"user_id": user_id})


# ---------------- sign-up and forgot password ----------------
def _reset_delivery(db: Database, kind: str, value: str):
    """Forgot password: the code goes to the email on file when there is one, otherwise to the phone number typed.
    Returns (user or None, kind and address the code is sent to)."""
    user = db.users.find_one({kind: value, "status": "active"})
    if user and user.get("email"):
        return user, "email", user["email"]
    return user, kind, value


@router.post("/auth/otp/request", response_model=OtpSentOut)
def request_code(payload: OtpRequestIn, db: Database = Depends(get_db)):
    kind, target = _clean_target(payload.purpose, payload.identifier)
    if payload.purpose == "register":
        if db.users.find_one({"email": target}):
            raise HTTPException(status_code=409, detail="This email is already registered. Try logging in.")
        return issue_code(db, "register", "email", target)
    # forgot password: the answer is the same whether or not the account exists
    user, d_kind, d_target = _reset_delivery(db, kind, target)
    return issue_code(db, "reset", d_kind, d_target, user_id=str(user["_id"]) if user else None,
                      deliver=user is not None, show_to=False)


@router.post("/auth/otp/verify", response_model=ProofOut)
def verify_code(payload: OtpVerifyIn, db: Database = Depends(get_db)):
    kind, target = _clean_target(payload.purpose, payload.identifier)
    if payload.purpose == "reset":
        _, _, code_target = _reset_delivery(db, kind, target)
    else:
        code_target = target
    check_code(db, payload.purpose, code_target, payload.code)
    return _proof_out(payload.purpose, target)


@router.post("/auth/password/reset")
def reset_password(payload: PasswordResetIn, db: Database = Depends(get_db)):
    proof = use_proof(db, payload.proof_token, "reset")
    kind = "email" if "@" in proof["target"] else "phone"
    user = db.users.find_one({kind: proof["target"], "status": "active"})
    if not user:
        raise HTTPException(status_code=400, detail="This step has expired. Please start again.")
    db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": _now()}})
    revoke_remember_tokens(db, user["_id"])  # every device must log in again
    throttle.reset(f"{kind}:{proof['target']}")
    return {"ok": True, "message": "Your password was changed. Please log in."}


# ---------------- change phone number ----------------
@router.post("/me/phone/otp", response_model=OtpSentOut)
def phone_otp(payload: PhoneOtpIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    if payload.phone == user["phone"]:
        raise HTTPException(status_code=422, detail="This is already your number.")
    if db.users.find_one({"phone": payload.phone}):
        raise HTTPException(status_code=409, detail="This phone number is already registered.")
    if user.get("email"):  # the code goes to the email on the account (no SMS needed)
        return issue_code(db, "change_phone", "email", user["email"], user_id=str(user["_id"]))
    return issue_code(db, "change_phone", "phone", payload.phone, user_id=str(user["_id"]))


@router.post("/me/phone/verify", response_model=ProofOut)
def phone_verify(payload: PhoneVerifyIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    check_code(db, "change_phone", user.get("email") or payload.phone, payload.code, user_id=str(user["_id"]))
    return _proof_out("change_phone", payload.phone, str(user["_id"]))


@router.put("/me/phone")
def change_phone(payload: PhoneChangeIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    key = f"pw:{user['_id']}"
    if throttle.is_blocked(key):
        raise HTTPException(status_code=429, detail="Too many wrong attempts. Try again in 15 minutes.")
    if not check_password(payload.password, user.get("password_hash")):
        throttle.record_failure(key)
        raise HTTPException(status_code=403, detail="Wrong password.")
    if peek_proof(payload.proof_token, "change_phone").get("uid") != str(user["_id"]):
        raise HTTPException(status_code=403, detail="This code was not issued for your account.")
    proof = use_proof(db, payload.proof_token, "change_phone")
    new_phone = normalize_phone(proof["target"])
    try:
        db.users.update_one({"_id": user["_id"]}, {"$set": {"phone": new_phone, "updated_at": _now()}})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="This phone number is already registered.")
    revoke_remember_tokens(db, user["_id"])
    throttle.reset(key)
    return {"ok": True, "phone": new_phone}


# ---------------- add an email to an account that has none ----------------
@router.post("/me/email/otp", response_model=OtpSentOut)
def email_otp(payload: EmailOtpIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    if user.get("email"):
        raise HTTPException(status_code=409, detail="Your account already has an email address.")
    if db.users.find_one({"email": payload.email}):
        raise HTTPException(status_code=409, detail="This email is already used by another account.")
    return issue_code(db, "add_email", "email", payload.email, user_id=str(user["_id"]))


@router.post("/me/email/verify", response_model=ProofOut)
def email_verify(payload: EmailVerifyIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    check_code(db, "add_email", payload.email, payload.code, user_id=str(user["_id"]))
    return _proof_out("add_email", payload.email, str(user["_id"]))


@router.put("/me/email")
def add_email(payload: EmailAddIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    if user.get("email"):
        raise HTTPException(status_code=409, detail="Your account already has an email address.")
    key = f"pw:{user['_id']}"
    if throttle.is_blocked(key):
        raise HTTPException(status_code=429, detail="Too many wrong attempts. Try again in 15 minutes.")
    if not check_password(payload.password, user.get("password_hash")):
        throttle.record_failure(key)
        raise HTTPException(status_code=403, detail="Wrong password.")
    if peek_proof(payload.proof_token, "add_email").get("uid") != str(user["_id"]):
        raise HTTPException(status_code=403, detail="This code was not issued for your account.")
    proof = use_proof(db, payload.proof_token, "add_email")
    try:
        db.users.update_one({"_id": user["_id"], "email": {"$exists": False}},
                            {"$set": {"email": proof["target"], "email_verified": True, "updated_at": _now()}})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="This email is already used by another account.")
    throttle.reset(key)
    return {"ok": True, "email": proof["target"]}


# ---------------- second step of login (code emailed after the password) ----------------
@router.post("/auth/login/verify", response_model=LoginOut)
def login_second_step(payload: LoginCodeIn, db: Database = Depends(get_db)):
    try:
        proof = otp.read_proof(payload.challenge_token, "login", get_jwt_secret())
    except otp.ProofError:
        raise HTTPException(status_code=400, detail="This step has expired. Please log in again.")
    check_code(db, "login", proof["target"], payload.code, user_id=proof.get("uid"))
    use_proof(db, payload.challenge_token, "login")  # the challenge works once
    from bson import ObjectId

    user = db.users.find_one({"_id": ObjectId(proof["uid"])})
    if user and user.get("status") == "suspended":
        raise account_suspended()
    if not user or user.get("status") != "active":
        raise HTTPException(status_code=401, detail="Please log in again.")
    return finish_login(user, db, payload.remember)


# ---------------- remember me ----------------
def issue_remember_token(db: Database, user_id) -> str:
    token = otp.new_remember_token()
    stamp = _now()
    db.remember_tokens.insert_one({
        "user_id": user_id, "token_hash": otp.hash_remember_token(token), "created_at": stamp,
        "expires_at": stamp + timedelta(days=otp.REMEMBER_DAYS),
    })
    old = list(db.remember_tokens.find({"user_id": user_id}, {"_id": 1}).sort("created_at", -1).skip(otp.MAX_REMEMBER_TOKENS))
    if old:
        db.remember_tokens.delete_many({"_id": {"$in": [d["_id"] for d in old]}})
    return token


@router.post("/auth/remember")
def use_remember_token(payload: RememberIn, db: Database = Depends(get_db)):
    doc = db.remember_tokens.find_one_and_delete({"token_hash": otp.hash_remember_token(payload.remember_token)})
    if not doc or doc["expires_at"] <= _now():
        raise HTTPException(status_code=401, detail="Please log in again.")
    user = db.users.find_one({"_id": doc["user_id"]})
    if user and user.get("status") == "suspended":
        raise account_suspended()
    if not user or user.get("status") != "active":
        raise HTTPException(status_code=401, detail="Please log in again.")
    result = auth_response(user)
    result.remember_token = issue_remember_token(db, user["_id"])  # a new token each time
    return result


@router.post("/auth/logout")
def logout(payload: RememberIn, db: Database = Depends(get_db)):
    db.remember_tokens.delete_one({"token_hash": otp.hash_remember_token(payload.remember_token)})
    return {"ok": True}
