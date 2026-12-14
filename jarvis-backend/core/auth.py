import os
import secrets
import smtplib
import sqlite3
import ssl
import hmac
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

load_dotenv()

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "jarvis.db")
JWT_SECRET = os.getenv("JWT_SECRET_KEY", "dev-fallback-secret-change-in-env")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

# Real-time Gmail SMTP settings (loaded from jarvis-backend/.env)
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "JARVIS AI")
OTP_EXPIRE_MINUTES = 10

security = HTTPBearer()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            city TEXT DEFAULT 'Hyderabad',
            gemini_api_key TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS password_resets (
            email TEXT PRIMARY KEY,
            otp TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(user_id: int, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE_HOURS)
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = int(payload.get("sub"))
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, full_name, email, city, gemini_api_key, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return dict(user)
def verify_stored_otp(plain_otp: str, stored_otp: str) -> bool:
    """Verify a submitted 6-digit OTP against a stored plain or bcrypt-hashed OTP."""
    if not plain_otp or not stored_otp:
        return False

    clean_otp = plain_otp.strip()

    # If the stored OTP is bcrypt-hashed (starts with $2a$, $2b$, or $2y$)
    if stored_otp.startswith(("$2a$", "$2b$", "$2y$")):
        return verify_password(clean_otp, stored_otp)

    # Constant-time comparison for plain-text stored OTPs
    return hmac.compare_digest(clean_otp, stored_otp.strip())


def generate_otp() -> str:
    """Generates a cryptographically secure 6-digit OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def send_otp_email(to_email: str, otp: str, purpose: str = "Verification") -> None:
    """Sends a real-time OTP email using Gmail SMTP with an App Password."""
    if not SMTP_USER or not SMTP_PASSWORD:
        raise RuntimeError(
            "SMTP_USER or SMTP_PASSWORD is missing in .env. Add your Gmail address and 16-character App Password."
        )

    msg = EmailMessage()
    msg["Subject"] = f"JARVIS {purpose} Code: {otp}"
    msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_USER}>"
    msg["To"] = to_email
    msg.set_content(
        f"Hello,\n\n"
        f"Your JARVIS {purpose.lower()} code is: {otp}\n\n"
        f"This code expires in {OTP_EXPIRE_MINUTES} minutes. "
        f"If you did not request this, you can safely ignore this email.\n\n"
        f"— JARVIS AI"
    )

    context = ssl.create_default_context()
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=20) as server:
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)


def create_and_send_otp(email: str, purpose: str = "Password Reset") -> str:
    """Generates an OTP, stores it in SQLite, and emails it in real time via Gmail SMTP."""
    clean_email = email.strip().lower()
    otp = generate_otp()
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRE_MINUTES)).isoformat()

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO password_resets (email, otp, expires_at)
        VALUES (?, ?, ?)
        ON CONFLICT(email) DO UPDATE SET otp = excluded.otp, expires_at = excluded.expires_at
        """,
        (clean_email, otp, expires_at),
    )