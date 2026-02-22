import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from deriv_client import DerivClient
import requests

class DummyResp:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data
    def json(self):
        return self._json


def test_get_balance_with_mock(monkeypatch):
    # mock requests.get to return a predictable payload
    def fake_get(url, headers=None, timeout=6):
        return DummyResp(200, {'balance': 1234.56})

    monkeypatch.setattr(requests, 'get', fake_get)
    c = DerivClient()
    b = c.get_balance('dummy-token')
    assert b == 1234.56


def test_get_balance_with_baseurl(monkeypatch):
    def fake_get(url, headers=None, timeout=6):
        if 'custom' in url:
            return DummyResp(200, {'account_balance': 42})
        return DummyResp(404, {})

    monkeypatch.setattr(requests, 'get', fake_get)
    c = DerivClient(base_url='https://custom-deriv.example.com/get')
    b = c.get_balance('dummy')
    assert b == 42
