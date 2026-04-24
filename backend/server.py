from dotenv import load_dotenv
load_dotenv()

import os
import bcrypt
import jwt
import httpx
import json
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional
from bson import ObjectId
from fastapi import FastAPI, HTTPException, Request, Response, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from motor.motor_asyncio import AsyncIOMotorClient
from cryptography.fernet import Fernet
import base64
import hashlib

# ─── App Setup ───
app = FastAPI(title="Google Review Inbox API")

FRONTEND_URL = os.environ.get("APP_URL", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Database ───
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "google_review_inbox")
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# ─── Encryption ───
def get_fernet():
    key = os.environ.get("ENCRYPTION_KEY", "review-inbox-encryption-key-32ch")
    key_bytes = hashlib.sha256(key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key_bytes))

def encrypt_token(token: str) -> str:
    return get_fernet().encrypt(token.encode()).decode()

def decrypt_token(encrypted: str) -> str:
    return get_fernet().decrypt(encrypted.encode()).decode()

# ─── Auth Helpers ───
JWT_ALGORITHM = "HS256"

def get_jwt_secret():
    return os.environ.get("JWT_SECRET", "review-inbox-jwt-secret-key-2024")

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))

def create_access_token(user_id: str, email: str) -> str:
    payload = {"sub": user_id, "email": email, "exp": datetime.now(timezone.utc) + timedelta(hours=24), "type": "access"}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=7), "type": "refresh"}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    # Check session_token (Google Auth) first
    session_token = request.cookies.get("session_token")
    if not session_token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            session_token = auth_header[7:]

    # Try session_token auth (Emergent Google Auth)
    if session_token:
        session = await db.user_sessions.find_one({"session_token": session_token})
        if session:
            expires_at = session.get("expires_at")
            if isinstance(expires_at, str):
                expires_at = datetime.fromisoformat(expires_at)
            if expires_at and expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at and expires_at > datetime.now(timezone.utc):
                user = await db.users.find_one({"user_id": session["user_id"]})
                if user:
                    user["_id"] = user.get("user_id", str(user["_id"]))
                    user.pop("password_hash", None)
                    return user

    # Try JWT access_token auth
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Giriş yapmanız gerekiyor")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Geçersiz token tipi")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token süresi dolmuş")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz token")

# ─── Pydantic Models ───
class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str

class LoginRequest(BaseModel):
    email: str
    password: str

class BrandSettingsUpdate(BaseModel):
    business_name: Optional[str] = None
    tone_of_voice: Optional[str] = None
    signature_text: Optional[str] = None
    default_language: Optional[str] = "tr"
    reply_rules_json: Optional[dict] = None

class ReplyUpdate(BaseModel):
    reply_text: str

class LocationConnect(BaseModel):
    location_ids: list[str]

class PushTokenRequest(BaseModel):
    platform: str
    push_token: str
    device_label: Optional[str] = None

# ─── Startup ───
@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.reviews.create_index([("user_id", 1), ("location_id", 1)])
    await db.reviews.create_index("google_review_name", unique=True, sparse=True)
    await db.device_tokens.create_index([("user_id", 1), ("push_token", 1)])
    await db.user_sessions.create_index("session_token")
    await db.user_sessions.create_index("user_id")
    await seed_admin()
    await seed_demo_data()

async def seed_admin():
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    existing = await db.users.find_one({"email": admin_email})
    if existing is None:
        hashed = hash_password(admin_password)
        await db.users.insert_one({
            "email": admin_email,
            "password_hash": hashed,
            "full_name": "Admin Kullanıcı",
            "role": "admin",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        })

