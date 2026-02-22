#!/usr/bin/env python3
import requests
import json

base_url = "http://localhost:3000"

print("=" * 60)
print("ALFA AI TRADER - API TEST SUITE")
print("=" * 60)

# Test 1: Health Check
print("\n✅ Test 1: Health Check")
try:
    r = requests.get(f"{base_url}/health", timeout=5)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()}")
except Exception as e:
    print(f"❌ Error: {e}")

# Test 2: ALFA Code Login
print("\n✅ Test 2: ALFA Code Login")
try:
    r = requests.post(
        f"{base_url}/token/alfa",
        json={"code": "ALFA_2026_MASTER_ACCESS_CODE_VOLATILITY_BOOM_CRASH"},
        timeout=5
    )
    print(f"Status: {r.status_code}")
    data = r.json()
    print(f"Response: {data}")
    if "access_token" in data:
        token = data["access_token"]
        print(f"✅ Token obtained: {token[:30]}...")
    else:
        print(f"❌ No token received")
        token = None
except Exception as e:
    print(f"❌ Error: {e}")
    token = None

# Test 3: Get Current User
if token:
    print("\n✅ Test 3: Get Current User")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{base_url}/users/me", headers=headers, timeout=5)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"❌ Error: {e}")

    # Test 4: Get Config (all 16 markets)
    print("\n✅ Test 4: Get Config (16 Markets)")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{base_url}/api/config", headers=headers, timeout=5)
        print(f"Status: {r.status_code}")
        data = r.json()
        print(f"Markets count: {len(data['markets'])}")
        print(f"Markets: {', '.join(data['markets'][:5])}...")
    except Exception as e:
        print(f"❌ Error: {e}")

    # Test 5: Get Trade Stats
    print("\n✅ Test 5: Get Trade Statistics")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{base_url}/api/trades/stats", headers=headers, timeout=5)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"❌ Error: {e}")

    # Test 6: Place a Single Trade (SmartAI)
    print("\n✅ Test 6: Place Single SmartAI Trade")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.post(
            f"{base_url}/api/trade",
            json={
                "symbol": "R_100",
                "amount": 1.0,
                "contract_type": "CALL",
                "strategy": "balanced"
            },
            headers=headers,
            timeout=5
        )
        print(f"Status: {r.status_code}")
        data = r.json()
        print(f"Result: {data}")
        if "win_rate" in data:
            print(f"✅ Trade executed - Win Rate: {data['win_rate']}%")
    except Exception as e:
        print(f"❌ Error: {e}")

    # Test 7: Get Trading History
    print("\n✅ Test 7: Get Trading History")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{base_url}/api/trades/history?limit=10", headers=headers, timeout=5)
        print(f"Status: {r.status_code}")
        data = r.json()
        print(f"Total trades recorded: {data['total']}")
        if data['trades']:
            print(f"Latest trade: {data['trades'][0]}")
    except Exception as e:
        print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("TEST SUITE COMPLETE")
print("=" * 60)
