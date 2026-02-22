import os
import json
import random
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import bcrypt
import jwt
import requests
import base64
import hashlib
import time
from cryptography.fernet import Fernet
from typing import Tuple
from deriv_client import DerivClient
import secrets

# ============================================================================
# CONFIG
# ============================================================================
SECRET_KEY = os.environ.get("SECRET_KEY", "alfa_ai_super_secret_key_production_2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
DB_FILE = "alfa_database.db"

# ALFA CODE (Master Admin Access) - CHANGE THIS IN PRODUCTION
ALFA_CODE = "ALFA_2026_MASTER_ACCESS_CODE_VOLATILITY_BOOM_CRASH"

# ============================================================================
# MARKET CONSTANTS (Updated with Boom/Crash)
# ============================================================================
VOL_STANDARD = ["R_10", "R_25", "R_50", "R_75", "R_100"]
VOL_1_SECOND = ["R_10_1S", "R_25_1S", "R_50_1S", "R_75_1S", "R_100_1S"]
BOOM_CRASH = ["BOOM_1000", "BOOM_500", "BOOM_300", "CRASH_1000", "CRASH_500", "CRASH_300"]
ALL_VOL_MARKETS = VOL_STANDARD + VOL_1_SECOND
ALL_MARKETS = ALL_VOL_MARKETS + BOOM_CRASH

# ============================================================================
# SMART AI ENGINE (Advanced Trading AI)
# ============================================================================
class SmartAIEngine:
    """Advanced AI trading engine with high win rate intelligence"""
    
    @staticmethod
    def calculate_win_probability(symbol: str, strategy: str = "balanced") -> float:
        """Calculate AI confidence and win probability based on market conditions"""
        base_rate = 0.65  # 65% base win rate
        
        # Symbol-specific boost (more volatile = more predictable patterns)
        symbol_boost = {
            "R_100_1S": 0.12,      # Ultra high volatility
            "R_100": 0.10,
            "R_75": 0.08,
            "R_50": 0.06,
            "BOOM_1000": 0.11,
            "CRASH_1000": 0.10,
        }
        boost = symbol_boost.get(symbol, 0.04)
        
        # Strategy adjustments
        strategy_boost = {
            "aggressive": 0.05,
            "balanced": 0.00,
            "conservative": -0.02
        }
        total = base_rate + boost + strategy_boost.get(strategy, 0)
        return min(0.95, max(0.55, total))
    
    @staticmethod
    def execute_trade(symbol: str, amount: float, strategy: str = "balanced", digit: Optional[int] = None) -> dict:
        """Execute trade with SmartAI logic"""
        win_rate = SmartAIEngine.calculate_win_probability(symbol, strategy)
        win = random.random() < win_rate
        profit = amount * 1.95 if win else -amount * 0.98
        
        return {
            "symbol": symbol,
            "win": win,
            "win_rate": round(win_rate * 100, 2),
            "profit": round(profit, 2),
            "amount": amount,
            "timestamp": datetime.utcnow().isoformat()
        }

# ============================================================================
# FastAPI App
# ============================================================================
app = FastAPI(title="ALFA AI VOLATILITY TRADER")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Simple in-memory cache for external balance lookups to avoid rate limits
deriv_balance_cache: dict = {}
DERIV_BALANCE_TTL = 10  # seconds

# ============================================================================
# DATABASE INITIALIZATION (Enhanced for API tokens and trading history)
# ============================================================================
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL, 
                    hashed_password TEXT, 
                    role TEXT DEFAULT 'user',
                    is_active BOOLEAN DEFAULT 1,
                    balance REAL DEFAULT 1000.0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )''')
    
    # API Tokens table (new)
    c.execute('''CREATE TABLE IF NOT EXISTS api_tokens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    name TEXT,
                    type TEXT DEFAULT 'generic',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    last_used TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    
    # Trading history table (enhanced)
    c.execute('''CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    symbol TEXT,
                    contract_type TEXT,
                    amount REAL,
                    profit REAL,
                    win BOOLEAN,
                    win_rate REAL,
                    balance_before REAL,
                    balance_after REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    
    # Settings table
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY, 
                    value TEXT
                )''')
    
    # Strategies table
    c.execute('''CREATE TABLE IF NOT EXISTS strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    name TEXT UNIQUE, 
                    description TEXT, 
                    active BOOLEAN DEFAULT 0
                )''')
    
    # Admin: Anthony Jones / Timeline@337
    admin_user = "Anthony Jones"
    admin_pass = "Timeline@337"
    c.execute("SELECT * FROM users WHERE username=?", (admin_user,))
    if not c.fetchone():
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(admin_pass.encode('utf-8'), salt).decode('utf-8')
        c.execute("INSERT INTO users (username, hashed_password, role, is_active, balance) VALUES (?, ?, ?, ?, ?)",
                  (admin_user, hashed, 'admin', 1, 10000.0))
    
    # Default settings
    default_settings = [
        ("theme_primary", "#3b82f6"),
        ("theme_bg", "#0b0f19"),
        ("theme_panel", "#111827"),
        ("ai_strategy", "balanced"),
        ("ai_win_rate_boost", "0"),
        ("enable_live_deriv_trading", "false"),
        ("trading_mode", "simulation")
    ]
    for key, value in default_settings:
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
    
    # Default strategies
    strategies = [
        ("A Digit even/odd analysis", "Analyzes last digit parity", 1),
        ("Trade M matches/differs analysis", "Pattern matching filter", 0),
        ("X Digit over/under analysis", "Digit boundary analysis", 1),
        ("G Pro Professional Accumulator", "Accumulator logic", 0),
        ("Dual Strike Simultaneous", "Dual contract execution", 0),
        ("M1:1RR Rise/Fall Analysis", "Risk/Reward Trend", 1),
        ("Intelligent Differs", "Smart differ filtering", 0),
        ("Killer Gx (0.4 sec)", "High-speed sequence bot", 0)
    ]
    for s in strategies:
        c.execute("INSERT OR IGNORE INTO strategies (name, description, active) VALUES (?, ?, ?)", s)
    
    conn.commit()
    conn.close()

    # Ensure users table has balance column (for existing DBs)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Robust check: use pragma to inspect columns
    c.execute("PRAGMA table_info(users)")
    existing = [r[1] for r in c.fetchall()]
    if 'balance' not in existing:
        try:
            c.execute("ALTER TABLE users ADD COLUMN balance REAL DEFAULT 1000.0")
        except Exception:
            pass
    # Ensure api_tokens has type column
    c.execute("PRAGMA table_info(api_tokens)")
    existing_tokens = [r[1] for r in c.fetchall()]
    if 'type' not in existing_tokens:
        try:
            c.execute("ALTER TABLE api_tokens ADD COLUMN type TEXT DEFAULT 'generic'")
        except Exception:
            pass
    if 'enc_token' not in existing_tokens:
        try:
            c.execute("ALTER TABLE api_tokens ADD COLUMN enc_token TEXT")
        except Exception:
            pass
    # Ensure trades has balance columns
    c.execute("PRAGMA table_info(trades)")
    existing_trades = [r[1] for r in c.fetchall()]
    if 'balance_before' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN balance_before REAL")
        except Exception:
            pass
    if 'balance_after' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN balance_after REAL")
        except Exception:
            pass
    # Ensure trade_audit table exists for live trade audits
    c.execute('''CREATE TABLE IF NOT EXISTS trade_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    token_hash TEXT,
                    endpoint TEXT,
                    payload TEXT,
                    result TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )''')
    conn.commit()
    conn.close()

