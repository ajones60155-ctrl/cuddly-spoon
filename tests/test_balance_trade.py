import requests

BASE = 'http://localhost:3000'
ADMIN = {"username": "Anthony Jones", "password": "Timeline@337"}


def get_token():
    resp = requests.post(f'{BASE}/token', data=ADMIN)
    assert resp.status_code == 200
    return resp.json()['access_token']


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
