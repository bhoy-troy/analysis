#!/usr/bin/env python3
"""
Quick diagnostic script to test Keycloak connectivity and configuration.
Run this to identify authentication issues.
"""

import os
import sys
from typing import Dict

import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ANSI color codes for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_header(text: str):
    """Print formatted header."""
    print(f"\n{BLUE}{'=' * 70}{RESET}")
    print(f"{BLUE}{text.center(70)}{RESET}")
    print(f"{BLUE}{'=' * 70}{RESET}\n")


def print_success(text: str):
    """Print success message."""
    print(f"{GREEN}✅ {text}{RESET}")


def print_error(text: str):
    """Print error message."""
    print(f"{RED}❌ {text}{RESET}")


def print_warning(text: str):
    """Print warning message."""
    print(f"{YELLOW}⚠️  {text}{RESET}")


def print_info(text: str):
    """Print info message."""
    print(f"{BLUE}ℹ️  {text}{RESET}")


def check_environment_variables() -> Dict[str, str]:
    """Check if all required environment variables are set."""
    print_header("Step 1: Checking Environment Variables")

    required_vars = {
        "KEYCLOAK_SERVER_URL": os.getenv("KEYCLOAK_SERVER_URL"),
        "KEYCLOAK_REALM": os.getenv("KEYCLOAK_REALM", "creim"),
        "KEYCLOAK_CLIENT_ID": os.getenv("KEYCLOAK_CLIENT_ID"),
    }

    optional_vars = {
        "KEYCLOAK_CLIENT_SECRET": os.getenv("KEYCLOAK_CLIENT_SECRET"),
    }

    config = {}
    all_present = True

    for var_name, var_value in required_vars.items():
        if var_value:
            print_success(f"{var_name}: {var_value}")
            config[var_name] = var_value
        else:
            print_error(f"{var_name}: NOT SET")
            all_present = False

    for var_name, var_value in optional_vars.items():
        if var_value:
            print_success(f"{var_name}: {'*' * 20} (hidden)")
            config[var_name] = var_value
        else:
            print_warning(f"{var_name}: Not set (needed for confidential clients)")

    if not all_present:
        print_error("\nMissing required environment variables!")
        print_info("Make sure you have a .env file with:")
        print("  KEYCLOAK_SERVER_URL=https://your-cloudiam.com/auth")
        print("  KEYCLOAK_REALM=creim")
        print("  KEYCLOAK_CLIENT_ID=your-client-id")
        print("  KEYCLOAK_CLIENT_SECRET=your-secret (if confidential client)")
        sys.exit(1)

    return config


def test_server_connectivity(server_url: str) -> bool:
    """Test if Keycloak server is reachable."""
    print_header("Step 2: Testing Server Connectivity")

    try:
        # Remove /auth if present, we'll add it back
        base_url = server_url.rstrip("/")

        print_info(f"Attempting to connect to: {base_url}")

        response = requests.get(base_url, timeout=10)

        if response.status_code == 200:
            print_success(f"Server is reachable (HTTP {response.status_code})")
            return True
        else:
            print_warning(f"Server responded with HTTP {response.status_code}")
            return True  # Still reachable

    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to {base_url}")
        print_info("Check that:")
        print("  1. The URL is correct")
        print("  2. You have network connectivity")
        print("  3. The CloudIAM instance is running")
        print("  4. No firewall is blocking the connection")
        return False

    except requests.exceptions.Timeout:
        print_error("Connection timed out")
        print_info("The server is not responding. Check network/firewall.")
        return False

    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False