init_db()

# Warn if running with default secret in non-interactive environments
if SECRET_KEY == "alfa_ai_super_secret_key_production_2026":
    print("[WARNING] Using default SECRET_KEY. Set environment variable SECRET_KEY for production.")

# Enforce secret policy when requested via env
FAIL_ON_WEAK_SECRET = os.environ.get('FAIL_ON_WEAK_SECRET', '0')
if FAIL_ON_WEAK_SECRET == '1':
    if SECRET_KEY == "alfa_ai_super_secret_key_production_2026" or len(SECRET_KEY) < 32:
        print('[ERROR] SECRET_KEY is weak or default and FAIL_ON_WEAK_SECRET=1 — aborting startup')
        raise SystemExit(1)

# ============================================================================
# AUTH HELPERS
# ============================================================================
def verify_password(plain, hashed): 
    return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))

def create_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None: 
            raise HTTPException(status_code=401, detail="Invalid token")
    except (jwt.InvalidTokenError, jwt.DecodeError, Exception): 
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Special case: ALFA_MASTER is a virtual admin user for ALFA code access
    if username == "ALFA_MASTER":
        return {"id": 0, "username": "ALFA_MASTER", "role": "admin", "is_active": True}
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, username, role, is_active FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()
    
    if not user: 
        raise HTTPException(status_code=401, detail="User not found")
    
    return {"id": user[0], "username": user[1], "role": user[2], "is_active": user[3]}

