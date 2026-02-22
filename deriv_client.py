"""Deriv client scaffold.
Provides a simple REST client interface and a mockable place to implement WebSocket later.
"""
import requests
from typing import Optional

class DerivClient:
    def __init__(self, base_url: Optional[str] = None, timeout: int = 6):
        # base_url can be overridden; if not set, client will try known endpoints
        self.base_url = base_url
        self.timeout = timeout

    def get_balance(self, token: str) -> Optional[float]:
        """Attempt to fetch balance from configured base_url or well-known endpoints.
        Returns float balance or None on failure.
        """
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        endpoints = []
        if self.base_url:
            endpoints.append(self.base_url)
        endpoints += [
            'https://api.deriv.com/api/v1/balance',
            'https://api.deriv.com/api/v1/account/balance',
            'https://api.binary.com/api/v1/balance',
        ]

        for url in endpoints:
            try:
                resp = requests.get(url, headers=headers, timeout=self.timeout)
                if resp.status_code != 200:
                    continue
                j = resp.json()
                if isinstance(j, dict):
                    if 'balance' in j:
                        return float(j['balance'])
                    if 'account_balance' in j:
                        return float(j['account_balance'])
                    for v in ['data', 'result', 'balance']:
                        val = j.get(v)
                        if isinstance(val, (int, float)):
                            return float(val)
                        if isinstance(val, dict) and 'balance' in val:
                            return float(val['balance'])
            except Exception:
                continue
        return None

    def place_trade(self, token: str, symbol: str, amount: float, contract_type: str = 'CALL', duration: int = 1, live: bool = False) -> Optional[dict]:
        """Place a trade. By default this is a simulated placeholder.
        If `live` is True the client will attempt a POST to plausible Deriv endpoints.
        Returns a dict with keys: win (bool), profit (float), amount (float), win_rate (float) or None on failure.
        """
        # Safety: do not perform live trades unless explicitly requested
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}

        if not live:
            # simulate: caller should prefer using SmartAIEngine for probabilities
            # Return None to indicate no live result available
            return None

        # Attempt live POST to plausible endpoints (best-effort)
        endpoints = []
        if self.base_url:
            endpoints.append(self.base_url.rstrip('/') + '/api/v1/trade')
        endpoints += [
            'https://api.deriv.com/api/v1/trade',
            'https://api.binary.com/api/v1/trade',
        ]

        payload = {
            'symbol': symbol,
            'amount': amount,
            'contract_type': contract_type,
            'duration': duration,
        }

        for url in endpoints:
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
                if resp.status_code not in (200, 201):
                    continue
                j = resp.json()
                # Try to parse common response shapes
                win = None
                profit = None
                if isinstance(j, dict):
                    if 'win' in j and isinstance(j['win'], bool):
                        win = j['win']
                    if 'profit' in j:
                        try:
                            profit = float(j['profit'])
                        except Exception:
                            profit = None
                    # nested results
                    if profit is None:
                        for k in ['result', 'data']:
                            sub = j.get(k)
                            if isinstance(sub, dict) and 'profit' in sub:
                                try:
                                    profit = float(sub['profit'])
                                except Exception:
                                    profit = None
                                    break

                if win is not None and profit is not None:
                    return {'win': win, 'profit': profit, 'amount': amount, 'win_rate': None}
            except Exception:
                continue

        return None
