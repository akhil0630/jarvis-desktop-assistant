import random
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from core.auth import (
    create_access_token,
    get_current_user,
    get_db_connection,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)


class UpdateProfileRequest(BaseModel):
    full_name: str | None = None
    city: str | None = None
    gemini_api_key: str | None = None


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(data: RegisterRequest):
    email = data.email.lower().strip()
    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="Email is already registered")

    pw_hash = hash_password(data.password)
    now = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "INSERT INTO users (full_name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (data.full_name.strip(), email, pw_hash, now),
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()

    token = create_access_token(user_id, email)
    return {
        "message": "Account created successfully",
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user_id, "full_name": data.full_name.strip(), "email": email},
    }


@router.post("/login")
def login_user(data: LoginRequest):
    email = data.email.lower().strip()
    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, full_name, email, password_hash, city FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    conn.close()

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user["id"], user["email"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "city": user["city"],
        },
    }


@router.get("/me")
def fetch_profile(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}


@router.put("/me")
def update_profile(data: UpdateProfileRequest, current_user: dict = Depends(get_current_user)):
    full_name = data.full_name.strip() if data.full_name else current_user["full_name"]
    city = data.city.strip() if data.city else current_user["city"]
    api_key = data.gemini_api_key.strip() if data.gemini_api_key is not None else current_user["gemini_api_key"]

    conn = get_db_connection()
    conn.execute(
        "UPDATE users SET full_name = ?, city = ?, gemini_api_key = ? WHERE id = ?",
        (full_name, city, api_key, current_user["id"]),
    )
    conn.commit()
    conn.close()

    return {
        "message": "Profile updated",
        "user": {
            "id": current_user["id"],
            "full_name": full_name,
            "email": current_user["email"],
            "city": city,
            "gemini_api_key": api_key,
        },
    }


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest):
    email = data.email.lower().strip()
    conn = get_db_connection()
    user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if not user:
        conn.close()
        # Return generic message so attackers cannot enumerate registered emails
        return {"message": "If an account exists for that email, a 6-digit OTP has been sent."}

    otp = f"{random.randint(100000, 999999)}"
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()

    conn.execute(
        "INSERT OR REPLACE INTO password_resets (email, otp, expires_at) VALUES (?, ?, ?)",
        (email, otp, expires_at),
    )
    conn.commit()
    conn.close()

    # Dev-mode output in terminal (can be swapped with SMTP email later)
    print(f"\n[JARVIS AUTH] Password reset OTP for {email}: {otp} (valid 15 min)\n")

    return {"message": "If an account exists for that email, a 6-digit OTP has been sent."}


@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest):
    email = data.email.lower().strip()
    conn = get_db_connection()
    record = conn.execute(
        "SELECT otp, expires_at FROM password_resets WHERE email = ?",
        (email,),
    ).fetchone()

    if not record or record["otp"] != data.otp.strip():
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid OTP code")

    if datetime.now(timezone.utc) > datetime.fromisoformat(record["expires_at"]):
        conn.execute("DELETE FROM password_resets WHERE email = ?", (email,))
        conn.commit()
        conn.close()
        raise HTTPException(status_code=400, detail="OTP has expired. Request a new one.")

    new_hash = hash_password(data.new_password)
    conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (new_hash, email))
    conn.execute("DELETE FROM password_resets WHERE email = ?", (email,))
    conn.commit()
    conn.close()

    return {"message": "Password reset successful. You can now log in."}