async def seed_demo_data():
    admin = await db.users.find_one({"email": "admin@example.com"})
    if not admin:
        return
    uid = str(admin["_id"])

    existing_loc = await db.locations.find_one({"user_id": uid})
    if existing_loc:
        return

    loc1_id = str(ObjectId())
    loc2_id = str(ObjectId())
    locations = [
        {
            "_id": ObjectId(loc1_id),
            "user_id": uid,
            "business_account_id": "demo_account_1",
            "google_location_name": "locations/demo-cafe-istanbul",
            "title": "Istanbul Cafe & Bistro",
            "address": "Beyoğlu, İstanbul",
            "phone": "+90 212 555 0001",
            "is_connected": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "_id": ObjectId(loc2_id),
            "user_id": uid,
            "business_account_id": "demo_account_1",
            "google_location_name": "locations/demo-restaurant-ankara",
            "title": "Ankara Lezzet Durağı",
            "address": "Çankaya, Ankara",
            "phone": "+90 312 555 0002",
            "is_connected": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
    ]
    await db.locations.insert_many(locations)

    reviews_data = [
        {
            "user_id": uid, "location_id": loc1_id,
            "google_review_name": "reviews/demo-1",
            "reviewer_name": "Mehmet Yılmaz",
            "reviewer_profile_photo_url": "",
            "star_rating": 5, "comment": "Harika bir mekan! Kahveleri muhteşem, personel çok ilgili. Kesinlikle tavsiye ederim.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(hours=2),
            "has_reply": False, "current_reply_text": None,
            "sentiment_label": "positive", "urgency_label": "low",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc1_id,
            "google_review_name": "reviews/demo-2",
            "reviewer_name": "Ayşe Kaya",
            "reviewer_profile_photo_url": "",
            "star_rating": 1, "comment": "Çok kötü deneyim yaşadık. Yemekler soğuk geldi, garson ilgisizdi. 45 dakika bekledik. Bir daha gelmeyiz.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(hours=1),
            "has_reply": False, "current_reply_text": None,
            "sentiment_label": "complaint", "urgency_label": "high",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc1_id,
            "google_review_name": "reviews/demo-3",
            "reviewer_name": "Ali Demir",
            "reviewer_profile_photo_url": "",
            "star_rating": 4, "comment": "Güzel mekan, atmosfer çok iyi. Sadece fiyatlar biraz yüksek. Ama kalite için ödemeye değer.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(days=1),
            "has_reply": True,
            "current_reply_text": "Değerli yorumunuz için teşekkür ederiz Ali Bey. Sizleri tekrar ağırlamaktan mutluluk duyarız!",
            "sentiment_label": "positive", "urgency_label": "low",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc1_id,
            "google_review_name": "reviews/demo-4",
            "reviewer_name": "Fatma Şahin",
            "reviewer_profile_photo_url": "",
            "star_rating": 2, "comment": "Beklentilerimi karşılamadı. Servis yavaştı ve sipariş yanlış geldi.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(hours=5),
            "has_reply": False, "current_reply_text": None,
            "sentiment_label": "complaint", "urgency_label": "high",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc2_id,
            "google_review_name": "reviews/demo-5",
            "reviewer_name": "Emre Öztürk",
            "reviewer_profile_photo_url": "",
            "star_rating": 5, "comment": "Ankara'nın en iyi restoranlarından biri. Lezzetler harika, sunum mükemmel!",
            "review_create_time": datetime.now(timezone.utc) - timedelta(hours=3),
            "has_reply": False, "current_reply_text": None,
            "sentiment_label": "positive", "urgency_label": "low",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc2_id,
            "google_review_name": "reviews/demo-6",
            "reviewer_name": "Zeynep Arslan",
            "reviewer_profile_photo_url": "",
            "star_rating": 3, "comment": "Ortalama bir deneyim. Yemekler fena değildi ama özel bir şey de yoktu.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(days=2),
            "has_reply": True,
            "current_reply_text": "Geri bildiriminiz için teşekkür ederiz Zeynep Hanım. Deneyiminizi iyileştirmek için çalışıyoruz.",
            "sentiment_label": "neutral", "urgency_label": "medium",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc2_id,
            "google_review_name": "reviews/demo-7",
            "reviewer_name": "Burak Çelik",
            "reviewer_profile_photo_url": "",
            "star_rating": 1, "comment": "Rezalet! Yemekte yabancı cisim çıktı. Hijyen konusunda ciddi sorunlar var. Sağlık müdürlüğüne şikayet edeceğim.",
            "review_create_time": datetime.now(timezone.utc) - timedelta(minutes=30),
            "has_reply": False, "current_reply_text": None,
            "sentiment_label": "urgent", "urgency_label": "high",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        },
        {
            "user_id": uid, "location_id": loc1_id,
            "google_review_name": "reviews/demo-8",
            "reviewer_name": "Selin Yıldız",
            "reviewer_profile_photo_url": "",
            "star_rating": 5, "comment": "Doğum günümü burada kutladık ve harika bir akşam geçirdik. Personel sürpriz pasta bile hazırlamış. Çok teşekkürler!",
            "review_create_time": datetime.now(timezone.utc) - timedelta(days=3),
            "has_reply": True,
            "current_reply_text": "Doğum gününüzü bizimle kutlamanızdan çok mutlu olduk Selin Hanım! Sizi tekrar ağırlamak isteriz.",
            "sentiment_label": "positive", "urgency_label": "low",
            "synced_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc), "updated_at": datetime.now(timezone.utc)
        }
    ]
    await db.reviews.insert_many(reviews_data)

    await db.brand_settings.insert_one({
        "user_id": uid,
        "business_name": "Istanbul Cafe & Bistro",
        "tone_of_voice": "Samimi ve profesyonel",
        "signature_text": "Istanbul Cafe & Bistro Ekibi",
        "default_language": "tr",
        "reply_rules_json": {"max_length": 300, "always_thank": True},
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    })

# ─── Health ───
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "Google Review Inbox API"}