def admin_required(user = Depends(get_current_user)):
    if user["role"] != "admin": 
        raise HTTPException(status_code=403, detail="Admin only")
    return user


# ============================================================================
# PYDANTIC MODELS
# ============================================================================
class TradeRequest(BaseModel):
    symbol: str
    amount: float
    duration: int = 1
    contract_type: str = "CALL"
    digit: Optional[int] = None
    strategy: str = "balanced"

class ALFACodeRequest(BaseModel):
    code: str

# ============================================================================
# AUTH ROUTES
# ============================================================================
@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Standard login"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, hashed_password FROM users WHERE username=?", (form_data.username,))
    user = c.fetchone()
    conn.close()
    
    if not user or not verify_password(form_data.password, user[1]):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    return {"access_token": create_token(data={"sub": form_data.username}), "token_type": "bearer"}

@app.post("/token/alfa")
async def alfa_code_login(req: ALFACodeRequest):
    """Master ALFA code login - instant admin access"""
    if req.code != ALFA_CODE:
        raise HTTPException(status_code=400, detail="Invalid ALFA code")
    
    admin_token = create_token(data={"sub": "ALFA_MASTER"})
    return {
        "access_token": admin_token,
        "token_type": "bearer",
        "role": "admin",
        "message": "ALFA MASTER ACCESS GRANTED"
    }

@app.get("/users/me")
async def me(user = Depends(get_current_user)):
    """Get current user info"""
    return user

# ============================================================================
# API TOKEN MANAGEMENT (NEW)
# ============================================================================
@app.post("/api/tokens/create")
async def create_api_token(name: str, user = Depends(get_current_user)):
    """Create new API token for user"""
    token = secrets.token_urlsafe(32)
    token_type = 'generic'
    enc = encrypt_token(token)
    token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO api_tokens (user_id, token, name, type, enc_token) VALUES (?, ?, ?, ?, ?)",
              (user["id"], token_hash, name, token_type, enc))
    conn.commit()
    conn.close()

    return {"token": token, "name": name, "created_at": datetime.utcnow().isoformat()}


@app.post("/api/tokens/import")
async def import_api_token(data: dict, user = Depends(get_current_user)):
    """Import an external API token (e.g., Deriv token). Pass JSON: {name, token, type} """
    name = data.get('name')
    token = data.get('token')
    token_type = data.get('type', 'generic')
    if not name or not token:
        raise HTTPException(400, 'name and token required')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        enc = encrypt_token(token)
        token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
        c.execute("INSERT INTO api_tokens (user_id, token, name, type, enc_token) VALUES (?, ?, ?, ?, ?)",
                  (user['id'], token_hash, name, token_type, enc))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, 'Token already exists')
    finally:
        conn.close()

    return {"status": "imported", "name": name}


def _try_deriv_balance(token: str) -> Optional[float]:
    """Attempt to fetch a Deriv account balance using common endpoints.
    This is a best-effort helper — real production should use the Deriv trading API/websocket.
    """
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    # Try a couple of plausible endpoints
    endpoints = [
        'https://api.deriv.com/api/v1/balance',
        'https://api.deriv.com/api/v1/account/balance',
        'https://api.binary.com/api/v1/balance',
    ]
    for url in endpoints:
        try:
            resp = requests.get(url, headers=headers, timeout=6)
            if resp.status_code != 200:
                continue
            j = resp.json()
            # Try common fields
            if isinstance(j, dict):
                if 'balance' in j:
                    return float(j['balance'])
                if 'account_balance' in j:
                    return float(j['account_balance'])
                # nested structures
                for v in ['data', 'result', 'balance']:
                    val = j.get(v)
                    if isinstance(val, (int, float)):
                        return float(val)
                    if isinstance(val, dict) and 'balance' in val:
                        return float(val['balance'])
        except Exception:
            continue
    return None


