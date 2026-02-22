import requests

BASE = 'http://localhost:3000'


def admin_token():
    r = requests.post(BASE + '/token', data={'username': 'Anthony Jones', 'password': 'Timeline@337'})
    r.raise_for_status()
    return r.json()['access_token']


def test_prune_audit():
    tok = admin_token()
    r = requests.post(BASE + '/admin/audit/prune?days=0', headers={'Authorization': 'Bearer ' + tok})
    assert r.status_code == 200
    data = r.json()
    assert 'deleted' in data
