import os
import tempfile

# Use temporary file for tests instead of :memory:
temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
temp_db.close()
os.environ['FASTAI_DB'] = temp_db.name

from fastapi.testclient import TestClient
import main
from main import init_db

# Initialize DB for tests
init_db()

client = TestClient(main.app)


def test_signup_login_trade_flow():
    # signup
    r = client.post('/api/signup', json={'username': 'tester', 'password': 'pass'})
    assert r.status_code in (200, 201)
    # login
    r = client.post('/api/login', json={'username': 'tester', 'password': 'pass'})
    assert r.status_code == 200
    token = r.json().get('token')
    assert token
    headers = {'authorization': f'Bearer {token}'}
    # analysis
    r = client.get('/api/analysis/R_100')
    assert r.status_code == 200
    data = r.json()
    assert 'confidence' in data and 'digits' in data
    # trade
    r = client.post('/api/trade', json={'symbol': 'R_100', 'digit': 3, 'amount': 1.0}, headers=headers)
    assert r.status_code == 200
    assert r.json().get('ok') is True
    # history
    r = client.get('/api/history', headers=headers)
    assert r.status_code == 200
    assert isinstance(r.json().get('trades'), list)
    # balance
    r = client.get('/api/balance', headers=headers)
    assert r.status_code == 200
    assert 'balance' in r.json()


def test_admin_list_users():
    # admin seeded
    r = client.post('/api/login', json={'username': 'Anthony Jones', 'password': 'Timeline@337'})
    assert r.status_code == 200
    token = r.json().get('token')
    assert token
    headers = {'authorization': f'Bearer {token}'}
    r = client.get('/api/admin/users', headers=headers)
    assert r.status_code == 200
    users = r.json().get('users')
    assert any(u['username'] == 'Anthony Jones' for u in users)
