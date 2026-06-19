#!/usr/bin/env python3
"""
Diagnose Keycloak user account issues.
Tests authentication and provides detailed error information.
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

# ANSI colors
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_header(text):
    print(f"\n{BLUE}{'=' * 70}{RESET}")
    print(f"{BLUE}{text.center(70)}{RESET}")
    print(f"{BLUE}{'=' * 70}{RESET}\n")


def test_user_authentication():
    """Test user authentication and diagnose issues."""
    print_header("Keycloak User Account Diagnostics")

    # Get configuration
    server_url = os.getenv("KEYCLOAK_SERVER_URL")
    realm = os.getenv("KEYCLOAK_REALM", "creim")
    client_id = os.getenv("KEYCLOAK_CLIENT_ID")
    client_secret = os.getenv("KEYCLOAK_CLIENT_SECRET")

    print(f"Server: {server_url}")
    print(f"Realm: {realm}")
    print(f"Client ID: {client_id}")
    print()

    # Get user credentials
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    if not username or not password:
        print(f"{RED}❌ Username and password are required{RESET}")
        sys.exit(1)

    print_header("Testing Authentication")

    token_url = f"{server_url}/realms/{realm}/protocol/openid-connect/token"
    print(f"Token URL: {token_url}\n")

    data = {
        "grant_type": "password",
        "client_id": client_id,
        "client_secret": client_secret,
        "username": username,
        "password": password,
    }

    try:
        response = requests.post(token_url, data=data, timeout=10)

        print(f"HTTP Status: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}\n")

        if response.status_code == 200:
            print(f"{GREEN}✅ SUCCESS! Authentication worked!{RESET}\n")
            token_data = response.json()
            print(f"Access Token: {token_data['access_token'][:50]}...")
            print(f"Expires In: {token_data['expires_in']}s")
            print(f"Token Type: {token_data['token_type']}")

            # Try to get user info
            print_header("Getting User Information")
            userinfo_url = f"{server_url}/realms/{realm}/protocol/openid-connect/userinfo"
            userinfo_response = requests.get(
                userinfo_url,
                headers={"Authorization": f"Bearer {token_data['access_token']}"},
                timeout=10,
            )

            if userinfo_response.status_code == 200:
                user_info = userinfo_response.json()
                print(f"{GREEN}✅ User Info Retrieved:{RESET}")
                for key, value in user_info.items():
                    print(f"  {key}: {value}")
            else:
                print(f"{YELLOW}⚠️  Could not retrieve user info: {userinfo_response.status_code}{RESET}")

        else:
            print(f"{RED}❌ FAILED - HTTP {response.status_code}{RESET}\n")

            try:
                error_data = response.json()
                error_type = error_data.get("error", "unknown")
                error_desc = error_data.get("error_description", "No description")

                print(f"{RED}Error Type: {error_type}{RESET}")
                print(f"{RED}Description: {error_desc}{RESET}\n")

                # Provide specific guidance
                print_header("Diagnosis and Solution")

                if error_type == "invalid_grant":
                    if "not fully set up" in error_desc.lower():
                        print(f"{YELLOW}⚠️  PROBLEM: Account is not fully configured{RESET}\n")
                        print("This means your Keycloak user account exists but needs setup.\n")
                        print(f"{GREEN}SOLUTION:{RESET}")
                        print("1. Login to Keycloak Admin Console:")
                        print(f"   {server_url.replace('/auth', '/auth/admin')}")
                        print()
                        print("2. Navigate to: Realm 'creim' → Users → [Your Username]")
                        print()
                        print("3. FIX CREDENTIALS (most common issue):")
                        print("   - Go to 'Credentials' tab")
                        print("   - Click 'Reset Password'")
                        print("   - Enter new password")
                        print(f"   - {YELLOW}IMPORTANT: Toggle 'Temporary' to OFF{RESET}")
                        print("   - Click 'Reset Password'")
                        print()
                        print("4. FIX EMAIL VERIFICATION:")
                        print("   - Go to 'Details' tab")
                        print("   - Find 'Email Verified' field")
                        print("   - Toggle to ON")
                        print("   - Click 'Save'")
                        print()
                        print("5. CLEAR REQUIRED ACTIONS:")
                        print("   - Go to 'Required User Actions' section")
                        print("   - Remove all actions (Verify Email, Update Password, etc.)")
                        print("   - Click 'Save'")
                        print()
                        print("6. ENSURE USER IS ENABLED:")
                        print("   - In 'Details' tab")
                        print("   - Verify 'Enabled' is ON")
                        print("   - Click 'Save'")
                        print()
                        print(f"{BLUE}After making these changes, try logging in again.{RESET}")

                    elif "invalid credentials" in error_desc.lower():
                        print(f"{YELLOW}⚠️  PROBLEM: Wrong username or password{RESET}\n")
                        print(f"{GREEN}SOLUTION:{RESET}")
                        print("- Double-check your username and password")
                        print("- Username is case-sensitive")
                        print("- Ensure no extra spaces")
                        print("- Try resetting password in Keycloak admin console")

                    else:
                        print(f"{YELLOW}⚠️  PROBLEM: Invalid grant - {error_desc}{RESET}\n")
                        print(f"{GREEN}POSSIBLE CAUSES:{RESET}")
                        print("- User account is disabled")
                        print("- User doesn't exist in realm 'creim'")
                        print("- Password expired or needs reset")
                        print("- Account locked due to failed login attempts")

                elif error_type == "unauthorized_client":
                    print(f"{YELLOW}⚠️  PROBLEM: Client not configured for password grant{RESET}\n")
                    print(f"{GREEN}SOLUTION:{RESET}")
                    print("Enable 'Direct Access Grants' in Keycloak:")
                    print(f"1. Admin Console → Clients → {client_id}")
                    print("2. Settings tab")
                    print("3. Enable 'Direct Access Grants Enabled'")
                    print("4. Save")

                elif error_type == "invalid_client":
                    print(f"{YELLOW}⚠️  PROBLEM: Client credentials invalid{RESET}\n")
                    print(f"{GREEN}SOLUTION:{RESET}")
                    print("Check your .env file:")
                    print(f"- KEYCLOAK_CLIENT_ID should be: {client_id}")
                    print("- KEYCLOAK_CLIENT_SECRET should match Keycloak")
                    print()
                    print("Verify in Keycloak Admin:")
                    print(f"1. Clients → {client_id}")
                    print("2. Credentials tab")
                    print("3. Copy the Secret")
                    print("4. Update .env file")

                else:
                    print(f"{YELLOW}⚠️  PROBLEM: {error_type}{RESET}\n")
                    print("Check Keycloak documentation for this error type")

            except ValueError:
                print(f"Raw Response: {response.text}")

    except requests.exceptions.ConnectionError:
        print(f"{RED}❌ Cannot connect to Keycloak server{RESET}")
        print(f"URL: {server_url}")
        print()
        print("Possible causes:")
        print("- Server is down")
        print("- Network connectivity issue")
        print("- Firewall blocking connection")
        print("- Incorrect server URL in .env")

    except Exception as e:
        print(f"{RED}❌ Unexpected error: {e}{RESET}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    try:
        test_user_authentication()
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Cancelled by user{RESET}")
        sys.exit(0)
