"""
Keycloak OAuth 2.0 Authorization Code Flow with PKCE.
Redirects users to Keycloak login page instead of embedding credentials in the app.
"""

import base64
import hashlib
import os
import secrets
from typing import Dict, Optional
from urllib.parse import urlencode

import requests


class KeycloakOAuth:
    """
    Keycloak OAuth 2.0 client using Authorization Code flow with PKCE.

    This implementation redirects users to the Keycloak login page,
    which is more secure than collecting credentials in the app.
    """

    def __init__(
        self,
        server_url: Optional[str] = None,
        realm: str = "creim",
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ):
        """
        Initialize Keycloak OAuth client.

        Args:
            server_url: Keycloak server URL (default: from env KEYCLOAK_SERVER_URL)
            realm: Keycloak realm name (default: creim)
            client_id: Client ID (default: from env KEYCLOAK_CLIENT_ID)
            client_secret: Client secret for confidential clients (default: from env KEYCLOAK_CLIENT_SECRET)
            redirect_uri: Redirect URI after login (default: from env KEYCLOAK_REDIRECT_URI)
        """
        self.server_url = (server_url or os.getenv("KEYCLOAK_SERVER_URL", "")).rstrip("/")
        self.realm = realm or os.getenv("KEYCLOAK_REALM", "creim")
        self.client_id = client_id or os.getenv("KEYCLOAK_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("KEYCLOAK_CLIENT_SECRET")
        self.redirect_uri = redirect_uri or os.getenv("KEYCLOAK_REDIRECT_URI", "http://localhost:8501")

        if not self.server_url:
            raise ValueError("KEYCLOAK_SERVER_URL not configured")
        if not self.client_id:
            raise ValueError("KEYCLOAK_CLIENT_ID not configured")

        # OAuth endpoints
        self.auth_endpoint = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/auth"
        self.token_endpoint = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/token"
        self.userinfo_endpoint = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/userinfo"
        self.logout_endpoint = f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/logout"

        # Stored tokens
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.id_token: Optional[str] = None

    def decode_state(self, encoded_state: str) -> tuple[str, str]:
        """
        Decode state parameter to extract CSRF token and code verifier.

        Args:
            encoded_state: Base64-encoded state from OAuth callback

        Returns:
            Tuple of (csrf_token, code_verifier)
        """
        import json

        try:
            # Add padding if needed
            padding = len(encoded_state) % 4
            if padding:
                encoded_state += "=" * (4 - padding)

            # Decode base64
            state_json = base64.urlsafe_b64decode(encoded_state).decode()
            state_data = json.loads(state_json)

            return state_data["csrf"], state_data["verifier"]
        except Exception as e:
            raise ValueError(f"Invalid state parameter: {e}")

    def generate_pkce_pair(self) -> tuple[str, str]:
        """
        Generate PKCE code verifier and challenge.

        Returns:
            Tuple of (code_verifier, code_challenge)
        """
        # Generate random code verifier (43-128 characters)
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")

        # Create code challenge from verifier using SHA256
        code_challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode("utf-8")).digest()).decode("utf-8").rstrip("=")
        )

        return code_verifier, code_challenge

    def get_authorization_url(self, state: Optional[str] = None) -> tuple[str, str, str]:
        """
        Generate authorization URL to redirect user to Keycloak login page.

        Args:
            state: Optional state parameter for CSRF protection

        Returns:
            Tuple of (authorization_url, state, code_verifier)
        """
        import json

        # Generate PKCE pair
        code_verifier, code_challenge = self.generate_pkce_pair()

        # Generate random state for CSRF protection
        csrf_token = secrets.token_urlsafe(32)

        # Encode both CSRF token and code_verifier in the state parameter
        # This way we don't need cookies - everything is in the URL
        state_data = {
            "csrf": csrf_token,
            "verifier": code_verifier,
        }
        # Base64 encode the state data
        state_json = json.dumps(state_data)
        encoded_state = base64.urlsafe_b64encode(state_json.encode()).decode().rstrip("=")

        # Build authorization URL
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": encoded_state,  # Use encoded state
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }

        auth_url = f"{self.auth_endpoint}?{urlencode(params)}"

        return auth_url, encoded_state, code_verifier

    def exchange_code_for_token(self, code: str, code_verifier: str) -> Dict[str, str]:
        """
        Exchange authorization code for access token.

        Args:
            code: Authorization code from callback
            code_verifier: PKCE code verifier

        Returns:
            Dict containing access_token, refresh_token, id_token, etc.

        Raises:
            Exception: If token exchange fails
        """
        import logging
        logger = logging.getLogger(__name__)

        data = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "code": code,
            "code_verifier": code_verifier,
        }

        # Add client_secret if available (for confidential clients)
        if self.client_secret:
            data["client_secret"] = self.client_secret

        logger.info(f"Exchanging code at: {self.token_endpoint}")
        logger.info(f"Client ID: {self.client_id}")
        logger.info(f"Redirect URI: {self.redirect_uri}")

        try:
            response = requests.post(self.token_endpoint, data=data, timeout=10)
            logger.info(f"Token exchange response status: {response.status_code}")
            response.raise_for_status()
            token_data = response.json()

            logger.info(f"Token response keys: {list(token_data.keys())}")
            logger.info(f"Access token type: {token_data.get('token_type')}")
            logger.info(f"Expires in: {token_data.get('expires_in')} seconds")
            logger.info(f"Scope: {token_data.get('scope')}")

            # Store tokens
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token")
            self.id_token = token_data.get("id_token")

            return token_data

        except requests.exceptions.HTTPError as e:
            logger.error(f"Token exchange HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Token exchange failed: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
            logger.error(f"Token exchange error: {str(e)}")
            raise Exception(f"Token exchange failed: {str(e)}")

    def refresh_access_token(self, refresh_token: str) -> Dict[str, str]:
        """
        Refresh the access token using refresh token.

        Args:
            refresh_token: Refresh token

        Returns:
            Dict containing new access_token, refresh_token, etc.

        Raises:
            Exception: If refresh fails
        """
        data = {
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "refresh_token": refresh_token,
        }

        # Add client_secret if available (for confidential clients)
        if self.client_secret:
            data["client_secret"] = self.client_secret

        try:
            response = requests.post(self.token_endpoint, data=data, timeout=10)
            response.raise_for_status()
            token_data = response.json()

            # Update tokens
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token", refresh_token)
            self.id_token = token_data.get("id_token")

            return token_data

        except requests.exceptions.HTTPError as e:
            raise Exception(f"Token refresh failed: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"Token refresh failed: {str(e)}")

    def get_user_info(self, access_token: Optional[str] = None) -> Dict:
        """
        Get user information from access token.

        Args:
            access_token: Access token (default: current token)

        Returns:
            Dict containing user information

        Raises:
            Exception: If request fails
        """
        import logging
        logger = logging.getLogger(__name__)

        token = access_token or self.access_token
        if not token:
            raise ValueError("No access token available")

        logger.info(f"Calling userinfo endpoint: {self.userinfo_endpoint}")
        logger.info(f"Access token (first 20 chars): {token[:20]}...")

        try:
            response = requests.get(
                self.userinfo_endpoint, headers={"Authorization": f"Bearer {token}"}, timeout=10
            )
            logger.info(f"Userinfo response status: {response.status_code}")
            response.raise_for_status()
            return response.json()

        except requests.exceptions.HTTPError as e:
            logger.error(f"Userinfo HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to get user info: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
            logger.error(f"Userinfo error: {str(e)}")
            raise Exception(f"Failed to get user info: {str(e)}")

    def logout(self, refresh_token: Optional[str] = None, redirect_uri: Optional[str] = None) -> str:
        """
        Logout and get logout URL.

        Args:
            refresh_token: Refresh token to revoke
            redirect_uri: Where to redirect after logout

        Returns:
            Logout URL to redirect user to
        """
        token = refresh_token or self.refresh_token

        # Revoke token if available
        if token:
            try:
                data = {
                    "client_id": self.client_id,
                    "refresh_token": token,
                }
                requests.post(
                    f"{self.server_url}/realms/{self.realm}/protocol/openid-connect/revoke",
                    data=data,
                    timeout=10,
                )
            except Exception:
                pass  # Ignore revocation errors

        # Build logout URL
        params = {}
        if redirect_uri:
            params["redirect_uri"] = redirect_uri
        else:
            params["redirect_uri"] = self.redirect_uri

        if self.id_token:
            params["id_token_hint"] = self.id_token

        logout_url = f"{self.logout_endpoint}?{urlencode(params)}"

        # Clear stored tokens
        self.access_token = None
        self.refresh_token = None
        self.id_token = None

        return logout_url

    def get_authorization_header(self, access_token: Optional[str] = None) -> Dict[str, str]:
        """
        Get HTTP Authorization header for API requests.

        Args:
            access_token: Access token (default: current token)

        Returns:
            Dict with Authorization header
        """
        token = access_token or self.access_token
        if not token:
            raise ValueError("No access token available")

        return {"Authorization": f"Bearer {token}"}
