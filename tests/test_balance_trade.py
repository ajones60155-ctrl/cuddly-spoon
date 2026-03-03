import requests
import time

BASE = 'http://localhost:3000'


def get_token():
    username = f"baltest_{int(time.time() * 1000)}"
    password = "Pass1234"

    signup = requests.post(f'{BASE}/api/signup', json={"username": username, "password": password})
    assert signup.status_code in (200, 201), signup.text

    resp = requests.post(f'{BASE}/api/login', json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()['token']


def test_single_trade_updates_balance():
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}

    b1 = requests.get(f'{BASE}/api/balance', headers=headers).json()
    assert 'balance' in b1

    res = requests.post(f'{BASE}/api/trade', json={"symbol": "R_100", "amount": 2.0, "contract_type": "CALL", "strategy": "balanced"}, headers=headers)
    assert res.status_code == 200
    j = res.json()
    assert 'balance_before' in j and 'balance_after' in j

    b2 = requests.get(f'{BASE}/api/balance', headers=headers).json()
    assert float(b2['balance']) == round(float(j['balance_after']), 2)


def test_custom_burst_updates_balance():
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}

    res = requests.post(f'{BASE}/api/custom-ai-burst', json={"count": 3, "symbol": "R_100", "amount": 1.0, "strategy": "balanced"}, headers=headers)
    assert res.status_code == 200
    j = res.json()
    assert 'balance_before' in j and 'balance_after' in j

    b = requests.get(f'{BASE}/api/balance', headers=headers).json()
    assert float(b['balance']) == round(float(j['balance_after']), 2)