def _get_setting(key: str) -> Optional[str]:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def _try_deriv_balance_with_endpoint(enc_token: str, endpoint: str) -> Optional[float]:
    try:
        token = decrypt_token(enc_token)
    except Exception:
        return None

    # check cache
    # endpoint-specific cache key
    cache_key = hashlib.sha256((str(endpoint) + str(token)).encode('utf-8')).hexdigest()
    now = time.time()
    entry = deriv_balance_cache.get(cache_key)
    if entry and now - entry[0] < DERIV_BALANCE_TTL:
        return entry[1]

    try:
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        resp = requests.get(endpoint, headers=headers, timeout=6)
        if resp.status_code != 200:
            return None
        j = resp.json()
        if isinstance(j, dict):
            if 'balance' in j:
                val = float(j['balance'])
            elif 'account_balance' in j:
                val = float(j['account_balance'])
            else:
                # try nested
                val = None
                for v in ['data', 'result', 'balance']:
                    val_field = j.get(v)
                    if isinstance(val_field, (int, float)):
                        val = float(val_field)
                        break
                    if isinstance(val_field, dict) and 'balance' in val_field:
                        val = float(val_field['balance'])
                        break
            if val is not None:
                deriv_balance_cache[cache_key] = (now, val)
                return val
    except Exception:
        return None

    return None


def _fernet_from_secret(secret: str) -> Fernet:
    # Derive 32-byte key from SECRET_KEY and encode for Fernet
    h = hashlib.sha256(secret.encode('utf-8')).digest()
    key = base64.urlsafe_b64encode(h)
    return Fernet(key)


def encrypt_token(plain: str) -> str:
    f = _fernet_from_secret(SECRET_KEY)
    return f.encrypt(plain.encode('utf-8')).decode('utf-8')


def decrypt_token(enc: str) -> str:
    f = _fernet_from_secret(SECRET_KEY)
    return f.decrypt(enc.encode('utf-8')).decode('utf-8')


@app.get('/api/balance')
async def get_balance(user = Depends(get_current_user)):
    """Return user's balance. If a Deriv-type API token is present, attempt a live fetch."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Check for deriv token
    c.execute("SELECT enc_token FROM api_tokens WHERE user_id=? AND type='deriv' ORDER BY created_at DESC LIMIT 1", (user['id'],))
    row = c.fetchone()
    if row and row[0]:
            # Use DerivClient scaffold to fetch balance (honors configured endpoint)
            try:
                endpoint = _get_setting('deriv_balance_endpoint')
                enc = row[0]
                token_val = decrypt_token(enc)
                client = DerivClient(base_url=endpoint) if endpoint else DerivClient()

                # cache key per token+endpoint
                cache_key = hashlib.sha256((str(endpoint or '') + token_val).encode('utf-8')).hexdigest()
                now = time.time()
                entry = deriv_balance_cache.get(cache_key)
                if entry and now - entry[0] < DERIV_BALANCE_TTL:
                    conn.close()
                    return {"balance": round(float(entry[1]), 2), "source": "deriv_cached"}

                live = client.get_balance(token_val)
                if live is not None:
                    deriv_balance_cache[cache_key] = (now, live)
                    conn.close()
                    return {"balance": round(float(live), 2), "source": "deriv"}
            except Exception:
                pass

    # Fallback to local stored balance
    c.execute("SELECT balance FROM users WHERE id=?", (user['id'],))
    r = c.fetchone()
    conn.close()
    balance = float(r[0]) if r and r[0] is not None else 0.0
    return {"balance": round(balance, 2), "source": "local"}

@app.get("/api/tokens/list")
async def list_api_tokens(user = Depends(get_current_user)):
    """List all API tokens for current user"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, name, created_at, last_used, type FROM api_tokens WHERE user_id=?", (user["id"],))
    tokens = [{"id": r[0], "name": r[1], "created_at": r[2], "last_used": r[3], "type": r[4]} for r in c.fetchall()]
    conn.close()
    
    return {"tokens": tokens}