def test_realm_configuration(server_url: str, realm: str) -> bool:
    """Test if the realm exists and is properly configured."""
    print_header("Step 3: Testing Realm Configuration")

    try:
        # OpenID configuration endpoint
        config_url = f"{server_url.rstrip('/')}/realms/{realm}/.well-known/openid-configuration"

        print_info(f"Fetching OpenID configuration from:\n  {config_url}")

        response = requests.get(config_url, timeout=10)

        if response.status_code == 200:
            config = response.json()
            print_success(f"Realm '{realm}' exists and is configured")
            print_info(f"Issuer: {config.get('issuer')}")
            print_info(f"Token Endpoint: {config.get('token_endpoint')}")
            print_info(f"Userinfo Endpoint: {config.get('userinfo_endpoint')}")
            print_info(f"Supported Grant Types: {', '.join(config.get('grant_types_supported', []))}")
            return True

        elif response.status_code == 404:
            print_error(f"Realm '{realm}' not found")
            print_info("Check that:")
            print("  1. Realm name is spelled correctly (case-sensitive)")
            print("  2. Realm exists in Keycloak admin console")
            return False

        else:
            print_error(f"Unexpected response: HTTP {response.status_code}")
            print_info(f"Response: {response.text}")
            return False

    except Exception as e:
        print_error(f"Failed to fetch realm configuration: {e}")
        return False


def test_client_authentication(config: Dict[str, str]) -> bool:
    """Test client authentication."""
    print_header("Step 4: Testing Client Authentication")

    server_url = config["KEYCLOAK_SERVER_URL"]
    realm = config["KEYCLOAK_REALM"]
    client_id = config["KEYCLOAK_CLIENT_ID"]
    client_secret = config.get("KEYCLOAK_CLIENT_SECRET")

    token_url = f"{server_url.rstrip('/')}/realms/{realm}/protocol/openid-connect/token"

    print_info(f"Token endpoint: {token_url}")
    print_info(f"Client ID: {client_id}")

    # Try client credentials grant if secret is available
    if client_secret:
        print_info("Testing client credentials grant (service account)...")

        try:
            response = requests.post(
                token_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
                timeout=10,
            )

            if response.status_code == 200:
                print_success("Client credentials authentication successful!")
                token_data = response.json()
                print_info(f"Access token received (expires in {token_data.get('expires_in')}s)")
                return True

            elif response.status_code == 401:
                print_error("Authentication failed: Invalid client credentials")
                error_data = response.json()
                print_info(f"Error: {error_data.get('error_description', error_data.get('error'))}")
                print_info("\nPossible causes:")
                print("  1. Client ID is incorrect")
                print("  2. Client secret is incorrect")
                print("  3. Client doesn't have 'Service Accounts Enabled'")
                print("  4. Client access type is not 'confidential'")
                return False

            elif response.status_code == 400:
                error_data = response.json()
                print_error(f"Bad request: {error_data.get('error_description', error_data.get('error'))}")
                print_info("\nPossible causes:")
                print("  1. Client is not enabled")
                print("  2. Grant type not allowed for this client")
                print("  3. Client configuration issue")
                return False

            else:
                print_error(f"Unexpected response: HTTP {response.status_code}")
                print_info(f"Response: {response.text}")
                return False

        except Exception as e:
            print_error(f"Request failed: {e}")
            return False
    else:
        print_warning("No client secret provided - skipping client credentials test")
        print_info("For password grant, you'll need valid username/password")
        print_info("This test cannot verify those credentials")
        return None