# ─── Auth Endpoints ───
@app.post("/api/auth/register")
async def register(req: RegisterRequest, response: Response):
    email = req.email.lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Bu e-posta adresi zaten kayıtlı")
    hashed = hash_password(req.password)
    user_doc = {
        "email": email,
        "password_hash": hashed,
        "full_name": req.full_name,
        "role": "user",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return {"id": user_id, "email": email, "full_name": req.full_name, "role": "user", "token": access_token}

@app.post("/api/auth/login")
async def login(req: LoginRequest, response: Response, request: Request):
    email = req.email.lower().strip()
    ip = request.client.host if request.client else "unknown"
    identifier = f"{ip}:{email}"
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    if attempt and attempt.get("count", 0) >= 5:
        lockout_until = attempt.get("locked_until")
        if lockout_until:
            if isinstance(lockout_until, str):
                lockout_until = datetime.fromisoformat(lockout_until)
            if lockout_until.tzinfo is None:
                lockout_until = lockout_until.replace(tzinfo=timezone.utc)
            if lockout_until > datetime.now(timezone.utc):
                raise HTTPException(status_code=429, detail="Çok fazla başarısız deneme. 15 dakika sonra tekrar deneyin.")
        await db.login_attempts.delete_one({"identifier": identifier})

    user = await db.users.find_one({"email": email})
    if not user or not verify_password(req.password, user["password_hash"]):
        await db.login_attempts.update_one(
            {"identifier": identifier},
            {"$inc": {"count": 1}, "$set": {"locked_until": datetime.now(timezone.utc) + timedelta(minutes=15)}},
            upsert=True
        )
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")
    await db.login_attempts.delete_one({"identifier": identifier})
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return {
        "id": user_id, "email": user["email"],
        "full_name": user.get("full_name", ""), "role": user.get("role", "user"),
        "token": access_token
    }

@app.post("/api/auth/logout")
async def logout(request: Request, response: Response):
    # Clear session_token if present
    session_token = request.cookies.get("session_token")
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    response.delete_cookie("session_token", path="/")
    return {"message": "Çıkış yapıldı"}

@app.get("/api/auth/me")
async def me(request: Request):
    user = await get_current_user(request)
    return user

@app.post("/api/auth/refresh")
async def refresh_token(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token bulunamadı")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Geçersiz token tipi")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
        user_id = str(user["_id"])
        new_access = create_access_token(user_id, user["email"])
        response.set_cookie(key="access_token", value=new_access, httponly=True, secure=False, samesite="lax", max_age=86400, path="/")
        return {"message": "Token yenilendi"}
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz refresh token")

# ─── Emergent Google Auth ───
import uuid

class GoogleSessionRequest(BaseModel):
    session_id: str

@app.post("/api/auth/google/session")
async def google_auth_session(req: GoogleSessionRequest, response: Response):
    """Exchange Emergent Auth session_id for user session."""
    try:
        print(f"[GOOGLE AUTH] Received session_id: {req.session_id[:20]}...")
        async with httpx.AsyncClient(timeout=15.0) as hc:
            resp = await hc.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": req.session_id}
            )
        print(f"[GOOGLE AUTH] Emergent Auth response: status={resp.status_code}, body={resp.text[:300]}")
        if resp.status_code != 200:
            raise HTTPException(status_code=401, detail=f"Google oturum doğrulanamadı: {resp.text[:200]}")
        data = resp.json()
        email = data.get("email", "").lower().strip()
        name = data.get("name", "")
        picture = data.get("picture", "")
        session_token = data.get("session_token", "")
        if not email or not session_token:
            raise HTTPException(status_code=400, detail="Geçersiz oturum verisi")
        # Find or create user
        existing = await db.users.find_one({"email": email})
        if existing:
            user_id = existing.get("user_id") or str(existing["_id"])
            # Update user info
            await db.users.update_one(
                {"email": email},
                {"$set": {
                    "full_name": name or existing.get("full_name", ""),
                    "picture": picture,
                    "updated_at": datetime.now(timezone.utc)
                }}
            )
            if not existing.get("user_id"):
                await db.users.update_one({"email": email}, {"$set": {"user_id": user_id}})
        else:
            user_id = f"user_{uuid.uuid4().hex[:12]}"
            await db.users.insert_one({
                "user_id": user_id,
                "email": email,
                "full_name": name,
                "picture": picture,
                "role": "user",
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            })
        # Store session
        await db.user_sessions.delete_many({"user_id": user_id})
        await db.user_sessions.insert_one({
            "user_id": user_id,
            "session_token": session_token,
            "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
            "created_at": datetime.now(timezone.utc)
        })
        # Set cookie
        response.set_cookie(
            key="session_token", value=session_token,
            httponly=True, secure=True, samesite="none",
            max_age=604800, path="/"
        )
        user_data = await db.users.find_one({"email": email}, {"_id": 0, "password_hash": 0})
        return user_data or {"user_id": user_id, "email": email, "full_name": name, "role": "user"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Google oturum hatası: {str(e)}")

# ─── Google Business Profile OAuth ───
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI", "")
GOOGLE_SCOPES = "https://www.googleapis.com/auth/business.manage"

@app.get("/api/google/oauth/start")
async def google_oauth_start(request: Request):
    user = await get_current_user(request)
    state = secrets.token_urlsafe(32)
    await db.oauth_states.insert_one({
        "state": state, "user_id": user["_id"],
        "created_at": datetime.now(timezone.utc),
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)
    })
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={GOOGLE_CLIENT_ID}&redirect_uri={GOOGLE_REDIRECT_URI}"
        f"&response_type=code&scope={GOOGLE_SCOPES}&access_type=offline"
        f"&prompt=consent&state={state}"
    )
    return {"auth_url": auth_url}

