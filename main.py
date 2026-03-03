import os
import json
import random
import math
import sqlite3
import re
from collections import Counter
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import bcrypt
import jwt
import requests
import base64
import hashlib
import hmac
import urllib.parse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from cryptography.fernet import Fernet
from typing import Tuple
from deriv_client import DerivClient
import secrets
try:
    from web3 import Web3
except Exception:
    Web3 = None

# ============================================================================
# CONFIG
# ============================================================================
SECRET_KEY = os.environ.get("SECRET_KEY", "alfa_ai_super_secret_key_production_2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
DB_FILE = os.environ.get("ALFA_DB_FILE") or os.environ.get("FASTAI_DB") or "alfa_database.db"
SIMULATION_START_BALANCE = float(os.environ.get("SIMULATION_DEFAULT_BALANCE", "20000000000"))
SIMULATION_INCLUDE_DEFAULT_IN_TRANSFERABLE = os.environ.get("SIMULATION_INCLUDE_DEFAULT_IN_TRANSFERABLE", "true").strip().lower() in {"1", "true", "yes", "on"}
SHIELD_ALLOW_SIM_OVERDRAFT = os.environ.get("SHIELD_ALLOW_SIM_OVERDRAFT", "true").strip().lower() in {"1", "true", "yes", "on"}
SHADOW_PAPER_ON_INSUFFICIENT_REAL = os.environ.get("SHADOW_PAPER_ON_INSUFFICIENT_REAL", "false").strip().lower() in {"1", "true", "yes", "on"}
USD_LIVE_WALLET_PRIMARY = os.environ.get("USD_LIVE_WALLET_PRIMARY", "true").strip().lower() in {"1", "true", "yes", "on"}
ALLOW_MIRROR_ONLY_DERIV_TRANSFERS = os.environ.get("ALLOW_MIRROR_ONLY_DERIV_TRANSFERS", "false").strip().lower() in {"1", "true", "yes", "on"}
DERIV_MIRROR_TRANSFER_REQUIRE_LIVE_SNAPSHOT = os.environ.get("DERIV_MIRROR_TRANSFER_REQUIRE_LIVE_SNAPSHOT", "false").strip().lower() in {"1", "true", "yes", "on"}
DERIV_ORDER_MAX_ATTEMPTS = max(1, int(os.environ.get("DERIV_ORDER_MAX_ATTEMPTS", "3") or "3"))
DERIV_ORDER_RETRY_BASE_SECONDS = max(0.05, float(os.environ.get("DERIV_ORDER_RETRY_BASE_SECONDS", "0.25") or "0.25"))
DERIV_ORDER_CLIENT_TIMEOUT_SECONDS = max(2, int(os.environ.get("DERIV_ORDER_CLIENT_TIMEOUT_SECONDS", "4") or "4"))
TRADE_MIN_AMOUNT = max(0.01, float(os.environ.get("TRADE_MIN_AMOUNT", "0.35") or "0.35"))
TRADE_MAX_AMOUNT = max(TRADE_MIN_AMOUNT, float(os.environ.get("TRADE_MAX_AMOUNT", "2000") or "2000"))
TRADE_PROFIT_CAP_MULTIPLIER = max(1.0, float(os.environ.get("TRADE_PROFIT_CAP_MULTIPLIER", "20") or "20"))
TRADE_PROFIT_HARD_CAP = max(10.0, float(os.environ.get("TRADE_PROFIT_HARD_CAP", "1000000") or "1000000"))
STATS_OUTLIER_ABS_PROFIT = max(10.0, float(os.environ.get("STATS_OUTLIER_ABS_PROFIT", "1000000") or "1000000"))
CRYPTO_AUTO_BROADCAST_ENABLED = os.environ.get("CRYPTO_AUTO_BROADCAST_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
USDC_ERC20_RPC_URL = os.environ.get("USDC_ERC20_RPC_URL", "").strip()
USDC_ERC20_CONTRACT = os.environ.get("USDC_ERC20_CONTRACT", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48").strip()
CRYPTO_TREASURY_PRIVATE_KEY = os.environ.get("CRYPTO_TREASURY_PRIVATE_KEY", "").strip()
CRYPTO_TREASURY_ADDRESS = os.environ.get("CRYPTO_TREASURY_ADDRESS", "").strip()
BTC_BROADCAST_PROVIDER = os.environ.get("BTC_BROADCAST_PROVIDER", "none").strip().lower()
BTC_SEND_API_URL = os.environ.get("BTC_SEND_API_URL", "").strip()
BTC_SEND_API_KEY = os.environ.get("BTC_SEND_API_KEY", "").strip()
BTC_SEND_FROM_WALLET = os.environ.get("BTC_SEND_FROM_WALLET", "").strip()
CRYPTO_SEND_API_URL = os.environ.get("CRYPTO_SEND_API_URL", BTC_SEND_API_URL).strip()
CRYPTO_SEND_API_KEY = os.environ.get("CRYPTO_SEND_API_KEY", BTC_SEND_API_KEY).strip()
CRYPTO_SEND_FROM_WALLET = os.environ.get("CRYPTO_SEND_FROM_WALLET", BTC_SEND_FROM_WALLET).strip()
BINANCE_API_BASE_URL = os.environ.get("BINANCE_API_BASE_URL", "https://api.binance.com").strip().rstrip("/")
BINANCE_API_KEY = os.environ.get("BINANCE_API_KEY", "").strip()
BINANCE_API_SECRET = os.environ.get("BINANCE_API_SECRET", "").strip()

# ALFA CODE (Master Admin Access) - CHANGE THIS IN PRODUCTION
ALFA_CODE = "ALFA_2026_MASTER_ACCESS_CODE_VOLATILITY_BOOM_CRASH"

# ============================================================================
# MARKET CONSTANTS (Updated with Boom/Crash)
# ============================================================================
VOL_STANDARD = ["R_10", "R_25", "R_50", "R_75", "R_100"]
VOL_1_SECOND = ["R_10_1S", "R_25_1S", "R_50_1S", "R_75_1S", "R_100_1S"]
BOOM_CRASH = ["BOOM_1000", "BOOM_500", "BOOM_300", "CRASH_1000", "CRASH_500", "CRASH_300"]
FX_CRYPTO_MARKETS = ["XRP/USDT", "XAUUSD"]
ALL_VOL_MARKETS = VOL_STANDARD + VOL_1_SECOND
ALL_MARKETS = ALL_VOL_MARKETS + BOOM_CRASH + FX_CRYPTO_MARKETS

TARGET_ACCURACY_CAP = 92.0
MIN_ENTRY_CONFIDENCE = 70.0
STRONG_ENTRY_CONFIDENCE = 82.0
LEARNING_MIN_CONFIDENCE = 45.0
LEARNING_MAX_CONFIDENCE = 97.0

ALFA_GOVERNANCE_LOOKBACK = 30
ALFA_GOVERNANCE_MIN_SAMPLE = 12
ALFA_MIN_PREDICTED_WIN_RATE = 56.0
ALFA_MIN_PROJECTED_WINLOSS_RATIO = 1.25
ALFA_MIN_HISTORICAL_WINLOSS_RATIO = 1.35
ALFA_HISTORICAL_RATIO_TOLERANCE = 0.05
ALFA_REQUIRED_WIN_GAP = 1
ALFA_WINRATE_BUFFER_ABOVE_BREAKEVEN = 8.0
ALFA_ENTRY_MARGIN = 2.0
ALFA_FIXED_RISK_RATIO = 1.0
ALFA_MODE_HISTORY_MIN_SAMPLE = int(os.environ.get("ALFA_MODE_HISTORY_MIN_SAMPLE", "8"))
ALFA_MODE_EDGE_WEIGHT = float(os.environ.get("ALFA_MODE_EDGE_WEIGHT", "7.5"))
ALFA_MODE_EDGE_MAX_BOOST = float(os.environ.get("ALFA_MODE_EDGE_MAX_BOOST", "5.0"))
ALFA_MODE_EDGE_MAX_PENALTY = float(os.environ.get("ALFA_MODE_EDGE_MAX_PENALTY", "6.0"))
ALFA_DOMINANCE_GUARD_ENABLED = os.environ.get("ALFA_DOMINANCE_GUARD_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_DOMINANCE_TARGET_WINRATE = float(os.environ.get("ALFA_DOMINANCE_TARGET_WINRATE", "78.0"))
ALFA_DOMINANCE_REAL_MIN_CONFIDENCE = float(os.environ.get("ALFA_DOMINANCE_REAL_MIN_CONFIDENCE", "52.0"))
ALFA_DOMINANCE_SHADOW_MIN_CONFIDENCE = float(os.environ.get("ALFA_DOMINANCE_SHADOW_MIN_CONFIDENCE", "78.0"))
ALFA_DOMINANCE_SIM_MIN_CONFIDENCE = float(os.environ.get("ALFA_DOMINANCE_SIM_MIN_CONFIDENCE", "76.0"))
ALFA_DOMINANCE_MIN_PROJECTED_RATIO = float(os.environ.get("ALFA_DOMINANCE_MIN_PROJECTED_RATIO", "0.72"))
ALFA_REAL_REQUIRED_WINRATE_CAP = max(45.0, min(90.0, float(os.environ.get("ALFA_REAL_REQUIRED_WINRATE_CAP", "48.0") or "48.0")))
ALFA_DOMINANCE_REAL_CONFIDENCE_CAP = max(50.0, min(95.0, float(os.environ.get("ALFA_DOMINANCE_REAL_CONFIDENCE_CAP", "52.0") or "52.0")))
ALFA_MIN_TICK_DATA_QUALITY = max(0.35, min(1.0, float(os.environ.get("ALFA_MIN_TICK_DATA_QUALITY", "0.65") or "0.65")))
ALFA_LOW_DATA_CONFIDENCE_CAP = max(55.0, min(90.0, float(os.environ.get("ALFA_LOW_DATA_CONFIDENCE_CAP", "78.0") or "78.0")))
ALFA_ADAPTIVE_TUNING_ENABLED = os.environ.get("ALFA_ADAPTIVE_TUNING_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_ADAPTIVE_LOOKBACK = max(10, int(os.environ.get("ALFA_ADAPTIVE_LOOKBACK", "40") or "40"))
ALFA_ADAPTIVE_MIN_SAMPLE = max(6, int(os.environ.get("ALFA_ADAPTIVE_MIN_SAMPLE", "10") or "10"))
ALFA_ADAPTIVE_ENTRY_SHIFT_MAX = max(1.0, float(os.environ.get("ALFA_ADAPTIVE_ENTRY_SHIFT_MAX", "5.0") or "5.0"))
ALFA_ADAPTIVE_DOMINANCE_SHIFT_MAX = max(1.0, float(os.environ.get("ALFA_ADAPTIVE_DOMINANCE_SHIFT_MAX", "4.0") or "4.0"))
ALFA_INTELLIGENCE_PROFILE = str(os.environ.get("ALFA_INTELLIGENCE_PROFILE", "strict") or "strict").strip().lower()
ALFA_INTELLIGENCE_STRICT_MODE = os.environ.get("ALFA_INTELLIGENCE_STRICT_MODE", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_INTELLIGENCE_REAL_MIN_DATA_QUALITY = max(0.5, min(1.0, float(os.environ.get("ALFA_INTELLIGENCE_REAL_MIN_DATA_QUALITY", "0.9") or "0.9")))
ALFA_INTELLIGENCE_REAL_MIN_STABILITY = max(45.0, min(95.0, float(os.environ.get("ALFA_INTELLIGENCE_REAL_MIN_STABILITY", "70.0") or "70.0")))
ALFA_INTELLIGENCE_REAL_MIN_TREND = max(0.0, min(1.0, float(os.environ.get("ALFA_INTELLIGENCE_REAL_MIN_TREND", "0.14") or "0.14")))
ALFA_INTELLIGENCE_REAL_MAX_VOL_BPS = max(5.0, float(os.environ.get("ALFA_INTELLIGENCE_REAL_MAX_VOL_BPS", "28.0") or "28.0"))
ALFA_STRONG_OPPORTUNITY_CONFIDENCE = max(80.0, min(99.0, float(os.environ.get("ALFA_STRONG_OPPORTUNITY_CONFIDENCE", "90.0") or "90.0")))
ALFA_STRONG_OPPORTUNITY_MIN_DATA_QUALITY = max(0.8, min(1.0, float(os.environ.get("ALFA_STRONG_OPPORTUNITY_MIN_DATA_QUALITY", "0.95") or "0.95")))
ALFA_STRONG_OPPORTUNITY_MIN_STABILITY = max(50.0, min(95.0, float(os.environ.get("ALFA_STRONG_OPPORTUNITY_MIN_STABILITY", "72.0") or "72.0")))
ALFA_STRONG_OPPORTUNITY_MAX_VOL_BPS = max(5.0, float(os.environ.get("ALFA_STRONG_OPPORTUNITY_MAX_VOL_BPS", "18.0") or "18.0"))
ALFA_WIN_OVER_LOSS_STRICT = os.environ.get("ALFA_WIN_OVER_LOSS_STRICT", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_WIN_OVER_LOSS_LOOKBACK = max(10, int(os.environ.get("ALFA_WIN_OVER_LOSS_LOOKBACK", "24") or "24"))
ALFA_WIN_OVER_LOSS_MIN_EDGE = max(0, int(os.environ.get("ALFA_WIN_OVER_LOSS_MIN_EDGE", "0") or "0"))
ALFA_WIN_OVER_LOSS_MIN_SAMPLE = max(8, int(os.environ.get("ALFA_WIN_OVER_LOSS_MIN_SAMPLE", "30") or "30"))
ALFA_WIN_OVER_LOSS_OVERRIDE_CONFIDENCE = max(85.0, min(99.0, float(os.environ.get("ALFA_WIN_OVER_LOSS_OVERRIDE_CONFIDENCE", "93.0") or "93.0")))
ALFA_FAST_ANALYSIS_ENABLED = os.environ.get("ALFA_FAST_ANALYSIS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_FAST_ANALYSIS_REAL_SAMPLE = max(12, min(60, int(os.environ.get("ALFA_FAST_ANALYSIS_REAL_SAMPLE", "24") or "24")))
ALFA_FAST_ANALYSIS_REAL_PREDICTION = max(12, min(ALFA_FAST_ANALYSIS_REAL_SAMPLE, int(os.environ.get("ALFA_FAST_ANALYSIS_REAL_PREDICTION", "18") or "18")))
ALFA_FAST_ANALYSIS_SIM_SAMPLE = max(12, min(80, int(os.environ.get("ALFA_FAST_ANALYSIS_SIM_SAMPLE", "26") or "26")))
ALFA_FAST_ANALYSIS_SIM_PREDICTION = max(12, min(ALFA_FAST_ANALYSIS_SIM_SAMPLE, int(os.environ.get("ALFA_FAST_ANALYSIS_SIM_PREDICTION", "20") or "20")))
ALFA_SMARTAI_TARGET_WINRATE = max(51.6, min(95.0, float(os.environ.get("ALFA_SMARTAI_TARGET_WINRATE", "51.6") or "51.6")))
ALFA_DUAL_CONFIDENCE_ENABLED = os.environ.get("ALFA_DUAL_CONFIDENCE_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
ALFA_DUAL_MARKET_WEIGHT = max(0.1, min(0.9, float(os.environ.get("ALFA_DUAL_MARKET_WEIGHT", "0.62") or "0.62")))
ALFA_DUAL_DIGIT_WEIGHT = max(0.1, min(0.9, float(os.environ.get("ALFA_DUAL_DIGIT_WEIGHT", "0.38") or "0.38")))
ALFA_DUAL_DIGIT_CONTRACT_WEIGHT = max(0.2, min(0.9, float(os.environ.get("ALFA_DUAL_DIGIT_CONTRACT_WEIGHT", "0.62") or "0.62")))
ALFA_DUAL_SYNC_BONUS_MAX = max(0.0, min(8.0, float(os.environ.get("ALFA_DUAL_SYNC_BONUS_MAX", "4.0") or "4.0")))

DIGIT_CONTRACTS = {"DIGITDIFF", "DIGITMATCH", "DIGITOVER", "DIGITUNDER", "DIGITEVEN", "DIGITODD"}
VALID_CONTRACT_TYPES = {"CALL", "PUT", "RISE", "FALL", *DIGIT_CONTRACTS}

STRATEGY_PROFILES = {
    "G_EVEN_ODD": {"label": "G Digit even/odd", "boost": 1.2},
    "TRADE_X_MATCH_DIFF": {"label": "Trade X matches/differs", "boost": 1.5},
    "FAST_MX_OVER_UNDER_RISE_FALL": {"label": "Fast MX over/under+rise/fall", "boost": 1.1},
    "M_PRO_ACCUMULATOR": {"label": "M Pro Accumulator", "boost": 0.9},
    "GAS_GAS_LEVERAGE": {"label": "Gas Gas Leverage", "boost": -1.5},
}

STRATEGY_RISK_PROFILES = {
    "aggressive": {
        "label": "Aggressive",
        "base_boost": 0.045,
        "regime_weight": 1.45,
        "learning_weight": 1.25,
        "duration_penalty_weight": 0.70,
        "entry_threshold_shift": -6.0,
    },
    "balanced": {
        "label": "Balanced",
        "base_boost": 0.0,
        "regime_weight": 1.0,
        "learning_weight": 1.0,
        "duration_penalty_weight": 1.0,
        "entry_threshold_shift": 0.0,
    },
    "conservative": {
        "label": "Conservative",
        "base_boost": -0.028,
        "regime_weight": 0.68,
        "learning_weight": 0.82,
        "duration_penalty_weight": 1.35,
        "entry_threshold_shift": 6.0,
    },
}

# ============================================================================
# SMART AI ENGINE (Advanced Trading AI)
# ============================================================================
class SmartAIEngine:
    """Advanced AI trading engine with high win rate intelligence"""
    
    @staticmethod
    def calculate_win_probability(
        symbol: str,
        strategy: str = "balanced",
        strategy_toggles: Optional[List[str]] = None,
        contract_type: str = "CALL",
        duration: int = 1,
        tick_confidence: Optional[float] = None,
        learning_adjustment: float = 0.0,
        regime_score: float = 0.0,
    ) -> float:
        """Calculate AI confidence and win probability based on market conditions"""
        strategy_key = (strategy or "balanced").lower()
        risk_profile = STRATEGY_RISK_PROFILES.get(strategy_key, STRATEGY_RISK_PROFILES["balanced"])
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
        combo_boost = 0.0
        for code in (strategy_toggles or []):
            profile = STRATEGY_PROFILES.get(code)
            if profile:
                combo_boost += profile["boost"] / 100.0

        contract = _normalize_contract(contract_type)
        contract_boost = {
            "CALL": 0.01,
            "PUT": 0.01,
            "DIGITDIFF": 0.02,
            "DIGITMATCH": -0.02,
            "DIGITOVER": 0.005,
            "DIGITUNDER": 0.005,
            "DIGITEVEN": 0.0,
            "DIGITODD": 0.0,
        }.get(contract, 0.0)

        safe_duration = max(1, int(duration or 1))
        duration_penalty = min(0.03, max(0.0, (safe_duration - 3) * 0.004))

        tick_component = 0.0
        if tick_confidence is not None:
            tick_component = max(-0.04, min(0.04, ((float(tick_confidence) - 65.0) / 100.0) * 0.5))

        learning_component = max(-0.06, min(0.06, float(learning_adjustment) / 200.0)) * float(risk_profile["learning_weight"])
        regime_component = max(-0.03, min(0.03, float(regime_score) / 250.0)) * float(risk_profile["regime_weight"])
        duration_penalty = duration_penalty * float(risk_profile["duration_penalty_weight"])
        strategy_bias = strategy_boost.get(strategy_key, 0.0) + float(risk_profile["base_boost"])

        total = (
            base_rate
            + boost
            + strategy_bias
            + combo_boost
            + contract_boost
            + tick_component
            + learning_component
            + regime_component
            - duration_penalty
        )
        return min(0.95, max(0.55, total))
    
    @staticmethod
    def execute_trade(symbol: str, amount: float, strategy: str = "balanced", digit: Optional[int] = None, contract_type: str = "CALL", duration: int = 1, strategy_toggles: Optional[List[str]] = None) -> dict:
        """Execute trade with SmartAI logic"""
        win_rate = SmartAIEngine.calculate_win_probability(
            symbol,
            strategy,
            strategy_toggles,
            contract_type=contract_type,
            duration=duration,
        )
        win = random.random() < win_rate
        ctype = _normalize_contract(contract_type)
        if win:
            if ctype in {"CALL", "PUT"}:
                profit = float(amount) * max(1.0, random.lognormvariate(0.15, 0.55))
            else:
                profit = float(amount) * float(PAPER_PAYOUTS.get(ctype, 1.95))
        else:
            profit = -float(amount) * ALFA_FIXED_RISK_RATIO
        
        return {
            "symbol": symbol,
            "win": win,
            "win_rate": round(win_rate * 100, 2),
            "profit": round(profit, 2),
            "amount": amount,
            "contract_type": contract_type,
            "duration": max(1, int(duration or 1)),
            "selected_digit": digit,
            "timestamp": datetime.utcnow().isoformat()
        }


PAPER_PAYOUTS = {
    "CALL": 1.95,
    "PUT": 1.95,
    "DIGITDIFF": 1.95,
    "DIGITMATCH": 9.0,
    "DIGITOVER": 2.2,
    "DIGITUNDER": 2.2,
    "DIGITEVEN": 1.95,
    "DIGITODD": 1.95,
}


def _last_digit_from_price(price: float) -> int:
    price_str = f"{float(price):.5f}"
    dec = price_str.split('.')[-1] if '.' in price_str else price_str
    for ch in reversed(dec):
        if ch.isdigit():
            return int(ch)
    return 0


def _normalize_contract(contract_type: str) -> str:
    ctype = (contract_type or "CALL").upper()
    if ctype == "RISE":
        return "CALL"
    if ctype == "FALL":
        return "PUT"
    return ctype


def _require_valid_trade_amount(amount: float) -> float:
    try:
        amount_value = float(amount)
    except Exception:
        raise HTTPException(400, "Invalid trade amount")

    if not math.isfinite(amount_value):
        raise HTTPException(400, "Invalid trade amount")
    if amount_value < TRADE_MIN_AMOUNT:
        raise HTTPException(400, f"Trade amount must be at least ${TRADE_MIN_AMOUNT:.2f}.")
    if amount_value > TRADE_MAX_AMOUNT:
        raise HTTPException(400, f"Trade amount exceeds max ${TRADE_MAX_AMOUNT:.2f}.")
    return round(amount_value, 2)


def _sanitize_trade_profit(profit: float, amount: float) -> float:
    try:
        profit_value = float(profit)
    except Exception:
        return 0.0

    if not math.isfinite(profit_value):
        return 0.0

    dynamic_cap = max(5.0, abs(float(amount)) * TRADE_PROFIT_CAP_MULTIPLIER)
    cap = min(TRADE_PROFIT_HARD_CAP, dynamic_cap)
    if abs(profit_value) > cap:
        profit_value = math.copysign(cap, profit_value)

    return round(profit_value, 2)


def _simulate_trade_from_price_series(symbol: str, amount: float, contract_type: str, duration: int = 1, digit: Optional[int] = None, prices: Optional[List[float]] = None, offset: int = 0) -> dict:
    ctype = _normalize_contract(contract_type)
    use_prices = prices or []
    if len(use_prices) < 2:
        return {
            **SmartAIEngine.execute_trade(symbol, amount, "balanced", digit, ctype, duration, []),
            "market_source": "ai_fallback",
            "paper_live_market": False,
            "contract_type": ctype,
            "duration": max(1, int(duration or 1)),
            "selected_digit": digit,
        }

    step = max(1, int(duration or 1))
    entry_idx = max(0, min(len(use_prices) - 2, int(offset)))
    exit_idx = min(len(use_prices) - 1, entry_idx + step)
    if exit_idx <= entry_idx:
        exit_idx = min(len(use_prices) - 1, entry_idx + 1)

    entry_price = float(use_prices[entry_idx])
    exit_price = float(use_prices[exit_idx])
    expiry_digit = _last_digit_from_price(exit_price)

    win = False
    if ctype == "CALL":
        win = exit_price > entry_price
    elif ctype == "PUT":
        win = exit_price < entry_price
    elif ctype == "DIGITDIFF":
        barrier = int(digit if digit is not None else 0)
        win = expiry_digit != barrier
    elif ctype == "DIGITMATCH":
        barrier = int(digit if digit is not None else 0)
        win = expiry_digit == barrier
    elif ctype == "DIGITOVER":
        barrier = int(digit if digit is not None else 0)
        win = expiry_digit > barrier
    elif ctype == "DIGITUNDER":
        barrier = int(digit if digit is not None else 0)
        win = expiry_digit < barrier
    elif ctype == "DIGITEVEN":
        win = (expiry_digit % 2 == 0)
    elif ctype == "DIGITODD":
        win = (expiry_digit % 2 == 1)

    if win:
        if ctype in {"CALL", "PUT"}:
            movement_ratio = abs(exit_price - entry_price) / max(abs(entry_price), 1e-9)
            payout = 1.0 + (movement_ratio * 12000.0)
        else:
            payout = float(PAPER_PAYOUTS.get(ctype, 1.95))
        profit = round(float(amount) * float(payout), 2)
    else:
        profit = round(-float(amount) * ALFA_FIXED_RISK_RATIO, 2)

    return {
        "symbol": symbol,
        "win": bool(win),
        "win_rate": None,
        "profit": profit,
        "amount": float(amount),
        "contract_type": ctype,
        "duration": step,
        "selected_digit": digit,
        "entry_price": round(entry_price, 5),
        "exit_price": round(exit_price, 5),
        "expiry_digit": expiry_digit,
        "paper_live_market": True,
        "market_source": "live_market_simulation",
        "timestamp": datetime.utcnow().isoformat(),
    }


def _simulate_live_market_trade(symbol: str, amount: float, contract_type: str, duration: int = 1, digit: Optional[int] = None) -> dict:
    ctype = _normalize_contract(contract_type)
    client = DerivClient()

    sample_count = max(10, int(duration or 1) + 8)
    prices = client.get_recent_prices(symbol, sample_count)
    if not prices and isinstance(symbol, str) and symbol.endswith('_1S'):
        prices = client.get_recent_prices(symbol[:-3], sample_count)

    if not prices:
        return {
            **SmartAIEngine.execute_trade(symbol, amount, "balanced", digit, ctype, duration, []),
            "market_source": "ai_fallback",
            "paper_live_market": False,
            "contract_type": ctype,
            "duration": max(1, int(duration or 1)),
            "selected_digit": digit,
        }

    return _simulate_trade_from_price_series(symbol, amount, ctype, duration, digit, prices=prices, offset=max(0, len(prices) - int(duration or 1) - 1))

# ============================================================================
# FastAPI App
# ============================================================================
app = FastAPI(title="ALFA AI VOLATILITY TRADER")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Simple in-memory cache for external balance lookups to avoid rate limits
deriv_balance_cache: dict = {}
DERIV_BALANCE_TTL = 10  # seconds
tick_analysis_cache: dict = {}
TICK_ANALYSIS_TTL = 3  # seconds
indicator_metrics_cache: dict = {}
INDICATOR_METRICS_TTL = max(1.0, float(os.environ.get("INDICATOR_METRICS_TTL", "2.0") or "2.0"))
shield_auto_reconcile_cache: dict = {}
SHIELD_AUTO_RECONCILE_TTL = max(5, int(os.environ.get("SHIELD_AUTO_RECONCILE_TTL", "10")))  # seconds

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
                    sim_balance REAL DEFAULT 1000.0,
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
                    selected_digit INTEGER,
                    strategy_meta TEXT,
                    contract_id TEXT,
                    sim_budget_mode INTEGER DEFAULT 0,
                    sim_risk_unit REAL DEFAULT 0.0,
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

    c.execute('''CREATE TABLE IF NOT EXISTS ai_learning (
                    user_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    contract_type TEXT NOT NULL,
                    trades INTEGER DEFAULT 0,
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    alpha REAL DEFAULT 1.0,
                    beta REAL DEFAULT 1.0,
                    ewma_profit REAL DEFAULT 0.0,
                    last_confidence REAL DEFAULT 65.0,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, symbol, contract_type)
                )''')
    
    # Admin: Anthony Jones / Timeline@337
    admin_user = "Anthony Jones"
    admin_pass = "Timeline@337"
    c.execute("SELECT * FROM users WHERE username=?", (admin_user,))
    if not c.fetchone():
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(admin_pass.encode('utf-8'), salt).decode('utf-8')
        c.execute("INSERT INTO users (username, hashed_password, role, is_active, balance, sim_balance) VALUES (?, ?, ?, ?, ?, ?)",
              (admin_user, hashed, 'admin', 1, 10000.0, 10000.0))
    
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
    if 'sim_balance' not in existing:
        try:
            c.execute("ALTER TABLE users ADD COLUMN sim_balance REAL DEFAULT 1000.0")
            c.execute("UPDATE users SET sim_balance=COALESCE(balance, ?) WHERE sim_balance IS NULL", (SIMULATION_START_BALANCE,))
        except Exception:
            pass
    if 'deriv_mirror_balance' not in existing:
        try:
            c.execute("ALTER TABLE users ADD COLUMN deriv_mirror_balance REAL DEFAULT 0.0")
            c.execute("UPDATE users SET deriv_mirror_balance=COALESCE(deriv_mirror_balance, 0.0)")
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
    if 'selected_digit' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN selected_digit INTEGER")
        except Exception:
            pass
    if 'strategy_meta' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN strategy_meta TEXT")
        except Exception:
            pass
    if 'contract_id' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN contract_id TEXT")
        except Exception:
            pass
    if 'sim_budget_mode' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN sim_budget_mode INTEGER DEFAULT 0")
        except Exception:
            pass
    if 'sim_risk_unit' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN sim_risk_unit REAL DEFAULT 0.0")
        except Exception:
            pass
    if 'execution_mode' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN execution_mode TEXT DEFAULT 'unknown'")
        except Exception:
            pass
    if 'shadow_fallback' not in existing_trades:
        try:
            c.execute("ALTER TABLE trades ADD COLUMN shadow_fallback INTEGER DEFAULT 0")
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
    # Ensure wallet_transfers table exists for simulation->real profit conversions
    c.execute('''CREATE TABLE IF NOT EXISTS wallet_transfers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    sim_balance_before REAL NOT NULL,
                    sim_balance_after REAL NOT NULL,
                    real_balance_before REAL NOT NULL,
                    real_balance_after REAL NOT NULL,
                    transferable_before REAL NOT NULL,
                    transferable_after REAL NOT NULL,
                    idempotency_key TEXT,
                    note TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS shield_reconciliations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    trade_id INTEGER NOT NULL,
                    contract_id TEXT NOT NULL,
                    settled_profit REAL NOT NULL,
                    shield_charged REAL DEFAULT 0.0,
                    status TEXT DEFAULT 'settled',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id),
                    FOREIGN KEY(trade_id) REFERENCES trades(id)
                )''')
    c.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_shield_reconcile_user_contract
                 ON shield_reconciliations(user_id, contract_id)''')
    c.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_wallet_transfers_user_idempotency
                 ON wallet_transfers(user_id, idempotency_key)
                 WHERE idempotency_key IS NOT NULL''')
    c.execute('''CREATE TABLE IF NOT EXISTS usd_deriv_transfers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    direction TEXT NOT NULL,
                    amount REAL NOT NULL,
                    usd_live_before REAL NOT NULL,
                    usd_live_after REAL NOT NULL,
                    deriv_mirror_before REAL NOT NULL,
                    deriv_mirror_after REAL NOT NULL,
                    deriv_live_snapshot REAL,
                    idempotency_key TEXT,
                    note TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    c.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_usd_deriv_transfers_user_idempotency
                 ON usd_deriv_transfers(user_id, idempotency_key)
                 WHERE idempotency_key IS NOT NULL''')
    c.execute('''CREATE TABLE IF NOT EXISTS crypto_withdrawals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    asset TEXT NOT NULL,
                    network TEXT NOT NULL,
                    address TEXT NOT NULL,
                    destination_tag TEXT,
                    amount REAL NOT NULL,
                    usd_live_before REAL NOT NULL,
                    usd_live_after REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'requested',
                    tx_hash TEXT,
                    failure_reason TEXT,
                    idempotency_key TEXT,
                    note TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )''')
    c.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_crypto_withdrawals_user_idempotency
                 ON crypto_withdrawals(user_id, idempotency_key)
                 WHERE idempotency_key IS NOT NULL''')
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
    strategy_toggles: List[str] = Field(default_factory=list)
    king_intelligent: bool = False
    force: bool = False
    use_sim_profit_budget: bool = False
    shadow_fallback_enabled: Optional[bool] = None
    dominance_guard_enabled: Optional[bool] = None

class ALFACodeRequest(BaseModel):
    code: str


class SimProfitTransferRequest(BaseModel):
    amount: Optional[float] = None
    idempotency_key: Optional[str] = None


class WalletBridgeTransferRequest(BaseModel):
    amount: float
    idempotency_key: Optional[str] = None
    note: Optional[str] = None


class CryptoWithdrawalRequest(BaseModel):
    asset: str = "USDC"
    network: str
    address: str
    amount: float
    destination_tag: Optional[str] = None
    note: Optional[str] = None
    idempotency_key: Optional[str] = None


class CryptoWithdrawalUpdateRequest(BaseModel):
    tx_hash: Optional[str] = None
    failure_reason: Optional[str] = None
    refund_on_fail: bool = True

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
    if isinstance(token, str):
        token = token.strip()
        if token.lower().startswith('bearer '):
            token = token[7:].strip()
        token = ''.join(token.split())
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


def _get_user_deriv_token(user_id: int) -> Optional[str]:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
                SELECT enc_token FROM api_tokens
                WHERE user_id=?
                    AND (
                        type='deriv'
                        OR (type='generic' AND LOWER(COALESCE(name,'')) LIKE '%deriv%')
                    )
                ORDER BY CASE WHEN type='deriv' THEN 0 ELSE 1 END, created_at DESC
        LIMIT 1
    """, (user_id,))
    row = c.fetchone()
    conn.close()

    if not row or not row[0]:
        return None

    try:
        token_val = decrypt_token(row[0]).strip()
    except Exception:
        return None
    if token_val.lower().startswith('bearer '):
        token_val = token_val[7:].strip()
    token_val = ''.join(token_val.split())
    return token_val if token_val else None


def _has_user_deriv_token(user_id: int) -> bool:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("""
                SELECT 1 FROM api_tokens
                WHERE user_id=?
                    AND (
                        type='deriv'
                        OR (type='generic' AND LOWER(COALESCE(name,'')) LIKE '%deriv%')
                    )
                LIMIT 1
        """, (user_id,))
        row = c.fetchone()
        conn.close()
        return bool(row)


def _get_user_mode(user_id: int) -> str:
        # Root rule: mode is user-scoped and token-driven.
        # Both modes use the same live market feed; only funding/account source changes.
        return 'real' if _has_user_deriv_token(user_id) else 'simulation'


def _get_user_wallet_snapshot(user_id: int) -> Tuple[float, float]:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance, sim_balance FROM users WHERE id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return 0.0, 0.0
    real_balance = float(row[0]) if row[0] is not None else 0.0
    sim_balance = float(row[1]) if row[1] is not None else 0.0
    return real_balance, sim_balance


def _get_user_wallet_snapshot_v2(user_id: int) -> Tuple[float, float, float]:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("SELECT balance, sim_balance, COALESCE(deriv_mirror_balance, 0.0) FROM users WHERE id=?", (user_id,))
        row = c.fetchone()
    except Exception:
        c.execute("SELECT balance, sim_balance FROM users WHERE id=?", (user_id,))
        row2 = c.fetchone()
        conn.close()
        if not row2:
            return 0.0, 0.0, 0.0
        real_balance = float(row2[0]) if row2[0] is not None else 0.0
        sim_balance = float(row2[1]) if row2[1] is not None else 0.0
        return real_balance, sim_balance, 0.0
    conn.close()
    if not row:
        return 0.0, 0.0, 0.0
    real_balance = float(row[0]) if row[0] is not None else 0.0
    sim_balance = float(row[1]) if row[1] is not None else 0.0
    deriv_mirror = float(row[2]) if row[2] is not None else 0.0
    return real_balance, sim_balance, deriv_mirror


def _get_deriv_live_balance_for_user(user_id: int, force_refresh: bool = False) -> Optional[float]:
    token_val = _get_user_deriv_token(user_id)
    if not token_val:
        return None
    endpoint = _get_setting('deriv_balance_endpoint')
    cache_key = hashlib.sha256((str(endpoint or '') + token_val).encode('utf-8')).hexdigest()
    now = time.time()
    entry = deriv_balance_cache.get(cache_key)
    if not force_refresh:
        if entry and now - entry[0] < DERIV_BALANCE_TTL:
            return float(entry[1])
    try:
        client = DerivClient(base_url=endpoint) if endpoint else DerivClient()
        live = client.get_balance(token_val)
        if live is None:
            if entry:
                return float(entry[1])
            return None
        deriv_balance_cache[cache_key] = (now, float(live))
        return float(live)
    except Exception:
        if entry:
            return float(entry[1])
        return None


def _get_deriv_compliance_status(user_id: int, force_refresh: bool = False) -> dict:
    mode = _get_user_mode(user_id)
    deriv_connected = _has_user_deriv_token(user_id)
    deriv_live_balance = _get_deriv_live_balance_for_user(user_id, force_refresh=force_refresh) if deriv_connected else None
    issues: List[str] = []

    if mode != 'real':
        issues.append('Mode is simulation. Real Deriv execution requires real mode with connected Deriv token.')
    if not deriv_connected:
        issues.append('Deriv token is not connected.')
    if deriv_connected and deriv_live_balance is None:
        issues.append('Deriv live balance could not be fetched.')
    if not ALLOW_MIRROR_ONLY_DERIV_TRANSFERS:
        issues.append('Mirror-only Deriv transfer safety is disabled.')

    return {
        'mode': mode,
        'deriv_connected': bool(deriv_connected),
        'deriv_live_balance': round(float(deriv_live_balance), 2) if deriv_live_balance is not None else None,
        'mirror_only_deriv_transfers_enabled': bool(ALLOW_MIRROR_ONLY_DERIV_TRANSFERS),
        'mirror_transfer_live_snapshot_required': bool(DERIV_MIRROR_TRANSFER_REQUIRE_LIVE_SNAPSHOT),
        'compliant': len(issues) == 0,
        'issues': issues,
    }


def _transferable_sim_profit(sim_balance: float) -> float:
    if SIMULATION_INCLUDE_DEFAULT_IN_TRANSFERABLE:
        return max(0.0, float(sim_balance))
    return max(0.0, float(sim_balance) - float(SIMULATION_START_BALANCE))


def _sim_overdraft_amount(sim_balance: float) -> float:
    return max(0.0, 0.0 - float(sim_balance))


USDC_SUPPORTED_NETWORKS = {"ERC20", "TRC20", "BASE", "SOL"}
BTC_SUPPORTED_NETWORKS = {"BTC"}
_ADDR_RE_EVM = re.compile(r"^0x[a-fA-F0-9]{40}$")
_ADDR_RE_TRC20 = re.compile(r"^T[1-9A-HJ-NP-Za-km-z]{33}$")
_ADDR_RE_SOL = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
_ADDR_RE_BTC_LEGACY = re.compile(r"^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$")
_ADDR_RE_BTC_BECH32 = re.compile(r"^(bc1)[ac-hj-np-z02-9]{11,71}$")
_TX_RE_EVM = re.compile(r"^0x[a-fA-F0-9]{64}$")
_TX_RE_HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")
_TX_RE_SOL = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{64,128}$")


def _is_valid_address_for_network(network: str, address: str) -> bool:
    net = str(network or "").strip().upper()
    addr = str(address or "").strip()
    if not addr:
        return False
    if net in {"ERC20", "BASE"}:
        return bool(_ADDR_RE_EVM.fullmatch(addr))
    if net == "TRC20":
        return bool(_ADDR_RE_TRC20.fullmatch(addr))
    if net == "SOL":
        return bool(_ADDR_RE_SOL.fullmatch(addr))
    if net == "BTC":
        return bool(_ADDR_RE_BTC_LEGACY.fullmatch(addr) or _ADDR_RE_BTC_BECH32.fullmatch(addr.lower()))
    return False


def _is_valid_tx_hash_for_network(network: str, tx_hash: str) -> bool:
    net = str(network or "").strip().upper()
    value = str(tx_hash or "").strip()
    if not value:
        return False
    if net in {"ERC20", "BASE"}:
        return bool(_TX_RE_EVM.fullmatch(value))
    if net in {"TRC20", "BTC"}:
        return bool(_TX_RE_HEX64.fullmatch(value))
    if net == "SOL":
        return bool(_TX_RE_SOL.fullmatch(value))
    return False


def _broadcast_btc_with_provider(address: str, amount: float, destination_tag: Optional[str] = None) -> str:
    if BTC_BROADCAST_PROVIDER != 'custodial-http':
        raise RuntimeError('BTC auto-send provider is not configured. Set BTC_BROADCAST_PROVIDER=custodial-http.')
    if not BTC_SEND_API_URL:
        raise RuntimeError('BTC_SEND_API_URL is missing.')

    headers = {'Content-Type': 'application/json'}
    if BTC_SEND_API_KEY:
        headers['Authorization'] = f'Bearer {BTC_SEND_API_KEY}'

    payload = {
        'asset': 'BTC',
        'network': 'BTC',
        'to_address': str(address),
        'amount': float(amount),
    }
    if BTC_SEND_FROM_WALLET:
        payload['from_wallet'] = BTC_SEND_FROM_WALLET
    if destination_tag:
        payload['destination_tag'] = str(destination_tag)

    try:
        response = requests.post(BTC_SEND_API_URL, headers=headers, json=payload, timeout=30)
    except Exception as exc:
        raise RuntimeError(f'BTC provider request failed: {exc}')

    body = None
    try:
        body = response.json()
    except Exception:
        body = None

    if response.status_code >= 300:
        detail = body if body is not None else response.text
        raise RuntimeError(f'BTC provider rejected transfer ({response.status_code}): {detail}')

    tx_hash = None
    if isinstance(body, dict):
        tx_hash = body.get('tx_hash') or body.get('txid') or body.get('hash')
    if not tx_hash:
        raise RuntimeError('BTC provider response missing tx hash (tx_hash/txid/hash).')
    if not _is_valid_tx_hash_for_network('BTC', str(tx_hash)):
        raise RuntimeError('BTC provider returned invalid tx hash format.')
    return str(tx_hash)


def _broadcast_crypto_with_provider(asset: str, network: str, address: str, amount: float, destination_tag: Optional[str] = None) -> str:
    if BTC_BROADCAST_PROVIDER != 'custodial-http':
        raise RuntimeError('Crypto auto-send provider is not configured. Set BTC_BROADCAST_PROVIDER=custodial-http.')

    api_url = CRYPTO_SEND_API_URL or BTC_SEND_API_URL
    if not api_url:
        raise RuntimeError('CRYPTO_SEND_API_URL (or BTC_SEND_API_URL) is missing.')

    headers = {'Content-Type': 'application/json'}
    api_key = CRYPTO_SEND_API_KEY or BTC_SEND_API_KEY
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'

    payload = {
        'asset': str(asset).upper(),
        'network': str(network).upper(),
        'to_address': str(address),
        'amount': float(amount),
    }
    from_wallet = CRYPTO_SEND_FROM_WALLET or BTC_SEND_FROM_WALLET
    if from_wallet:
        payload['from_wallet'] = from_wallet
    if destination_tag:
        payload['destination_tag'] = str(destination_tag)

    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
    except Exception as exc:
        raise RuntimeError(f'Crypto provider request failed: {exc}')

    body = None
    try:
        body = response.json()
    except Exception:
        body = None

    if response.status_code >= 300:
        detail = body if body is not None else response.text
        raise RuntimeError(f'Crypto provider rejected transfer ({response.status_code}): {detail}')

    tx_hash = None
    if isinstance(body, dict):
        tx_hash = body.get('tx_hash') or body.get('txid') or body.get('hash')
    if not tx_hash:
        raise RuntimeError('Crypto provider response missing tx hash (tx_hash/txid/hash).')
    if not _is_valid_tx_hash_for_network(str(network).upper(), str(tx_hash)):
        raise RuntimeError(f'Crypto provider returned invalid tx hash format for {str(network).upper()}.')
    return str(tx_hash)


def _map_network_to_binance(network: str) -> Optional[str]:
    net = str(network or '').strip().upper()
    mapping = {
        'BTC': 'BTC',
        'ERC20': 'ETH',
        'TRC20': 'TRX',
        'BASE': 'BASE',
        'SOL': 'SOL',
    }
    return mapping.get(net)


def _broadcast_with_binance(asset: str, network: str, address: str, amount: float, destination_tag: Optional[str] = None) -> str:
    if not BINANCE_API_KEY or not BINANCE_API_SECRET:
        raise RuntimeError('BINANCE_API_KEY/BINANCE_API_SECRET are missing.')

    coin = str(asset or '').strip().upper()
    net = _map_network_to_binance(network)
    if not net:
        raise RuntimeError(f'Unsupported network for Binance provider: {network}')

    timestamp = int(time.time() * 1000)
    params = {
        'coin': coin,
        'address': str(address),
        'amount': f"{float(amount):.8f}",
        'network': net,
        'timestamp': str(timestamp),
        'recvWindow': '60000',
    }
    if destination_tag:
        params['addressTag'] = str(destination_tag)

    query = urllib.parse.urlencode(params)
    signature = hmac.new(
        BINANCE_API_SECRET.encode('utf-8'),
        query.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()
    url = f"{BINANCE_API_BASE_URL}/sapi/v1/capital/withdraw/apply?{query}&signature={signature}"

    headers = {
        'X-MBX-APIKEY': BINANCE_API_KEY,
        'Content-Type': 'application/json',
    }

    try:
        response = requests.post(url, headers=headers, timeout=30)
    except Exception as exc:
        raise RuntimeError(f'Binance request failed: {exc}')

    body = None
    try:
        body = response.json()
    except Exception:
        body = None

    if response.status_code >= 300:
        detail = body if body is not None else response.text
        raise RuntimeError(f'Binance rejected withdrawal ({response.status_code}): {detail}')

    if isinstance(body, dict):
        withdraw_id = body.get('id') or body.get('withdrawOrderId') or body.get('msg')
        if withdraw_id:
            # Binance returns withdrawal id (not on-chain tx hash) immediately; use prefixed id for traceability.
            return f"binance:{withdraw_id}"

    raise RuntimeError('Binance response missing withdrawal id.')


def _attempt_auto_broadcast_withdrawal(asset: str, network: str, address: str, amount: float, destination_tag: Optional[str] = None) -> Tuple[Optional[str], Optional[str]]:
    try:
        asset_u = str(asset or '').strip().upper()
        network_u = str(network or '').strip().upper()

        if BTC_BROADCAST_PROVIDER == 'binance':
            if asset_u == 'BTC' and network_u == 'BTC':
                return _broadcast_with_binance(asset='BTC', network='BTC', address=address, amount=amount, destination_tag=destination_tag), None
            if asset_u == 'USDC' and network_u in USDC_SUPPORTED_NETWORKS:
                return _broadcast_with_binance(asset='USDC', network=network_u, address=address, amount=amount, destination_tag=destination_tag), None
            return None, f'Binance provider supports BTC/BTC and USDC on {", ".join(sorted(USDC_SUPPORTED_NETWORKS))}.'

        if asset_u == 'BTC' and network_u == 'BTC':
            return _broadcast_btc_with_provider(address=address, amount=amount, destination_tag=destination_tag), None
        if asset_u == 'USDC' and network_u in USDC_SUPPORTED_NETWORKS:
            return _broadcast_crypto_with_provider(asset='USDC', network=network_u, address=address, amount=amount, destination_tag=destination_tag), None
        return None, f'Auto-broadcast is not configured for {asset_u}/{network_u}.'
    except Exception as exc:
        return None, str(exc)


def _finalize_withdrawal_auto_result(withdrawal_id: int, tx_hash: Optional[str], error_message: Optional[str]) -> Tuple[str, Optional[str], Optional[str]]:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    final_status = 'requested'
    final_tx_hash = None
    final_failure = None
    try:
        c.execute('BEGIN IMMEDIATE')
        c.execute('''
            SELECT user_id, amount, status
            FROM crypto_withdrawals
            WHERE id=?
            LIMIT 1
        ''', (int(withdrawal_id),))
        row = c.fetchone()
        if not row:
            conn.commit()
            return 'unknown', None, 'withdrawal_not_found'

        target_user_id = int(row[0])
        amount = float(row[1])
        current_status = str(row[2] or '').lower()
        if current_status != 'requested':
            conn.commit()
            return current_status, None, None

        if tx_hash:
            c.execute('''
                UPDATE crypto_withdrawals
                SET status='sent', tx_hash=?, failure_reason=NULL, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (str(tx_hash), int(withdrawal_id)))
            final_status = 'sent'
            final_tx_hash = str(tx_hash)
        else:
            c.execute('SELECT balance FROM users WHERE id=?', (target_user_id,))
            user_row = c.fetchone()
            if user_row:
                current_balance = float(user_row[0]) if user_row[0] is not None else 0.0
                c.execute('UPDATE users SET balance=? WHERE id=?', (round(current_balance + amount, 2), target_user_id))
            final_failure = (error_message or 'Auto-broadcast failed').strip()
            c.execute('''
                UPDATE crypto_withdrawals
                SET status='failed', failure_reason=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (final_failure, int(withdrawal_id)))
            final_status = 'failed'

        conn.commit()
    finally:
        conn.close()
    return final_status, final_tx_hash, final_failure


def _is_insufficient_balance_error(reason: Optional[str]) -> bool:
    text = str(reason or "").lower()
    if not text:
        return False
    return (
        "insufficientbalance" in text
        or "insufficient balance" in text
        or "account balance" in text and "insufficient" in text
        or "not enough balance" in text
    )


def _is_shadow_fallback_eligible(reason: Optional[str]) -> bool:
    text = str(reason or "").lower()
    if not text:
        return False
    if _is_insufficient_balance_error(reason):
        return True
    return (
        "invalidtoken" in text
        or "token is invalid" in text
        or ("authorize" in text and "invalid" in text)
        or "ratelimit" in text
        or "rate limit" in text
        or "websockettimeoutexception" in text
        or "connection timed out" in text
        or "temporarily unavailable" in text
    )


def _resolve_shadow_fallback_enabled(override_value: Optional[bool]) -> bool:
    return False


def _resolve_dominance_guard_enabled(override_value: Optional[bool]) -> bool:
    if override_value is None:
        return bool(ALFA_DOMINANCE_GUARD_ENABLED)
    return bool(override_value)


def _set_trade_execution_meta(c: sqlite3.Cursor, trade_id: int, execution_mode: str, shadow_fallback: bool = False) -> None:
    try:
        c.execute(
            "UPDATE trades SET execution_mode=?, shadow_fallback=? WHERE id=?",
            (str(execution_mode or 'unknown'), 1 if bool(shadow_fallback) else 0, int(trade_id))
        )
    except Exception:
        pass


def _preferred_execution_modes_for_mode(mode: Optional[str]) -> List[str]:
    normalized = str(mode or '').strip().lower()
    if normalized == 'real':
        return ['live_real']
    if normalized == 'simulation':
        return ['simulation']
    if normalized == 'shadow':
        return ['shadow_paper']
    return []


def _fetch_recent_trade_rows(
    c: sqlite3.Cursor,
    user_id: int,
    limit: int,
    symbol: Optional[str] = None,
    execution_modes: Optional[List[str]] = None,
) -> List[tuple]:
    safe_limit = max(1, int(limit or 1))
    params: List = [user_id]
    where_parts = ["user_id=?"]

    if symbol:
        where_parts.append("symbol=?")
        params.append(str(symbol).upper())

    mode_clause = ""
    if execution_modes:
        placeholders = ",".join(["?"] * len(execution_modes))
        mode_clause = f" AND COALESCE(execution_mode, '') IN ({placeholders})"
        params.extend([str(m) for m in execution_modes])

    params.append(safe_limit)

    sql = f"SELECT win, symbol FROM trades WHERE {' AND '.join(where_parts)}{mode_clause} ORDER BY created_at DESC LIMIT ?"
    try:
        c.execute(sql, tuple(params))
        return c.fetchall()
    except sqlite3.OperationalError:
        fallback_params = [user_id]
        fallback_where = ["user_id=?"]
        if symbol:
            fallback_where.append("symbol=?")
            fallback_params.append(str(symbol).upper())
        fallback_params.append(safe_limit)
        c.execute(
            f"SELECT win, symbol FROM trades WHERE {' AND '.join(fallback_where)} ORDER BY created_at DESC LIMIT ?",
            tuple(fallback_params),
        )
        return c.fetchall()


def _auto_reset_simulation_wallet_if_needed(user_id: int, current_sim_balance: Optional[float] = None) -> Tuple[float, bool]:
    sim_balance = float(current_sim_balance) if current_sim_balance is not None else None
    if sim_balance is None:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user_id,))
        row = c.fetchone()
        conn.close()
        sim_balance = float(row[0]) if row and row[0] is not None else 0.0

    if sim_balance > 0:
        return sim_balance, False

    reset_balance = float(SIMULATION_START_BALANCE)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET sim_balance=? WHERE id=?", (reset_balance, user_id))
    conn.commit()
    conn.close()
    return reset_balance, True


def _compute_adaptive_live_tuning(c: sqlite3.Cursor, user_id: int, mode_hint: Optional[str]) -> dict:
    if (not ALFA_ADAPTIVE_TUNING_ENABLED) or str(mode_hint or '').strip().lower() != 'real':
        return {
            "enabled": bool(ALFA_ADAPTIVE_TUNING_ENABLED),
            "applied": False,
            "sample": 0,
            "entry_shift": 0.0,
            "dominance_shift": 0.0,
            "confidence_offset": 0.0,
            "win_rate": 0.0,
            "pnl_sum": 0.0,
            "pnl_per_trade": 0.0,
            "loss_streak": 0,
            "reason": "Adaptive tuning inactive for non-real mode",
        }

    try:
        c.execute(
            """
            SELECT win, profit
            FROM trades
            WHERE user_id=?
              AND COALESCE(execution_mode,'')='live_real'
              AND profit IS NOT NULL
              AND ABS(profit) <= ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user_id, STATS_OUTLIER_ABS_PROFIT, ALFA_ADAPTIVE_LOOKBACK),
        )
        rows = c.fetchall()
    except Exception:
        rows = []

    filtered_rows = []
    for row in rows:
        win = bool(row[0])
        profit = float(row[1] or 0.0)
        if (not win) and abs(profit) < 1e-9:
            continue
        filtered_rows.append((win, profit))

    sample = len(filtered_rows)
    if sample < ALFA_ADAPTIVE_MIN_SAMPLE:
        return {
            "enabled": True,
            "applied": False,
            "sample": sample,
            "entry_shift": 0.0,
            "dominance_shift": 0.0,
            "confidence_offset": 0.0,
            "win_rate": 0.0,
            "pnl_sum": 0.0,
            "pnl_per_trade": 0.0,
            "loss_streak": 0,
            "reason": f"Need at least {ALFA_ADAPTIVE_MIN_SAMPLE} settled live trades",
        }

    wins = sum(1 for w, _ in filtered_rows if w)
    win_rate = (wins / sample) * 100.0
    pnl_sum = sum(float(p) for _, p in filtered_rows)
    pnl_per_trade = pnl_sum / sample

    loss_streak = 0
    for w, p in filtered_rows:
        if w:
            break
        if abs(float(p)) < 1e-9:
            continue
        loss_streak += 1

    pressure = 0.0
    target_wr = float(ALFA_SMARTAI_TARGET_WINRATE)
    if win_rate < target_wr:
        pressure += min(2.6, (target_wr - win_rate) / 5.0)
    if pnl_per_trade < 0.0:
        pressure += min(2.6, abs(pnl_per_trade) / 0.35)
    if loss_streak >= 3:
        pressure += min(2.0, (loss_streak - 2) * 0.7)

    momentum = 0.0
    if win_rate >= 60.0 and pnl_per_trade > 0 and loss_streak == 0:
        momentum += min(1.8, ((win_rate - 60.0) / 10.0) + min(1.0, pnl_per_trade / 0.45))

    raw_shift = pressure - momentum
    entry_shift = max(-1.5, min(ALFA_ADAPTIVE_ENTRY_SHIFT_MAX, raw_shift * 0.6))
    dominance_shift = max(-1.0, min(ALFA_ADAPTIVE_DOMINANCE_SHIFT_MAX, raw_shift * 0.45))
    confidence_offset = max(-3.0, min(1.5, -raw_shift * 0.8))

    reason = "Neutral"
    if raw_shift > 0.25:
        reason = f"Tightened thresholds after weak live performance vs target {round(target_wr, 2)}%"
    elif raw_shift < -0.25:
        reason = "Slightly relaxed thresholds after strong live performance"

    return {
        "enabled": True,
        "applied": True,
        "sample": int(sample),
        "entry_shift": round(entry_shift, 2),
        "dominance_shift": round(dominance_shift, 2),
        "confidence_offset": round(confidence_offset, 2),
        "win_rate": round(win_rate, 2),
        "pnl_sum": round(pnl_sum, 2),
        "pnl_per_trade": round(pnl_per_trade, 4),
        "loss_streak": int(loss_streak),
        "reason": reason,
    }


def _resolve_analysis_window(mode_hint: Optional[str], sample_size: int = 30, prediction_window: int = 24) -> tuple[int, int]:
    requested_sample = max(12, min(100, int(sample_size or 30)))
    requested_prediction = max(12, min(requested_sample, int(prediction_window or 24)))
    if not ALFA_FAST_ANALYSIS_ENABLED:
        return requested_sample, requested_prediction

    safe_mode = str(mode_hint or '').strip().lower()
    if safe_mode == 'real':
        return int(ALFA_FAST_ANALYSIS_REAL_SAMPLE), int(ALFA_FAST_ANALYSIS_REAL_PREDICTION)
    if safe_mode == 'simulation':
        return int(ALFA_FAST_ANALYSIS_SIM_SAMPLE), int(ALFA_FAST_ANALYSIS_SIM_PREDICTION)
    return requested_sample, requested_prediction


def _get_shield_status(user_id: int) -> dict:
    real_balance, sim_balance, deriv_mirror_balance = _get_user_wallet_snapshot_v2(user_id)
    transferable = round(_transferable_sim_profit(sim_balance), 2)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT COUNT(*), COALESCE(SUM(CASE WHEN COALESCE(sim_budget_mode,0)=1 THEN COALESCE(sim_risk_unit, amount * ?) ELSE 0 END), 0)
        FROM trades t
        WHERE t.user_id=?
          AND t.contract_id IS NOT NULL
          AND ABS(COALESCE(t.profit, 0)) < 0.000001
          AND NOT EXISTS (
            SELECT 1 FROM shield_reconciliations sr
            WHERE sr.user_id=t.user_id AND sr.trade_id=t.id
          )
    """, (ALFA_FIXED_RISK_RATIO, user_id))
    pending_row = c.fetchone() or (0, 0)

    c.execute("""
        SELECT COUNT(*), COALESCE(SUM(shield_charged), 0)
        FROM shield_reconciliations
        WHERE user_id=? AND COALESCE(shield_charged, 0) > 0
    """, (user_id,))
    charged_row = c.fetchone() or (0, 0)

    c.execute("SELECT COUNT(*) FROM shield_reconciliations WHERE user_id=?", (user_id,))
    settled_count = int((c.fetchone() or [0])[0] or 0)
    conn.close()

    return {
        "real_balance": round(real_balance, 2),
        "usd_live_balance": round(real_balance, 2),
        "sim_balance": round(sim_balance, 2),
        "deriv_mirror_balance": round(deriv_mirror_balance, 2),
        "transferable_profit": transferable,
        "pending_contracts": int(pending_row[0] or 0),
        "pending_shield_risk_estimate": round(float(pending_row[1] or 0.0), 2),
        "settled_pending_count": settled_count,
        "sim_overdraft_amount": round(_sim_overdraft_amount(sim_balance), 2),
        "sim_overdraft_enabled": bool(SHIELD_ALLOW_SIM_OVERDRAFT),
        "shield_losses_charged_count": int(charged_row[0] or 0),
        "shield_losses_charged_total": round(float(charged_row[1] or 0.0), 2),
        "deriv_connected": _has_user_deriv_token(user_id),
        "mode": _get_user_mode(user_id),
    }


def _reconcile_pending_shield_trades(user_id: int, max_items: int = 12) -> dict:
    mode = _get_user_mode(user_id)
    token_val = _get_user_deriv_token(user_id)
    safe_limit = max(1, min(50, int(max_items or 12)))

    if mode != 'real' or not token_val:
        return {
            "status": "skipped",
            "reason": "real_mode_with_deriv_required",
            "checked": 0,
            "settled": 0,
            "charged": 0,
            "charged_amount": 0.0,
            "balance_delta": 0.0,
        }

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT t.id, t.amount, t.contract_id, COALESCE(t.sim_budget_mode, 0), COALESCE(t.sim_risk_unit, 0.0)
        FROM trades t
        WHERE t.user_id=?
          AND t.contract_id IS NOT NULL
          AND ABS(COALESCE(t.profit, 0)) < 0.000001
          AND NOT EXISTS (
            SELECT 1 FROM shield_reconciliations sr
            WHERE sr.user_id=t.user_id AND sr.trade_id=t.id
          )
        ORDER BY t.id DESC
        LIMIT ?
    """, (user_id, safe_limit))
    candidates = c.fetchall()
    conn.close()

    if not candidates:
        return {
            "status": "ok",
            "reason": "no_pending_contracts",
            "checked": 0,
            "settled": 0,
            "charged": 0,
            "charged_amount": 0.0,
            "balance_delta": 0.0,
        }

    client = DerivClient(base_url=_get_setting('deriv_balance_endpoint') or None)
    settled_rows = []
    for trade_id, amount, contract_id, sim_budget_mode, sim_risk_unit in candidates:
        settlement = client.get_contract_settlement(token_val, str(contract_id))
        if not settlement or not settlement.get('settled'):
            continue
        profit = settlement.get('profit')
        if profit is None:
            continue
        settled_rows.append({
            "trade_id": int(trade_id),
            "amount": float(amount or 0.0),
            "contract_id": str(contract_id),
            "profit": round(float(profit), 2),
            "sim_budget_mode": int(sim_budget_mode or 0),
            "sim_risk_unit": round(float(sim_risk_unit or 0.0), 2),
        })

    if not settled_rows:
        return {
            "status": "ok",
            "reason": "pending_not_settled_yet",
            "checked": len(candidates),
            "settled": 0,
            "charged": 0,
            "charged_amount": 0.0,
            "balance_delta": 0.0,
        }

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("BEGIN IMMEDIATE")
    c.execute("SELECT balance, sim_balance FROM users WHERE id=?", (user_id,))
    urow = c.fetchone()
    real_balance = float(urow[0]) if urow and urow[0] is not None else 0.0
    sim_balance = float(urow[1]) if urow and urow[1] is not None else 0.0

    charged_count = 0
    charged_amount = 0.0
    balance_delta = 0.0

    for row in settled_rows:
        profit = float(row["profit"])
        is_win = 1 if profit > 0 else 0
        c.execute("UPDATE trades SET profit=?, win=? WHERE id=? AND user_id=?", (profit, is_win, row["trade_id"], user_id))

        real_balance = round(real_balance + profit, 2)
        balance_delta = round(balance_delta + profit, 2)

        shield_charged = 0.0
        if int(row["sim_budget_mode"]) == 1 and profit < 0:
            risk_unit = round(float(row["sim_risk_unit"] or 0.0), 2)
            if risk_unit <= 0:
                risk_unit = round(float(row["amount"]) * float(ALFA_FIXED_RISK_RATIO), 2)
            transferable = round(_transferable_sim_profit(sim_balance), 2)
            shield_charged = round(min(risk_unit, max(0.0, transferable)), 2)
            if shield_charged > 0:
                sim_balance = round(sim_balance - shield_charged, 2)
                charged_count += 1
                charged_amount = round(charged_amount + shield_charged, 2)

        c.execute("""
            INSERT OR IGNORE INTO shield_reconciliations (
                user_id, trade_id, contract_id, settled_profit, shield_charged, status
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, row["trade_id"], row["contract_id"], profit, shield_charged, 'settled'))

    c.execute("UPDATE users SET balance=?, sim_balance=? WHERE id=?", (real_balance, sim_balance, user_id))
    conn.commit()
    conn.close()

    return {
        "status": "ok",
        "reason": "reconciled",
        "checked": len(candidates),
        "settled": len(settled_rows),
        "charged": int(charged_count),
        "charged_amount": round(charged_amount, 2),
        "balance_delta": round(balance_delta, 2),
    }


def _maybe_auto_reconcile_shield(user_id: int, max_items: int = 5) -> Optional[dict]:
    mode = _get_user_mode(user_id)
    if mode != 'real' or not _has_user_deriv_token(user_id):
        return None

    now = time.time()
    last_run = float(shield_auto_reconcile_cache.get(user_id, 0.0) or 0.0)
    if (now - last_run) < SHIELD_AUTO_RECONCILE_TTL:
        return None

    shield_auto_reconcile_cache[user_id] = now
    try:
        return _reconcile_pending_shield_trades(user_id, max_items=max_items)
    except Exception:
        return None


@app.get('/api/balance')
async def get_balance(user = Depends(get_current_user)):
    """Return user's balance. If a Deriv-type API token is present, attempt a live fetch."""
    _maybe_auto_reconcile_shield(user['id'])
    mode = _get_user_mode(user['id'])
    token_val = _get_user_deriv_token(user['id'])
    real_wallet, sim_wallet, deriv_mirror_balance = _get_user_wallet_snapshot_v2(user['id'])
    sim_auto_reset = False
    if mode == 'simulation':
        sim_wallet, sim_auto_reset = _auto_reset_simulation_wallet_if_needed(user['id'], sim_wallet)
    transferable_profit = round(_transferable_sim_profit(sim_wallet), 2)
    if mode == 'real' and token_val:
        live = _get_deriv_live_balance_for_user(user['id'])
        endpoint = _get_setting('deriv_balance_endpoint')
        return {
            "balance": round(real_wallet, 2) if USD_LIVE_WALLET_PRIMARY else round(float(live or real_wallet), 2),
            "source": "usd_live_wallet_primary" if USD_LIVE_WALLET_PRIMARY else ("deriv" if live is not None else "real_wallet"),
            "endpoint": endpoint,
            "mode": "real",
            "display_balance": round(real_wallet, 2),
            "real_balance_local": round(real_wallet, 2),
            "usd_live_balance": round(real_wallet, 2),
            "deriv_live_balance": round(float(live), 2) if live is not None else None,
            "deriv_mirror_balance": round(deriv_mirror_balance, 2),
            "sim_balance": round(sim_wallet, 2),
            "transferable_profit": transferable_profit,
            "note": "USD live wallet is primary for platform-side live trading controls; Deriv stays connected for execution and sync.",
        }

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    if mode == 'real':
        c.execute("SELECT balance FROM users WHERE id=?", (user['id'],))
        r = c.fetchone()
        conn.close()
        balance = float(r[0]) if r and r[0] is not None else 0.0
        if token_val:
            return {
                "balance": round(balance, 2),
                "source": "real_wallet",
                "mode": "real",
                "display_balance": round(balance, 2),
                "note": "Deriv is connected but live balance lookup failed; showing last known real balance.",
                "real_balance_local": round(real_wallet, 2),
                "usd_live_balance": round(real_wallet, 2),
                "deriv_mirror_balance": round(deriv_mirror_balance, 2),
                "sim_balance": round(sim_wallet, 2),
                "transferable_profit": transferable_profit,
            }
        return {
            "balance": round(balance, 2),
            "source": "real_wallet",
            "mode": "real",
            "display_balance": round(balance, 2),
            "note": "Real mode is enabled but no Deriv token is connected. Connect a Deriv token to trade live.",
            "real_balance_local": round(real_wallet, 2),
            "usd_live_balance": round(real_wallet, 2),
            "deriv_mirror_balance": round(deriv_mirror_balance, 2),
            "sim_balance": round(sim_wallet, 2),
            "transferable_profit": transferable_profit,
        }

    c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
    r = c.fetchone()
    conn.close()
    balance = float(r[0]) if r and r[0] is not None else 0.0
    return {
        "balance": round(balance, 2),
        "source": "simulation_wallet",
        "mode": "simulation",
        "display_balance": round(balance, 2),
        "note": "Using simulation funds. No active Deriv connection.",
        "real_balance_local": round(real_wallet, 2),
        "usd_live_balance": round(real_wallet, 2),
        "deriv_mirror_balance": round(deriv_mirror_balance, 2),
        "sim_balance": round(balance, 2),
        "transferable_profit": transferable_profit,
        "simulation_auto_reset": bool(sim_auto_reset),
    }


@app.get('/api/wallets/summary')
async def get_wallet_summary(user = Depends(get_current_user)):
    _maybe_auto_reconcile_shield(user['id'])
    mode = _get_user_mode(user['id'])
    real_balance, sim_balance, deriv_mirror_balance = _get_user_wallet_snapshot_v2(user['id'])
    if mode == 'simulation':
        sim_balance, _ = _auto_reset_simulation_wallet_if_needed(user['id'], sim_balance)
    transferable = _transferable_sim_profit(sim_balance)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT id, amount, sim_balance_before, sim_balance_after, real_balance_before, real_balance_after, transferable_before, transferable_after, created_at
        FROM wallet_transfers
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT 1
    """, (user['id'],))
    row = c.fetchone()
    conn.close()

    last_transfer = None
    if row:
        last_transfer = {
            "id": row[0],
            "amount": round(float(row[1]), 2),
            "sim_balance_before": round(float(row[2]), 2),
            "sim_balance_after": round(float(row[3]), 2),
            "real_balance_before": round(float(row[4]), 2),
            "real_balance_after": round(float(row[5]), 2),
            "transferable_before": round(float(row[6]), 2),
            "transferable_after": round(float(row[7]), 2),
            "created_at": row[8],
        }

    deriv_live_balance = _get_deriv_live_balance_for_user(user['id']) if _has_user_deriv_token(user['id']) else None
    return {
        "real_balance": round(real_balance, 2),
        "usd_live_balance": round(real_balance, 2),
        "sim_balance": round(sim_balance, 2),
        "deriv_mirror_balance": round(deriv_mirror_balance, 2),
        "deriv_live_balance": round(float(deriv_live_balance), 2) if deriv_live_balance is not None else None,
        "transferable_profit": round(transferable, 2),
        "mode": mode,
        "deriv_connected": _has_user_deriv_token(user['id']),
        "usd_live_wallet_primary": bool(USD_LIVE_WALLET_PRIMARY),
        "mirror_only_deriv_transfers_enabled": bool(ALLOW_MIRROR_ONLY_DERIV_TRANSFERS),
        "last_transfer": last_transfer,
        "shield_status": _get_shield_status(user['id']),
    }


@app.get('/api/wallets/deriv-compliance-status')
async def get_deriv_compliance_status(force_refresh: bool = False, user = Depends(get_current_user)):
    return _get_deriv_compliance_status(user['id'], force_refresh=bool(force_refresh))


@app.post('/api/wallets/sync-deriv-mirror')
async def sync_deriv_mirror_balance(user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if not _has_user_deriv_token(user['id']):
        raise HTTPException(409, 'Connect a Deriv token first.')

    live = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
    if live is None:
        raise HTTPException(502, 'Unable to fetch Deriv live balance now.')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT COALESCE(deriv_mirror_balance, 0.0) FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    before = float(row[0]) if row and row[0] is not None else 0.0
    after = round(float(live), 2)
    c.execute("UPDATE users SET deriv_mirror_balance=? WHERE id=?", (after, user['id']))
    conn.commit()
    conn.close()

    return {
        "status": "synced",
        "deriv_mirror_before": round(before, 2),
        "deriv_mirror_after": round(after, 2),
        "deriv_live_balance": round(after, 2),
    }


@app.get('/api/wallets/usd-deriv-transfers')
async def get_usd_deriv_transfers(limit: int = 20, user = Depends(get_current_user)):
    safe_limit = max(1, min(100, int(limit or 20)))
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT id, direction, amount, usd_live_before, usd_live_after,
               deriv_mirror_before, deriv_mirror_after, deriv_live_snapshot, note, created_at
        FROM usd_deriv_transfers
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT ?
    """, (user['id'], safe_limit))
    rows = c.fetchall()
    conn.close()

    items = []
    for row in rows:
        items.append({
            "id": int(row[0]),
            "direction": row[1],
            "amount": round(float(row[2]), 2),
            "usd_live_before": round(float(row[3]), 2),
            "usd_live_after": round(float(row[4]), 2),
            "deriv_mirror_before": round(float(row[5]), 2),
            "deriv_mirror_after": round(float(row[6]), 2),
            "deriv_live_snapshot": round(float(row[7]), 2) if row[7] is not None else None,
            "note": row[8],
            "created_at": row[9],
        })

    return {"transfers": items, "count": len(items)}


@app.post('/api/wallets/transfer-usd-to-deriv')
async def transfer_usd_live_to_deriv(req: WalletBridgeTransferRequest, user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if not _has_user_deriv_token(user['id']):
        raise HTTPException(409, 'Connect a Deriv token first.')
    amount = round(float(req.amount or 0.0), 2)
    if amount <= 0:
        raise HTTPException(400, 'Amount must be greater than 0.')
    if not ALLOW_MIRROR_ONLY_DERIV_TRANSFERS:
        raise HTTPException(
            409,
            'Automatic Deriv wallet funding from this API is disabled to guarantee broker-truth balances. '
            'Transfer on Deriv platform first, then run Sync Deriv Mirror.'
        )
    idem_key = (req.idempotency_key or '').strip() or None

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("BEGIN IMMEDIATE")
        if idem_key:
            c.execute("SELECT id, amount, usd_live_after, deriv_mirror_after, created_at FROM usd_deriv_transfers WHERE user_id=? AND idempotency_key=? LIMIT 1", (user['id'], idem_key))
            existing = c.fetchone()
            if existing:
                conn.commit()
                return {
                    "status": "success",
                    "idempotent_replay": True,
                    "transfer_id": existing[0],
                    "amount": round(float(existing[1]), 2),
                    "usd_live_after": round(float(existing[2]), 2),
                    "deriv_mirror_after": round(float(existing[3]), 2),
                    "created_at": existing[4],
                }

        c.execute("SELECT balance, COALESCE(deriv_mirror_balance, 0.0) FROM users WHERE id=?", (user['id'],))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'User not found')
        usd_before = float(row[0]) if row[0] is not None else 0.0
        deriv_before = float(row[1]) if row[1] is not None else 0.0

        if usd_before + 1e-9 < amount:
            raise HTTPException(409, f'Insufficient USD live wallet balance. Available ${usd_before:.2f}.')

        usd_after = round(usd_before - amount, 2)
        deriv_after = round(deriv_before + amount, 2)
        deriv_live_snapshot = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
        if DERIV_MIRROR_TRANSFER_REQUIRE_LIVE_SNAPSHOT and deriv_live_snapshot is None:
            raise HTTPException(
                502,
                'Unable to verify Deriv live balance now. Retry later to keep mirror reconciliation compliant.'
            )

        c.execute("UPDATE users SET balance=?, deriv_mirror_balance=? WHERE id=?", (usd_after, deriv_after, user['id']))
        c.execute("""
            INSERT INTO usd_deriv_transfers (
                user_id, direction, amount, usd_live_before, usd_live_after,
                deriv_mirror_before, deriv_mirror_after, deriv_live_snapshot,
                idempotency_key, note
            ) VALUES (?, 'usd_to_deriv', ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user['id'], amount, usd_before, usd_after, deriv_before, deriv_after,
            deriv_live_snapshot, idem_key, (req.note or 'USD live wallet -> Deriv mirror transfer').strip()
        ))
        transfer_id = c.lastrowid
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(409, 'Duplicate transfer request detected.')
    finally:
        conn.close()

    return {
        "status": "success",
        "idempotent_replay": False,
        "transfer_id": transfer_id,
        "direction": "usd_to_deriv",
        "amount": round(amount, 2),
        "usd_live_before": round(usd_before, 2),
        "usd_live_after": round(usd_after, 2),
        "deriv_mirror_before": round(deriv_before, 2),
        "deriv_mirror_after": round(deriv_after, 2),
        "deriv_live_snapshot": round(float(deriv_live_snapshot), 2) if deriv_live_snapshot is not None else None,
    }


@app.post('/api/wallets/transfer-deriv-to-usd')
async def transfer_deriv_to_usd_live(req: WalletBridgeTransferRequest, user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if not _has_user_deriv_token(user['id']):
        raise HTTPException(409, 'Connect a Deriv token first.')
    amount = round(float(req.amount or 0.0), 2)
    if amount <= 0:
        raise HTTPException(400, 'Amount must be greater than 0.')
    if not ALLOW_MIRROR_ONLY_DERIV_TRANSFERS:
        raise HTTPException(
            409,
            'Automatic Deriv wallet withdrawal to this API is disabled to guarantee broker-truth balances. '
            'Withdraw on Deriv platform first, then run Sync Deriv Mirror and update USD wallet intentionally.'
        )
    idem_key = (req.idempotency_key or '').strip() or None

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("BEGIN IMMEDIATE")
        if idem_key:
            c.execute("SELECT id, amount, usd_live_after, deriv_mirror_after, created_at FROM usd_deriv_transfers WHERE user_id=? AND idempotency_key=? LIMIT 1", (user['id'], idem_key))
            existing = c.fetchone()
            if existing:
                conn.commit()
                return {
                    "status": "success",
                    "idempotent_replay": True,
                    "transfer_id": existing[0],
                    "amount": round(float(existing[1]), 2),
                    "usd_live_after": round(float(existing[2]), 2),
                    "deriv_mirror_after": round(float(existing[3]), 2),
                    "created_at": existing[4],
                }

        c.execute("SELECT balance, COALESCE(deriv_mirror_balance, 0.0) FROM users WHERE id=?", (user['id'],))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'User not found')
        usd_before = float(row[0]) if row[0] is not None else 0.0
        deriv_before = float(row[1]) if row[1] is not None else 0.0
        if deriv_before + 1e-9 < amount:
            raise HTTPException(409, f'Insufficient Deriv mirror balance. Available ${deriv_before:.2f}. Sync Deriv mirror first if needed.')

        usd_after = round(usd_before + amount, 2)
        deriv_after = round(deriv_before - amount, 2)
        deriv_live_snapshot = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
        if DERIV_MIRROR_TRANSFER_REQUIRE_LIVE_SNAPSHOT and deriv_live_snapshot is None:
            raise HTTPException(
                502,
                'Unable to verify Deriv live balance now. Retry later to keep mirror reconciliation compliant.'
            )

        c.execute("UPDATE users SET balance=?, deriv_mirror_balance=? WHERE id=?", (usd_after, deriv_after, user['id']))
        c.execute("""
            INSERT INTO usd_deriv_transfers (
                user_id, direction, amount, usd_live_before, usd_live_after,
                deriv_mirror_before, deriv_mirror_after, deriv_live_snapshot,
                idempotency_key, note
            ) VALUES (?, 'deriv_to_usd', ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user['id'], amount, usd_before, usd_after, deriv_before, deriv_after,
            deriv_live_snapshot, idem_key, (req.note or 'Deriv mirror -> USD live wallet transfer').strip()
        ))
        transfer_id = c.lastrowid
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(409, 'Duplicate transfer request detected.')
    finally:
        conn.close()

    return {
        "status": "success",
        "idempotent_replay": False,
        "transfer_id": transfer_id,
        "direction": "deriv_to_usd",
        "amount": round(amount, 2),
        "usd_live_before": round(usd_before, 2),
        "usd_live_after": round(usd_after, 2),
        "deriv_mirror_before": round(deriv_before, 2),
        "deriv_mirror_after": round(deriv_after, 2),
        "deriv_live_snapshot": round(float(deriv_live_snapshot), 2) if deriv_live_snapshot is not None else None,
    }


@app.post('/api/wallets/crypto-withdrawals/request')
async def request_crypto_withdrawal(req: CryptoWithdrawalRequest, user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if user['id'] == 0:
        raise HTTPException(400, 'ALFA master virtual account cannot request crypto withdrawals')

    asset = str(req.asset or '').strip().upper()
    network = str(req.network or '').strip().upper()
    address = str(req.address or '').strip()
    amount = round(float(req.amount or 0.0), 2)
    destination_tag = (req.destination_tag or '').strip() or None
    idem_key = (req.idempotency_key or '').strip() or None
    note = (req.note or '').strip() or None

    if asset == 'USDC':
        if network not in USDC_SUPPORTED_NETWORKS:
            raise HTTPException(400, f'Unsupported USDC network. Supported: {", ".join(sorted(USDC_SUPPORTED_NETWORKS))}.')
    elif asset == 'BTC':
        if network not in BTC_SUPPORTED_NETWORKS:
            raise HTTPException(400, 'Unsupported BTC network. Supported: BTC.')
    else:
        raise HTTPException(400, 'Supported assets: USDC, BTC.')
    if not _is_valid_address_for_network(network, address):
        raise HTTPException(400, f'Invalid destination address format for {network}.')
    if amount <= 0:
        raise HTTPException(400, 'Amount must be greater than 0.')
    if idem_key and len(idem_key) > 120:
        raise HTTPException(400, 'idempotency_key is too long (max 120 chars)')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('BEGIN IMMEDIATE')

        if idem_key:
            c.execute('''
                SELECT id, amount, usd_live_after, status, created_at
                FROM crypto_withdrawals
                WHERE user_id=? AND idempotency_key=?
                LIMIT 1
            ''', (user['id'], idem_key))
            existing = c.fetchone()
            if existing:
                conn.commit()
                return {
                    'status': 'success',
                    'idempotent_replay': True,
                    'withdrawal_id': int(existing[0]),
                    'amount': round(float(existing[1]), 2),
                    'usd_live_after': round(float(existing[2]), 2),
                    'withdrawal_status': existing[3],
                    'created_at': existing[4],
                }

        c.execute('SELECT balance FROM users WHERE id=?', (user['id'],))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'User not found')

        usd_before = float(row[0]) if row[0] is not None else 0.0
        if usd_before + 1e-9 < amount:
            raise HTTPException(409, f'Insufficient USD live wallet balance. Available ${usd_before:.2f}.')

        usd_after = round(usd_before - amount, 2)
        c.execute('UPDATE users SET balance=? WHERE id=?', (usd_after, user['id']))
        c.execute('''
            INSERT INTO crypto_withdrawals (
                user_id, asset, network, address, destination_tag, amount,
                usd_live_before, usd_live_after, status, idempotency_key, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'requested', ?, ?)
        ''', (
            user['id'], asset, network, address, destination_tag, amount,
            usd_before, usd_after, idem_key, note
        ))
        withdrawal_id = c.lastrowid
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(409, 'Duplicate withdrawal request detected.')
    finally:
        conn.close()

    auto_broadcast_attempted = False
    auto_broadcast_error = None
    final_withdrawal_status = 'requested'
    if CRYPTO_AUTO_BROADCAST_ENABLED:
        auto_broadcast_attempted = True
        tx_hash, auto_err = _attempt_auto_broadcast_withdrawal(
            asset=asset,
            network=network,
            address=address,
            amount=amount,
            destination_tag=destination_tag,
        )
        final_status, final_tx_hash, final_failure = _finalize_withdrawal_auto_result(
            withdrawal_id=int(withdrawal_id),
            tx_hash=tx_hash,
            error_message=auto_err,
        )
        final_withdrawal_status = final_status
        if final_status == 'sent':
            return {
                'status': 'success',
                'idempotent_replay': False,
                'withdrawal_id': int(withdrawal_id),
                'withdrawal_status': 'sent',
                'asset': asset,
                'network': network,
                'address': address,
                'destination_tag': destination_tag,
                'amount': round(amount, 2),
                'usd_live_before': round(usd_before, 2),
                'usd_live_after': round(usd_after, 2),
                'tx_hash': final_tx_hash,
                'auto_broadcast': True,
            }
        auto_broadcast_error = final_failure or auto_err or 'Auto-broadcast failed'
        if final_status == 'failed':
            return {
                'status': 'failed',
                'idempotent_replay': False,
                'withdrawal_id': int(withdrawal_id),
                'withdrawal_status': 'failed',
                'asset': asset,
                'network': network,
                'address': address,
                'destination_tag': destination_tag,
                'amount': round(amount, 2),
                'usd_live_before': round(usd_before, 2),
                'usd_live_after': round(usd_after, 2),
                'auto_broadcast': True,
                'auto_broadcast_error': auto_broadcast_error,
                'next_step': 'Set valid payout provider config and retry with a new withdrawal request.',
            }

    return {
        'status': 'success',
        'idempotent_replay': False,
        'withdrawal_id': int(withdrawal_id),
        'withdrawal_status': final_withdrawal_status,
        'asset': asset,
        'network': network,
        'address': address,
        'destination_tag': destination_tag,
        'amount': round(amount, 2),
        'usd_live_before': round(usd_before, 2),
        'usd_live_after': round(usd_after, 2),
        'auto_broadcast': bool(auto_broadcast_attempted),
        'auto_broadcast_error': auto_broadcast_error,
        'next_step': f'Treasury/admin should send on-chain {asset} and then mark this withdrawal as sent with tx_hash.'
    }


@app.get('/api/wallets/crypto-withdrawals')
async def get_crypto_withdrawals(limit: int = 20, user = Depends(get_current_user)):
    safe_limit = max(1, min(200, int(limit or 20)))
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        SELECT id, asset, network, address, destination_tag, amount,
               usd_live_before, usd_live_after, status, tx_hash, failure_reason,
               note, created_at, updated_at
        FROM crypto_withdrawals
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT ?
    ''', (user['id'], safe_limit))
    rows = c.fetchall()
    conn.close()

    items = []
    for row in rows:
        items.append({
            'id': int(row[0]),
            'asset': row[1],
            'network': row[2],
            'address': row[3],
            'destination_tag': row[4],
            'amount': round(float(row[5]), 2),
            'usd_live_before': round(float(row[6]), 2),
            'usd_live_after': round(float(row[7]), 2),
            'status': row[8],
            'tx_hash': row[9],
            'failure_reason': row[10],
            'note': row[11],
            'created_at': row[12],
            'updated_at': row[13],
        })

    return {'withdrawals': items, 'count': len(items)}


@app.get('/api/wallets/crypto-engine-status')
async def get_crypto_engine_status(user = Depends(admin_required)):
    issues: List[str] = []
    crypto_api_url = CRYPTO_SEND_API_URL or BTC_SEND_API_URL
    if not CRYPTO_AUTO_BROADCAST_ENABLED:
        issues.append('CRYPTO_AUTO_BROADCAST_ENABLED=false')
    if BTC_BROADCAST_PROVIDER == 'custodial-http':
        if not crypto_api_url:
            issues.append('CRYPTO_SEND_API_URL (or BTC_SEND_API_URL) is missing')
    elif BTC_BROADCAST_PROVIDER == 'binance':
        if not BINANCE_API_KEY:
            issues.append('BINANCE_API_KEY is missing')
        if not BINANCE_API_SECRET:
            issues.append('BINANCE_API_SECRET is missing')
    elif BTC_BROADCAST_PROVIDER != 'none':
        issues.append(f'Unsupported BTC_BROADCAST_PROVIDER={BTC_BROADCAST_PROVIDER}')

    return {
        'auto_broadcast_enabled': bool(CRYPTO_AUTO_BROADCAST_ENABLED),
        'btc_provider': BTC_BROADCAST_PROVIDER,
        'btc_provider_ready': bool(
            (BTC_BROADCAST_PROVIDER == 'custodial-http' and crypto_api_url)
            or (BTC_BROADCAST_PROVIDER == 'binance' and BINANCE_API_KEY and BINANCE_API_SECRET)
        ),
        'crypto_send_api_url_configured': bool(crypto_api_url),
        'crypto_send_api_key_configured': bool(CRYPTO_SEND_API_KEY or BTC_SEND_API_KEY),
        'crypto_from_wallet_configured': bool(CRYPTO_SEND_FROM_WALLET or BTC_SEND_FROM_WALLET),
        'binance_api_base_url': BINANCE_API_BASE_URL,
        'binance_api_key_configured': bool(BINANCE_API_KEY),
        'binance_api_secret_configured': bool(BINANCE_API_SECRET),
        'supported_auto_assets': ['BTC/BTC', 'USDC/ERC20', 'USDC/TRC20', 'USDC/BASE', 'USDC/SOL'],
        'web3_available': bool(Web3 is not None),
        'ready': len(issues) == 0,
        'issues': issues,
    }


@app.post('/api/wallets/crypto-withdrawals/{withdrawal_id}/mark-sent')
async def mark_crypto_withdrawal_sent(withdrawal_id: int, req: CryptoWithdrawalUpdateRequest, user = Depends(admin_required)):
    tx_hash = (req.tx_hash or '').strip()
    if not tx_hash:
        raise HTTPException(400, 'tx_hash is required to mark withdrawal as sent.')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('BEGIN IMMEDIATE')
        c.execute('SELECT status, network FROM crypto_withdrawals WHERE id=? LIMIT 1', (int(withdrawal_id),))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'Withdrawal not found')
        if str(row[0]) == 'sent':
            conn.commit()
            return {'status': 'success', 'withdrawal_id': int(withdrawal_id), 'withdrawal_status': 'sent', 'idempotent': True}
        network = str(row[1] or '').strip().upper()
        if not _is_valid_tx_hash_for_network(network, tx_hash):
            raise HTTPException(400, f'Invalid tx_hash format for {network or "selected"} network.')

        c.execute('''
            UPDATE crypto_withdrawals
            SET status='sent', tx_hash=?, failure_reason=NULL, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        ''', (tx_hash, int(withdrawal_id)))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {'status': 'success', 'withdrawal_id': int(withdrawal_id), 'withdrawal_status': 'sent', 'tx_hash': tx_hash}


@app.post('/api/wallets/crypto-withdrawals/{withdrawal_id}/mark-failed')
async def mark_crypto_withdrawal_failed(withdrawal_id: int, req: CryptoWithdrawalUpdateRequest, user = Depends(admin_required)):
    reason = (req.failure_reason or 'Withdrawal failed').strip()
    refund_on_fail = bool(req.refund_on_fail)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('BEGIN IMMEDIATE')
        c.execute('''
            SELECT user_id, amount, status
            FROM crypto_withdrawals
            WHERE id=?
            LIMIT 1
        ''', (int(withdrawal_id),))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'Withdrawal not found')

        target_user_id = int(row[0])
        amount = float(row[1])
        status = str(row[2] or '').lower()

        if status == 'failed' and not refund_on_fail:
            conn.commit()
            return {'status': 'success', 'withdrawal_id': int(withdrawal_id), 'withdrawal_status': 'failed', 'idempotent': True}

        if refund_on_fail and status != 'failed':
            c.execute('SELECT balance FROM users WHERE id=?', (target_user_id,))
            user_row = c.fetchone()
            if user_row:
                current_balance = float(user_row[0]) if user_row[0] is not None else 0.0
                c.execute('UPDATE users SET balance=? WHERE id=?', (round(current_balance + amount, 2), target_user_id))

        c.execute('''
            UPDATE crypto_withdrawals
            SET status='failed', failure_reason=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        ''', (reason, int(withdrawal_id)))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        'status': 'success',
        'withdrawal_id': int(withdrawal_id),
        'withdrawal_status': 'failed',
        'refund_applied': refund_on_fail,
        'failure_reason': reason,
    }


@app.post('/api/wallets/crypto-withdrawals/{withdrawal_id}/auto-send')
async def auto_send_crypto_withdrawal(withdrawal_id: int, user = Depends(admin_required)):
    if not CRYPTO_AUTO_BROADCAST_ENABLED:
        raise HTTPException(409, 'Auto-broadcast is disabled. Set CRYPTO_AUTO_BROADCAST_ENABLED=true and provider settings.')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        SELECT asset, network, address, amount, destination_tag, status
        FROM crypto_withdrawals
        WHERE id=?
        LIMIT 1
    ''', (int(withdrawal_id),))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, 'Withdrawal not found')

    asset = str(row[0] or '').strip().upper()
    network = str(row[1] or '').strip().upper()
    address = str(row[2] or '').strip()
    amount = float(row[3] or 0.0)
    destination_tag = row[4]
    status = str(row[5] or '').strip().lower()

    if status != 'requested':
        raise HTTPException(409, f'Only requested withdrawals can be auto-sent. Current status: {status}')

    tx_hash, auto_err = _attempt_auto_broadcast_withdrawal(
        asset=asset,
        network=network,
        address=address,
        amount=amount,
        destination_tag=destination_tag,
    )
    final_status, final_tx_hash, final_failure = _finalize_withdrawal_auto_result(
        withdrawal_id=int(withdrawal_id),
        tx_hash=tx_hash,
        error_message=auto_err,
    )

    return {
        'status': 'success',
        'withdrawal_id': int(withdrawal_id),
        'asset': asset,
        'network': network,
        'withdrawal_status': final_status,
        'tx_hash': final_tx_hash,
        'failure_reason': final_failure,
        'auto_broadcast': True,
    }


@app.get('/api/wallets/transfers')
async def get_wallet_transfers(limit: int = 20, user = Depends(get_current_user)):
    safe_limit = max(1, min(100, int(limit or 20)))
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT id, amount, sim_balance_before, sim_balance_after, real_balance_before, real_balance_after,
               transferable_before, transferable_after, created_at
        FROM wallet_transfers
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT ?
    """, (user['id'], safe_limit))
    rows = c.fetchall()
    conn.close()

    items = []
    for row in rows:
        items.append({
            "id": int(row[0]),
            "amount": round(float(row[1]), 2),
            "sim_balance_before": round(float(row[2]), 2),
            "sim_balance_after": round(float(row[3]), 2),
            "real_balance_before": round(float(row[4]), 2),
            "real_balance_after": round(float(row[5]), 2),
            "transferable_before": round(float(row[6]), 2),
            "transferable_after": round(float(row[7]), 2),
            "created_at": row[8],
        })

    return {"transfers": items, "count": len(items)}


@app.post('/api/wallets/transfer-sim-profit')
async def transfer_sim_profit_to_real(req: SimProfitTransferRequest, user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if user['id'] == 0:
        raise HTTPException(400, 'ALFA master virtual account cannot transfer wallets')
    if not _has_user_deriv_token(user['id']):
        raise HTTPException(409, 'Connect a Deriv token first to enable transfer to your real trading side.')

    idem_key = (req.idempotency_key or '').strip() or None
    if idem_key and len(idem_key) > 120:
        raise HTTPException(400, 'idempotency_key is too long (max 120 chars)')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("BEGIN IMMEDIATE")

        if idem_key:
            c.execute("""
                SELECT id, amount, sim_balance_before, sim_balance_after, real_balance_before, real_balance_after, transferable_before, transferable_after, created_at
                FROM wallet_transfers
                WHERE user_id=? AND idempotency_key=?
                LIMIT 1
            """, (user['id'], idem_key))
            existing = c.fetchone()
            if existing:
                conn.commit()
                return {
                    "status": "success",
                    "idempotent_replay": True,
                    "transfer_id": existing[0],
                    "amount": round(float(existing[1]), 2),
                    "sim_balance_before": round(float(existing[2]), 2),
                    "sim_balance_after": round(float(existing[3]), 2),
                    "real_balance_before": round(float(existing[4]), 2),
                    "real_balance_after": round(float(existing[5]), 2),
                    "transferable_profit_before": round(float(existing[6]), 2),
                    "transferable_profit_after": round(float(existing[7]), 2),
                    "created_at": existing[8],
                }

        c.execute("SELECT balance, sim_balance FROM users WHERE id=?", (user['id'],))
        row = c.fetchone()
        if not row:
            raise HTTPException(404, 'User not found')

        real_before = float(row[0]) if row[0] is not None else 0.0
        sim_before = float(row[1]) if row[1] is not None else 0.0
        transferable_before = _transferable_sim_profit(sim_before)
        if transferable_before <= 0:
            raise HTTPException(409, 'No transferable simulation profit available yet.')

        requested_amount = transferable_before if req.amount is None else float(req.amount)
        if requested_amount <= 0:
            raise HTTPException(400, 'Transfer amount must be greater than 0.')
        if requested_amount - transferable_before > 1e-9:
            raise HTTPException(409, f'Transfer amount exceeds transferable profit (${transferable_before:.2f}).')

        amount = round(requested_amount, 2)
        if amount <= 0:
            raise HTTPException(400, 'Transfer amount is too small. Minimum is 0.01.')

        sim_after = round(sim_before - amount, 2)
        real_after = round(real_before + amount, 2)
        transferable_after = round(_transferable_sim_profit(sim_after), 2)

        c.execute("UPDATE users SET balance=?, sim_balance=? WHERE id=?", (real_after, sim_after, user['id']))
        c.execute("""
            INSERT INTO wallet_transfers (
                user_id, amount,
                sim_balance_before, sim_balance_after,
                real_balance_before, real_balance_after,
                transferable_before, transferable_after,
                idempotency_key, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user['id'], amount,
            sim_before, sim_after,
            real_before, real_after,
            round(transferable_before, 2), transferable_after,
            idem_key,
            'Simulation profit converted to USD live wallet',
        ))
        transfer_id = c.lastrowid

        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(409, 'Duplicate transfer request detected. Reuse the same idempotency_key safely.')
    except ValueError:
        conn.rollback()
        raise HTTPException(400, 'Invalid transfer amount.')
    finally:
        conn.close()

    return {
        "status": "success",
        "idempotent_replay": False,
        "transfer_id": transfer_id,
        "amount": round(amount, 2),
        "sim_balance_before": round(sim_before, 2),
        "sim_balance_after": round(sim_after, 2),
        "real_balance_before": round(real_before, 2),
        "real_balance_after": round(real_after, 2),
        "usd_live_balance_before": round(real_before, 2),
        "usd_live_balance_after": round(real_after, 2),
        "transferable_profit_before": round(transferable_before, 2),
        "transferable_profit_after": round(transferable_after, 2),
        "mode": _get_user_mode(user['id']),
    }


@app.post('/api/wallets/reset-simulation')
async def reset_simulation_wallet(user = Depends(get_current_user)):
    if not user.get('is_active', False):
        raise HTTPException(403, 'Account disabled')
    if user['id'] == 0:
        raise HTTPException(400, 'ALFA master virtual account cannot reset wallets')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    sim_before = float(row[0]) if row and row[0] is not None else 0.0

    sim_after = float(SIMULATION_START_BALANCE)
    c.execute("UPDATE users SET sim_balance=? WHERE id=?", (sim_after, user['id']))
    conn.commit()
    conn.close()

    return {
        "status": "simulation_reset",
        "sim_balance_before": round(sim_before, 2),
        "sim_balance_after": round(sim_after, 2),
        "transferable_profit_after": round(_transferable_sim_profit(sim_after), 2),
    }


@app.get('/api/wallets/shield-status')
async def get_wallet_shield_status(user = Depends(get_current_user)):
    _maybe_auto_reconcile_shield(user['id'])
    return _get_shield_status(user['id'])


@app.post('/api/wallets/reconcile-pending')
async def reconcile_pending_wallet_shield(user = Depends(get_current_user)):
    result = _reconcile_pending_shield_trades(user['id'])
    return {
        **result,
        "shield_status": _get_shield_status(user['id']),
    }

@app.get("/api/tokens/list")
async def list_api_tokens(user = Depends(get_current_user)):
    """List all API tokens for current user"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, name, created_at, last_used, type FROM api_tokens WHERE user_id=?", (user["id"],))
    tokens = []
    for r in c.fetchall():
        t = r[4]
        name = (r[1] or '').lower()
        if t == 'generic' and 'deriv' in name:
            t = 'deriv'
        tokens.append({"id": r[0], "name": r[1], "created_at": r[2], "last_used": r[3], "type": t})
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


@app.post('/api/tokens/disconnect-deriv')
async def disconnect_deriv_token(user = Depends(get_current_user)):
    """Disconnect all Deriv tokens for current user in one action."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        SELECT COUNT(*) FROM api_tokens
        WHERE user_id=?
          AND (
            type='deriv'
            OR (type='generic' AND LOWER(COALESCE(name,'')) LIKE '%deriv%')
          )
    """, (user['id'],))
    deriv_count = c.fetchone()[0] or 0
    c.execute("""
        DELETE FROM api_tokens
        WHERE user_id=?
          AND (
            type='deriv'
            OR (type='generic' AND LOWER(COALESCE(name,'')) LIKE '%deriv%')
          )
    """, (user['id'],))
    conn.commit()

    conn.close()

    if deriv_count > 0:
        deriv_balance_cache.clear()

    return {
        'status': 'disconnected',
        'deleted_tokens': int(deriv_count),
        'mode': 'simulation'
    }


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
    c.execute("""SELECT id, symbol, contract_type, amount, profit, win, win_rate, selected_digit, contract_id, created_at,
                        COALESCE(execution_mode, CASE WHEN contract_id IS NOT NULL THEN 'live_real' ELSE 'unknown' END),
                        COALESCE(shadow_fallback, 0)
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
            "selected_digit": row[7],
            "contract_id": row[8],
            "created_at": row[9],
            "execution_mode": row[10],
            "shadow_fallback": bool(row[11]),
        })
    conn.close()
    
    return {"trades": trades, "total": len(trades)}

@app.get("/api/trades/stats")
async def get_trade_stats(user = Depends(get_current_user)):
    """Get trading statistics"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM trades WHERE user_id=?", (user["id"],))
    raw_total = c.fetchone()[0] or 0

    profit_filter = "profit IS NOT NULL AND ABS(profit) <= ?"
    c.execute(f"SELECT COUNT(*), COALESCE(SUM(profit), 0) FROM trades WHERE user_id=? AND {profit_filter}", (user["id"], STATS_OUTLIER_ABS_PROFIT))
    total, total_profit = c.fetchone()
    total = total or 0
    total_profit = float(total_profit or 0.0)

    c.execute(f"SELECT COUNT(*) FROM trades WHERE user_id=? AND win=1 AND {profit_filter}", (user["id"], STATS_OUTLIER_ABS_PROFIT))
    wins = c.fetchone()[0] or 0

    c.execute(f"SELECT AVG(win_rate) FROM trades WHERE user_id=? AND {profit_filter}", (user["id"], STATS_OUTLIER_ABS_PROFIT))
    avg_win_rate = c.fetchone()[0] or 0

    c.execute("""
        SELECT COALESCE(SUM(profit), 0)
        FROM trades
        WHERE user_id=? AND COALESCE(execution_mode, '')='live_real' AND ABS(profit) <= ?
    """, (user["id"], STATS_OUTLIER_ABS_PROFIT))
    live_real_profit = float((c.fetchone() or [0])[0] or 0.0)

    c.execute("""
        SELECT COALESCE(SUM(profit), 0)
        FROM trades
        WHERE user_id=? AND ABS(profit) <= ? AND (
            COALESCE(execution_mode, '')='shadow_paper'
            OR COALESCE(shadow_fallback, 0)=1
        )
    """, (user["id"], STATS_OUTLIER_ABS_PROFIT))
    shadow_profit = float((c.fetchone() or [0])[0] or 0.0)

    c.execute("""
        SELECT COALESCE(SUM(profit), 0)
        FROM trades
        WHERE user_id=? AND COALESCE(execution_mode, '')='simulation' AND ABS(profit) <= ?
    """, (user["id"], STATS_OUTLIER_ABS_PROFIT))
    simulation_profit = float((c.fetchone() or [0])[0] or 0.0)
    
    conn.close()
    
    win_rate = (wins / total * 100) if total > 0 else 0
    
    return {
        "total_trades": total,
        "stats_excluded_outliers": max(0, int(raw_total) - int(total)),
        "total_profit": round(total_profit, 2),
        "live_real_profit": round(live_real_profit, 2),
        "shadow_profit": round(shadow_profit, 2),
        "simulation_profit": round(simulation_profit, 2),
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
        "strategy_profiles": [{"code": code, "label": data["label"]} for code, data in STRATEGY_PROFILES.items()],
        "ai_risk_profiles": [{"code": code, "label": data["label"]} for code, data in STRATEGY_RISK_PROFILES.items()],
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


def _place_live_trade_with_retry(
    token: str,
    symbol: str,
    amount: float,
    contract_type: str,
    duration: int,
    barrier: Optional[int],
    endpoint: Optional[str],
    max_attempts: int = 2,
) -> Optional[dict]:
    attempts = max(1, int(max_attempts or 1))
    last_response = None

    for attempt in range(attempts):
        try:
            client_timeout = DERIV_ORDER_CLIENT_TIMEOUT_SECONDS
            client = DerivClient(base_url=endpoint, timeout=client_timeout) if endpoint else DerivClient(timeout=client_timeout)
            live_res = client.place_trade(token, symbol, amount, contract_type, duration, live=True, barrier=barrier)
            last_response = live_res
            if live_res and isinstance(live_res, dict) and bool(live_res.get('live_executed')):
                return live_res
        except Exception:
            pass

        if attempt < attempts - 1:
            time.sleep(DERIV_ORDER_RETRY_BASE_SECONDS * (attempt + 1))

    return last_response

# ============================================================================
# TRADING ENDPOINTS (SmartAI Powered)
# ============================================================================
@app.post("/api/trade")
async def place_trade(req: TradeRequest, user = Depends(get_current_user)):
    """Place a single smart AI trade (mode is derived from user Deriv token connection)."""
    if not user["is_active"]:
        raise HTTPException(403, "Account disabled")

    mode = _get_user_mode(user['id'])
    trade_amount = _require_valid_trade_amount(req.amount)
    sim_budget_enabled = bool(req.use_sim_profit_budget)
    shadow_fallback_enabled = _resolve_shadow_fallback_enabled(req.shadow_fallback_enabled)
    dominance_guard_enabled = _resolve_dominance_guard_enabled(req.dominance_guard_enabled)

    contract_type = (req.contract_type or "CALL").upper()
    if contract_type not in VALID_CONTRACT_TYPES:
        raise HTTPException(400, f"Unsupported contract_type: {contract_type}")
    if contract_type == "RISE":
        contract_type = "CALL"
    if contract_type == "FALL":
        contract_type = "PUT"

    trade_window_sample, trade_window_prediction = _resolve_analysis_window(mode, 30, 24)
    tick_analysis = _analyze_ticks(symbol=req.symbol or "R_10", sample_size=trade_window_sample, prediction_window=trade_window_prediction)

    selected_digit = req.digit
    if selected_digit is not None:
        try:
            selected_digit = int(selected_digit)
        except Exception:
            selected_digit = None
    if selected_digit is not None and (selected_digit < 0 or selected_digit > 9):
        raise HTTPException(400, "digit must be 0-9")

    if req.king_intelligent:
        selected_digit = tick_analysis.get("least_frequent_digit")

    if contract_type in {"DIGITDIFF", "DIGITMATCH", "DIGITOVER", "DIGITUNDER"} and selected_digit is None:
        selected_digit = tick_analysis.get("least_frequent_digit")

    strategy_resolution = _resolve_strategy_for_user(user['id'], req.strategy, req.symbol)
    effective_strategy = strategy_resolution.get('resolved', 'balanced')

    indicator = _compute_indicator_metrics(
        user['id'],
        req.symbol,
        effective_strategy,
        contract_type,
        req.duration,
        tick_analysis,
        mode,
    )
    indicator = _apply_dual_confidence(indicator, tick_analysis, contract_type, mode)
    entry_threshold = float((indicator.get('strategy_profile') or {}).get('entry_floor', MIN_ENTRY_CONFIDENCE))
    if indicator['confidence'] < entry_threshold and not req.force:
        raise HTTPException(409, f"Entry blocked: confidence {indicator['confidence']}% is below {round(entry_threshold, 2)}% threshold")

    quality_gate = _analysis_quality_gate(indicator, mode)
    indicator_with_quality = {**indicator, 'quality_gate': quality_gate}

    rr_guard = _alfa_risk_reward_guard(user['id'], req.symbol, contract_type, mode, indicator)
    if not rr_guard.get('allowed') and not req.force:
        raise HTTPException(409, f"ALFA risk guard blocked entry: {'; '.join(rr_guard.get('blocked_reasons', []))}")
    dominance_gate = _alfa_dominance_gate(indicator_with_quality, rr_guard, mode, enabled=dominance_guard_enabled)
    if dominance_guard_enabled and (not dominance_gate.get('allowed')) and not req.force:
        raise HTTPException(409, f"ALFA dominance gate blocked entry: {'; '.join(dominance_gate.get('blocked_reasons', []))}")
    win_over_loss_guard = _win_over_loss_guard(user['id'], mode, indicator_with_quality)
    if win_over_loss_guard.get('enabled') and (not win_over_loss_guard.get('allowed')) and not req.force:
        raise HTTPException(409, f"Win-over-loss guard blocked entry: {'; '.join(win_over_loss_guard.get('blocked_reasons', []))}")
    if quality_gate.get('enabled') and (not quality_gate.get('allowed')) and not req.force:
        raise HTTPException(409, f"Intelligence quality gate blocked entry: {'; '.join(quality_gate.get('blocked_reasons', []))}")

    sim_risk_used = round(float(trade_amount) * float(ALFA_FIXED_RISK_RATIO), 2)
    sim_losses_charged = 0
    sim_pending_not_charged = 0
    sim_balance_before_local = None
    sim_balance_after_local = None
    sim_transferable_before = None
    sim_transferable_after = None

    if sim_budget_enabled:
        if mode != 'real':
            raise HTTPException(409, "Simulation profit budget mode requires real mode with a connected Deriv token.")
        conn_sb = sqlite3.connect(DB_FILE)
        c_sb = conn_sb.cursor()
        c_sb.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        row_sb = c_sb.fetchone()
        conn_sb.close()
        sim_balance_before_local = float(row_sb[0]) if row_sb and row_sb[0] is not None else 0.0
        sim_transferable_before = round(_transferable_sim_profit(sim_balance_before_local), 2)
        if (not SHIELD_ALLOW_SIM_OVERDRAFT) and (sim_transferable_before + 1e-9 < sim_risk_used):
            raise HTTPException(409, f"Insufficient transferable simulation profit for this real trade. Required ${sim_risk_used:.2f}, available ${sim_transferable_before:.2f}.")
    
    # Default result: simulation mode uses live-market paper execution.
    if mode == 'simulation':
        result = _simulate_live_market_trade(
            req.symbol,
            trade_amount,
            contract_type,
            req.duration,
            selected_digit,
        )
        if result.get('win_rate') is None:
            result['win_rate'] = round(
                SmartAIEngine.calculate_win_probability(
                    req.symbol,
                    effective_strategy,
                    req.strategy_toggles,
                    contract_type=contract_type,
                    duration=req.duration,
                    tick_confidence=indicator.get('tick_confidence'),
                    learning_adjustment=indicator.get('learning_adjustment', 0.0),
                    regime_score=indicator.get('regime_score', 0.0),
                ) * 100.0,
                2,
            )
    else:
        result = SmartAIEngine.execute_trade(
            req.symbol,
            trade_amount,
            effective_strategy,
            selected_digit,
            contract_type,
            req.duration,
            req.strategy_toggles,
        )
    live_cache_key = None
    live_trade_executed = False
    live_failure_reason = None
    shadow_fallback_executed = False

    # Real mode executes only with live Deriv token + successful live placement.
    try:
        token_val = _get_user_deriv_token(user['id'])
        if mode == 'real' and not token_val:
            raise HTTPException(400, "Real mode requires a connected Deriv token. Connect your Deriv token in Account Overview first.")
        if mode == 'real' and token_val:
            live_balance = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
            if live_balance is None:
                raise HTTPException(502, "Could not fetch Deriv live balance before trade execution.")
            if float(live_balance) + 1e-9 < float(trade_amount):
                raise HTTPException(409, f"Insufficient Deriv live balance. Required ${trade_amount:.2f}, available ${float(live_balance):.2f}.")
            endpoint = _get_setting('deriv_balance_endpoint')
            live_cache_key = hashlib.sha256((str(endpoint or '') + token_val).encode('utf-8')).hexdigest()
            live_res = _place_live_trade_with_retry(
                token=token_val,
                symbol=req.symbol,
                amount=trade_amount,
                contract_type=contract_type,
                duration=req.duration,
                barrier=selected_digit,
                endpoint=endpoint,
                max_attempts=DERIV_ORDER_MAX_ATTEMPTS,
            )
            if isinstance(live_res, dict) and live_res.get('error'):
                live_failure_reason = str(live_res.get('error'))
            if live_res and isinstance(live_res, dict) and 'win' in live_res and 'profit' in live_res:
                result = {
                    'symbol': req.symbol,
                    'win': live_res['win'],
                    'win_rate': live_res.get('win_rate') or result['win_rate'],
                    'profit': _sanitize_trade_profit(live_res['profit'], trade_amount) if live_res['profit'] is not None else _sanitize_trade_profit(result['profit'], trade_amount),
                    'amount': trade_amount,
                    'contract_type': contract_type,
                    'duration': req.duration,
                    'selected_digit': selected_digit,
                    'timestamp': datetime.utcnow().isoformat()
                }
                if live_res.get('balance_before') is not None:
                    result['balance_before_live'] = round(float(live_res['balance_before']), 2)
                if live_res.get('balance_after') is not None:
                    result['balance_after_live'] = round(float(live_res['balance_after']), 2)
                result['live_executed'] = bool(live_res.get('live_executed'))
                result['pending_settlement'] = bool(live_res.get('pending_settlement'))
                result['contract_id'] = live_res.get('contract_id')
                live_trade_executed = bool(live_res.get('live_executed'))
                try:
                    conn_a = sqlite3.connect(DB_FILE)
                    c_a = conn_a.cursor()
                    token_hash = hashlib.sha256(token_val.encode('utf-8')).hexdigest()
                    payload = json.dumps({'symbol': req.symbol, 'amount': trade_amount, 'contract_type': contract_type, 'duration': req.duration, 'digit': selected_digit, 'strategy_toggles': req.strategy_toggles, 'king_intelligent': req.king_intelligent})
                    result_blob = json.dumps(live_res)
                    c_a.execute("INSERT INTO trade_audit (user_id, token_hash, endpoint, payload, result) VALUES (?, ?, ?, ?, ?)",
                                (user['id'], token_hash, endpoint or '', payload, result_blob))
                    conn_a.commit()
                    conn_a.close()
                except Exception:
                    pass
    except HTTPException:
        raise
    except Exception:
        pass

    result['amount'] = float(trade_amount)
    result['profit'] = _sanitize_trade_profit(result.get('profit', 0.0), trade_amount)

    if mode == 'real' and not live_trade_executed:
        detail = "Real mode active but live Deriv trade did not execute. Shadow fallback is disabled."
        if live_failure_reason:
            detail = f"{detail} Reason: {live_failure_reason}"
        raise HTTPException(502, detail)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # fetch current balance by mode
    # In real mode, even shadow fallback should update the USD live wallet ledger.
    effective_wallet_mode = mode
    balance_col = 'balance' if effective_wallet_mode == 'real' else 'sim_balance'
    c.execute(f"SELECT {balance_col} FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    balance_before = float(row[0]) if row and row[0] is not None else 0.0

    if (not USD_LIVE_WALLET_PRIMARY) and result.get('live_executed') and result.get('balance_before_live') is not None:
        balance_before = float(result['balance_before_live'])

    # compute balance change
    if (not USD_LIVE_WALLET_PRIMARY) and result.get('live_executed') and result.get('balance_after_live') is not None:
        balance_after = float(result['balance_after_live'])
        if live_cache_key:
            deriv_balance_cache[live_cache_key] = (time.time(), balance_after)
    else:
        if mode == 'real' and bool(result.get('pending_settlement')):
            balance_change = 0.0
        else:
            balance_change = result['profit'] if result['win'] else -trade_amount * ALFA_FIXED_RISK_RATIO
        balance_after = balance_before + balance_change

    strategy_meta = json.dumps({
        "strategy": effective_strategy,
        "strategy_requested": req.strategy,
        "strategy_mode": strategy_resolution.get('mode'),
        "strategy_reason": strategy_resolution.get('reason'),
        "strategy_metrics": strategy_resolution.get('metrics', {}),
        "strategy_toggles": req.strategy_toggles,
        "king_intelligent": req.king_intelligent,
        "tick_confidence": tick_analysis.get("confidence"),
    })

    c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, selected_digit, strategy_meta, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
              (
                  user['id'], req.symbol, contract_type, trade_amount, result['profit'], result['win'], result['win_rate'],
                  selected_digit, strategy_meta, result.get('contract_id'), 1 if sim_budget_enabled else 0, sim_risk_used,
                  balance_before, balance_after
              ))
    trade_id = c.lastrowid
    execution_mode_value = 'shadow_paper' if shadow_fallback_executed else ('live_real' if mode == 'real' else 'simulation')
    _set_trade_execution_meta(c, trade_id, execution_mode_value, shadow_fallback_executed)

    learning_snapshot = _update_learning_after_trade(
        c,
        user['id'],
        req.symbol,
        contract_type,
        bool(result['win']),
        float(result['profit']),
        float(indicator['confidence'])
    )

    # update balance wallet by mode
    if mode == 'real' and sim_budget_enabled and not shadow_fallback_executed:
        charge_loss_from_sim = (not bool(result.get('win'))) and (not bool(result.get('pending_settlement')))
        sim_risk_charged = sim_risk_used if charge_loss_from_sim else 0.0
        if charge_loss_from_sim:
            sim_losses_charged = 1
        elif bool(result.get('pending_settlement')):
            sim_pending_not_charged = 1
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        row_sim = c.fetchone()
        sim_now = float(row_sim[0]) if row_sim and row_sim[0] is not None else 0.0
        transferable_now = _transferable_sim_profit(sim_now)
        if (not SHIELD_ALLOW_SIM_OVERDRAFT) and (transferable_now + 1e-9 < sim_risk_charged):
            raise HTTPException(409, f"Simulation profit shield changed before execution. Required ${sim_risk_charged:.2f}, available ${transferable_now:.2f}.")
        sim_balance_after_local = round(sim_now - sim_risk_charged, 2)
        sim_transferable_after = round(_transferable_sim_profit(sim_balance_after_local), 2)
        c.execute("UPDATE users SET balance=?, sim_balance=? WHERE id=?", (balance_after, sim_balance_after_local, user['id']))
    else:
        c.execute(f"UPDATE users SET {balance_col}=? WHERE id=?", (balance_after, user['id']))
    conn.commit()

    sim_auto_reset_applied = False
    if mode == 'simulation' and balance_after <= 0:
        reset_balance, sim_auto_reset_applied = _auto_reset_simulation_wallet_if_needed(user['id'], balance_after)
        if sim_auto_reset_applied:
            balance_after = float(reset_balance)

    conn.close()

    res = {
        **result,
        'balance_before': round(balance_before, 2),
        'balance_after': round(balance_after, 2),
        'mode': mode,
        'shadow_fallback_enabled': bool(shadow_fallback_enabled),
        'dominance_guard_enabled': bool(dominance_guard_enabled),
        'execution_mode': 'shadow_paper' if shadow_fallback_executed else ('live_real' if mode == 'real' else 'simulation'),
        'confidence': indicator['confidence'],
        'projected_accuracy': indicator['projected_accuracy'],
        'strategy': effective_strategy,
        'strategy_requested': req.strategy,
        'strategy_resolution': strategy_resolution,
        'contract_type': contract_type,
        'duration': req.duration,
        'selected_digit': selected_digit,
        'strategy_toggles': req.strategy_toggles,
        'king_intelligent': req.king_intelligent,
        'tick_analysis': tick_analysis,
        'market_source': result.get('market_source', 'live_market_real' if mode == 'real' else 'live_market_simulation'),
        'learning': learning_snapshot,
        'ai_context': {
            'regime': indicator.get('regime'),
            'risk_band': indicator.get('risk_band'),
            'tick_confidence': indicator.get('tick_confidence'),
            'regime_score': indicator.get('regime_score'),
            'ai_notes': indicator.get('ai_notes', []),
        },
        'risk_governor': rr_guard,
        'dominance_gate': dominance_gate,
        'quality_gate': quality_gate,
        'win_over_loss_guard': win_over_loss_guard,
    }
    if sim_budget_enabled:
        res['sim_profit_budget_mode'] = True
        res['sim_overdraft_enabled'] = bool(SHIELD_ALLOW_SIM_OVERDRAFT)
        res['sim_risk_per_trade'] = round(sim_risk_used, 2)
        res['sim_risk_charged'] = round((sim_losses_charged * sim_risk_used), 2)
        res['sim_losses_charged'] = int(sim_losses_charged)
        res['sim_pending_not_charged'] = int(sim_pending_not_charged)
        if sim_balance_before_local is not None:
            res['sim_balance_before'] = round(sim_balance_before_local, 2)
        if sim_balance_after_local is not None:
            res['sim_balance_after'] = round(sim_balance_after_local, 2)
        if sim_transferable_before is not None:
            res['sim_transferable_before'] = round(sim_transferable_before, 2)
        if sim_transferable_after is not None:
            res['sim_transferable_after'] = round(sim_transferable_after, 2)
        if sim_balance_after_local is not None:
            res['sim_overdraft_after'] = round(_sim_overdraft_amount(sim_balance_after_local), 2)
    if shadow_fallback_executed:
        res['shadow_fallback'] = True
        res['shadow_reason'] = live_failure_reason
    if req.force and indicator['confidence'] < entry_threshold:
        res['forced_entry'] = True
    if mode == 'simulation':
        res['simulation_auto_reset'] = bool(sim_auto_reset_applied)
        if sim_auto_reset_applied:
            res['balance_after'] = round(balance_after, 2)
            res['simulation_default_balance'] = round(float(SIMULATION_START_BALANCE), 2)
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
        c.execute("INSERT INTO users (username, hashed_password, role, is_active, balance, sim_balance) VALUES (?, ?, ?, 1, ?, ?)",
              (username, hashed, 'user', SIMULATION_START_BALANCE, SIMULATION_START_BALANCE))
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


def _analyze_ticks(symbol: str = "R_10", sample_size: int = 30, prediction_window: int = 24) -> dict:
    safe_sample = max(12, min(100, int(sample_size or 30)))
    safe_prediction = max(12, min(safe_sample, int(prediction_window or 24)))

    cache_key = f"{symbol}:{safe_sample}:{safe_prediction}"
    now = time.time()
    cache_hit = tick_analysis_cache.get(cache_key)
    if cache_hit and (now - cache_hit[0] <= TICK_ANALYSIS_TTL):
        return cache_hit[1]

    client = DerivClient()
    digits = client.get_recent_ticks(symbol, safe_sample)

    recent = digits[-safe_sample:] if digits else []
    prediction_slice = recent[-safe_prediction:]
    freq = Counter(recent)
    data_quality = min(1.0, len(recent) / max(1, safe_sample))

    for digit in range(10):
        freq.setdefault(digit, 0)

    least_frequent_digit = min(range(10), key=lambda d: (freq[d], d))
    hottest_digit = max(range(10), key=lambda d: (freq[d], -d))

    signal_score = 50.0
    parity_bias = 0.0
    dispersion = 0.0
    if prediction_slice:
        odd = sum(1 for d in prediction_slice if d % 2 == 1)
        even = len(prediction_slice) - odd
        parity_bias = abs(odd - even) / len(prediction_slice)
        dispersion = len(set(prediction_slice)) / 10.0
        signal_score = min(92.0, max(48.0, 58.0 + (dispersion * 22.0) + ((1.0 - parity_bias) * 12.0)))

    prices = client.get_recent_prices(symbol, max(20, safe_sample))
    if not prices and isinstance(symbol, str) and symbol.endswith('_1S'):
        prices = client.get_recent_prices(symbol[:-3], max(20, safe_sample))

    momentum_bps = 0.0
    trend_consistency = 0.0
    vol_bps = 0.0
    if prices and len(prices) >= 6:
        try:
            use_prices = [float(p) for p in prices[-max(20, safe_prediction):] if p is not None]
            if len(use_prices) >= 6:
                start = use_prices[0]
                end = use_prices[-1]
                if abs(start) > 1e-12:
                    momentum_bps = ((end - start) / abs(start)) * 10000.0

                returns = []
                directions = []
                for i in range(1, len(use_prices)):
                    prev = use_prices[i - 1]
                    cur = use_prices[i]
                    if abs(prev) <= 1e-12:
                        continue
                    r = (cur - prev) / abs(prev)
                    returns.append(r)
                    if r > 0:
                        directions.append(1)
                    elif r < 0:
                        directions.append(-1)

                if returns:
                    mean_r = sum(returns) / len(returns)
                    var_r = sum((r - mean_r) ** 2 for r in returns) / len(returns)
                    vol_bps = (var_r ** 0.5) * 10000.0
                if directions:
                    trend_consistency = abs(sum(directions)) / len(directions)
        except Exception:
            momentum_bps = 0.0
            trend_consistency = 0.0
            vol_bps = 0.0

    market_structure_boost = max(-6.0, min(6.0, (trend_consistency * 8.0) - (min(120.0, vol_bps) / 30.0)))
    signal_score = max(45.0, min(93.0, signal_score + market_structure_boost))

    if data_quality < ALFA_MIN_TICK_DATA_QUALITY:
        quality_penalty = (ALFA_MIN_TICK_DATA_QUALITY - data_quality) * 22.0
        signal_score = max(45.0, signal_score - quality_penalty)

    confidence_stability = max(35.0, min(95.0, (data_quality * 60.0) + (trend_consistency * 25.0) + ((1.0 - min(1.0, vol_bps / 120.0)) * 10.0)))

    result = {
        "symbol": symbol,
        "window": safe_sample,
        "prediction_window": safe_prediction,
        "ticks": recent,
        "prediction_ticks": prediction_slice,
        "current_last_digit": recent[-1] if recent else None,
        "least_frequent_digit": least_frequent_digit,
        "most_frequent_digit": hottest_digit,
        "counts": {str(k): int(v) for k, v in sorted(freq.items())},
        "confidence": round(signal_score, 2),
        "data_quality": round(data_quality, 3),
        "confidence_stability": round(confidence_stability, 2),
        "price_momentum_bps": round(momentum_bps, 2),
        "price_volatility_bps": round(vol_bps, 2),
        "trend_consistency": round(trend_consistency, 3),
        "note": f"{len(prediction_slice)}/{safe_sample} real ticks analyzed; confidence is quality-weighted",
    }
    tick_analysis_cache[cache_key] = (now, result)
    return result


def _build_market_regime(tick_analysis: dict) -> dict:
    prediction_ticks = tick_analysis.get("prediction_ticks") or []
    counts_raw = tick_analysis.get("counts") or {}
    counts = {int(k): int(v) for k, v in counts_raw.items()} if counts_raw else {}

    dispersion = 0.0
    if prediction_ticks:
        dispersion = len(set(prediction_ticks)) / 10.0

    if prediction_ticks:
        odd = sum(1 for d in prediction_ticks if d % 2 == 1)
        even = len(prediction_ticks) - odd
        parity_imbalance = abs(odd - even) / len(prediction_ticks)
    else:
        parity_imbalance = 0.0

    top_count = max(counts.values()) if counts else 0
    concentration = (top_count / max(1, len(prediction_ticks))) if prediction_ticks else 0.0
    data_quality = float(tick_analysis.get("data_quality") or 0.0)
    momentum_bps = float(tick_analysis.get("price_momentum_bps") or 0.0)
    vol_bps = float(tick_analysis.get("price_volatility_bps") or 0.0)
    trend_consistency = float(tick_analysis.get("trend_consistency") or 0.0)

    momentum_component = max(-12.0, min(12.0, momentum_bps / 18.0))
    trend_component = max(0.0, min(15.0, trend_consistency * 18.0))
    volatility_penalty = max(0.0, min(20.0, vol_bps / 6.0))
    quality_component = max(-15.0, min(12.0, (data_quality - 0.65) * 35.0))

    regime_score = (
        (dispersion * 88.0)
        - (parity_imbalance * 34.0)
        - (concentration * 30.0)
        + momentum_component
        + trend_component
        + quality_component
        - volatility_penalty
    )

    if regime_score >= 55:
        regime = "EXPANSION"
        risk = "LOW"
    elif regime_score >= 35:
        regime = "STABLE"
        risk = "MEDIUM"
    elif regime_score >= 15:
        regime = "CHOPPY"
        risk = "ELEVATED"
    else:
        regime = "NOISY"
        risk = "HIGH"

    return {
        "regime": regime,
        "risk_band": risk,
        "regime_score": round(regime_score, 2),
        "dispersion": round(dispersion, 3),
        "parity_imbalance": round(parity_imbalance, 3),
        "concentration": round(concentration, 3),
        "data_quality": round(data_quality, 3),
        "price_momentum_bps": round(momentum_bps, 2),
        "price_volatility_bps": round(vol_bps, 2),
        "trend_consistency": round(trend_consistency, 3),
    }


def _resolve_strategy_for_user(user_id: int, requested_strategy: str, symbol: Optional[str] = None) -> dict:
    requested = (requested_strategy or "balanced").lower()
    if requested in STRATEGY_RISK_PROFILES:
        return {
            "requested": requested,
            "resolved": requested,
            "mode": "manual",
            "reason": "User-selected strategy",
            "metrics": {},
        }

    if requested not in {"auto", "adaptive", "smart"}:
        return {
            "requested": requested,
            "resolved": "balanced",
            "mode": "fallback",
            "reason": "Unknown strategy; defaulted to balanced",
            "metrics": {},
        }

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT win, profit, balance_after FROM trades WHERE user_id=? ORDER BY created_at DESC LIMIT 40", (user_id,))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return {
            "requested": requested,
            "resolved": "balanced",
            "mode": "adaptive",
            "reason": "Insufficient history; starting balanced",
            "metrics": {"trades": 0},
        }

    wins_recent = sum(1 for r in rows[:20] if bool(r[0]))
    total_recent = max(1, len(rows[:20]))
    recent_win_rate = (wins_recent / total_recent) * 100.0

    loss_streak = 0
    for r in rows:
        if bool(r[0]):
            break
        loss_streak += 1

    balances = [float(r[2]) for r in rows if r[2] is not None]
    drawdown_pct = 0.0
    if balances:
        current_balance = balances[0]
        peak_balance = max(balances)
        if peak_balance > 0:
            drawdown_pct = max(0.0, ((peak_balance - current_balance) / peak_balance) * 100.0)

    if drawdown_pct >= 6.0 or loss_streak >= 3 or recent_win_rate < 45.0:
        resolved = "conservative"
        reason = "Risk-off: drawdown/loss pressure detected"
    elif drawdown_pct <= 2.0 and recent_win_rate >= 62.0 and loss_streak == 0:
        resolved = "aggressive"
        reason = "Risk-on: momentum and stability detected"
    else:
        resolved = "balanced"
        reason = "Neutral regime: balanced profile"

    return {
        "requested": requested,
        "resolved": resolved,
        "mode": "adaptive",
        "reason": reason,
        "metrics": {
            "trades": len(rows),
            "recent_win_rate": round(recent_win_rate, 2),
            "loss_streak": int(loss_streak),
            "drawdown_pct": round(drawdown_pct, 2),
        },
    }


def _ensure_learning_profile(cursor, user_id: int, symbol: str, contract_type: str):
    safe_symbol = (symbol or "R_10").upper()
    safe_contract = _normalize_contract(contract_type or "CALL")
    cursor.execute(
        """INSERT OR IGNORE INTO ai_learning (user_id, symbol, contract_type, trades, wins, losses, alpha, beta, ewma_profit, last_confidence)
           VALUES (?, ?, ?, 0, 0, 0, 1.0, 1.0, 0.0, 65.0)""",
        (user_id, safe_symbol, safe_contract),
    )


def _get_learning_profile(cursor, user_id: int, symbol: str, contract_type: str) -> dict:
    safe_symbol = (symbol or "R_10").upper()
    safe_contract = _normalize_contract(contract_type or "CALL")
    _ensure_learning_profile(cursor, user_id, safe_symbol, safe_contract)
    cursor.execute(
        """SELECT trades, wins, losses, alpha, beta, ewma_profit, last_confidence, updated_at
           FROM ai_learning
           WHERE user_id=? AND symbol=? AND contract_type=?""",
        (user_id, safe_symbol, safe_contract),
    )
    row = cursor.fetchone()
    if not row:
        return {
            "user_id": user_id,
            "symbol": safe_symbol,
            "contract_type": safe_contract,
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "alpha": 1.0,
            "beta": 1.0,
            "ewma_profit": 0.0,
            "last_confidence": 65.0,
            "updated_at": None,
        }
    return {
        "user_id": user_id,
        "symbol": safe_symbol,
        "contract_type": safe_contract,
        "trades": int(row[0] or 0),
        "wins": int(row[1] or 0),
        "losses": int(row[2] or 0),
        "alpha": float(row[3] or 1.0),
        "beta": float(row[4] or 1.0),
        "ewma_profit": float(row[5] or 0.0),
        "last_confidence": float(row[6] or 65.0),
        "updated_at": row[7],
    }


def _learning_confidence_adjustment(profile: dict) -> float:
    trades = max(0, int(profile.get("trades", 0)))
    alpha = max(0.001, float(profile.get("alpha", 1.0)))
    beta = max(0.001, float(profile.get("beta", 1.0)))
    ewma_profit = float(profile.get("ewma_profit", 0.0))

    posterior = alpha / (alpha + beta)
    posterior_edge = (posterior - 0.5) * 28.0
    experience_weight = min(1.0, trades / 80.0)
    profit_edge = max(-6.0, min(6.0, ewma_profit * 0.8))
    stability_edge = min(2.5, trades * 0.03)
    return max(-12.0, min(12.0, (posterior_edge * experience_weight) + profit_edge + stability_edge))


def _apply_learning_to_confidence(base_confidence: float, profile: dict) -> float:
    adjustment = _learning_confidence_adjustment(profile)
    return max(LEARNING_MIN_CONFIDENCE, min(LEARNING_MAX_CONFIDENCE, float(base_confidence) + adjustment))


def _update_learning_after_trade(cursor, user_id: int, symbol: str, contract_type: str, win: bool, profit: float, confidence_used: float):
    safe_symbol = (symbol or "R_10").upper()
    safe_contract = _normalize_contract(contract_type or "CALL")
    profile = _get_learning_profile(cursor, user_id, safe_symbol, safe_contract)

    trades = int(profile["trades"]) + 1
    wins = int(profile["wins"]) + (1 if bool(win) else 0)
    losses = int(profile["losses"]) + (0 if bool(win) else 1)
    alpha = float(profile["alpha"]) + (1.0 if bool(win) else 0.0)
    beta = float(profile["beta"]) + (0.0 if bool(win) else 1.0)
    prev_ewma = float(profile["ewma_profit"])
    ewma_profit = (prev_ewma * 0.88) + (float(profit) * 0.12)

    cursor.execute(
        """UPDATE ai_learning
           SET trades=?, wins=?, losses=?, alpha=?, beta=?, ewma_profit=?, last_confidence=?, updated_at=CURRENT_TIMESTAMP
           WHERE user_id=? AND symbol=? AND contract_type=?""",
        (trades, wins, losses, alpha, beta, ewma_profit, float(confidence_used), user_id, safe_symbol, safe_contract),
    )

    post_profile = {
        "trades": trades,
        "wins": wins,
        "losses": losses,
        "alpha": alpha,
        "beta": beta,
        "ewma_profit": ewma_profit,
        "last_confidence": float(confidence_used),
    }
    posterior_conf = (alpha / (alpha + beta)) * 100.0
    return {
        "symbol": safe_symbol,
        "contract_type": safe_contract,
        "trades": trades,
        "wins": wins,
        "losses": losses,
        "posterior_confidence": round(posterior_conf, 2),
        "ewma_profit": round(ewma_profit, 4),
        "adjustment": round(_learning_confidence_adjustment(post_profile), 2),
    }


@app.get('/api/ticks/analysis')
async def api_ticks_analysis(symbol: str = "R_10", window: int = 30, prediction_window: int = 24, user = Depends(get_current_user)):
    data = _analyze_ticks(symbol=symbol, sample_size=window, prediction_window=prediction_window)
    data['mode'] = _get_user_mode(user['id'])
    return data


def _compute_indicator_metrics(
    user_id: int,
    symbol: str,
    strategy: str = "balanced",
    contract_type: str = "CALL",
    duration: int = 1,
    tick_analysis: Optional[dict] = None,
    mode_hint: Optional[str] = None,
) -> dict:
    strategy_key = (strategy or "balanced").lower()
    risk_profile = STRATEGY_RISK_PROFILES.get(strategy_key, STRATEGY_RISK_PROFILES["balanced"])
    safe_contract = _normalize_contract(contract_type)
    safe_duration = max(1, int(duration or 1))
    cache_key = None
    now = time.time()
    if tick_analysis is None:
        cache_key = f"{int(user_id)}:{str(symbol or '').upper()}:{strategy_key}:{safe_contract}:{safe_duration}:{str(mode_hint or '').lower()}"
        cached = indicator_metrics_cache.get(cache_key)
        if cached and (now - cached[0] <= INDICATOR_METRICS_TTL):
            return dict(cached[1])

    resolved_sample, resolved_prediction = _resolve_analysis_window(mode_hint, 30, 24)
    tick_data = tick_analysis or _analyze_ticks(symbol=symbol, sample_size=resolved_sample, prediction_window=resolved_prediction)
    regime_data = _build_market_regime(tick_data)

    base_conf = SmartAIEngine.calculate_win_probability(
        symbol,
        strategy,
        contract_type=safe_contract,
        duration=safe_duration,
        tick_confidence=float(tick_data.get("confidence") or 0.0),
        regime_score=float(regime_data.get("regime_score") or 0.0),
    ) * 100.0

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    adaptive_tuning = _compute_adaptive_live_tuning(c, user_id, mode_hint)
    preferred_modes = _preferred_execution_modes_for_mode(mode_hint)
    history_scope = "all"

    recent = _fetch_recent_trade_rows(c, user_id, 30, execution_modes=preferred_modes)
    symbol_recent = _fetch_recent_trade_rows(c, user_id, 12, symbol=symbol, execution_modes=preferred_modes)

    if preferred_modes and (len(recent) < ALFA_MODE_HISTORY_MIN_SAMPLE):
        history_scope = "all_fallback"
        recent = _fetch_recent_trade_rows(c, user_id, 30)
        symbol_recent = _fetch_recent_trade_rows(c, user_id, 12, symbol=symbol)
    elif preferred_modes:
        history_scope = preferred_modes[0]

    recent_win_rate = 50.0
    if recent:
        recent_win_rate = (sum(1 for r in recent if r[0]) / len(recent)) * 100.0

    symbol_win_rate = base_conf
    if symbol_recent:
        symbol_win_rate = (sum(1 for r in symbol_recent if r[0]) / len(symbol_recent)) * 100.0

    streak_boost = 0.0
    if recent and len(recent) >= 3:
        streak = 0
        for row in recent:
            if row[0]:
                streak += 1
            else:
                break
        streak_boost = min(8.0, streak * 2.0)

    confidence_before_learning = (base_conf * 0.58) + (recent_win_rate * 0.22) + (symbol_win_rate * 0.14) + streak_boost

    mode_recent_edge_component = ((recent_win_rate - 50.0) / 50.0) * ALFA_MODE_EDGE_WEIGHT
    mode_recent_edge_component = max(-ALFA_MODE_EDGE_MAX_PENALTY, min(ALFA_MODE_EDGE_MAX_BOOST, mode_recent_edge_component))
    symbol_edge_component = ((symbol_win_rate - 50.0) / 50.0) * (ALFA_MODE_EDGE_WEIGHT * 0.45)
    symbol_edge_component = max(-2.8, min(2.8, symbol_edge_component))
    confidence_before_learning += mode_recent_edge_component + symbol_edge_component

    tick_confidence = float(tick_data.get("confidence") or 50.0)
    tick_data_quality = float(tick_data.get("data_quality") or 0.0)
    confidence_stability = float(tick_data.get("confidence_stability") or 0.0)
    trend_consistency = float(tick_data.get("trend_consistency") or 0.0)
    price_volatility_bps = float(tick_data.get("price_volatility_bps") or 0.0)
    price_momentum_bps = float(tick_data.get("price_momentum_bps") or 0.0)
    directional_alignment = 0.0
    if safe_contract == "CALL":
        directional_alignment = 1.0 if price_momentum_bps > 0 else (-1.0 if price_momentum_bps < 0 else 0.0)
    elif safe_contract == "PUT":
        directional_alignment = 1.0 if price_momentum_bps < 0 else (-1.0 if price_momentum_bps > 0 else 0.0)

    tick_component = ((tick_confidence - 60.0) / 100.0) * 18.0
    quality_component = ((tick_data_quality - 0.65) / 0.35) * 7.0
    stability_component = ((confidence_stability - 60.0) / 40.0) * 4.0
    trend_component = (trend_consistency - 0.5) * 6.0
    volatility_component = -max(0.0, min(6.0, (price_volatility_bps - 22.0) / 12.0))
    if abs(price_momentum_bps) >= 1.5:
        alignment_component = directional_alignment * 3.0
    else:
        alignment_component = directional_alignment * 1.2

    contract_component = {
        "CALL": 1.0,
        "PUT": 1.0,
        "DIGITDIFF": 1.8,
        "DIGITMATCH": -1.5,
        "DIGITOVER": 0.5,
        "DIGITUNDER": 0.5,
        "DIGITEVEN": 0.4,
        "DIGITODD": 0.4,
    }.get(safe_contract, 0.0)

    duration_component = max(-2.5, min(1.5, 1.8 - ((safe_duration - 1) * 0.55)))

    regime_component = max(-6.0, min(6.0, float(regime_data.get("regime_score", 0.0)) / 10.0))

    profile_regime_component = regime_component * float(risk_profile["regime_weight"])
    profile_duration_component = duration_component / max(0.6, float(risk_profile["duration_penalty_weight"]))

    if strategy_key == "aggressive":
        profile_tick_component = tick_component * 1.05
    elif strategy_key == "conservative":
        profile_tick_component = tick_component * 0.90
    else:
        profile_tick_component = tick_component

    confidence_before_learning += (
        profile_tick_component
        + contract_component
        + profile_duration_component
        + profile_regime_component
        + quality_component
        + stability_component
        + trend_component
        + volatility_component
        + alignment_component
    )
    adaptive_confidence_offset = float(adaptive_tuning.get("confidence_offset") or 0.0)
    confidence_before_learning += adaptive_confidence_offset

    target_win_rate_gap = max(0.0, float(ALFA_SMARTAI_TARGET_WINRATE) - float(recent_win_rate))
    target_winrate_shift = min(2.0, target_win_rate_gap / 3.5)
    confidence_before_learning -= (target_winrate_shift * 0.6)
    confidence_before_learning = max(45.0, min(95.0, confidence_before_learning))

    learning_profile = _get_learning_profile(c, user_id, symbol, contract_type)
    learning_adjustment = _learning_confidence_adjustment(learning_profile)
    confidence = _apply_learning_to_confidence(confidence_before_learning, learning_profile)
    if tick_data_quality < ALFA_MIN_TICK_DATA_QUALITY:
        confidence = min(confidence, ALFA_LOW_DATA_CONFIDENCE_CAP)
    if safe_contract in {"CALL", "PUT"} and trend_consistency < 0.20:
        confidence = min(confidence, 88.0)
    if price_volatility_bps > 48.0:
        confidence = min(confidence, 84.0)
    if recent_win_rate < 52.0 and symbol_win_rate < 52.0:
        confidence = min(confidence, 82.0)
    conn.commit()
    conn.close()

    projected_accuracy = min(TARGET_ACCURACY_CAP, confidence + 2.0)

    adaptive_entry_shift = float(adaptive_tuning.get("entry_shift") or 0.0)
    adaptive_dominance_shift = float(adaptive_tuning.get("dominance_shift") or 0.0)
    profile_entry_shift = 0.0
    if ALFA_INTELLIGENCE_PROFILE == "elite":
        profile_entry_shift = 2.0
    elif ALFA_INTELLIGENCE_PROFILE == "strict":
        profile_entry_shift = 1.0

    entry_floor = max(58.0, min(82.0, MIN_ENTRY_CONFIDENCE + float(risk_profile["entry_threshold_shift"]) + adaptive_entry_shift + profile_entry_shift + target_winrate_shift))
    strong_floor = max(entry_floor + 6.0, min(92.0, STRONG_ENTRY_CONFIDENCE + float(risk_profile["entry_threshold_shift"]) + adaptive_entry_shift + (target_winrate_shift * 0.8)))

    if confidence >= strong_floor:
        signal = "STRONG_ENTRY"
        timing = "Enter now (next 1-2 ticks)"
        action = "High-confidence setup detected"
    elif confidence >= entry_floor:
        signal = "ENTRY"
        timing = "Enter on next stable tick"
        action = "Favorable conditions"
    elif confidence >= 60:
        signal = "CAUTION"
        timing = "Wait for one more confirmation"
        action = "Mixed conditions"
    else:
        signal = "WAIT"
        timing = "Avoid entry now"
        action = "Low-confidence setup"

    if safe_contract in {"CALL", "PUT"}:
        if directional_alignment < 0:
            signal = "WAIT"
            timing = "Avoid entry now"
            action = "Momentum opposes trade direction"
        elif signal == "STRONG_ENTRY" and abs(price_momentum_bps) < 1.5:
            signal = "ENTRY"
            timing = "Enter on next confirmation tick"
            action = "Strong setup but weak momentum; confirmation required"

    result = {
        "symbol": symbol,
        "strategy": strategy,
        "contract_type": safe_contract,
        "duration": safe_duration,
        "confidence": round(confidence, 2),
        "projected_accuracy": round(projected_accuracy, 2),
        "signal": signal,
        "timing": timing,
        "action": action,
        "base_confidence": round(base_conf, 2),
        "recent_win_rate": round(recent_win_rate, 2),
        "symbol_win_rate": round(symbol_win_rate, 2),
        "confidence_before_learning": round(confidence_before_learning, 2),
        "learning_adjustment": round(learning_adjustment, 2),
        "learning_trades": int(learning_profile.get("trades", 0)),
        "strategy_profile": {
            "name": strategy_key,
            "label": risk_profile["label"],
            "entry_floor": round(entry_floor, 2),
            "strong_floor": round(strong_floor, 2),
        },
        "tick_confidence": round(tick_confidence, 2),
        "tick_data_quality": round(tick_data_quality, 3),
        "confidence_stability": round(confidence_stability, 2),
        "trend_consistency": round(trend_consistency, 3),
        "price_momentum_bps": round(price_momentum_bps, 2),
        "directional_alignment": round(directional_alignment, 2),
        "price_volatility_bps": round(price_volatility_bps, 2),
        "regime": regime_data.get("regime"),
        "risk_band": regime_data.get("risk_band"),
        "regime_score": round(float(regime_data.get("regime_score") or 0.0), 2),
        "mode_hint": mode_hint,
        "history_scope": history_scope,
        "mode_recent_edge": round(mode_recent_edge_component, 2),
        "symbol_edge": round(symbol_edge_component, 2),
        "adaptive_tuning": adaptive_tuning,
        "adaptive_confidence_offset": round(adaptive_confidence_offset, 2),
        "target_winrate_shift": round(target_winrate_shift, 2),
        "target_winrate": round(float(ALFA_SMARTAI_TARGET_WINRATE), 2),
        "fast_analysis_enabled": bool(ALFA_FAST_ANALYSIS_ENABLED),
        "analysis_window": {
            "sample_size": int(resolved_sample),
            "prediction_window": int(resolved_prediction),
        },
        "adaptive_entry_shift": round(adaptive_entry_shift, 2),
        "adaptive_dominance_shift": round(adaptive_dominance_shift, 2),
        "intelligence_profile": ALFA_INTELLIGENCE_PROFILE,
        "ai_notes": [
            f"Tick confidence {round(tick_confidence, 2)}%",
            f"Data quality {round(tick_data_quality * 100.0, 1)}%",
            f"Stability {round(confidence_stability, 2)}",
            f"Momentum {round(price_momentum_bps, 2)} bps (alignment {round(directional_alignment, 2)})",
            f"Regime {regime_data.get('regime')} ({regime_data.get('risk_band')} risk)",
            f"Contract {safe_contract} at {safe_duration} tick(s)",
            f"History scope: {history_scope}",
            f"Profile: {ALFA_INTELLIGENCE_PROFILE.upper()}",
            f"Target WR {round(float(ALFA_SMARTAI_TARGET_WINRATE), 2)}% shift {round(target_winrate_shift, 2)}",
            f"Adaptive: {adaptive_tuning.get('reason', 'Neutral')}",
        ],
    }
    if cache_key:
        indicator_metrics_cache[cache_key] = (now, dict(result))
    return result


def _combine_dual_confidence(
    indicator: Optional[dict],
    tick_analysis: Optional[dict],
    contract_type: str,
    mode: Optional[str] = None,
) -> dict:
    indicator_data = indicator or {}
    tick_data = tick_analysis or {}
    safe_contract = _normalize_contract(contract_type)
    market_conf = float(indicator_data.get("confidence") or 0.0)
    digit_conf = float(tick_data.get("confidence") or indicator_data.get("tick_confidence") or market_conf)

    if safe_contract in DIGIT_CONTRACTS:
        digit_weight = float(ALFA_DUAL_DIGIT_CONTRACT_WEIGHT)
        market_weight = max(0.1, 1.0 - digit_weight)
    else:
        market_weight = float(ALFA_DUAL_MARKET_WEIGHT)
        digit_weight = float(ALFA_DUAL_DIGIT_WEIGHT)

    weight_sum = max(0.01, market_weight + digit_weight)
    market_weight /= weight_sum
    digit_weight /= weight_sum

    quality = float(tick_data.get("data_quality") or indicator_data.get("tick_data_quality") or 0.0)
    stability = float(tick_data.get("confidence_stability") or indicator_data.get("confidence_stability") or 0.0)
    trend = float(tick_data.get("trend_consistency") or indicator_data.get("trend_consistency") or 0.0)
    volatility_bps = float(tick_data.get("price_volatility_bps") or indicator_data.get("price_volatility_bps") or 0.0)

    confidence_spread = abs(market_conf - digit_conf)
    sync_bonus = max(0.0, float(ALFA_DUAL_SYNC_BONUS_MAX) - (confidence_spread * 0.14))

    quality_bonus = ((quality - 0.65) * 5.0) + (((stability - 60.0) / 40.0) * 2.0) + ((trend - 0.5) * 2.0)
    volatility_penalty = max(0.0, min(3.5, (volatility_bps - 35.0) / 20.0))

    combined = (market_conf * market_weight) + (digit_conf * digit_weight) + sync_bonus + quality_bonus - volatility_penalty
    safe_mode = str(mode or "").strip().lower()
    if safe_mode == "real":
        combined = max(40.0, min(96.0, combined))
    else:
        combined = max(38.0, min(96.0, combined))

    return {
        "market_confidence": round(market_conf, 2),
        "digit_prediction_confidence": round(digit_conf, 2),
        "combined_confidence": round(combined, 2),
        "market_weight": round(market_weight, 3),
        "digit_weight": round(digit_weight, 3),
        "sync_bonus": round(sync_bonus, 2),
        "confidence_spread": round(confidence_spread, 2),
    }


def _apply_dual_confidence(
    indicator: Optional[dict],
    tick_analysis: Optional[dict],
    contract_type: str,
    mode: Optional[str] = None,
) -> dict:
    data = dict(indicator or {})
    dual = _combine_dual_confidence(data, tick_analysis, contract_type, mode)

    data["market_confidence"] = dual["market_confidence"]
    data["digit_prediction_confidence"] = dual["digit_prediction_confidence"]
    data["dual_confidence"] = dual["combined_confidence"]
    data["dual_confidence_enabled"] = bool(ALFA_DUAL_CONFIDENCE_ENABLED)
    data["dual_confidence_weights"] = {
        "market": dual["market_weight"],
        "digit": dual["digit_weight"],
    }
    data["dual_confidence_sync_bonus"] = dual["sync_bonus"]
    data["dual_confidence_spread"] = dual["confidence_spread"]

    if ALFA_DUAL_CONFIDENCE_ENABLED:
        data["confidence"] = dual["combined_confidence"]
        data["projected_accuracy"] = round(min(TARGET_ACCURACY_CAP, dual["combined_confidence"] + 2.0), 2)
        notes = list(data.get("ai_notes") or [])
        notes.append(
            f"Dual confidence active: market {dual['market_confidence']}% + digit {dual['digit_prediction_confidence']}% -> {dual['combined_confidence']}%"
        )
        data["ai_notes"] = notes

    return data


def _alfa_risk_reward_guard(
    user_id: int,
    symbol: str,
    contract_type: str,
    mode: str,
    indicator: Optional[dict] = None,
) -> dict:
    safe_mode = (mode or 'simulation').lower()
    safe_contract = _normalize_contract(contract_type)
    indicator_data = indicator or {}

    projected_win_rate = float(indicator_data.get('confidence') or 0.0)
    projected_loss_rate = max(0.01, 100.0 - projected_win_rate)
    projected_ratio = projected_win_rate / projected_loss_rate

    reward_policy = 'bounded'
    if safe_contract in {'CALL', 'PUT'}:
        reward_multiple = None
        reward_policy = 'unbounded'
        breakeven = 0.0
    else:
        reward_multiple = float(PAPER_PAYOUTS.get(safe_contract, 1.95))
        breakeven = (ALFA_FIXED_RISK_RATIO / (reward_multiple + ALFA_FIXED_RISK_RATIO)) * 100.0
    entry_floor = float((indicator_data.get('strategy_profile') or {}).get('entry_floor', MIN_ENTRY_CONFIDENCE))
    required_win_rate = max(
        ALFA_MIN_PREDICTED_WIN_RATE,
        breakeven + ALFA_WINRATE_BUFFER_ABOVE_BREAKEVEN,
        entry_floor + ALFA_ENTRY_MARGIN,
    )
    if safe_mode == 'real':
        required_win_rate = min(required_win_rate, float(ALFA_REAL_REQUIRED_WINRATE_CAP))

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    preferred_modes = _preferred_execution_modes_for_mode(safe_mode)
    history_scope = "all"
    recent_rows = _fetch_recent_trade_rows(c, user_id, ALFA_GOVERNANCE_LOOKBACK, execution_modes=preferred_modes)
    if preferred_modes and len(recent_rows) < ALFA_MODE_HISTORY_MIN_SAMPLE:
        history_scope = "all_fallback"
        recent_rows = _fetch_recent_trade_rows(c, user_id, ALFA_GOVERNANCE_LOOKBACK)
    elif preferred_modes:
        history_scope = preferred_modes[0]
    conn.close()

    total = len(recent_rows)
    wins = sum(1 for r in recent_rows if bool(r[0]))
    losses = max(0, total - wins)
    historical_ratio = wins / max(1, losses)

    loss_streak = 0
    for row in recent_rows:
        if bool(row[0]):
            break
        loss_streak += 1

    blocked_reasons = []
    tick_quality = float(indicator_data.get('tick_data_quality') or 0.0)
    stability = float(indicator_data.get('confidence_stability') or 0.0)
    volatility_bps = float(indicator_data.get('price_volatility_bps') or 0.0)
    momentum_bps = float(indicator_data.get('price_momentum_bps') or 0.0)
    directional_alignment = float(indicator_data.get('directional_alignment') or 0.0)
    if projected_win_rate < required_win_rate:
        blocked_reasons.append(
            f"Projected win rate {round(projected_win_rate, 2)}% is below guarded floor {round(required_win_rate, 2)}%"
        )
    if tick_quality > 0.0 and tick_quality < ALFA_MIN_TICK_DATA_QUALITY:
        blocked_reasons.append(
            f"Market data quality {round(tick_quality * 100.0, 1)}% is below required {round(ALFA_MIN_TICK_DATA_QUALITY * 100.0, 1)}%"
        )
    if tick_quality > 0.0 and stability < 52.0:
        blocked_reasons.append(
            f"Signal stability {round(stability, 2)} is below guarded minimum 52.0"
        )
    if tick_quality > 0.0 and volatility_bps > 55.0:
        blocked_reasons.append(
            f"Price volatility {round(volatility_bps, 2)} bps is too high for protected entry"
        )
    if safe_contract in {'CALL', 'PUT'}:
        if tick_quality > 0.0 and directional_alignment < 0 and abs(momentum_bps) >= 2.5:
            blocked_reasons.append("Directional momentum is misaligned with contract direction")
        elif tick_quality > 0.0 and abs(momentum_bps) < 1.5 and projected_win_rate < (required_win_rate + 2.0):
            blocked_reasons.append("Directional momentum is too weak for protected entry")
    if reward_policy != 'unbounded' and projected_ratio < ALFA_MIN_PROJECTED_WINLOSS_RATIO:
        blocked_reasons.append(
            f"Projected win/loss ratio {round(projected_ratio, 2)} is below minimum {ALFA_MIN_PROJECTED_WINLOSS_RATIO}"
        )

    if total >= ALFA_GOVERNANCE_MIN_SAMPLE and reward_policy != 'unbounded':
        if wins <= losses + ALFA_REQUIRED_WIN_GAP:
            blocked_reasons.append(
                f"Recent results require wins to exceed losses by at least {ALFA_REQUIRED_WIN_GAP}; got wins={wins}, losses={losses}"
            )
        if historical_ratio < (ALFA_MIN_HISTORICAL_WINLOSS_RATIO - ALFA_HISTORICAL_RATIO_TOLERANCE):
            blocked_reasons.append(
                f"Historical win/loss ratio {round(historical_ratio, 2)} is below minimum {ALFA_MIN_HISTORICAL_WINLOSS_RATIO} (tolerance {ALFA_HISTORICAL_RATIO_TOLERANCE})"
            )

    if reward_policy != 'unbounded' and loss_streak >= 2 and projected_win_rate < (required_win_rate + 2.0):
        blocked_reasons.append(
            f"Loss-streak guard active ({loss_streak} losses); waiting for stronger setup"
        )

    allowed = len(blocked_reasons) == 0
    return {
        "allowed": allowed,
        "policy": "ALFA_RR_GUARD_V1",
        "mode": safe_mode,
        "symbol": symbol,
        "contract_type": safe_contract,
        "projected_win_rate": round(projected_win_rate, 2),
        "projected_loss_rate": round(projected_loss_rate, 2),
        "projected_winloss_ratio": round(projected_ratio, 2),
        "required_win_rate": round(required_win_rate, 2),
        "breakeven_win_rate": round(breakeven, 2),
        "reward_policy": reward_policy,
        "reward_multiple": round(reward_multiple, 4) if reward_multiple is not None else None,
        "loss_multiple": round(ALFA_FIXED_RISK_RATIO, 4),
        "recent_sample": total,
        "recent_wins": wins,
        "recent_losses": losses,
        "historical_winloss_ratio": round(historical_ratio, 2),
        "loss_streak": int(loss_streak),
        "history_scope": history_scope,
        "blocked_reasons": blocked_reasons,
    }


def _dominance_min_confidence_for_mode(mode: str, execution_mode_hint: Optional[str] = None) -> float:
    exec_hint = str(execution_mode_hint or '').strip().lower()
    if exec_hint == 'shadow_paper':
        return float(ALFA_DOMINANCE_SHADOW_MIN_CONFIDENCE)
    safe_mode = str(mode or '').strip().lower()
    if safe_mode == 'real':
        return float(ALFA_DOMINANCE_REAL_MIN_CONFIDENCE)
    return float(ALFA_DOMINANCE_SIM_MIN_CONFIDENCE)


def _alfa_dominance_gate(
    indicator: Optional[dict],
    rr_guard: Optional[dict],
    mode: str,
    execution_mode_hint: Optional[str] = None,
    enabled: Optional[bool] = None,
) -> dict:
    indicator_data = indicator or {}
    guard_data = rr_guard or {}
    conf = float(indicator_data.get('confidence') or 0.0)
    projected_ratio = float(guard_data.get('projected_winloss_ratio') or 0.0)
    required_rr = float(guard_data.get('required_win_rate') or 0.0)
    entry_floor = float((indicator_data.get('strategy_profile') or {}).get('entry_floor', MIN_ENTRY_CONFIDENCE))
    base_min_conf = max(
        _dominance_min_confidence_for_mode(mode, execution_mode_hint),
        entry_floor,
        required_rr,
    )
    adaptive_dominance_shift = float(indicator_data.get('adaptive_dominance_shift') or 0.0)

    data_quality = float(indicator_data.get('tick_data_quality') or 0.0)
    trend_consistency = float(indicator_data.get('trend_consistency') or 0.0)
    price_volatility_bps = float(indicator_data.get('price_volatility_bps') or 0.0)

    quality_bonus = 0.0
    quality_penalty = 0.0
    if data_quality >= 0.90 and trend_consistency >= 0.45 and price_volatility_bps <= 18.0:
        quality_bonus = 3.0
    elif data_quality >= 0.80 and trend_consistency >= 0.35 and price_volatility_bps <= 25.0:
        quality_bonus = 1.5

    if data_quality < ALFA_MIN_TICK_DATA_QUALITY:
        quality_penalty += 3.0
    if price_volatility_bps > 52.0:
        quality_penalty += 3.0
    elif price_volatility_bps > 35.0:
        quality_penalty += 1.5

    profile_shift = 0.0
    if ALFA_INTELLIGENCE_PROFILE == 'elite':
        profile_shift = 1.0
    elif ALFA_INTELLIGENCE_PROFILE == 'strict':
        profile_shift = 0.75

    min_conf = max(68.0, min(96.0, base_min_conf + adaptive_dominance_shift + profile_shift + quality_penalty - quality_bonus))
    if str(mode or '').strip().lower() == 'real':
        min_conf = min(min_conf, float(ALFA_DOMINANCE_REAL_CONFIDENCE_CAP))

    gate_enabled = bool(ALFA_DOMINANCE_GUARD_ENABLED) if enabled is None else bool(enabled)

    likely_90 = conf >= float(ALFA_DOMINANCE_TARGET_WINRATE)
    strong_override = bool((indicator_data.get('quality_gate') or {}).get('strong_opportunity_override'))
    if strong_override:
        min_conf = max(74.0, min(min_conf, conf))

    blocked = []
    if gate_enabled:
        if conf < min_conf:
            blocked.append(f"Dominance confidence gate: {round(conf,2)}% < {round(min_conf,2)}%")
        if projected_ratio < float(ALFA_DOMINANCE_MIN_PROJECTED_RATIO):
            blocked.append(
                f"Dominance projected ratio gate: {round(projected_ratio,2)} < {ALFA_DOMINANCE_MIN_PROJECTED_RATIO}"
            )
        if strong_override and blocked:
            ratio_only = [r for r in blocked if "projected ratio gate" in r]
            blocked = ratio_only
    return {
        "enabled": gate_enabled,
        "target_win_rate": round(float(ALFA_DOMINANCE_TARGET_WINRATE), 2),
        "base_min_confidence_required": round(base_min_conf, 2),
        "adaptive_dominance_shift": round(adaptive_dominance_shift, 2),
        "profile_shift": round(profile_shift, 2),
        "min_confidence_required": round(min_conf, 2),
        "quality_bonus": round(quality_bonus, 2),
        "quality_penalty": round(quality_penalty, 2),
        "projected_win_rate": round(conf, 2),
        "projected_winloss_ratio": round(projected_ratio, 2),
        "likely_90_win_profile": bool(likely_90),
        "strong_opportunity_override": bool(strong_override),
        "allowed": len(blocked) == 0,
        "blocked_reasons": blocked,
    }


def _analysis_quality_gate(indicator: Optional[dict], mode: str) -> dict:
    safe_mode = str(mode or '').strip().lower()
    data = indicator or {}

    data_quality = float(data.get('tick_data_quality') or 0.0)
    stability = float(data.get('confidence_stability') or 0.0)
    trend_consistency = float(data.get('trend_consistency') or 0.0)
    volatility_bps = float(data.get('price_volatility_bps') or 0.0)
    confidence = float(data.get('confidence') or 0.0)
    signal = str(data.get('signal') or '').upper()

    strict_enabled = bool(ALFA_INTELLIGENCE_STRICT_MODE) and safe_mode == 'real'
    profile = ALFA_INTELLIGENCE_PROFILE if ALFA_INTELLIGENCE_PROFILE in {"elite", "strict", "balanced"} else "elite"

    min_data_quality = ALFA_INTELLIGENCE_REAL_MIN_DATA_QUALITY
    min_stability = ALFA_INTELLIGENCE_REAL_MIN_STABILITY
    min_trend = ALFA_INTELLIGENCE_REAL_MIN_TREND
    max_volatility_bps = ALFA_INTELLIGENCE_REAL_MAX_VOL_BPS

    if profile == "elite":
        min_data_quality = max(min_data_quality, 0.94)
        min_stability = max(min_stability, 74.0)
        min_trend = max(min_trend, 0.24)
        max_volatility_bps = min(max_volatility_bps, 20.0)
    elif profile == "strict":
        min_data_quality = max(min_data_quality, 0.9)
        min_stability = max(min_stability, 70.0)
        min_trend = max(min_trend, 0.18)
        max_volatility_bps = min(max_volatility_bps, 24.0)
    blocked_reasons: List[str] = []

    if strict_enabled:
        data_available = data_quality > 0.0
        if data_available and data_quality < min_data_quality:
            blocked_reasons.append(
                f"Data quality {round(data_quality * 100.0, 1)}% < required {round(min_data_quality * 100.0, 1)}%"
            )
        if data_available and stability < min_stability:
            blocked_reasons.append(
                f"Stability {round(stability, 2)} < required {round(min_stability, 2)}"
            )
        if data_available and trend_consistency < min_trend:
            blocked_reasons.append(
                f"Trend consistency {round(trend_consistency, 3)} < required {round(min_trend, 3)}"
            )
        if data_available and volatility_bps > max_volatility_bps:
            blocked_reasons.append(
                f"Volatility {round(volatility_bps, 2)} bps > max {round(max_volatility_bps, 2)} bps"
            )

    strong_opportunity_override = False
    strong_override_reason = ""
    if strict_enabled and blocked_reasons:
        strong_candidate = (
            signal == "STRONG_ENTRY"
            and confidence >= ALFA_STRONG_OPPORTUNITY_CONFIDENCE
            and data_quality >= ALFA_STRONG_OPPORTUNITY_MIN_DATA_QUALITY
            and stability >= ALFA_STRONG_OPPORTUNITY_MIN_STABILITY
            and volatility_bps <= ALFA_STRONG_OPPORTUNITY_MAX_VOL_BPS
        )
        if strong_candidate:
            non_trend_blocks = [r for r in blocked_reasons if "Trend consistency" not in r]
            if len(non_trend_blocks) == 0:
                strong_opportunity_override = True
                strong_override_reason = "Strong opportunity override: high-confidence high-quality setup accepted"
                blocked_reasons = []

    return {
        "enabled": strict_enabled,
        "allowed": len(blocked_reasons) == 0,
        "strong_opportunity_override": strong_opportunity_override,
        "strong_override_reason": strong_override_reason,
        "profile": profile,
        "mode": safe_mode,
        "data_quality": round(data_quality, 3),
        "stability": round(stability, 2),
        "trend_consistency": round(trend_consistency, 3),
        "volatility_bps": round(volatility_bps, 2),
        "required_data_quality": round(min_data_quality, 3),
        "required_stability": round(min_stability, 2),
        "required_trend_consistency": round(min_trend, 3),
        "max_volatility_bps": round(max_volatility_bps, 2),
        "blocked_reasons": blocked_reasons,
    }


def _win_over_loss_guard(user_id: int, mode: str, indicator: Optional[dict] = None) -> dict:
    safe_mode = str(mode or '').strip().lower()
    if (not ALFA_WIN_OVER_LOSS_STRICT) or safe_mode != 'real':
        return {
            "enabled": bool(ALFA_WIN_OVER_LOSS_STRICT),
            "allowed": True,
            "sample": 0,
            "wins": 0,
            "losses": 0,
            "edge": 0,
            "required_edge": int(ALFA_WIN_OVER_LOSS_MIN_EDGE),
            "override_used": False,
            "blocked_reasons": [],
        }

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        """
        SELECT win, profit
        FROM trades
        WHERE user_id=?
          AND COALESCE(execution_mode,'')='live_real'
          AND ABS(COALESCE(profit,0)) > 0.0001
          AND ABS(COALESCE(profit,0)) <= ?
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (user_id, STATS_OUTLIER_ABS_PROFIT, ALFA_WIN_OVER_LOSS_LOOKBACK),
    )
    rows = c.fetchall()
    conn.close()

    sample = len(rows)
    wins = sum(1 for r in rows if bool(r[0]))
    losses = max(0, sample - wins)
    edge = wins - losses
    required_edge = int(ALFA_WIN_OVER_LOSS_MIN_EDGE)

    blocked_reasons = []
    override_used = False
    if sample >= ALFA_WIN_OVER_LOSS_MIN_SAMPLE and edge < required_edge:
        blocked_reasons.append(
            f"Recent live settled trades not win-dominant: wins={wins}, losses={losses}, required edge={required_edge}"
        )

        signal = str((indicator or {}).get('signal') or '').upper()
        conf = float((indicator or {}).get('confidence') or 0.0)
        data_quality = float((indicator or {}).get('tick_data_quality') or 0.0)
        stability = float((indicator or {}).get('confidence_stability') or 0.0)
        volatility_bps = float((indicator or {}).get('price_volatility_bps') or 0.0)
        trend_consistency = float((indicator or {}).get('trend_consistency') or 0.0)

        if (
            signal == 'STRONG_ENTRY'
            and conf >= ALFA_WIN_OVER_LOSS_OVERRIDE_CONFIDENCE
            and data_quality >= 0.95
            and stability >= 74.0
            and volatility_bps <= 18.0
            and trend_consistency >= 0.22
        ):
            override_used = True
            blocked_reasons = []

    return {
        "enabled": True,
        "allowed": len(blocked_reasons) == 0,
        "sample": int(sample),
        "wins": int(wins),
        "losses": int(losses),
        "edge": int(edge),
        "required_edge": int(required_edge),
        "override_used": bool(override_used),
        "blocked_reasons": blocked_reasons,
    }


@app.get('/api/indicator')
async def api_indicator(
    symbol: str = "R_100",
    strategy: str = "balanced",
    contract_type: str = "CALL",
    duration: int = 1,
    user = Depends(get_current_user)
):
    """Smart entry indicator: returns confidence and suggested entry timing."""
    strategy_resolution = _resolve_strategy_for_user(user['id'], strategy, symbol)
    effective_strategy = strategy_resolution.get('resolved', 'balanced')
    mode = _get_user_mode(user['id'])
    indicator_window_sample, indicator_window_prediction = _resolve_analysis_window(mode, 30, 24)
    tick_data = _analyze_ticks(symbol=symbol, sample_size=indicator_window_sample, prediction_window=indicator_window_prediction)
    data = _compute_indicator_metrics(user['id'], symbol, effective_strategy, contract_type, duration, tick_data, mode)
    data = _apply_dual_confidence(data, tick_data, contract_type, mode)
    quality_gate = _analysis_quality_gate(data, mode)
    data_with_quality = {**data, 'quality_gate': quality_gate}
    risk_governor = _alfa_risk_reward_guard(user['id'], symbol, contract_type, mode, data)
    dominance_gate = _alfa_dominance_gate(data_with_quality, risk_governor, mode, enabled=True)
    win_over_loss_guard = _win_over_loss_guard(user['id'], mode, data_with_quality)
    data['mode'] = _get_user_mode(user['id'])
    data['strategy_requested'] = strategy
    data['strategy_resolution'] = strategy_resolution
    data['tick_analysis'] = tick_data
    data['quality_gate'] = quality_gate
    data['dominance_gate'] = dominance_gate
    data['win_over_loss_guard'] = win_over_loss_guard
    return data


@app.get('/api/ai/diagnostics')
async def api_ai_diagnostics(
    symbol: str = "R_100",
    strategy: str = "balanced",
    contract_type: str = "CALL",
    duration: int = 1,
    dominance_guard_enabled: Optional[bool] = None,
    user = Depends(get_current_user)
):
    strategy_resolution = _resolve_strategy_for_user(user['id'], strategy, symbol)
    effective_strategy = strategy_resolution.get('resolved', 'balanced')
    mode = _get_user_mode(user['id'])
    diagnostics_window_sample, diagnostics_window_prediction = _resolve_analysis_window(mode, 30, 24)
    tick_data = _analyze_ticks(symbol=symbol, sample_size=diagnostics_window_sample, prediction_window=diagnostics_window_prediction)
    indicator = _compute_indicator_metrics(user['id'], symbol, effective_strategy, contract_type, duration, tick_data, mode)
    indicator = _apply_dual_confidence(indicator, tick_data, contract_type, mode)
    mode = _get_user_mode(user['id'])

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    learning_profile = _get_learning_profile(c, user['id'], symbol, contract_type)
    conn.commit()
    conn.close()

    risk_governor = _alfa_risk_reward_guard(user['id'], symbol, contract_type, mode, indicator)
    quality_gate = _analysis_quality_gate(indicator, mode)
    indicator_with_quality = {**indicator, 'quality_gate': quality_gate}
    resolved_dominance_guard = _resolve_dominance_guard_enabled(dominance_guard_enabled)
    dominance_gate = _alfa_dominance_gate(indicator_with_quality, risk_governor, mode, enabled=resolved_dominance_guard)
    win_over_loss_guard = _win_over_loss_guard(user['id'], mode, indicator_with_quality)

    return {
        "symbol": symbol,
        "mode": mode,
        "strategy_requested": strategy,
        "strategy_resolution": strategy_resolution,
        "indicator": indicator,
        "ticks": tick_data,
        "learning": {
            "trades": learning_profile.get("trades", 0),
            "wins": learning_profile.get("wins", 0),
            "losses": learning_profile.get("losses", 0),
            "last_confidence": learning_profile.get("last_confidence", 65.0),
            "adjustment": round(_learning_confidence_adjustment(learning_profile), 2),
        },
        "quality_gate": quality_gate,
        "risk_governor": risk_governor,
        "dominance_gate": dominance_gate,
        "win_over_loss_guard": win_over_loss_guard,
        "dominance_guard_enabled": bool(resolved_dominance_guard),
    }


@app.get('/api/learning/stats')
async def api_learning_stats(symbol: Optional[str] = None, contract_type: Optional[str] = None, user = Depends(get_current_user)):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    params = [user['id']]
    where = "WHERE user_id=?"
    if symbol:
        where += " AND symbol=?"
        params.append(symbol.upper())
    if contract_type:
        where += " AND contract_type=?"
        params.append(_normalize_contract(contract_type.upper()))

    c.execute(
        f"""SELECT symbol, contract_type, trades, wins, losses, alpha, beta, ewma_profit, last_confidence, updated_at
            FROM ai_learning
            {where}
            ORDER BY trades DESC, updated_at DESC
            LIMIT 200""",
        tuple(params),
    )
    rows = c.fetchall()
    conn.close()

    profiles = []
    total_trades = 0
    total_wins = 0
    for row in rows:
        posterior = (float(row[5]) / max(0.001, (float(row[5]) + float(row[6])))) * 100.0
        profile = {
            "symbol": row[0],
            "contract_type": row[1],
            "trades": int(row[2] or 0),
            "wins": int(row[3] or 0),
            "losses": int(row[4] or 0),
            "posterior_confidence": round(posterior, 2),
            "ewma_profit": round(float(row[7] or 0.0), 4),
            "last_confidence": round(float(row[8] or 0.0), 2),
            "updated_at": row[9],
        }
        profile["learning_adjustment"] = round(_learning_confidence_adjustment({
            "trades": profile["trades"],
            "alpha": float(row[5] or 1.0),
            "beta": float(row[6] or 1.0),
            "ewma_profit": float(row[7] or 0.0),
        }), 2)
        total_trades += profile["trades"]
        total_wins += profile["wins"]
        profiles.append(profile)

    aggregate_win_rate = (total_wins / total_trades * 100.0) if total_trades > 0 else 0.0
    return {
        "profiles": profiles,
        "total_profiles": len(profiles),
        "total_learning_trades": total_trades,
        "aggregate_learning_win_rate": round(aggregate_win_rate, 2),
    }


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
    amount = _require_valid_trade_amount(req.get("amount", 1.0))
    count = req.get("count", 10)
    auto_size_to_live_balance = bool(req.get("auto_size_to_live_balance", False))
    sim_budget_enabled = bool(req.get("use_sim_profit_budget", False))
    shadow_fallback_enabled = _resolve_shadow_fallback_enabled(req.get("shadow_fallback_enabled", None))
    dominance_guard_enabled = _resolve_dominance_guard_enabled(req.get("dominance_guard_enabled", None))
    sim_risk_unit = round(float(amount) * float(ALFA_FIXED_RISK_RATIO), 2)
    results = []
    mode = _get_user_mode(user['id'])

    if sim_budget_enabled and mode != 'real':
        raise HTTPException(409, "Simulation profit budget mode requires real mode with a connected Deriv token.")
    
    if count > 100:
        raise HTTPException(400, "Max 100 trades at once")

    plan_markets = []
    if action == "auto_random_all_vol":
        plan_markets = ALL_VOL_MARKETS[:]
    elif action == "trade_1s_indices":
        plan_markets = VOL_1_SECOND[:]
    elif action == "boom_crash_sweep":
        plan_markets = BOOM_CRASH[:]
    elif action == "xrp_xau_sweep":
        plan_markets = FX_CRYPTO_MARKETS[:]
    elif action == "ai_burst":
        plan_markets = ["R_100_1S"] * count
    elif action == "random_mixed":
        plan_markets = [random.choice(ALL_MARKETS) for _ in range(count)]

    if not plan_markets:
        raise HTTPException(400, "Invalid bulk action")

    gated_markets = []
    for market in plan_markets:
        bulk_window_sample, bulk_window_prediction = _resolve_analysis_window(mode, 30, 24)
        tick_data = _analyze_ticks(symbol=market, sample_size=bulk_window_sample, prediction_window=bulk_window_prediction)
        gate = _compute_indicator_metrics(user['id'], market, "balanced", "CALL", 1, tick_data, mode)
        gate = _apply_dual_confidence(gate, tick_data, "CALL", mode)
        quality = _analysis_quality_gate(gate, mode)
        gate_with_quality = {**gate, 'quality_gate': quality}
        guard = _alfa_risk_reward_guard(user['id'], market, "CALL", mode, gate)
        dominance = _alfa_dominance_gate(gate_with_quality, guard, mode, enabled=dominance_guard_enabled)
        win_over_loss = _win_over_loss_guard(user['id'], mode, gate_with_quality)
        gated_markets.append((market, gate['confidence'], guard, dominance, quality, win_over_loss, gate))

    bulk_win_over_loss_guard = None
    if gated_markets:
        strongest_market = max(gated_markets, key=lambda x: x[1])
        bulk_win_over_loss_guard = strongest_market[5]

    market_gate_confidence = {}
    for market, _conf, _guard, _dom, _quality, _wol, gate_data in gated_markets:
        market_gate_confidence[market] = float(gate_data.get('confidence') or _conf or 0.0)

    executable_markets = [
        m for m, conf, guard, dominance, quality, win_over_loss, _gate in gated_markets
        if conf >= MIN_ENTRY_CONFIDENCE
        and bool(guard.get('allowed'))
        and (not dominance_guard_enabled or bool(dominance.get('allowed')))
        and (not quality.get('enabled') or bool(quality.get('allowed')))
        and (not win_over_loss.get('enabled') or bool(win_over_loss.get('allowed')))
    ]
    fallback_executed = False
    if not executable_markets and gated_markets:
        allowed_candidates = [
            row for row in gated_markets
            if bool(row[2].get('allowed'))
            and (not dominance_guard_enabled or bool(row[3].get('allowed')))
            and (not row[4].get('enabled') or bool(row[4].get('allowed')))
            and (not row[5].get('enabled') or bool(row[5].get('allowed')))
        ]
        if allowed_candidates:
            best_market, _, _, _, _, _, _ = max(allowed_candidates, key=lambda x: x[1])
            executable_markets = [best_market]
            fallback_executed = True
        else:
            primary_reasons = gated_markets[0][2].get('blocked_reasons') or ['ALFA risk guard blocked all candidates']
            if dominance_guard_enabled:
                dominance_reasons = gated_markets[0][3].get('blocked_reasons') or []
                if dominance_reasons:
                    primary_reasons = primary_reasons + dominance_reasons
            quality_reasons = gated_markets[0][4].get('blocked_reasons') or []
            if quality_reasons:
                primary_reasons = primary_reasons + quality_reasons
            win_over_loss_reasons = gated_markets[0][5].get('blocked_reasons') or []
            if win_over_loss_reasons:
                primary_reasons = primary_reasons + win_over_loss_reasons
            raise HTTPException(409, f"Bulk trade blocked: {'; '.join(primary_reasons)}")

    live_cache_key = None
    live_client = None
    live_token = None
    live_balance_snapshot = None
    auto_size_applied = False
    amount_before_auto_size = float(amount)
    requested_executable_count = len(executable_markets)
    endpoint = _get_setting('deriv_balance_endpoint')
    if mode == 'real':
        live_token = _get_user_deriv_token(user['id'])
        if not live_token:
            raise HTTPException(502, "Real mode active but no Deriv token found")
        live_cache_key = hashlib.sha256((str(endpoint or '') + live_token).encode('utf-8')).hexdigest()
        live_balance = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
        live_balance_snapshot = float(live_balance) if live_balance is not None else None
        if live_balance_snapshot is None:
            raise HTTPException(502, "Could not fetch Deriv live balance for bulk trade.")

        if auto_size_to_live_balance and live_balance_snapshot + 1e-9 < float(amount):
            if live_balance_snapshot + 1e-9 < TRADE_MIN_AMOUNT:
                raise HTTPException(409, f"Insufficient Deriv live balance for minimum stake. Minimum ${TRADE_MIN_AMOUNT:.2f}, available ${live_balance_snapshot:.2f}.")
            amount = _require_valid_trade_amount(live_balance_snapshot)
            sim_risk_unit = round(float(amount) * float(ALFA_FIXED_RISK_RATIO), 2)
            auto_size_applied = True

        max_affordable = int(live_balance_snapshot // float(amount))
        if max_affordable <= 0:
            raise HTTPException(409, f"Insufficient Deriv live balance. Required ${amount:.2f} per trade, available ${live_balance_snapshot:.2f}.")
        if len(executable_markets) > max_affordable:
            if auto_size_to_live_balance:
                executable_markets = executable_markets[:max_affordable]
                auto_size_applied = True
            else:
                raise HTTPException(409, f"Insufficient Deriv live balance for {len(executable_markets)} trades at ${amount:.2f} each. Max affordable trades: {max_affordable}.")
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # get current balance
    balance_col = 'balance' if mode == 'real' else 'sim_balance'
    c.execute(f"SELECT {balance_col} FROM users WHERE id=?", (user['id'],))
    row = c.fetchone()
    balance = float(row[0]) if row and row[0] is not None else 0.0

    sim_balance_before_local = None
    sim_balance_after_local = None
    sim_transferable_before = None
    sim_transferable_after = None
    if mode == 'real' and sim_budget_enabled:
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        sim_row = c.fetchone()
        sim_balance_before_local = float(sim_row[0]) if sim_row and sim_row[0] is not None else 0.0
        sim_transferable_before = round(_transferable_sim_profit(sim_balance_before_local), 2)
        required_risk = round(len(executable_markets) * sim_risk_unit, 2)
        if (not SHIELD_ALLOW_SIM_OVERDRAFT) and (sim_transferable_before + 1e-9 < required_risk):
            conn.close()
            raise HTTPException(409, f"Insufficient transferable simulation profit for bulk real trades. Required ${required_risk:.2f}, available ${sim_transferable_before:.2f}.")

    failed_live = 0
    shadow_count = 0
    shadow_profit_total = 0.0
    shadow_failure_reasons = []
    shadow_count = 0
    shadow_profit_total = 0.0
    shadow_failure_reasons = []
    shadow_count = 0
    shadow_profit_total = 0.0
    shadow_failure_reasons = []
    shadow_count = 0
    shadow_profit_total = 0.0
    shadow_failure_reasons = []

    if mode == 'real':
        max_workers = min(5, max(1, len(executable_markets)))
        future_to_market = {}
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            for market in executable_markets:
                fut = ex.submit(_place_live_trade_with_retry, live_token, market, amount, 'CALL', 1, None, endpoint, 2)
                future_to_market[fut] = market

            live_rows = []
            for fut in as_completed(future_to_market):
                market = future_to_market[fut]
                try:
                    live_res = fut.result()
                except Exception:
                    live_res = None
                if not live_res or not live_res.get('live_executed'):
                    failed_live += 1
                    fail_reason = (live_res or {}).get('error') if isinstance(live_res, dict) else None
                    if fail_reason:
                        shadow_failure_reasons.append(str(fail_reason))

                    if shadow_fallback_enabled and _is_shadow_fallback_eligible(fail_reason):
                        shadow = _simulate_live_market_trade(
                            market,
                            amount,
                            'CALL',
                            1,
                            None,
                        )
                        shadow_profit = float(shadow.get('profit', 0.0) or 0.0)
                        shadow_profit = _sanitize_trade_profit(shadow_profit, amount)
                        usd_before_shadow = balance
                        usd_after_shadow = round(usd_before_shadow + shadow_profit, 2)
                        balance = usd_after_shadow

                        c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                  (
                                      user['id'], market, "CALL", float(amount), shadow_profit, bool(shadow.get('win')),
                                      shadow.get('win_rate'), None, 1 if sim_budget_enabled else 0, sim_risk_unit,
                                      usd_before_shadow, usd_after_shadow
                                  ))
                        shadow_trade_id = c.lastrowid
                        _set_trade_execution_meta(c, shadow_trade_id, 'shadow_paper', True)
                        _update_learning_after_trade(c, user['id'], market, "CALL", bool(shadow.get('win')), shadow_profit, 0.0)

                        shadow_count += 1
                        shadow_profit_total += shadow_profit
                        results.append({
                            **shadow,
                            'symbol': market,
                            'amount': float(amount),
                            'contract_type': 'CALL',
                            'shadow_fallback': True,
                            'shadow_reason': str(fail_reason or ''),
                            'execution_mode': 'shadow_paper',
                            'market_source': 'shadow_paper_fallback',
                            'balance_before': round(usd_before_shadow, 2),
                            'balance_after': round(usd_after_shadow, 2),
                        })
                    continue
                live_rows.append((market, live_res))

        balance_cursor = balance
        for market, live_res in live_rows:
            result = {
                'symbol': market,
                'win': bool(live_res.get('win')),
                'win_rate': None,
                'profit': _sanitize_trade_profit(live_res.get('profit', 0.0), amount),
                'amount': float(amount),
                'timestamp': datetime.utcnow().isoformat(),
                'contract_id': live_res.get('contract_id'),
                'live_executed': True,
                'pending_settlement': bool(live_res.get('pending_settlement')),
            }
            balance_before = balance_cursor
            balance_cursor = balance_before + float(result['profit'])
            balance_after = balance_cursor

            c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                      (
                          user['id'], result['symbol'], "CALL", result['amount'], result['profit'], result['win'],
                          result.get('win_rate'), result.get('contract_id'), 1 if sim_budget_enabled else 0, sim_risk_unit,
                          balance_before, balance_after
                      ))
            live_trade_id = c.lastrowid
            _set_trade_execution_meta(c, live_trade_id, 'live_real', False)
            _update_learning_after_trade(
                c,
                user['id'],
                result['symbol'],
                "CALL",
                bool(result['win']),
                float(result['profit']),
                float(market_gate_confidence.get(result['symbol'], 0.0)),
            )
            results.append({**result, 'balance_before': round(balance_before, 2), 'balance_after': round(balance_after, 2)})

        # Refresh final balance directly from Deriv after batch
        live_client = DerivClient(base_url=endpoint) if endpoint else DerivClient()
        final_live_balance = live_client.get_balance(live_token)
        balance = balance_cursor if USD_LIVE_WALLET_PRIMARY else (float(final_live_balance) if final_live_balance is not None else balance_cursor)
    else:
        sim_client = DerivClient()
        market_prices: dict = {}
        market_offsets: dict = {}
        for market in executable_markets:
            if market not in market_prices:
                prices = sim_client.get_recent_prices(market, 60)
                if not prices and isinstance(market, str) and market.endswith('_1S'):
                    prices = sim_client.get_recent_prices(market[:-3], 60)
                market_prices[market] = prices
                market_offsets[market] = 0

            result = _simulate_trade_from_price_series(
                symbol=market,
                amount=amount,
                contract_type='CALL',
                duration=1,
                digit=None,
                prices=market_prices.get(market) or [],
                offset=market_offsets.get(market, 0)
            )
            market_offsets[market] = market_offsets.get(market, 0) + 1
            if result.get('win_rate') is None:
                bulk_window_sample, bulk_window_prediction = _resolve_analysis_window(mode, 30, 24)
                market_tick = _analyze_ticks(symbol=market, sample_size=bulk_window_sample, prediction_window=bulk_window_prediction)
                result['win_rate'] = round(
                    SmartAIEngine.calculate_win_probability(
                        market,
                        "balanced",
                        [],
                        contract_type='CALL',
                        duration=1,
                        tick_confidence=market_tick.get('confidence'),
                        regime_score=_build_market_regime(market_tick).get('regime_score', 0.0),
                    ) * 100.0,
                    2,
                )

            result['profit'] = _sanitize_trade_profit(result.get('profit', 0.0), amount)

            balance_before = balance
            if result['win']:
                balance_change = result['profit']
            else:
                balance_change = -result['amount'] * ALFA_FIXED_RISK_RATIO
            balance = balance_before + balance_change
            balance_after = balance

            c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                      (
                          user['id'], result['symbol'], "CALL", result['amount'], result['profit'], result['win'],
                          result.get('win_rate'), result.get('contract_id'), 1 if sim_budget_enabled else 0, sim_risk_unit,
                          balance_before, balance_after
                      ))
            sim_trade_id = c.lastrowid
            _set_trade_execution_meta(c, sim_trade_id, 'simulation', False)
            _update_learning_after_trade(
                c,
                user['id'],
                result['symbol'],
                "CALL",
                bool(result['win']),
                float(result['profit']),
                float(market_gate_confidence.get(result['symbol'], 0.0)),
            )
            results.append({**result, 'balance_before': round(balance_before, 2), 'balance_after': round(balance_after, 2)})

    # update final balance
    sim_losses_charged = 0
    sim_pending_not_charged = 0
    if mode == 'real' and sim_budget_enabled:
        sim_losses_charged = sum(1 for r in results if (not bool(r.get('shadow_fallback'))) and (not bool(r.get('win'))) and (not bool(r.get('pending_settlement'))))
        sim_pending_not_charged = sum(1 for r in results if (not bool(r.get('shadow_fallback'))) and bool(r.get('pending_settlement')))
        executed_risk = round(sim_losses_charged * sim_risk_unit, 2)
        sim_balance_after_local = round((sim_balance_before_local or 0.0) - executed_risk, 2)
        sim_transferable_after = round(_transferable_sim_profit(sim_balance_after_local), 2)
        c.execute("UPDATE users SET balance=?, sim_balance=? WHERE id=?", (balance, sim_balance_after_local, user['id']))
    elif mode == 'real' and shadow_count > 0:
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        sim_row = c.fetchone()
        sim_balance_after_local = float(sim_row[0]) if sim_row and sim_row[0] is not None else 0.0
        sim_transferable_after = round(_transferable_sim_profit(sim_balance_after_local), 2)
        c.execute("UPDATE users SET balance=? WHERE id=?", (balance, user['id']))
    else:
        c.execute(f"UPDATE users SET {balance_col}=? WHERE id=?", (balance, user['id']))
    conn.commit()

    sim_auto_reset_applied = False
    if mode == 'simulation' and balance <= 0:
        reset_balance, sim_auto_reset_applied = _auto_reset_simulation_wallet_if_needed(user['id'], balance)
        if sim_auto_reset_applied:
            balance = float(reset_balance)

    conn.close()

    if mode == 'real' and live_cache_key:
        deriv_balance_cache[live_cache_key] = (time.time(), float(balance))

    wins = sum(1 for r in results if r["win"])
    total_profit = sum(r["profit"] for r in results)
    skipped = max(0, len(plan_markets) - len(results))
    
    response = {
        "status": "completed",
        "mode": mode,
        "execution_mode": (
            "simulation" if mode == "simulation" else
            ("mixed_live_shadow" if shadow_count > 0 and (len(results) - shadow_count) > 0 else
             ("shadow_paper" if shadow_count > 0 else "live_real"))
        ),
        "total_trades": len(results),
        "requested_trades": len(plan_markets),
        "skipped_low_confidence": skipped,
        "fallback_executed": fallback_executed,
        "failed_live": failed_live,
        "wins": wins,
        "losses": len(results) - wins,
        "total_profit": round(total_profit, 2),
        "results": results[:10],
        "win_over_loss_guard": bulk_win_over_loss_guard,
        "dual_confidence_enabled": bool(ALFA_DUAL_CONFIDENCE_ENABLED),
    }
    if mode == 'real':
        response["auto_size_to_live_balance"] = bool(auto_size_to_live_balance)
        response["auto_size_applied"] = bool(auto_size_applied)
        response["auto_size_amount_before"] = round(float(amount_before_auto_size), 2)
        response["auto_size_amount_after"] = round(float(amount), 2)
        if live_balance_snapshot is not None:
            response["deriv_live_balance"] = round(float(live_balance_snapshot), 2)
        response["requested_executable_trades"] = int(requested_executable_count)
        response["executed_trade_capacity"] = int(len(executable_markets))
    if shadow_count > 0:
        response["shadow_fallback_executed"] = True
        response["shadow_fallback_count"] = int(shadow_count)
        response["shadow_total_profit"] = round(float(shadow_profit_total), 2)
        if shadow_failure_reasons:
            response["shadow_last_reason"] = shadow_failure_reasons[-1]
    if mode == 'real' and failed_live > 0 and shadow_fallback_enabled:
        response["shadow_fallback_available"] = True
        response["shadow_fallback_note"] = "Live order rejected by broker due to low real balance. Use single trade for transparent shadow-paper fallback execution."
    if sim_budget_enabled:
        response["sim_profit_budget_mode"] = True
        response["sim_overdraft_enabled"] = bool(SHIELD_ALLOW_SIM_OVERDRAFT)
        response["sim_risk_per_trade"] = round(sim_risk_unit, 2)
        response["sim_risk_charged"] = round(sim_losses_charged * sim_risk_unit, 2)
        response["sim_losses_charged"] = int(sim_losses_charged)
        response["sim_pending_not_charged"] = int(sim_pending_not_charged)
        if sim_transferable_before is not None:
            response["sim_transferable_before"] = round(sim_transferable_before, 2)
        if sim_transferable_after is not None:
            response["sim_transferable_after"] = round(sim_transferable_after, 2)
        if sim_balance_after_local is not None:
            response["sim_overdraft_after"] = round(_sim_overdraft_amount(sim_balance_after_local), 2)
    if mode == 'simulation':
        response["simulation_auto_reset"] = bool(sim_auto_reset_applied)
        if sim_auto_reset_applied:
            response["simulation_default_balance"] = round(float(SIMULATION_START_BALANCE), 2)
    return response

@app.post("/api/custom-ai-burst")
async def custom_ai_burst(req: dict, user = Depends(get_current_user)):
    """Custom burst with specified count"""
    if not user["is_active"]:
        raise HTTPException(403, "Account disabled")
    
    count = req.get("count", 1)
    symbol = req.get("symbol", "R_100")
    amount = _require_valid_trade_amount(req.get("amount", 1.0))
    auto_size_to_live_balance = bool(req.get("auto_size_to_live_balance", False))
    strategy = req.get("strategy", "balanced")
    sim_budget_enabled = bool(req.get("use_sim_profit_budget", False))
    shadow_fallback_enabled = _resolve_shadow_fallback_enabled(req.get("shadow_fallback_enabled", None))
    dominance_guard_enabled = _resolve_dominance_guard_enabled(req.get("dominance_guard_enabled", None))
    sim_risk_unit = round(float(amount) * float(ALFA_FIXED_RISK_RATIO), 2)
    strategy_resolution = _resolve_strategy_for_user(user['id'], strategy, symbol)
    effective_strategy = strategy_resolution.get('resolved', 'balanced')
    mode = _get_user_mode(user['id'])

    if sim_budget_enabled and mode != 'real':
        raise HTTPException(409, "Simulation profit budget mode requires real mode with a connected Deriv token.")
    
    if count > 100:
        raise HTTPException(400, "Max 100 trades at once")
    
    results = []
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # Get current balance
    balance_col = 'balance' if mode == 'real' else 'sim_balance'
    c.execute(f"SELECT {balance_col} FROM users WHERE id=?", (user["id"],))
    balance = float(c.fetchone()[0])

    live_cache_key = None
    live_client = None
    live_token = None
    live_balance = None
    amount_before_auto_size = float(amount)
    auto_size_applied = False
    endpoint = _get_setting('deriv_balance_endpoint')
    if mode == 'real':
        live_token = _get_user_deriv_token(user['id'])
        if not live_token:
            conn.close()
            raise HTTPException(502, "Real mode active but no Deriv token found")
        live_cache_key = hashlib.sha256((str(endpoint or '') + live_token).encode('utf-8')).hexdigest()
        live_balance = _get_deriv_live_balance_for_user(user['id'], force_refresh=True)
        if live_balance is None:
            conn.close()
            raise HTTPException(502, "Could not fetch Deriv live balance for burst trade.")

        if auto_size_to_live_balance and float(live_balance) + 1e-9 < float(amount):
            if float(live_balance) + 1e-9 < TRADE_MIN_AMOUNT:
                conn.close()
                raise HTTPException(409, f"Insufficient Deriv live balance for minimum stake. Minimum ${TRADE_MIN_AMOUNT:.2f}, available ${float(live_balance):.2f}.")
            amount = _require_valid_trade_amount(float(live_balance))
            sim_risk_unit = round(float(amount) * float(ALFA_FIXED_RISK_RATIO), 2)
            auto_size_applied = True

    burst_window_sample, burst_window_prediction = _resolve_analysis_window(mode, 30, 24)
    burst_tick_data = _analyze_ticks(symbol=symbol, sample_size=burst_window_sample, prediction_window=burst_window_prediction)
    gate = _compute_indicator_metrics(user['id'], symbol, effective_strategy, "CALL", 1, burst_tick_data, mode)
    gate = _apply_dual_confidence(gate, burst_tick_data, "CALL", mode)
    gate_quality = _analysis_quality_gate(gate, mode)
    gate_with_quality = {**gate, 'quality_gate': gate_quality}
    gate_guard = _alfa_risk_reward_guard(user['id'], symbol, "CALL", mode, gate)
    gate_dominance = _alfa_dominance_gate(gate_with_quality, gate_guard, mode, enabled=dominance_guard_enabled)
    gate_win_over_loss = _win_over_loss_guard(user['id'], mode, gate_with_quality)
    if not gate_guard.get('allowed') and gate_guard.get('reward_policy') != 'unbounded':
        conn.close()
        raise HTTPException(409, f"Burst blocked: {'; '.join(gate_guard.get('blocked_reasons', []))}")
    if dominance_guard_enabled and not gate_dominance.get('allowed'):
        conn.close()
        raise HTTPException(409, f"Burst blocked by dominance gate: {'; '.join(gate_dominance.get('blocked_reasons', []))}")
    if gate_win_over_loss.get('enabled') and not gate_win_over_loss.get('allowed'):
        conn.close()
        raise HTTPException(409, f"Burst blocked by win-over-loss guard: {'; '.join(gate_win_over_loss.get('blocked_reasons', []))}")
    if gate_quality.get('enabled') and not gate_quality.get('allowed'):
        conn.close()
        raise HTTPException(409, f"Burst blocked by intelligence quality gate: {'; '.join(gate_quality.get('blocked_reasons', []))}")
    fallback_executed = False
    gate_floor = float((gate.get('strategy_profile') or {}).get('entry_floor', MIN_ENTRY_CONFIDENCE))
    if gate['confidence'] >= gate_floor:
        execute_count = count
    else:
        execute_count = 1 if count > 0 else 0
        fallback_executed = execute_count > 0

    if mode == 'real':
        max_affordable = int(float(live_balance) // float(amount))
        if max_affordable <= 0:
            conn.close()
            raise HTTPException(409, f"Insufficient Deriv live balance. Required ${amount:.2f} per trade, available ${float(live_balance):.2f}.")
        if execute_count > max_affordable:
            if auto_size_to_live_balance:
                execute_count = min(execute_count, max_affordable)
                auto_size_applied = True
            else:
                conn.close()
                raise HTTPException(409, f"Insufficient Deriv live balance for {execute_count} trades at ${amount:.2f} each. Max affordable trades: {max_affordable}.")

    skipped = max(0, count - execute_count)

    sim_balance_before_local = None
    sim_balance_after_local = None
    sim_transferable_before = None
    sim_transferable_after = None
    if mode == 'real' and sim_budget_enabled:
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        sim_row = c.fetchone()
        sim_balance_before_local = float(sim_row[0]) if sim_row and sim_row[0] is not None else 0.0
        sim_transferable_before = round(_transferable_sim_profit(sim_balance_before_local), 2)
        required_risk = round(execute_count * sim_risk_unit, 2)
        if (not SHIELD_ALLOW_SIM_OVERDRAFT) and (sim_transferable_before + 1e-9 < required_risk):
            conn.close()
            raise HTTPException(409, f"Insufficient transferable simulation profit for burst real trades. Required ${required_risk:.2f}, available ${sim_transferable_before:.2f}.")

    failed_live = 0
    shadow_count = 0
    shadow_profit_total = 0.0
    shadow_failure_reasons = []

    if mode == 'real':
        max_workers = min(5, max(1, execute_count))
        futures = []
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            for _ in range(execute_count):
                futures.append(ex.submit(_place_live_trade_with_retry, live_token, symbol, amount, 'CALL', 1, None, endpoint, 2))

            live_rows = []
            for fut in as_completed(futures):
                try:
                    live_res = fut.result()
                except Exception:
                    live_res = None
                if not live_res or not live_res.get('live_executed'):
                    failed_live += 1
                    fail_reason = (live_res or {}).get('error') if isinstance(live_res, dict) else None
                    if fail_reason:
                        shadow_failure_reasons.append(str(fail_reason))

                    if shadow_fallback_enabled and _is_shadow_fallback_eligible(fail_reason):
                        shadow = _simulate_live_market_trade(
                            symbol,
                            amount,
                            'CALL',
                            1,
                            None,
                        )
                        shadow_profit = float(shadow.get('profit', 0.0) or 0.0)
                        shadow_profit = _sanitize_trade_profit(shadow_profit, amount)
                        usd_before_shadow = balance
                        usd_after_shadow = round(usd_before_shadow + shadow_profit, 2)
                        balance = usd_after_shadow

                        c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                  (
                                      user["id"], symbol, "CALL", float(amount), shadow_profit, bool(shadow.get('win')),
                                      shadow.get('win_rate'), None, 1 if sim_budget_enabled else 0, sim_risk_unit,
                                      usd_before_shadow, usd_after_shadow
                                  ))
                        shadow_trade_id = c.lastrowid
                        _set_trade_execution_meta(c, shadow_trade_id, 'shadow_paper', True)
                        _update_learning_after_trade(c, user['id'], symbol, "CALL", bool(shadow.get('win')), shadow_profit, float(gate.get('confidence', 0.0)))

                        shadow_count += 1
                        shadow_profit_total += shadow_profit
                        results.append({
                            **shadow,
                            "symbol": symbol,
                            "amount": float(amount),
                            "contract_type": "CALL",
                            "shadow_fallback": True,
                            "shadow_reason": str(fail_reason or ''),
                            "execution_mode": "shadow_paper",
                            "market_source": "shadow_paper_fallback",
                            "balance_before": round(usd_before_shadow, 2),
                            "balance_after": round(usd_after_shadow, 2),
                        })
                    continue
                live_rows.append(live_res)

        balance_cursor = balance
        for live_res in live_rows:
            result = {
                'symbol': symbol,
                'win': bool(live_res.get('win')),
                'win_rate': 0.0,
                'profit': _sanitize_trade_profit(live_res.get('profit', 0.0), amount),
                'amount': float(amount),
                'timestamp': datetime.utcnow().isoformat(),
                'contract_id': live_res.get('contract_id'),
                'live_executed': True,
                'pending_settlement': bool(live_res.get('pending_settlement')),
            }
            balance_before = balance_cursor
            balance_cursor = balance_before + float(result['profit'])
            balance_after = balance_cursor

            c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                      (
                          user["id"], symbol, "CALL", amount, result["profit"], result["win"], result.get("win_rate"),
                          result.get("contract_id"), 1 if sim_budget_enabled else 0, sim_risk_unit,
                          balance_before, balance_after
                      ))
            live_trade_id = c.lastrowid
            _set_trade_execution_meta(c, live_trade_id, 'live_real', False)
            _update_learning_after_trade(c, user['id'], symbol, "CALL", bool(result['win']), float(result['profit']), float(gate.get('confidence', 0.0)))

            results.append({**result, "balance_before": round(balance_before, 2), "balance_after": round(balance_after, 2)})

        live_client = DerivClient(base_url=endpoint) if endpoint else DerivClient()
        final_live_balance = live_client.get_balance(live_token)
        balance = balance_cursor if USD_LIVE_WALLET_PRIMARY else (float(final_live_balance) if final_live_balance is not None else balance_cursor)
    else:
        sim_client = DerivClient()
        sim_prices = sim_client.get_recent_prices(symbol, max(40, execute_count + 10))
        if not sim_prices and isinstance(symbol, str) and symbol.endswith('_1S'):
            sim_prices = sim_client.get_recent_prices(symbol[:-3], max(40, execute_count + 10))

        for _ in range(execute_count):
            idx = len(results)
            result = _simulate_trade_from_price_series(
                symbol=symbol,
                amount=amount,
                contract_type='CALL',
                duration=1,
                digit=None,
                prices=sim_prices,
                offset=idx,
            )
            if result.get('win_rate') is None:
                burst_window_sample, burst_window_prediction = _resolve_analysis_window(mode, 30, 24)
                burst_tick = _analyze_ticks(symbol=symbol, sample_size=burst_window_sample, prediction_window=burst_window_prediction)
                result['win_rate'] = round(
                    SmartAIEngine.calculate_win_probability(
                        symbol,
                        effective_strategy,
                        [],
                        contract_type='CALL',
                        duration=1,
                        tick_confidence=burst_tick.get('confidence'),
                        regime_score=_build_market_regime(burst_tick).get('regime_score', 0.0),
                    ) * 100.0,
                    2,
                )

            balance_before = balance
            if result["win"]:
                result["profit"] = _sanitize_trade_profit(result.get("profit", 0.0), amount)
                balance_change = result["profit"]
            else:
                balance_change = -amount * ALFA_FIXED_RISK_RATIO
            balance = balance_before + balance_change

            c.execute("""INSERT INTO trades (user_id, symbol, contract_type, amount, profit, win, win_rate, contract_id, sim_budget_mode, sim_risk_unit, balance_before, balance_after)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                      (
                          user["id"], symbol, "CALL", amount, result["profit"], result["win"], result.get("win_rate"),
                          result.get("contract_id"), 1 if sim_budget_enabled else 0, sim_risk_unit,
                          balance_before, balance
                      ))
            sim_trade_id = c.lastrowid
            _set_trade_execution_meta(c, sim_trade_id, 'simulation', False)
            _update_learning_after_trade(c, user['id'], symbol, "CALL", bool(result['win']), float(result['profit']), float(gate.get('confidence', 0.0)))

            results.append({**result, "balance_before": round(balance_before, 2), "balance_after": round(balance, 2)})

    # Update final balance
    sim_losses_charged = 0
    sim_pending_not_charged = 0
    if mode == 'real' and sim_budget_enabled:
        sim_losses_charged = sum(1 for r in results if (not bool(r.get('shadow_fallback'))) and (not bool(r.get('win'))) and (not bool(r.get('pending_settlement'))))
        sim_pending_not_charged = sum(1 for r in results if (not bool(r.get('shadow_fallback'))) and bool(r.get('pending_settlement')))
        executed_risk = round(sim_losses_charged * sim_risk_unit, 2)
        sim_balance_after_local = round((sim_balance_before_local or 0.0) - executed_risk, 2)
        sim_transferable_after = round(_transferable_sim_profit(sim_balance_after_local), 2)
        c.execute("UPDATE users SET balance=?, sim_balance=? WHERE id=?", (balance, sim_balance_after_local, user["id"]))
    elif mode == 'real' and shadow_count > 0:
        c.execute("SELECT sim_balance FROM users WHERE id=?", (user['id'],))
        sim_row = c.fetchone()
        sim_balance_after_local = float(sim_row[0]) if sim_row and sim_row[0] is not None else 0.0
        sim_transferable_after = round(_transferable_sim_profit(sim_balance_after_local), 2)
        c.execute("UPDATE users SET balance=? WHERE id=?", (balance, user["id"]))
    else:
        c.execute(f"UPDATE users SET {balance_col}=? WHERE id=?", (balance, user["id"]))
    conn.commit()

    sim_auto_reset_applied = False
    if mode == 'simulation' and balance <= 0:
        reset_balance, sim_auto_reset_applied = _auto_reset_simulation_wallet_if_needed(user['id'], balance)
        if sim_auto_reset_applied:
            balance = float(reset_balance)

    conn.close()

    if mode == 'real' and live_cache_key:
        deriv_balance_cache[live_cache_key] = (time.time(), float(balance))

    wins = sum(1 for r in results if r["win"])
    total_profit = sum(r["profit"] for r in results)

    win_rate = (wins / len(results) * 100) if len(results) > 0 else 0
    avg_ai_conf = round(
        sum(float(r.get('win_rate') or 0.0) for r in results) / len(results),
        2
    ) if results else 0

    response = {
        "status": "completed",
        "mode": mode,
        "execution_mode": (
            "simulation" if mode == "simulation" else
            ("mixed_live_shadow" if shadow_count > 0 and (len(results) - shadow_count) > 0 else
             ("shadow_paper" if shadow_count > 0 else "live_real"))
        ),
        "total_trades": len(results),
        "requested_trades": count,
        "strategy": effective_strategy,
        "strategy_requested": strategy,
        "strategy_resolution": strategy_resolution,
        "skipped_low_confidence": skipped,
        "fallback_executed": fallback_executed,
        "failed_live": failed_live,
        "wins": wins,
        "losses": len(results) - wins,
        "total_profit": round(total_profit, 2),
        "win_rate": round(win_rate,2),
        "avg_ai_confidence": avg_ai_conf,
        "balance_before": round(results[0]["balance_before"] if results else balance, 2),
        "balance_after": round(balance, 2),
        "results": results[:10],
        "win_over_loss_guard": gate_win_over_loss,
    }
    if mode == 'real':
        response["auto_size_to_live_balance"] = bool(auto_size_to_live_balance)
        response["auto_size_applied"] = bool(auto_size_applied)
        response["auto_size_amount_before"] = round(float(amount_before_auto_size), 2)
        response["auto_size_amount_after"] = round(float(amount), 2)
        if live_balance is not None:
            response["deriv_live_balance"] = round(float(live_balance), 2)
        response["requested_trades"] = int(count)
        response["executed_trade_capacity"] = int(execute_count)
    if shadow_count > 0:
        response["shadow_fallback_executed"] = True
        response["shadow_fallback_count"] = int(shadow_count)
        response["shadow_total_profit"] = round(float(shadow_profit_total), 2)
        if shadow_failure_reasons:
            response["shadow_last_reason"] = shadow_failure_reasons[-1]
    if mode == 'real' and failed_live > 0 and shadow_fallback_enabled:
        response["shadow_fallback_available"] = True
        response["shadow_fallback_note"] = "Live order rejected by broker due to low real balance. Use single trade for transparent shadow-paper fallback execution."
    if sim_budget_enabled:
        response["sim_profit_budget_mode"] = True
        response["sim_overdraft_enabled"] = bool(SHIELD_ALLOW_SIM_OVERDRAFT)
        response["sim_risk_per_trade"] = round(sim_risk_unit, 2)
        response["sim_risk_charged"] = round(sim_losses_charged * sim_risk_unit, 2)
        response["sim_losses_charged"] = int(sim_losses_charged)
        response["sim_pending_not_charged"] = int(sim_pending_not_charged)
        if sim_transferable_before is not None:
            response["sim_transferable_before"] = round(sim_transferable_before, 2)
        if sim_transferable_after is not None:
            response["sim_transferable_after"] = round(sim_transferable_after, 2)
        if sim_balance_after_local is not None:
            response["sim_overdraft_after"] = round(_sim_overdraft_amount(sim_balance_after_local), 2)
    if mode == 'simulation':
        response["simulation_auto_reset"] = bool(sim_auto_reset_applied)
        if sim_auto_reset_applied:
            response["balance_after"] = round(balance, 2)
            response["simulation_default_balance"] = round(float(SIMULATION_START_BALANCE), 2)
    return response

# ============================================================================
# SERVE FRONTEND
# ============================================================================
app.mount("/static", StaticFiles(directory="static"), name="static")

NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}

@app.get("/")
async def root():
    return FileResponse("static/auth.html", headers=NO_CACHE_HEADERS)

@app.get("/auth")
async def auth_page():
    return FileResponse("static/auth.html", headers=NO_CACHE_HEADERS)

@app.get("/app")
async def app_page():
    return FileResponse("static/index.html", headers=NO_CACHE_HEADERS)

@app.get("/admin")
async def admin():
    """Admin control panel (requires admin login)"""
    return FileResponse("static/admin.html", headers=NO_CACHE_HEADERS)

@app.post("/api/tokens/import-deriv-direct")
async def import_deriv_direct(user = Depends(get_current_user), token: str = None):
    """Direct Deriv token import endpoint for real Deriv account linking."""
    if isinstance(token, str):
        token = token.strip()
        if token.lower().startswith('bearer '):
            token = token[7:].strip()
        token = ''.join(token.split())
    if not token or len(token) < 10:
        raise HTTPException(400, 'Invalid token - too short')

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        enc = encrypt_token(token)
        token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()

        c.execute("SELECT id, user_id FROM api_tokens WHERE token=? LIMIT 1", (token_hash,))
        existing_same_hash = c.fetchone()
        if existing_same_hash:
            existing_id, existing_user_id = existing_same_hash
            if int(existing_user_id) != int(user['id']):
                raise HTTPException(409, 'This Deriv token is already connected to another account in this platform.')
            c.execute("UPDATE api_tokens SET name=?, type=?, enc_token=? WHERE id=?", ('Deriv Account', 'deriv', enc, existing_id))
            conn.commit()
            print(f"✅ [IMPORT] Reused existing Deriv token for user {user['id']}")
            return {"status": "connected", "name": "Deriv Account", "type": "deriv", "mode": "real", "message": "Deriv token already connected."}

        c.execute("""
            SELECT id FROM api_tokens
            WHERE user_id=?
              AND (
                type='deriv'
                OR (type='generic' AND LOWER(COALESCE(name,'')) LIKE '%deriv%')
              )
            ORDER BY created_at DESC
        """, (user['id'],))
        existing_deriv_ids = [row[0] for row in c.fetchall()]

        if existing_deriv_ids:
            keep_id = existing_deriv_ids[0]
            c.execute("UPDATE api_tokens SET token=?, name=?, type=?, enc_token=? WHERE id=?", (token_hash, 'Deriv Account', 'deriv', enc, keep_id))
            for extra_id in existing_deriv_ids[1:]:
                c.execute("DELETE FROM api_tokens WHERE id=?", (extra_id,))
        else:
            c.execute("INSERT INTO api_tokens (user_id, token, name, type, enc_token) VALUES (?, ?, ?, ?, ?)",
                      (user['id'], token_hash, 'Deriv Account', 'deriv', enc))

        conn.commit()
        print(f"✅ [IMPORT] Saved Deriv token for user {user['id']}")
        return {"status": "connected", "name": "Deriv Account", "type": "deriv", "mode": "real"}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        raise HTTPException(400, f'Token already exists: {str(e)}')
    finally:
        conn.close()
@app.get("/health")
async def health():
    return {"status": "alive", "ai_engine": "SmartAI v2.0", "markets": len(ALL_MARKETS)}
