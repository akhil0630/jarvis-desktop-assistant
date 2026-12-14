import smtplib
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from core.auth import (
    create_access_token,
    create_and_send_otp,
    get_current_user,
    get_db_connection,
    hash_password,
    verify_password,
    verify_stored_otp,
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
        "user": {
            "id": user_id,
            "full_name": data.full_name.strip(),
            "email": email,
            "city": "Hyderabad",
            "gemini_api_key": "",
        },
    }


@router.post("/login")
def login_user(data: LoginRequest):
    email = data.email.lower().strip()
    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, full_name, email, password_hash, city, gemini_api_key FROM users WHERE email = ?",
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
            "gemini_api_key": user["gemini_api_key"] or "",
        },
    }


@router.get("/me")
def fetch_profile(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}


@router.put("/me")
def update_profile(data: UpdateProfileRequest, current_user: dict = Depends(get_current_user)):
    full_name = data.full_name.strip() if data.full_name else current_user["full_name"]
    city = data.city.strip() if data.city else current_user["city"]
    api_key = (
        data.gemini_api_key.strip()
        if data.gemini_api_key is not None
        else current_user["gemini_api_key"]
    )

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
    conn.close()

    if not user:
        # Generic response prevents email enumeration
        return {"message": "If an account exists for that email, a 6-digit OTP has been sent."}

    try:
        create_and_send_otp(email, purpose="Password Reset")
    except smtplib.SMTPAuthenticationError:
        raise HTTPException(
            status_code=500,
            detail="Gmail SMTP login failed. Verify SMTP_USER and your 16-character App Password in .env.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send OTP email: {str(exc)}",
        )

    return {"message": "If an account exists for that email, a 6-digit OTP has been sent."}


@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest):
    email = data.email.lower().strip()

    if not verify_stored_otp(email, data.otp):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP code")

    new_hash = hash_password(data.new_password)
    conn = get_db_connection()
    conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (new_hash, email))
    conn.commit()
    conn.close()

    return {"message": "Password reset successful. You can now log in."}