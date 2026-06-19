#!/usr/bin/env python3
"""
Debug 400 errors from Keycloak authentication.
This script shows the exact error message and common fixes.
"""

import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()

# Get config
SERVER_URL = os.getenv("KEYCLOAK_SERVER_URL", "").rstrip("/")
REALM = os.getenv("KEYCLOAK_REALM", "creim")
CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("KEYCLOAK_CLIENT_SECRET", "")

print("=" * 70)
print("KEYCLOAK 400 ERROR DEBUGGER")
print("=" * 70)

print(f"\n📋 Configuration:")
print(f"   Server: {SERVER_URL}")
print(f"   Realm: {REALM}")
print(f"   Client ID: {CLIENT_ID}")
print(f"   Client Secret: {'***' if CLIENT_SECRET else '(not set)'}")

# Construct token URL
token_url = f"{SERVER_URL}/realms/{REALM}/protocol/openid-connect/token"
print(f"\n🔗 Token URL: {token_url}")

# Test 1: Client Credentials
print("\n" + "=" * 70)
print("TEST 1: CLIENT CREDENTIALS GRANT")
print("=" * 70)

data1 = {
    "grant_type": "client_credentials",
    "client_id": CLIENT_ID,
}

if CLIENT_SECRET:
    data1["client_secret"] = CLIENT_SECRET

print(f"\n📤 Request data:")
for key, value in data1.items():
    if key == "client_secret":
        print(f"   {key}: ***")
    else:
        print(f"   {key}: {value}")

try:
    response1 = requests.post(token_url, data=data1, timeout=10)

    print(f"\n📥 Response: HTTP {response1.status_code}")

    if response1.status_code == 200:
        print("✅ SUCCESS!")
        token_data = response1.json()
        print(f"   Access token: {token_data['access_token'][:30]}...")
        print(f"   Expires in: {token_data['expires_in']}s")
    else:
        print(f"❌ FAILED")
        try:
            error_data = response1.json()
            print(f"\n🔴 Error Details:")
            print(f"   Error: {error_data.get('error', 'unknown')}")
            print(f"   Description: {error_data.get('error_description', 'No description')}")

            # Analyze the error
            error_type = error_data.get('error', '')

            if error_type == 'unauthorized_client':
                print(f"\n💡 FIX: The client is not authorized for this grant type")
                print(f"   In Keycloak Admin Console:")
                print(f"   1. Go to: Clients → {CLIENT_ID}")
                print(f"   2. Settings tab → Enable 'Service Accounts Enabled'")
                print(f"   3. Set Access Type to 'confidential'")
                print(f"   4. Save")

            elif error_type == 'invalid_client':
                print(f"\n💡 FIX: Client authentication failed")
                print(f"   Possible causes:")
                print(f"   1. Client ID is incorrect")
                print(f"   2. Client secret is incorrect (check Credentials tab)")
                print(f"   3. Client doesn't exist in realm '{REALM}'")

            elif error_type == 'invalid_request':
                print(f"\n💡 FIX: Request is malformed or missing required parameters")

        except:
            print(f"   Raw response: {response1.text}")

except Exception as e:
    print(f"❌ Request failed: {e}")

# Test 2: Password Grant (if credentials provided)
print("\n" + "=" * 70)
print("TEST 2: PASSWORD GRANT (RESOURCE OWNER PASSWORD CREDENTIALS)")
print("=" * 70)

username = input("\nEnter username (or press Enter to skip): ").strip()
password = input("Enter password (or press Enter to skip): ").strip()