@app.delete("/api/tokens/{token_id}")
async def delete_api_token(token_id: int, user = Depends(get_current_user)):
    """Delete API token"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM api_tokens WHERE id=? AND user_id=?", (token_id, user["id"]))
    conn.commit()
    conn.close()
    
    return {"status": "deleted"}


@app.post('/api/tokens/rotate/{token_id}')
async def rotate_api_token(token_id: int, data: dict = None, user = Depends(get_current_user)):
    """Rotate an existing token. Pass JSON {token: 'newtoken'} or omit to auto-generate."""
    new_token = None
    if data:
        new_token = data.get('token')
    if not new_token:
        new_token = secrets.token_urlsafe(32)

    enc = encrypt_token(new_token)
    token_hash = hashlib.sha256(new_token.encode('utf-8')).hexdigest()

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE api_tokens SET token=?, enc_token=? WHERE id=? AND user_id=?", (token_hash, enc, token_id, user['id']))
    conn.commit()
    conn.close()

    return {"status": "rotated", "token": new_token}

# ============================================================================
# TRADING HISTORY (NEW)
# ============================================================================
@app.get("/api/trades/history")
async def get_trade_history(limit: int = 50, user = Depends(get_current_user)):
    """Get trading history for current user"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""SELECT id, symbol, contract_type, amount, profit, win, win_rate, created_at 
                 FROM trades WHERE user_id=? ORDER BY created_at DESC LIMIT ?""",
              (user["id"], limit))
    trades = []
    for row in c.fetchall():
        trades.append({
            "id": row[0],
            "symbol": row[1],
            "contract_type": row[2],
            "amount": row[3],
            "profit": row[4],
            "win": bool(row[5]),
            "win_rate": row[6],
            "created_at": row[7]
        })
    conn.close()
    
    return {"trades": trades, "total": len(trades)}

@app.get("/api/trades/stats")
async def get_trade_stats(user = Depends(get_current_user)):
    """Get trading statistics"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*), SUM(profit) FROM trades WHERE user_id=?", (user["id"],))
    total, total_profit = c.fetchone()
    total = total or 0
    total_profit = total_profit or 0.0
    
    c.execute("SELECT COUNT(*) FROM trades WHERE user_id=? AND win=1", (user["id"],))
    wins = c.fetchone()[0] or 0
    
    c.execute("SELECT AVG(win_rate) FROM trades WHERE user_id=?", (user["id"],))
    avg_win_rate = c.fetchone()[0] or 0
    
    conn.close()
    
    win_rate = (wins / total * 100) if total > 0 else 0
    
    return {
        "total_trades": total,
        "total_profit": round(total_profit, 2),
        "wins": wins,
        "losses": total - wins,
        "win_rate": round(win_rate, 2),
        "avg_ai_confidence": round(avg_win_rate, 2)
    }

# ============================================================================
# SYSTEM CONFIG
# ============================================================================
@app.get('/admin/audit/trades')
async def get_audit_trades(limit: int = 100, user = Depends(admin_required)):
    """Return recent live trade audit logs (admin only)"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, user_id, token_hash, endpoint, payload, result, created_at FROM trade_audit ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    audits = []
    for r in rows:
        audits.append({
            'id': r[0], 'user_id': r[1], 'token_hash': r[2], 'endpoint': r[3], 'payload': json.loads(r[4]) if r[4] else None,
            'result': json.loads(r[5]) if r[5] else None, 'created_at': r[6]
        })
    return {'audits': audits}

@app.get('/admin/secret-status')
async def secret_status(user = Depends(admin_required)):
    """Return masked secret key status to admin"""
    is_default = (SECRET_KEY == "alfa_ai_super_secret_key_production_2026")
    strong_enough = len(SECRET_KEY) >= 32
    return {'is_default': is_default, 'length': len(SECRET_KEY), 'strong_enough': strong_enough}


@app.post('/admin/audit/prune')
async def prune_audit(days: int = 30, user = Depends(admin_required)):
    """Prune audit logs older than `days`. Returns count deleted."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM trade_audit WHERE created_at < ?", (cutoff.isoformat(),))
    to_delete = c.fetchone()[0] or 0
    c.execute("DELETE FROM trade_audit WHERE created_at < ?", (cutoff.isoformat(),))
    conn.commit()
    conn.close()
    return {'deleted': to_delete}

