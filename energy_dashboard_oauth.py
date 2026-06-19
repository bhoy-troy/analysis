"""
Energy Dashboard with Keycloak OAuth 2.0 redirect-based authentication.

This version redirects users to the Keycloak login page instead of
embedding a login form in the app.

Run with: streamlit run energy_dashboard_oauth.py
"""

import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import extra_streamlit_components as stx
import streamlit as st

# Add parent directory to path to import utils
sys.path.insert(0, str(Path(__file__).parent))

from utils.keycloak_oauth import KeycloakOAuth

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("energy_dashboard_oauth.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

st.set_page_config(page_title="Energy Dashboard - OAuth", layout="wide")


def init_oauth_client():
    """Initialize OAuth client and store in session state."""
    if "oauth_client" not in st.session_state:
        try:
            st.session_state.oauth_client = KeycloakOAuth()
            logger.info("OAuth client initialized")
        except ValueError as e:
            logger.error(f"OAuth configuration error: {e}")
            st.error(f"❌ Configuration error: {e}")
            st.info(
                """
                Please configure the following in your `.env` file:
                ```
                KEYCLOAK_SERVER_URL=https://lemur-10.cloud-iam.com/auth
                KEYCLOAK_REALM=creim
                KEYCLOAK_CLIENT_ID=your-client-id
                KEYCLOAK_REDIRECT_URI=http://localhost:8501
                ```
                """
            )
            st.stop()


def handle_oauth_callback():
    """Handle OAuth callback with authorization code."""
    # Initialize cookie manager
    import extra_streamlit_components as stx

    cookie_manager = stx.CookieManager()

    # Get query parameters
    try:
        query_params = st.query_params
    except AttributeError:
        # Fallback for older Streamlit versions
        query_params = st.experimental_get_query_params()

    # Check if we have an authorization code
    if "code" in query_params:
        code = query_params["code"]
        if isinstance(code, list):
            code = code[0]

        state = query_params.get("state", [None])
        if isinstance(state, list):
            state = state[0]

        logger.info(f"Received OAuth callback with code: {code[:20]}...")

        # Get state and code_verifier from cookies (since session state is lost on redirect)
        stored_state = cookie_manager.get("oauth_state")
        code_verifier = cookie_manager.get("code_verifier")

        # Verify state matches (CSRF protection)
        if state != stored_state:
            logger.warning(f"State mismatch in OAuth callback - Expected: {stored_state}, Got: {state}")
            st.error("❌ Security error: Invalid state parameter")
            st.info("Please try logging in again.")
            # Clear cookies
            cookie_manager.delete("oauth_state")
            cookie_manager.delete("code_verifier")
            st.stop()

        # Check code verifier
        if not code_verifier:
            logger.error("No code verifier found in cookies")
            st.error("❌ Session error: Missing code verifier")
            st.info("Please try logging in again. Make sure cookies are enabled.")
            st.stop()

        try:
            # Exchange code for token
            oauth_client = st.session_state.oauth_client
            token_response = oauth_client.exchange_code_for_token(code, code_verifier)

            logger.info("Successfully exchanged authorization code for access token")

            # Get user info
            user_info = oauth_client.get_user_info()
            logger.info(f"Retrieved user info: {user_info.get('email', 'unknown')}")

            # Store in session state
            st.session_state.authenticated = True
            st.session_state.access_token = token_response["access_token"]
            st.session_state.refresh_token = token_response.get("refresh_token")
            st.session_state.id_token = token_response.get("id_token")
            st.session_state.user_email = user_info.get("email")
            st.session_state.username = user_info.get("preferred_username")

            # Clear OAuth temporary data from cookies
            cookie_manager.delete("oauth_state")
            cookie_manager.delete("code_verifier")

            # Clear query parameters
            try:
                st.query_params.clear()
            except AttributeError:
                st.experimental_set_query_params()

            logger.info(f"User authenticated: {st.session_state.user_email}")
            st.success("✅ Authentication successful! Redirecting...")
            st.rerun()

        except Exception as e:
            logger.error(f"Token exchange failed: {e}")
            st.error(f"❌ Authentication failed: {e}")
            if st.button("Try Again"):
                try:
                    st.query_params.clear()
                except AttributeError:
                    st.experimental_set_query_params()
                st.rerun()
            st.stop()


def check_authentication():
    """Check if user is authenticated."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    return st.session_state.authenticated


def login_page():
    """Display login page with redirect to Keycloak."""
    st.title("🔒 Energy Dashboard Login")
    st.markdown("Click the button below to sign in with Keycloak")

    st.info(
        """
        **You will be redirected to the Keycloak login page**

        ✓ Secure authentication via OAuth 2.0
        ✓ No credentials stored in the app
        ✓ Single Sign-On (SSO) support
        """
    )

    try:
        # Generate authorization URL
        oauth_client = st.session_state.oauth_client
        auth_url, state, code_verifier = oauth_client.get_authorization_url()

        # Store state and code verifier in cookies (session state is lost on redirect)
        cookie_manager = stx.CookieManager()
        cookie_manager.set("oauth_state", state, expires_at=datetime.now(UTC) + timedelta(minutes=10))
        cookie_manager.set("code_verifier", code_verifier, expires_at=datetime.now(UTC) + timedelta(minutes=10))

        logger.info(f"Generated Keycloak login URL: {auth_url[:50]}...")

        # Use st.link_button to redirect (Streamlit 1.29+)
        # This is the proper way to handle redirects in Streamlit
        st.link_button(
            "🔐 Sign in with Keycloak",
            auth_url,
            type="primary",
        )

        st.info("👆 Click the button above to sign in with Keycloak")

        st.markdown("---")
        st.caption("You will be redirected to the Keycloak login page where you can enter your credentials securely.")

    except Exception as e:
        logger.error(f"Failed to generate authorization URL: {e}")
        st.error(f"❌ Error: {e}")


def logout():
    """Logout user from the app."""
    username = st.session_state.get("username", "unknown")
    logger.info(f"Logout initiated for user: {username}")

    try:
        # Revoke tokens in Keycloak
        oauth_client = st.session_state.oauth_client
        oauth_client.logout(st.session_state.get("refresh_token"))
        logger.info("Tokens revoked in Keycloak")
    except Exception as e:
        logger.warning(f"Token revocation failed (continuing anyway): {e}")

    # Clear session state
    st.session_state.authenticated = False
    for key in ["access_token", "refresh_token", "id_token", "username", "user_email"]:
        if key in st.session_state:
            del st.session_state[key]

    logger.info(f"User {username} logged out")

    # Rerun to show login page
    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# Main Application Flow
# ══════════════════════════════════════════════════════════════════════════════

# Initialize OAuth client
init_oauth_client()

# Handle OAuth callback if present
handle_oauth_callback()

# Check authentication
if not check_authentication():
    login_page()
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# Authenticated Dashboard Content
# ══════════════════════════════════════════════════════════════════════════════

st.title("⚡ Energy Usage Dashboard")
st.caption("Connected Resource & Energy Intelligence Monitoring")

# Sidebar with user info
st.sidebar.header("👤 User")
if "user_email" in st.session_state:
    st.sidebar.info(f"Logged in as: {st.session_state.user_email}")
elif "username" in st.session_state:
    st.sidebar.info(f"Logged in as: {st.session_state.username}")

st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", width='stretch'):
    logout()

# Main content
st.success("✅ Successfully authenticated via Keycloak OAuth 2.0!")

st.markdown(
    """
    ## Authentication Details

    You have been authenticated using the **OAuth 2.0 Authorization Code flow** with PKCE.

    **What happened:**
    1. ✓ Redirected to Keycloak login page
    2. ✓ Entered credentials on Keycloak (not in this app)
    3. ✓ Keycloak redirected back with authorization code
    4. ✓ App exchanged code for access token
    5. ✓ Retrieved your user information

    **Benefits:**
    - 🔒 Your password never enters this application
    - ✅ Industry-standard OAuth 2.0 protocol
    - 🔐 PKCE prevents authorization code interception
    - 🎫 Single Sign-On (SSO) if configured
    """
)

# Show user information
if st.session_state.get("user_email"):
    with st.expander("📋 User Information", expanded=False):
        st.json(
            {
                "Email": st.session_state.get("user_email"),
                "Username": st.session_state.get("username"),
                "Access Token": f"{st.session_state.get('access_token', '')[:50]}...",
                "Has Refresh Token": bool(st.session_state.get("refresh_token")),
            }
        )

st.markdown("---")

st.info(
    """
    **Next Steps:**

    1. Copy this authentication logic to `energy_dashboard/app.py`
    2. Replace the embedded login form with the OAuth redirect
    3. Configure Keycloak client for public access (no client secret needed)
    4. Set redirect URI in Keycloak to match your Streamlit app URL

    See `utils/keycloak_oauth.py` for the implementation.
    """
)