if username and password:
    data2 = {
        "grant_type": "password",
        "client_id": CLIENT_ID,
        "username": username,
        "password": password,
    }

    if CLIENT_SECRET:
        data2["client_secret"] = CLIENT_SECRET

    print(f"\n📤 Request data:")
    for key, value in data2.items():
        if key in ["client_secret", "password"]:
            print(f"   {key}: ***")
        else:
            print(f"   {key}: {value}")

    try:
        response2 = requests.post(token_url, data=data2, timeout=10)

        print(f"\n📥 Response: HTTP {response2.status_code}")

        if response2.status_code == 200:
            print("✅ SUCCESS!")
            token_data = response2.json()
            print(f"   Access token: {token_data['access_token'][:30]}...")
            print(f"   Expires in: {token_data['expires_in']}s")
            print(f"   Refresh token: {'Yes' if token_data.get('refresh_token') else 'No'}")
        else:
            print(f"❌ FAILED")
            try:
                error_data = response2.json()
                print(f"\n🔴 Error Details:")
                print(f"   Error: {error_data.get('error', 'unknown')}")
                print(f"   Description: {error_data.get('error_description', 'No description')}")

                # Analyze the error
                error_type = error_data.get('error', '')

                if error_type == 'unauthorized_client':
                    print(f"\n💡 FIX: Client not configured for password grant")
                    print(f"   In Keycloak Admin Console:")
                    print(f"   1. Go to: Clients → {CLIENT_ID}")
                    print(f"   2. Settings tab → Enable 'Direct Access Grants Enabled'")
                    print(f"   3. Save")

                elif error_type == 'invalid_grant':
                    print(f"\n💡 FIX: Invalid user credentials")
                    print(f"   Possible causes:")
                    print(f"   1. Wrong username or password")
                    print(f"   2. User doesn't exist in realm '{REALM}'")
                    print(f"   3. User account is disabled")
                    print(f"   4. User credentials have expired")

                elif error_type == 'invalid_client':
                    print(f"\n💡 FIX: Client authentication failed")
                    print(f"   Check client ID and secret")

            except:
                print(f"   Raw response: {response2.text}")

    except Exception as e:
        print(f"❌ Request failed: {e}")
else:
    print("⏭️  Skipped (no credentials provided)")

# Test 3: Check OpenID configuration
print("\n" + "=" * 70)
print("TEST 3: VERIFY REALM AND ENDPOINTS")
print("=" * 70)

config_url = f"{SERVER_URL}/realms/{REALM}/.well-known/openid-configuration"
print(f"\n🔗 Fetching: {config_url}")

try:
    response3 = requests.get(config_url, timeout=10)

    if response3.status_code == 200:
        config = response3.json()
        print(f"\n✅ Realm '{REALM}' exists and is accessible")
        print(f"\n📋 Available Endpoints:")
        print(f"   Token: {config.get('token_endpoint')}")
        print(f"   Userinfo: {config.get('userinfo_endpoint')}")
        print(f"   Authorization: {config.get('authorization_endpoint')}")

        print(f"\n🔑 Supported Grant Types:")
        for grant in config.get('grant_types_supported', []):
            print(f"   - {grant}")

    elif response3.status_code == 404:
        print(f"\n❌ Realm '{REALM}' not found")
        print(f"\n💡 FIX:")
        print(f"   1. Check realm name spelling (case-sensitive)")
        print(f"   2. Verify realm exists in Keycloak admin console")
        print(f"   3. Try visiting: {SERVER_URL}/admin")

    else:
        print(f"❌ Unexpected response: HTTP {response3.status_code}")

except Exception as e:
    print(f"❌ Request failed: {e}")

# Summary
print("\n" + "=" * 70)
print("SUMMARY & NEXT STEPS")
print("=" * 70)

print(f"""
🔧 COMMON FIXES FOR 400 ERRORS:

1. Enable Required Grant Types:
   - Keycloak Admin → Clients → {CLIENT_ID} → Settings
   - For password grant: Enable "Direct Access Grants Enabled"
   - For client credentials: Enable "Service Accounts Enabled"
   - Click Save

2. Check Access Type:
   - For confidential clients: Set to "confidential"
   - For public clients (SPAs): Set to "public"
   - Get client secret from Credentials tab (confidential only)

3. Verify Client Configuration:
   - Client exists in realm '{REALM}'
   - Client is Enabled (toggle at top of settings)
   - Valid redirect URIs are configured (if using auth code flow)

4. Check User Account (for password grant):
   - User exists in realm '{REALM}'
   - User is enabled
   - Email is verified (if required)
   - Credentials are not temporary

5. Double-Check .env File:
   - KEYCLOAK_SERVER_URL includes /auth
   - KEYCLOAK_REALM is exactly 'creim' (case-sensitive)
   - KEYCLOAK_CLIENT_ID matches exactly
   - KEYCLOAK_CLIENT_SECRET is correct (no extra spaces)

📚 More Info:
   - Keycloak Admin: {SERVER_URL}/admin
   - OpenID Config: {config_url}
""")