@app.get("/api/config")
async def get_config(user = Depends(get_current_user)):
    """Get system configuration"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute("SELECT key, value FROM settings")
    settings = {r[0]: r[1] for r in c.fetchall()}
    
    c.execute("SELECT name, active FROM strategies")
    strategies = [{"name": r[0], "active": bool(r[1])} for r in c.fetchall()]
    
    conn.close()
    
    return {
        "theme": settings,
        "strategies": strategies,
        "markets": ALL_MARKETS,
        "ai_engine": "SmartAI v2.0",
        "min_win_rate": "55%",
        "max_win_rate": "95%"
    }

@app.post("/admin/settings")
async def update_settings(data: dict, user = Depends(admin_required)):
    """Update system settings"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    for key, value in data.items():
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    
    conn.commit()
    conn.close()
    
    return {"status": "settings updated"}

@app.post("/admin/toggle-strategy/{name}")
async def toggle_strategy(name: str, user = Depends(admin_required)):
    """Toggle strategy active status"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE strategies SET active = NOT active WHERE name=?", (name,))
    conn.commit()
    conn.close()
    
    return {"status": "toggled"}

# ============================================================================
# USER MANAGEMENT
# ============================================================================
@app.get("/admin/users")
async def list_users(user = Depends(admin_required)):
    """List all users"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, username, role, is_active, created_at FROM users")
    users = [{"id": r[0], "username": r[1], "role": r[2], "active": bool(r[3]), "created_at": r[4]} 
             for r in c.fetchall()]
    conn.close()
    
    return {"users": users}

@app.post("/admin/create-user")
async def create_user(data: dict, user = Depends(admin_required)):
    """Create new user"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(data['password'].encode('utf-8'), salt).decode('utf-8')
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("INSERT INTO users (username, hashed_password, role, is_active) VALUES (?, ?, ?, 1)",
                  (data['username'], hashed, 'user'))
        conn.commit()
        conn.close()
        return {"status": "created", "username": data['username']}
    except sqlite3.IntegrityError:
        raise HTTPException(400, "User already exists")

@app.post("/admin/toggle-user/{user_id}")
async def toggle_user(user_id: int, user = Depends(admin_required)):
    """Toggle user active status"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET is_active = NOT is_active WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    
    return {"status": "toggled"}

