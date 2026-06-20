import logging
import os
from typing import Dict, Optional

import requests
from keycloak import KeycloakOpenID

logger = logging.getLogger(__name__)


class KeycloakAuthenticator:
    """
    Keycloak authentication client for CloudIAM (creim realm).
    
    Supports multiple authentication flows:
    - Password grant (username + password)
    - Client credentials (service accounts)
    - Token refresh
    - Token introspection
    """

    def __init__(
            self,
            server_url: Optional[str] = None,
            realm: str = "creim",
            client_id: Optional[str] = None,
            client_secret: Optional[str] = None,
    ):
        """
        Initialize Keycloak authenticator.
        
        Args:
            server_url: Keycloak server URL (default: from env KEYCLOAK_SERVER_URL)
            realm: Keycloak realm name (default: creim)
            client_id: Client ID (default: from env KEYCLOAK_CLIENT_ID)
            client_secret: Client secret (default: from env KEYCLOAK_CLIENT_SECRET)
        """
        self.server_url = server_url or os.getenv("KEYCLOAK_SERVER_URL")
        self.realm = realm or os.getenv("KEYCLOAK_REALM", "creim")
        self.client_id = client_id or os.getenv("KEYCLOAK_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("KEYCLOAK_CLIENT_SECRET")

        if not self.server_url:
            raise ValueError("KEYCLOAK_SERVER_URL not configured")
        if not self.client_id:
            raise ValueError("KEYCLOAK_CLIENT_ID not configured")

        # Initialize Keycloak OpenID client
        self.keycloak_openid = KeycloakOpenID(
            server_url=self.server_url,
            client_id=self.client_id,
            realm_name=self.realm,
            client_secret_key=self.client_secret,
        )

        # Store current tokens
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_info: Optional[Dict] = None

    def authenticate_password(
            self, username: str, password: str
    ) -> Dict[str, str]:
        """
        Authenticate using username and password (Resource Owner Password Credentials).

        Args:
            username: User's username
            password: User's password

        Returns:
            Dict containing access_token, refresh_token, expires_in, etc.

        Raises:
            Exception: If authentication fails
        """
        logger.info(f"Authenticating using username: {username}")
        token_url = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/token"

        # Use data parameter for OAuth2 token request
        data = {
            "grant_type": "password",
            "client_id": self.client_id,
            "username": username,
            "password": password,
        }

        if self.client_secret:
            data["client_secret"] = self.client_secret

        try:
            response = requests.post(token_url, data=data, timeout=10)
            response.raise_for_status()
            token = response.json()

            # Store tokens
            self.access_token = token["access_token"]
            self.refresh_token = token.get("refresh_token")
            self.token_info = token

            return token
        except requests.exceptions.HTTPError as e:
            raise Exception(f"Authentication failed: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"Authentication failed: {str(e)}")

    def authenticate_client_credentials(self) -> Dict[str, str]:
        """
        Authenticate using client credentials (service account).

        Requires client_secret to be configured.

        Returns:
            Dict containing access_token, expires_in, etc.

        Raises:
            Exception: If authentication fails
        """
        logger.info(f"Authenticating using client credentials")

        if not self.client_secret:
            raise ValueError("Client secret required for client credentials flow")

        token_url = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/token"

        # Use data parameter for OAuth2 token request
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        try:
            response = requests.post(token_url, data=data, timeout=10)
            response.raise_for_status()
            token = response.json()

            # Store tokens
            self.access_token = token["access_token"]
            self.refresh_token = token.get("refresh_token")
            self.token_info = token

            return token
        except requests.exceptions.HTTPError as e:
            raise Exception(f"Client credentials authentication failed: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"Client credentials authentication failed: {str(e)}")

    def refresh_token_if_needed(self) -> Dict[str, str]:
        """
        Refresh the access token using the refresh token.
        
        Returns:
            Dict containing new access_token, refresh_token, etc.
            
        Raises:
            Exception: If refresh fails or no refresh token available
        """
        if not self.refresh_token:
            logger.error("No refresh token available")
            raise ValueError("No refresh token available")

        try:
            logger.info("Refreshing access token")
            token = self.keycloak_openid.refresh_token(self.refresh_token)

            # Update tokens
            self.access_token = token["access_token"]
            self.refresh_token = token.get("refresh_token")
            self.token_info = token

            return token
        except Exception as e:
            raise Exception(f"Token refresh failed: {str(e)}")

    def get_user_info(self) -> Dict:
        """
        Get user information from the access token.
        
        Returns:
            Dict containing user information (sub, email, name, etc.)
            
        Raises:
            Exception: If no valid access token or request fails
        """
        if not self.access_token:
            raise ValueError("No access token available")

        try:
            logger.info("Getting user info for access token")
            return self.keycloak_openid.userinfo(self.access_token)
        except Exception as e:
            raise Exception(f"Failed to get user info: {str(e)}")

    def introspect_token(self, token: Optional[str] = None) -> Dict:
        """
        Introspect a token to check if it's valid and get metadata.
        
        Args:
            token: Token to introspect (default: current access_token)
            
        Returns:
            Dict containing token introspection results (active, exp, iat, etc.)
        """
        token_to_check = token or self.access_token
        logger.info(f"Introspecting token")
        if not token_to_check:
            raise ValueError("No token available to introspect")

        try:
            return self.keycloak_openid.introspect(token_to_check)
        except Exception as e:
            raise Exception(f"Token introspection failed: {str(e)}")

    def logout(self) -> None:
        """
        Logout and revoke tokens.
        """
        logger.info(f"Logout and revoke tokens")
        if self.refresh_token:
            try:
                self.keycloak_openid.logout(self.refresh_token)
            except Exception as e:
                print(f"Warning: Logout failed: {str(e)}")

        # Clear stored tokens
        self.access_token = None
        self.refresh_token = None
        self.token_info = None

    def is_token_valid(self) -> bool:
        """
        Check if the current access token is valid.
        
        Returns:
            True if token is valid, False otherwise
        """
        logger.info("Checking if token is valid")
        if not self.access_token:
            logger.error("No access token available")
            return False

        try:
            introspection = self.introspect_token()
            return introspection.get("active", False)
        except:
            return False

    def get_authorization_header(self) -> Dict[str, str]:
        """
        Get HTTP Authorization header for API requests.
        
        Returns:
            Dict with Authorization header
            
        Example:
            headers = auth.get_authorization_header()
            response = requests.get(url, headers=headers)
        """
        logger.info("Getting authorization header")
        if not self.access_token:
            raise ValueError("No access token available")

        return {"Authorization": f"Bearer {self.access_token}"}


if __name__ == "__main__":
    import sys
    from dotenv import load_dotenv

    load_dotenv()

    print("=" * 70)
    print("Keycloak Authentication Test")
    print("=" * 70)

    try:
        # Initialize authenticator
        auth = KeycloakAuthenticator()
        print(f"\n✅ Initialized Keycloak client")
        print(f"   Server: {auth.server_url}")
        print(f"   Realm: {auth.realm}")
        print(f"   Client ID: {auth.client_id}")

        # Test client credentials authentication
        print("\n" + "=" * 70)
        print("Testing Client Credentials Authentication")
        print("=" * 70)

        token_response = auth.authenticate_client_credentials()
        print(f"\n✅ Authentication successful!")
        print(f"   Access Token: {token_response['access_token'][:50]}...")
        print(f"   Token Type: {token_response['token_type']}")
        print(f"   Expires In: {token_response['expires_in']} seconds")

        # Get authorization header
        print("\n" + "=" * 70)
        print("Testing Authorization Header")
        print("=" * 70)

        headers = auth.get_authorization_header()
        print(f"\n✅ Authorization header:")
        print(f"   {headers}")

        # Check token validity
        print("\n" + "=" * 70)
        print("Testing Token Validation")
        print("=" * 70)

        is_valid = auth.is_token_valid()
        print(f"\n✅ Token is valid: {is_valid}")

        if is_valid:
            introspection = auth.introspect_token()
            print(f"   Active: {introspection.get('active')}")
            print(f"   Client ID: {introspection.get('client_id')}")
            print(f"   Token Type: {introspection.get('typ')}")
            print(f"   Scope: {introspection.get('scope')}")

        # Logout
        print("\n" + "=" * 70)
        print("Testing Logout")
        print("=" * 70)

        auth.logout()
        print(f"\n✅ Logged out successfully")
        print(f"   Token valid after logout: {auth.is_token_valid()}")

        print("\n" + "=" * 70)
        print("✅ All tests passed!")
        print("=" * 70)

    except ValueError as e:
        print(f"\n❌ Configuration error: {e}")
        print("\nMake sure you have a .env file with:")
        print("  KEYCLOAK_SERVER_URL=https://your-cloudiam.com/auth")
        print("  KEYCLOAK_REALM=creim")
        print("  KEYCLOAK_CLIENT_ID=your-client-id")
        print("  KEYCLOAK_CLIENT_SECRET=your-client-secret")
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)