@app.get("/api/google/oauth/callback")
async def google_oauth_callback(code: str = "", state: str = ""):
    oauth_state = await db.oauth_states.find_one({"state": state})
    if not oauth_state:
        raise HTTPException(status_code=400, detail="Geçersiz OAuth durumu")
    if oauth_state["expires_at"] < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="OAuth süresi dolmuş")
    user_id = oauth_state["user_id"]
    await db.oauth_states.delete_one({"state": state})
    try:
        async with httpx.AsyncClient() as hc:
            token_resp = await hc.post("https://oauth2.googleapis.com/token", data={
                "code": code, "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GOOGLE_REDIRECT_URI, "grant_type": "authorization_code"
            })
        if token_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Google token alınamadı")
        tokens = token_resp.json()
        access_token = tokens.get("access_token", "")
        refresh_token = tokens.get("refresh_token", "")
        expires_in = tokens.get("expires_in", 3600)
        async with httpx.AsyncClient() as hc:
            info_resp = await hc.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
        google_email = info_resp.json().get("email", "unknown") if info_resp.status_code == 200 else "unknown"
        conn_id = str(ObjectId())
        await db.google_connections.update_one(
            {"user_id": str(user_id)},
            {"$set": {
                "google_account_email": google_email,
                "access_token_encrypted": encrypt_token(access_token),
                "refresh_token_encrypted": encrypt_token(refresh_token) if refresh_token else "",
                "token_expiry_at": datetime.now(timezone.utc) + timedelta(seconds=expires_in),
                "scopes": GOOGLE_SCOPES,
                "updated_at": datetime.now(timezone.utc)
            }, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
            upsert=True
        )
        return {"message": "Google hesabı bağlandı", "email": google_email}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Google bağlantı hatası: {str(e)}")

@app.get("/api/google/accounts")
async def google_accounts(request: Request):
    user = await get_current_user(request)
    connections = []
    async for conn in db.google_connections.find({"user_id": user["_id"]}, {"_id": 0, "access_token_encrypted": 0, "refresh_token_encrypted": 0}):
        connections.append(conn)
    return {"accounts": connections}

@app.get("/api/google/locations")
async def google_locations(request: Request):
    user = await get_current_user(request)
    locations = []
    async for loc in db.locations.find({"user_id": user["_id"]}):
        loc["_id"] = str(loc["_id"])
        locations.append(loc)
    return {"locations": locations}

# ─── Locations ───
@app.post("/api/locations/connect")
async def connect_locations(req: LocationConnect, request: Request):
    user = await get_current_user(request)
    for loc_id in req.location_ids:
        await db.locations.update_one(
            {"_id": ObjectId(loc_id), "user_id": user["_id"]},
            {"$set": {"is_connected": True, "updated_at": datetime.now(timezone.utc)}}
        )
    return {"message": f"{len(req.location_ids)} konum bağlandı"}

# ─── Reviews ───
@app.get("/api/reviews")
async def list_reviews(
    request: Request,
    filter: str = "all",
    location_id: Optional[str] = None,
    page: int = 1,
    limit: int = 20
):
    user = await get_current_user(request)
    query = {"user_id": user["_id"]}

    if location_id:
        query["location_id"] = location_id
    if filter == "unanswered":
        query["has_reply"] = False
    elif filter == "low_rating":
        query["star_rating"] = {"$lte": 2}
    elif filter == "recent":
        query["review_create_time"] = {"$gte": datetime.now(timezone.utc) - timedelta(days=7)}

    skip = (page - 1) * limit
    total = await db.reviews.count_documents(query)
    reviews = []
    cursor = db.reviews.find(query).sort("review_create_time", -1).skip(skip).limit(limit)
    async for rev in cursor:
        rev["_id"] = str(rev["_id"])
        loc = await db.locations.find_one({"_id": ObjectId(rev["location_id"])}) if rev.get("location_id") else None
        rev["location_title"] = loc["title"] if loc else "Bilinmeyen Konum"
        if rev.get("review_create_time"):
            rev["review_create_time"] = rev["review_create_time"].isoformat()
        if rev.get("synced_at"):
            rev["synced_at"] = rev["synced_at"].isoformat()
        if rev.get("created_at"):
            rev["created_at"] = rev["created_at"].isoformat()
        if rev.get("updated_at"):
            rev["updated_at"] = rev["updated_at"].isoformat()
        reviews.append(rev)

    return {"reviews": reviews, "total": total, "page": page, "limit": limit}

@app.get("/api/reviews/{review_id}")
async def get_review(review_id: str, request: Request):
    user = await get_current_user(request)
    rev = await db.reviews.find_one({"_id": ObjectId(review_id), "user_id": user["_id"]})
    if not rev:
        raise HTTPException(status_code=404, detail="Yorum bulunamadı")
    rev["_id"] = str(rev["_id"])
    loc = await db.locations.find_one({"_id": ObjectId(rev["location_id"])}) if rev.get("location_id") else None
    rev["location_title"] = loc["title"] if loc else "Bilinmeyen Konum"
    for field in ["review_create_time", "synced_at", "created_at", "updated_at"]:
        if rev.get(field) and isinstance(rev[field], datetime):
            rev[field] = rev[field].isoformat()
    suggestions = []
    async for s in db.ai_reply_suggestions.find({"review_id": review_id}).sort("created_at", -1):
        s["_id"] = str(s["_id"])
        if s.get("created_at") and isinstance(s["created_at"], datetime):
            s["created_at"] = s["created_at"].isoformat()
        suggestions.append(s)
    rev["ai_suggestions"] = suggestions
    return rev

# ─── AI Reply Generation ───
@app.post("/api/reviews/{review_id}/generate-reply")
async def generate_reply(review_id: str, request: Request):
    user = await get_current_user(request)
    rev = await db.reviews.find_one({"_id": ObjectId(review_id), "user_id": user["_id"]})
    if not rev:
        raise HTTPException(status_code=404, detail="Yorum bulunamadı")
    loc = await db.locations.find_one({"_id": ObjectId(rev["location_id"])}) if rev.get("location_id") else None
    brand = await db.brand_settings.find_one({"user_id": user["_id"]})

    business_name = brand.get("business_name", loc["title"] if loc else "İşletme") if brand else (loc["title"] if loc else "İşletme")
    tone = brand.get("tone_of_voice", "Samimi ve profesyonel") if brand else "Samimi ve profesyonel"
    signature = brand.get("signature_text", "") if brand else ""
    language = brand.get("default_language", "tr") if brand else "tr"

    prompt = f"""Sen bir Türk işletme sahibinin Google yorumlarına cevap yazan profesyonel bir asistansın.

İşletme: {business_name}
Konum: {loc['title'] if loc else 'Bilinmiyor'}
Ton: {tone}
İmza: {signature}
Dil: Türkçe

Yorum bilgileri:
- Yıldız: {rev['star_rating']}/5
- Yorumcu: {rev['reviewer_name']}
- Yorum: {rev.get('comment', '')}

Lütfen aşağıdaki JSON formatında 3 farklı cevap önerisi üret:
{{
  "sentiment": "positive | neutral | complaint | urgent",
  "urgency": "low | medium | high",
  "suggestions": [
    {{"style": "short", "text": "Kısa ve öz cevap"}},
    {{"style": "professional", "text": "Profesyonel ve detaylı cevap"}},
    {{"style": "empathetic", "text": "Empatik ve anlayışlı cevap"}}
  ],
  "reasoning_short": "Kısa açıklama"
}}

Kurallar:
- Asla agresif dil kullanma
- Düşük puanlı yorumlarda empati ve çözüm odaklı ol
- Yüksek puanlı yorumlarda doğal ve samimi ol
- Robotik ses çıkarmadan yaz
- Türkçe yaz
- Cevaplar 300 karakteri geçmesin"""

    glm_api_key = os.environ.get("GLM_API_KEY", "")
    glm_api_url = os.environ.get("GLM_API_URL", "https://open.bigmodel.cn/api/paas/v4/chat/completions")

    ai_result = None
    if glm_api_key and glm_api_key != "placeholder_glm_key":
        try:
            async with httpx.AsyncClient(timeout=30.0) as hc:
                resp = await hc.post(glm_api_url, json={
                    "model": "glm-5.1",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                }, headers={"Authorization": f"Bearer {glm_api_key}", "Content-Type": "application/json"})
            if resp.status_code == 200:
                content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
                try:
                    cleaned = content.strip()
                    if cleaned.startswith("```"):
                        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
                        cleaned = cleaned.rsplit("```", 1)[0]
                    ai_result = json.loads(cleaned)
                except json.JSONDecodeError:
                    ai_result = None
        except Exception:
            ai_result = None

    if not ai_result:
        star = rev["star_rating"]
        name = rev["reviewer_name"].split()[0] if rev.get("reviewer_name") else "Değerli Müşterimiz"
        biz = business_name

        if star >= 4:
            ai_result = {
                "sentiment": "positive", "urgency": "low",
                "suggestions": [
                    {"style": "short", "text": f"Teşekkürler {name}! Güzel yorumunuz bizim için çok değerli. Sizi tekrar ağırlamaktan mutluluk duyarız. - {signature}" if signature else f"Teşekkürler {name}! Güzel yorumunuz bizim için çok değerli."},
                    {"style": "professional", "text": f"Sayın {name}, {biz} olarak güzel değerlendirmeniz için teşekkür ederiz. Misafirlerimizin memnuniyeti bizim önceliğimizdir. Sizi tekrar ağırlamak isteriz.{(' - ' + signature) if signature else ''}"},
                    {"style": "empathetic", "text": f"{name}, harika geri bildiriminiz için çok teşekkürler! Sizinle bu deneyimi paylaşmak bizi gerçekten mutlu etti. Bir sonraki ziyaretinizi sabırsızlıkla bekliyoruz!{(' - ' + signature) if signature else ''}"}
                ],
                "reasoning_short": "Olumlu yorum - samimi teşekkür ve tekrar davet"
            }
        elif star == 3:
            ai_result = {
                "sentiment": "neutral", "urgency": "medium",
                "suggestions": [
                    {"style": "short", "text": f"Değerli geri bildiriminiz için teşekkürler {name}. Deneyiminizi iyileştirmek için çalışıyoruz."},
                    {"style": "professional", "text": f"Sayın {name}, yorumunuz için teşekkür ederiz. Geri bildirimleriniz bizim için çok önemli. Eksikliklerimizi gidermek ve size daha iyi hizmet sunmak için sürekli çalışıyoruz.{(' - ' + signature) if signature else ''}"},
                    {"style": "empathetic", "text": f"{name}, yorumunuz için teşekkürler. Deneyiminizin beklentilerinizi tam olarak karşılayamadığını duyduğumuz için üzgünüz. Bir sonraki ziyaretinizde farkı hissetmenizi sağlamak istiyoruz.{(' - ' + signature) if signature else ''}"}
                ],
                "reasoning_short": "Nötr yorum - iyileştirme sözü ve geri bildirim takdiri"
            }
        else:
            ai_result = {
                "sentiment": "complaint", "urgency": "high",
                "suggestions": [
                    {"style": "short", "text": f"Yaşadığınız deneyim için çok üzgünüz {name}. Sizinle iletişime geçmek istiyoruz."},
                    {"style": "professional", "text": f"Sayın {name}, yaşadığınız olumsuz deneyim için içtenlikle özür dileriz. Bu durum standartlarımızın altındadır. Konuyu detaylı inceleyip gerekli düzeltmeleri yapacağız. Sizinle doğrudan iletişime geçmek isteriz.{(' - ' + signature) if signature else ''}"},
                    {"style": "empathetic", "text": f"{name}, bu deneyimi yaşamanız bizi gerçekten üzdü. Haklısınız ve geri bildiriminiz çok değerli. Hemen gerekli adımları atıyoruz. Lütfen bize ulaşın, telafi etmek istiyoruz.{(' - ' + signature) if signature else ''}"}
                ],
                "reasoning_short": "Olumsuz yorum - empati, özür ve çözüm odaklı yaklaşım"
            }

    for suggestion in ai_result.get("suggestions", []):
        await db.ai_reply_suggestions.insert_one({
            "review_id": review_id,
            "style": suggestion["style"],
            "prompt_version": "v1",
            "model_name": "glm-5.1" if (glm_api_key and glm_api_key != "placeholder_glm_key") else "fallback",
            "generated_text": suggestion["text"],
            "sentiment": ai_result.get("sentiment", "neutral"),
            "urgency": ai_result.get("urgency", "medium"),
            "reasoning_short": ai_result.get("reasoning_short", ""),
            "created_at": datetime.now(timezone.utc)
        })

    await db.reply_audit_logs.insert_one({
        "review_id": review_id, "user_id": user["_id"],
        "action_type": "ai_generated", "source": "glm-5.1",
        "previous_text": None, "new_text": json.dumps(ai_result.get("suggestions", []), ensure_ascii=False),
        "created_at": datetime.now(timezone.utc)
    })

    return ai_result

# ─── Reply Management ───
@app.put("/api/reviews/{review_id}/reply")
async def update_reply(review_id: str, req: ReplyUpdate, request: Request):
    user = await get_current_user(request)
    rev = await db.reviews.find_one({"_id": ObjectId(review_id), "user_id": user["_id"]})
    if not rev:
        raise HTTPException(status_code=404, detail="Yorum bulunamadı")
    previous = rev.get("current_reply_text")
    await db.reviews.update_one(
        {"_id": ObjectId(review_id)},
        {"$set": {
            "current_reply_text": req.reply_text,
            "has_reply": True,
            "updated_at": datetime.now(timezone.utc)
        }}
    )
    await db.reply_audit_logs.insert_one({
        "review_id": review_id, "user_id": user["_id"],
        "action_type": "reply_published", "source": "manual",
        "previous_text": previous, "new_text": req.reply_text,
        "created_at": datetime.now(timezone.utc)
    })
    return {"message": "Cevap yayınlandı", "reply_text": req.reply_text}

@app.delete("/api/reviews/{review_id}/reply")
async def delete_reply(review_id: str, request: Request):
    user = await get_current_user(request)
    rev = await db.reviews.find_one({"_id": ObjectId(review_id), "user_id": user["_id"]})
    if not rev:
        raise HTTPException(status_code=404, detail="Yorum bulunamadı")
    previous = rev.get("current_reply_text")
    await db.reviews.update_one(
        {"_id": ObjectId(review_id)},
        {"$set": {"current_reply_text": None, "has_reply": False, "updated_at": datetime.now(timezone.utc)}}
    )
    await db.reply_audit_logs.insert_one({
        "review_id": review_id, "user_id": user["_id"],
        "action_type": "reply_deleted", "source": "manual",
        "previous_text": previous, "new_text": None,
        "created_at": datetime.now(timezone.utc)
    })
    return {"message": "Cevap silindi"}

# ─── Device Tokens ───
@app.post("/api/devices/push-token")
async def register_push_token(req: PushTokenRequest, request: Request):
    user = await get_current_user(request)
    await db.device_tokens.update_one(
        {"user_id": user["_id"], "push_token": req.push_token},
        {"$set": {
            "platform": req.platform,
            "device_label": req.device_label,
            "is_active": True,
            "updated_at": datetime.now(timezone.utc)
        }, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
        upsert=True
    )
    return {"message": "Push token kaydedildi"}

@app.delete("/api/devices/push-token")
async def remove_push_token(req: PushTokenRequest, request: Request):
    user = await get_current_user(request)
    await db.device_tokens.update_one(
        {"user_id": user["_id"], "push_token": req.push_token},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
    )
    return {"message": "Push token kaldırıldı"}

# ─── Brand Settings ───
@app.get("/api/settings/brand")
async def get_brand_settings(request: Request):
    user = await get_current_user(request)
    settings = await db.brand_settings.find_one({"user_id": user["_id"]}, {"_id": 0})
    if not settings:
        return {
            "business_name": "", "tone_of_voice": "Samimi ve profesyonel",
            "signature_text": "", "default_language": "tr", "reply_rules_json": {}
        }
    for field in ["created_at", "updated_at"]:
        if settings.get(field) and isinstance(settings[field], datetime):
            settings[field] = settings[field].isoformat()
    return settings

@app.put("/api/settings/brand")
async def update_brand_settings(req: BrandSettingsUpdate, request: Request):
    user = await get_current_user(request)
    update_data = {k: v for k, v in req.dict().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc)
    await db.brand_settings.update_one(
        {"user_id": user["_id"]},
        {"$set": update_data, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
        upsert=True
    )
    return {"message": "Marka ayarları güncellendi"}

# ─── Stats ───
@app.get("/api/stats")
async def get_stats(request: Request):
    user = await get_current_user(request)
    uid = user["_id"]
    total = await db.reviews.count_documents({"user_id": uid})
    unanswered = await db.reviews.count_documents({"user_id": uid, "has_reply": False})
    low_rating = await db.reviews.count_documents({"user_id": uid, "star_rating": {"$lte": 2}})
    locations_count = await db.locations.count_documents({"user_id": uid, "is_connected": True})
    pipeline = [
        {"$match": {"user_id": uid}},
        {"$group": {"_id": None, "avg": {"$avg": "$star_rating"}}}
    ]
    avg_result = await db.reviews.aggregate(pipeline).to_list(1)
    avg_rating = round(avg_result[0]["avg"], 1) if avg_result and avg_result[0].get("avg") else 0
    return {
        "total_reviews": total,
        "unanswered_reviews": unanswered,
        "low_rating_reviews": low_rating,
        "connected_locations": locations_count,
        "average_rating": avg_rating
    }