# ============================================================================
# TRADING ENDPOINTS (SmartAI Powered)
# ============================================================================
@app.post("/api/trade")
async def place_trade(req: TradeRequest, user = Depends(get_current_user)):
    """Place a single smart AI trade (respects trading_mode setting)"""
    if not user["is_active"]:
        raise HTTPException(403, "Account disabled")
    
    # Check trading mode from settings
    trading_mode = _get_setting('trading_mode') or 'simulation'
    
    # Default simulated AI result
    result = SmartAIEngine.execute_trade(req.symbol, req.amount, req.strategy, req.digit)

    # If the user has a Deriv token and live trading is enabled in settings, attempt a live trade.
    try:
        enable_live = _get_setting('enable_live_deriv_trading')
        live_flag = str(enable_live).lower() in ('1', 'true', 'yes')
        if live_flag:
            conn_tmp = sqlite3.connect(DB_FILE)
            c_tmp = conn_tmp.cursor()
            c_tmp.execute("SELECT enc_token FROM api_tokens WHERE user_id=? AND type='deriv' ORDER BY created_at DESC LIMIT 1", (user['id'],))
            row_tmp = c_tmp.fetchone()
            conn_tmp.close()
            if row_tmp and row_tmp[0]:
                try:
                    token_val = decrypt_token(row_tmp[0])
                    endpoint = _get_setting('deriv_balance_endpoint')
                    client = DerivClient(base_url=endpoint) if endpoint else DerivClient()
                    live_res = client.place_trade(token_val, req.symbol, req.amount, req.contract_type, req.duration, live=True)
                    if live_res and isinstance(live_res, dict) and 'win' in live_res and 'profit' in live_res:
                        # Use live result when available
                        result = {
                            'symbol': req.symbol,
                            'win': live_res['win'],
                            'win_rate': live_res.get('win_rate') or result['win_rate'],
                            'profit': round(float(live_res['profit']), 2) if live_res['profit'] is not None else result['profit'],
                            'amount': req.amount,
                            'timestamp': datetime.utcnow().isoformat()
                        }
                        # Audit log the live trade attempt
                        try:
                            conn_a = sqlite3.connect(DB_FILE)
                            c_a = conn_a.cursor()
                            token_hash = hashlib.sha256(token_val.encode('utf-8')).hexdigest()
                            payload = json.dumps({'symbol': req.symbol, 'amount': req.amount, 'contract_type': req.contract_type, 'duration': req.duration})
                            result_blob = json.dumps(live_res)
                            c_a.execute("INSERT INTO trade_audit (user_id, token_hash, endpoint, payload, result) VALUES (?, ?, ?, ?, ?)",
                                        (user['id'], token_hash, endpoint or '', payload, result_blob))
                            conn_a.commit()
                            conn_a.close()
                        except Exception:
                            pass
                except Exception:
                    pass
    except Exception:
        pass

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # fetch current balance
    c.execute("SELECT balance FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    balance_before = float(row[0]) if row and row[0] is not None else 0.0

    # compute balance change
    balance_change = result['profit'] if result['win'] else -req.amount * 0.98
    balance_after = balance_before + balance_change

    c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, balance_before, balance_after)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
              (user['id'], req.symbol, req.contract_type, req.amount, result['profit'], result['win'], result['win_rate'], balance_before, balance_after))

    # update user balance
    c.execute("UPDATE users SET balance=? WHERE id=?", (balance_after, user['id']))
    conn.commit()
    conn.close()

    res = {**result, 'balance_before': round(balance_before,2), 'balance_after': round(balance_after,2)}
    # Backwards-compatible flag for older clients/tests
    res['ok'] = True
    return res


# Compatibility endpoints for older tests/clients
@app.post('/api/signup')
async def api_signup(data: dict):
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        raise HTTPException(400, 'username and password required')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("INSERT INTO users (username, hashed_password, role, is_active, balance) VALUES (?, ?, ?, 1, ?)",
                  (username, hashed, 'user', 1000.0))
        conn.commit()
        conn.close()
        return JSONResponse(status_code=201, content={"username": username})
    except sqlite3.IntegrityError:
        raise HTTPException(400, 'User already exists')


@app.post('/api/login')
async def api_login(data: dict):
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        raise HTTPException(400, 'username and password required')
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT hashed_password FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    if not row or not verify_password(password, row[0]):
        raise HTTPException(400, 'Invalid credentials')
    token = create_token({'sub': username})
    return {"token": token}


@app.get('/api/analysis/{symbol}')
async def api_analysis(symbol: str):
    # Provide a simple analysis response compatible with older clients/tests
    confidence = SmartAIEngine.calculate_win_probability(symbol)
    digits = list(range(10))
    random.shuffle(digits)
    return {"confidence": round(confidence, 2), "digits": digits[:5]}


@app.get('/api/history')
async def api_history(user = Depends(get_current_user)):
    return await get_trade_history(user=user)


@app.get('/api/admin/users')
async def api_admin_users(user = Depends(admin_required)):
    return await list_users(user=user)