def test_user_authentication(config: Dict[str, str]) -> bool:
    """Test user password authentication (interactive)."""
    print_header("Step 5: Testing User Password Authentication (Optional)")

    print_info("To test password authentication, you need a username and password")

    try:
        test_auth = input("\nDo you want to test with username/password? (y/N): ").strip().lower()

        if test_auth != 'y':
            print_info("Skipping user authentication test")
            return None

        username = input("Username: ").strip()
        password = input("Password: ").strip()

        if not username or not password:
            print_warning("Username or password empty - skipping test")
            return None

        server_url = config["KEYCLOAK_SERVER_URL"]
        realm = config["KEYCLOAK_REALM"]
        client_id = config["KEYCLOAK_CLIENT_ID"]
        client_secret = config.get("KEYCLOAK_CLIENT_SECRET")

        token_url = f"{server_url.rstrip('/')}/realms/{realm}/protocol/openid-connect/token"

        data = {
            "grant_type": "password",
            "client_id": client_id,
            "username": username,
            "password": password,
        }

        if client_secret:
            data["client_secret"] = client_secret

        print_info("Attempting authentication...")

        response = requests.post(token_url, data=data, timeout=10)

        if response.status_code == 200:
            print_success("Password authentication successful!")
            token_data = response.json()
            print_info(f"Access token received (expires in {token_data.get('expires_in')}s)")
            print_info(f"Refresh token: {'Yes' if token_data.get('refresh_token') else 'No'}")
            return True

        elif response.status_code == 401:
            print_error("Authentication failed: Invalid credentials")
            error_data = response.json()
            print_info(f"Error: {error_data.get('error_description', error_data.get('error'))}")
            print_info("\nPossible causes:")
            print("  1. Username is incorrect")
            print("  2. Password is incorrect")
            print("  3. User account is disabled")
            print("  4. User doesn't exist in the 'creim' realm")
            return False

        elif response.status_code == 400:
            error_data = response.json()
            print_error(f"Bad request: {error_data.get('error_description', error_data.get('error'))}")

            if "unauthorized_client" in response.text:
                print_info("\nThe client is not configured for password grant")
                print_info("In Keycloak admin console:")
                print("  1. Go to Clients → Your Client")
                print("  2. Enable 'Direct Access Grants'")
                print("  3. Save")
            return False

        else:
            print_error(f"Unexpected response: HTTP {response.status_code}")
            print_info(f"Response: {response.text}")
            return False

    except KeyboardInterrupt:
        print_info("\nTest cancelled")
        return None
    except Exception as e:
        print_error(f"Test failed: {e}")
        return False


def main():
    """Run all diagnostic tests."""
    print_header("Keycloak Authentication Diagnostics")
    print("This script will help identify configuration and connectivity issues\n")

    # Step 1: Check environment
    config = check_environment_variables()

    # Step 2: Test connectivity
    if not test_server_connectivity(config["KEYCLOAK_SERVER_URL"]):
        print_error("\n❌ Cannot proceed - server is not reachable")
        sys.exit(1)

    # Step 3: Test realm
    if not test_realm_configuration(config["KEYCLOAK_SERVER_URL"], config["KEYCLOAK_REALM"]):
        print_error("\n❌ Cannot proceed - realm configuration issue")
        sys.exit(1)

    # Step 4: Test client auth
    client_result = test_client_authentication(config)

    # Step 5: Test user auth (optional)
    user_result = test_user_authentication(config)

    # Summary
    print_header("Diagnostic Summary")

    if client_result is True:
        print_success("Client credentials authentication: WORKING")
    elif client_result is False:
        print_error("Client credentials authentication: FAILED")
    else:
        print_warning("Client credentials authentication: NOT TESTED")

    if user_result is True:
        print_success("Password authentication: WORKING")
    elif user_result is False:
        print_error("Password authentication: FAILED")
    else:
        print_warning("Password authentication: NOT TESTED")

    print("\n" + "=" * 70)

    if client_result is True or user_result is True:
        print_success("\n✅ At least one authentication method is working!")
        print_info("You can proceed with the Jupyter notebook")
    elif client_result is False or user_result is False:
        print_error("\n❌ Authentication is not working")
        print_info("\nNext steps:")
        print("  1. Review the error messages above")
        print("  2. Check Keycloak admin console for client configuration")
        print("  3. Verify user credentials are correct")
        print("  4. Check Keycloak server logs for more details")
    else:
        print_warning("\n⚠️  Could not fully test authentication")
        print_info("Try running with valid username/password to test")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_info("\n\nDiagnostics cancelled by user")
        sys.exit(0)
    except Exception as e:
        print_error(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
