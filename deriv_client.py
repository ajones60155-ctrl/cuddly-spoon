"""Deriv client scaffold.
Provides a simple REST client interface and a mockable place to implement WebSocket later.
"""
import requests
from typing import Optional, List
import json
import time
from websocket import create_connection

class DerivClient:
    def __init__(self, base_url: Optional[str] = None, timeout: int = 3):
        # base_url can be overridden; if not set, client will try known endpoints
        self.base_url = base_url
        self.timeout = timeout

    def get_balance(self, token: str) -> Optional[float]:
        """Fetch balance using Deriv WebSocket API (required for security API tokens)."""
        ws_endpoints = [
            "wss://ws.derivws.com/websockets/v3?app_id=1089",
            "wss://ws.binaryws.com/websockets/v3?app_id=1089",
        ]

        for ws_url in ws_endpoints:
            try:
                ws = create_connection(ws_url, timeout=self.timeout)
                ws.send(json.dumps({"authorize": token}))
                auth_raw = ws.recv()
                auth_data = json.loads(auth_raw)

                if isinstance(auth_data, dict) and auth_data.get("error"):
                    ws.close()
                    continue

                balance = self._extract_balance_aggressively(auth_data)
                if balance is not None:
                    ws.close()
                    return balance

                ws.send(json.dumps({"balance": 1}))
                bal_raw = ws.recv()
                bal_data = json.loads(bal_raw)
                balance = self._extract_balance_aggressively(bal_data)
                ws.close()

                if balance is not None:
                    return balance
            except Exception:
                continue

        # Minimal HTTP fallback (legacy/non-standard setups)
        urls_to_try = []
        if self.base_url:
            urls_to_try.append(self.base_url)
        urls_to_try.extend([
            "https://api.binary.com/api/v3/account",
            "https://api.binary.com/api/authorize",
        ])
        for url in urls_to_try:
            try:
                headers = {
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }
                resp = requests.get(url, headers=headers, timeout=self.timeout)
                if resp.status_code != 200:
                    continue
                j = resp.json()
                balance = self._extract_balance_aggressively(j)
                if balance is not None:
                    return balance
            except Exception:
                continue
        return None

    def get_recent_ticks(self, symbol: str = "R_10", count: int = 30) -> List[int]:
        """Get recent last-digit ticks from Deriv public ticks history endpoint.
        Returns an array of digits (0-9), newest first when available.
        """
        safe_count = max(5, min(200, int(count or 30)))
        ws_endpoints = [
            "wss://ws.derivws.com/websockets/v3?app_id=1089",
            "wss://ws.binaryws.com/websockets/v3?app_id=1089",
        ]

        for ws_url in ws_endpoints:
            ws = None
            try:
                ws = create_connection(ws_url, timeout=self.timeout)
                ws.settimeout(min(1.0, float(self.timeout)))
                ws.send(json.dumps({
                    "ticks_history": symbol,
                    "adjust_start_time": 1,
                    "count": safe_count,
                    "end": "latest",
                    "start": 1,
                    "style": "ticks",
                }))
                payload = json.loads(ws.recv())
                if isinstance(payload, dict) and payload.get("error"):
                    continue

                history = payload.get("history") if isinstance(payload, dict) else None
                prices = []
                if isinstance(history, dict):
                    prices = history.get("prices") or []
                if not prices:
                    continue

                digits = []
                for price in prices[-safe_count:]:
                    p = str(price)
                    if "." in p:
                        d = p.split(".")[-1][-1]
                    else:
                        d = p[-1]
                    if d.isdigit():
                        digits.append(int(d))

                if digits:
                    return digits[-safe_count:]
            except Exception:
                continue
            finally:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass

        return []

    def get_recent_prices(self, symbol: str = "R_10", count: int = 50) -> List[float]:
        """Get recent tick prices from Deriv public ticks history endpoint."""
        safe_count = max(5, min(500, int(count or 50)))
        ws_endpoints = [
            "wss://ws.derivws.com/websockets/v3?app_id=1089",
            "wss://ws.binaryws.com/websockets/v3?app_id=1089",
        ]

        for ws_url in ws_endpoints:
            ws = None
            try:
                ws = create_connection(ws_url, timeout=self.timeout)
                ws.settimeout(min(1.0, float(self.timeout)))
                ws.send(json.dumps({
                    "ticks_history": symbol,
                    "adjust_start_time": 1,
                    "count": safe_count,
                    "end": "latest",
                    "start": 1,
                    "style": "ticks",
                }))
                payload = json.loads(ws.recv())
                if isinstance(payload, dict) and payload.get("error"):
                    continue

                history = payload.get("history") if isinstance(payload, dict) else None
                prices = []
                if isinstance(history, dict):
                    raw_prices = history.get("prices") or []
                    for price in raw_prices[-safe_count:]:
                        try:
                            prices.append(float(price))
                        except Exception:
                            continue
                if prices:
                    return prices
            except Exception:
                continue
            finally:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass

        return []
    
    def _extract_balance_aggressively(self, obj, depth=0, max_depth=6) -> Optional[float]:
        """Recursively search entire response structure for any balance value"""
        if depth > max_depth:
            return None
            
        if isinstance(obj, dict):
            # Look for common balance keys at this level
            for key in ['balance', 'account_balance', 'currency_balance', 'amount', 'available_balance', 
                       'total_balance', 'usd_balance', 'balance_usd', 'cashier_balance', 'portfolio_balance',
                       'wallet_balance', 'real_balance', 'login_balance']:
                if key in obj and obj[key] not in [None, '', 'null']:
                    try:
                        val = float(obj[key])
                        if val >= 0:  # Accept 0 or positive
                            return val
                    except (TypeError, ValueError):
                        pass
            
            # Recurse into all dict values
            for k, v in obj.items():
                if isinstance(v, (dict, list)):
                    result = self._extract_balance_aggressively(v, depth+1, max_depth)
                    if result is not None:
                        return result
                        
        elif isinstance(obj, list) and len(obj) > 0:
            # Try first element
            result = self._extract_balance_aggressively(obj[0], depth+1, max_depth)
            if result is not None:
                return result
        
        return None

    def place_trade(self, token: str, symbol: str, amount: float, contract_type: str = 'CALL', duration: int = 1, live: bool = False, barrier: Optional[int] = None) -> Optional[dict]:
        """Place a live Deriv trade over WebSocket and return real balance delta.
        Returns keys: win, profit, amount, win_rate, live_executed, contract_id, balance_before, balance_after.
        """
        if not live:
            return None

        ws_endpoints = [
            "wss://ws.derivws.com/websockets/v3?app_id=1089",
            "wss://ws.binaryws.com/websockets/v3?app_id=1089",
        ]

        side = (contract_type or 'CALL').upper()
        if side not in ('CALL', 'PUT', 'DIGITDIFF', 'DIGITMATCH', 'DIGITOVER', 'DIGITUNDER', 'DIGITODD', 'DIGITEVEN', 'RISE', 'FALL'):
            side = 'CALL'
        if side == 'RISE':
            side = 'CALL'
        if side == 'FALL':
            side = 'PUT'

        symbol_candidates = [symbol]
        if isinstance(symbol, str) and symbol.endswith('_1S'):
            symbol_candidates.append(symbol[:-3])

        failure_reasons = []

        for ws_url in ws_endpoints:
            ws = None
            try:
                ws = create_connection(ws_url, timeout=self.timeout)
                ws.settimeout(0.8)
                ws.send(json.dumps({"authorize": token}))
                auth_data = json.loads(ws.recv())
                if isinstance(auth_data, dict) and auth_data.get("error"):
                    err = auth_data.get("error") or {}
                    failure_reasons.append(f"authorize:{err.get('code') or 'unknown'}:{err.get('message') or 'failed'}")
                    continue

                balance_before = self._extract_balance_aggressively(auth_data)

                proposal_data = None
                used_symbol = None
                for candidate in symbol_candidates:
                    proposal_req = {
                        "proposal": 1,
                        "amount": float(amount),
                        "basis": "stake",
                        "contract_type": side,
                        "currency": "USD",
                        "duration": int(duration) if duration and int(duration) > 0 else 1,
                        "duration_unit": "t",
                        "symbol": candidate,
                    }
                    if side in ('DIGITDIFF', 'DIGITMATCH', 'DIGITOVER', 'DIGITUNDER') and barrier is not None:
                        proposal_req["barrier"] = str(int(barrier))

                    ws.send(json.dumps(proposal_req))
                    proposal_try = json.loads(ws.recv())
                    if isinstance(proposal_try, dict) and proposal_try.get("error"):
                        err = proposal_try.get("error") or {}
                        failure_reasons.append(f"proposal:{candidate}:{err.get('code') or 'unknown'}:{err.get('message') or 'failed'}")
                        continue
                    proposal_data = proposal_try
                    used_symbol = candidate
                    break

                if proposal_data is None:
                    failure_reasons.append("proposal:none:No valid proposal returned")
                    continue

                proposal = proposal_data.get("proposal", {}) if isinstance(proposal_data, dict) else {}
                proposal_id = proposal.get("id")
                ask_price = proposal.get("ask_price")
                if not proposal_id or ask_price is None:
                    failure_reasons.append("proposal:invalid:missing id or ask_price")
                    continue

                ws.send(json.dumps({"buy": proposal_id, "price": float(ask_price)}))
                buy_data = json.loads(ws.recv())
                if isinstance(buy_data, dict) and buy_data.get("error"):
                    err = buy_data.get("error") or {}
                    failure_reasons.append(f"buy:{err.get('code') or 'unknown'}:{err.get('message') or 'failed'}")
                    continue

                contract_id = None
                if isinstance(buy_data, dict):
                    if isinstance(buy_data.get("buy"), dict):
                        contract_id = buy_data["buy"].get("contract_id")
                    if not contract_id and isinstance(buy_data.get("echo_req"), dict):
                        contract_id = buy_data["echo_req"].get("buy")

                settled = False
                settled_profit = None
                if contract_id:
                    ws.send(json.dumps({"proposal_open_contract": 1, "contract_id": contract_id, "subscribe": 1}))
                    # Ultra-fast path: brief probe only, then return pending state.
                    wait_seconds = max(0.25, min(0.8, float(duration or 1) * 0.4))
                    end_time = time.time() + wait_seconds

                    while time.time() < end_time:
                        try:
                            msg = json.loads(ws.recv())
                        except Exception:
                            continue

                        if isinstance(msg, dict) and msg.get("error"):
                            break

                        poc = msg.get("proposal_open_contract") if isinstance(msg, dict) else None
                        if not isinstance(poc, dict):
                            continue

                        is_sold = poc.get("is_sold") in (1, True, "1")
                        if not is_sold:
                            continue

                        settled = True
                        raw_profit = poc.get("profit")
                        if raw_profit is not None:
                            try:
                                settled_profit = float(raw_profit)
                            except Exception:
                                settled_profit = None

                        if settled_profit is None:
                            try:
                                buy_price = float(poc.get("buy_price", amount))
                                sell_price = float(poc.get("sell_price", 0.0))
                                settled_profit = round(sell_price - buy_price, 2)
                            except Exception:
                                settled_profit = None
                        break

                if balance_before is None:
                    balance_before = 0.0

                if settled_profit is not None:
                    profit = float(settled_profit)
                    balance_after = float(balance_before) + profit
                else:
                    profit = 0.0
                    balance_after = float(balance_before)

                return {
                    'win': bool(profit > 0),
                    'profit': profit,
                    'amount': float(amount),
                    'symbol_used': used_symbol or symbol,
                    'win_rate': None,
                    'live_executed': True,
                    'pending_settlement': not settled,
                    'contract_id': contract_id,
                    'balance_before': balance_before,
                    'balance_after': balance_after,
                }
            except Exception as exc:
                failure_reasons.append(f"exception:{type(exc).__name__}:{str(exc)}")
                continue
            finally:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass

        error_message = " | ".join(failure_reasons[-3:]) if failure_reasons else "Unknown live execution failure"
        return {
            'live_executed': False,
            'error': error_message,
        }

    def get_contract_settlement(self, token: str, contract_id: str) -> Optional[dict]:
        """Check settlement status for an existing contract.
        Returns: {settled: bool, profit: Optional[float], is_sold: bool}
        """
        if not contract_id:
            return None

        ws_endpoints = [
            "wss://ws.derivws.com/websockets/v3?app_id=1089",
            "wss://ws.binaryws.com/websockets/v3?app_id=1089",
        ]

        for ws_url in ws_endpoints:
            ws = None
            try:
                ws = create_connection(ws_url, timeout=self.timeout)
                ws.settimeout(max(1.0, float(self.timeout)))
                ws.send(json.dumps({"authorize": token}))
                auth_data = json.loads(ws.recv())
                if isinstance(auth_data, dict) and auth_data.get("error"):
                    continue

                ws.send(json.dumps({"proposal_open_contract": 1, "contract_id": str(contract_id)}))
                msg = json.loads(ws.recv())
                if isinstance(msg, dict) and msg.get("error"):
                    continue

                poc = msg.get("proposal_open_contract") if isinstance(msg, dict) else None
                if not isinstance(poc, dict):
                    continue

                is_sold = poc.get("is_sold") in (1, True, "1")
                raw_profit = poc.get("profit")
                profit = None
                if raw_profit is not None:
                    try:
                        profit = float(raw_profit)
                    except Exception:
                        profit = None

                if is_sold and profit is None:
                    try:
                        buy_price = float(poc.get("buy_price", 0.0))
                        sell_price = float(poc.get("sell_price", 0.0))
                        profit = round(sell_price - buy_price, 2)
                    except Exception:
                        profit = None

                return {
                    "settled": bool(is_sold),
                    "is_sold": bool(is_sold),
                    "profit": profit,
                }
            except Exception:
                continue
            finally:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass

        return None