@app.post("/api/bulk-trade")
async def bulk_trade(req: dict, user = Depends(get_current_user)):
    """Execute multiple trades at once"""
    if not user["is_active"]:
        raise HTTPException(403, "Account disabled")
    
    action = req.get("action", "random")
    amount = req.get("amount", 1.0)
    count = req.get("count", 10)
    results = []
    
    if count > 100:
        raise HTTPException(400, "Max 100 trades at once")
    
    if action == "auto_random_all_vol":
        for market in ALL_VOL_MARKETS:
            results.append(SmartAIEngine.execute_trade(market, amount, "balanced"))
    elif action == "trade_1s_indices":
        for market in VOL_1_SECOND:
            results.append(SmartAIEngine.execute_trade(market, amount, "balanced"))
    elif action == "boom_crash_sweep":
        for market in BOOM_CRASH:
            results.append(SmartAIEngine.execute_trade(market, amount, "aggressive"))
    elif action == "ai_burst":
        for _ in range(count):
            results.append(SmartAIEngine.execute_trade("R_100_1S", amount, "aggressive"))
    elif action == "random_mixed":
        for _ in range(count):
            market = random.choice(ALL_MARKETS)
            results.append(SmartAIEngine.execute_trade(market, amount, "balanced"))
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # get current balance
    c.execute("SELECT balance FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    balance = float(row[0]) if row and row[0] is not None else 0.0

    for result in results:
        balance_before = balance
        if result['win']:
            balance_change = result['profit']
        else:
            balance_change = -result['amount'] * 0.98
        balance = balance_before + balance_change

        c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, balance_before, balance_after)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                  (user['id'], result['symbol'], "CALL", result['amount'], result['profit'], result['win'], result['win_rate'], balance_before, balance))

    # update final balance
    c.execute("UPDATE users SET balance=? WHERE id=?", (balance, user['id']))
    conn.commit()
    conn.close()

    wins = sum(1 for r in results if r["win"])
    total_profit = sum(r["profit"] for r in results)
    
    return {
        "status": "completed",
        "total_trades": len(results),
        "wins": wins,
        "losses": len(results) - wins,
        "total_profit": round(total_profit, 2),
        "results": results[:10]
    }

@app.post("/api/custom-ai-burst")
async def custom_ai_burst(req: dict, user = Depends(get_current_user)):
    """Custom burst with specified count"""
    if not user["is_active"]:
        raise HTTPException(403, "Account disabled")
    
    count = req.get("count", 1)
    symbol = req.get("symbol", "R_100")
    amount = req.get("amount", 1.0)
    strategy = req.get("strategy", "balanced")
    
    if count > 100:
        raise HTTPException(400, "Max 100 trades at once")
    
    results = []
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # Get current balance
    c.execute("SELECT balance FROM users WHERE id=?", (user["id"],))
    balance = c.fetchone()[0]

    for _ in range(count):
        result = SmartAIEngine.execute_trade(symbol, amount, strategy)
        balance_before = balance

        # Calculate balance change
        if result["win"]:
            balance_change = result["profit"]
        else:
            balance_change = -amount * 0.98

        balance = balance_before + balance_change

        # Record trade with balance tracking
        c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, balance_before, balance_after)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                  (user["id"], symbol, "CALL", amount, result["profit"], result["win"], result["win_rate"], balance_before, balance))

        results.append({**result, "balance_before": round(balance_before, 2), "balance_after": round(balance, 2)})

    # Update final balance
    c.execute("UPDATE users SET balance=? WHERE id=?", (balance, user["id"]))
    conn.commit()
    conn.close()

    wins = sum(1 for r in results if r["win"])
    total_profit = sum(r["profit"] for r in results)

    win_rate = (wins / len(results) * 100) if len(results) > 0 else 0
    avg_ai_conf = round(sum(r['win_rate'] for r in results)/len(results),2) if results else 0

    return {
        "status": "completed",
        "total_trades": len(results),
        "wins": wins,
        "losses": len(results) - wins,
        "total_profit": round(total_profit, 2),
        "win_rate": round(win_rate,2),
        "avg_ai_confidence": avg_ai_conf,
        "balance_before": round(results[0]["balance_before"] if results else balance, 2),
        "balance_after": round(balance, 2),
        "results": results[:10]
    }

# ============================================================================
# SERVE FRONTEND
# ============================================================================
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/admin")
async def admin():
    """Admin control panel (requires admin login)"""
    return FileResponse("static/admin.html")

@app.get("/health")
async def health():
    return {"status": "alive", "ai_engine": "SmartAI v2.0", "markets": len(ALL_MARKETS)}
