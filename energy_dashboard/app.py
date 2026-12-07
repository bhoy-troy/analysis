import calendar
import logging
import secrets
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Set dark theme for all Plotly charts
pio.templates.default = "plotly_dark"

# Add parent directory to path to import utils
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("energy_dashboard.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

from utils.calculations import (
    calculate_capacitor_kvar_required,
    calculate_kva_reduction,
    calculate_monthly_capacity_savings,
)
from utils.dynamodb import parse_v2_items, query_energy_v2
from utils.keycloak_oauth import KeycloakOAuth
from utils.tariffs import INDUSTRIAL_LEU_TARIFF, get_time_of_day_category

try:
    from utils.tariffs import variable_energy_rate_per_kwh
except ImportError:
    # Deploy may briefly serve a stale utils/tariffs.py; keep a local fallback.
    def variable_energy_rate_per_kwh(hour: int, tariff: dict | None = None) -> float:
        if tariff is None:
            tariff = INDUSTRIAL_LEU_TARIFF
        tod = get_time_of_day_category(hour, tariff)
        if tod == "peak":
            duos = tariff["duos_peak_rate"]
            tuos = tariff["tuos_day_rate_per_mwh"] / 1000.0
        elif tod == "day":
            duos = tariff["duos_day_rate"]
            tuos = tariff["tuos_day_rate_per_mwh"] / 1000.0
        else:
            duos = tariff["duos_night_rate"]
            tuos = tariff["tuos_night_rate_per_mwh"] / 1000.0
        ex_vat = (
            tariff["energy_rate"]
            + duos
            + tuos
            + tariff["demand_network_capacity_per_mwh"] / 1000.0
            + tariff["imperfections_charge"]
            + tariff["market_operator_charge"]
            + tariff["currency_adjustment_charge"]
            + tariff["capacity_socialisation_charge"]
            + tariff["eeos_charge"]
            + tariff["eeos_credit"]
            + tariff["electricity_tax"]
        )
        return ex_vat * (1.0 + tariff["vat_rate"])


MIC_DEFAULT = INDUSTRIAL_LEU_TARIFF["max_import_capacity_kva"]
# 69a58037-ff2b-5a9c-8fe2-9adf3d3b08a2
GATEWAY_ID = "4c0b9d19-8e12-589b-938a-f8c11a3aaab6"  # Fixed gateway ID

st.set_page_config(page_title="Energy Dashboard", layout="wide")


# ── Server-side session store (survives page refresh) ────────────────────────
@st.cache_resource
def _get_session_store():
    """Global session store keyed by session token. Persists across reruns."""
    return {}


SESSION_STORE = _get_session_store()
SESSION_TTL = 3600  # 1 hour


# ── Authentication ────────────────────────────────────────────────────────────
def init_oauth_client():
    """Initialize OAuth client and store in session state."""
    if "oauth_client" not in st.session_state:
        try:
            st.session_state.oauth_client = KeycloakOAuth()
            logger.info("OAuth client initialized")
        except ValueError as e:
            logger.error(f"OAuth configuration error: {e}")
            st.error(f"❌ Configuration error: {e}")
            st.info("""
                Please configure the following in your `.env` file:
                ```
                KEYCLOAK_SERVER_URL=https://lemur-10.cloud-iam.com/auth
                KEYCLOAK_REALM=creim
                KEYCLOAK_CLIENT_ID=your-client-id
                KEYCLOAK_REDIRECT_URI=http://localhost:8501
                ```
                """)
            st.stop()


def handle_oauth_callback():
    """Handle OAuth callback with authorization code."""
    # Skip callback processing if already authenticated
    # This prevents Streamlit from processing the callback multiple times in parallel
    if st.session_state.get("authenticated", False):
        logger.info("Already authenticated, skipping callback processing")
        # Remove OAuth params but keep sid
        if "code" in st.query_params:
            sid = st.query_params.get("sid")
            st.query_params.clear()
            if sid:
                st.query_params["sid"] = sid
        return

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

        # Prevent processing the same code multiple times
        # Each authorization code can only be used once
        if "processed_code" in st.session_state and st.session_state.processed_code == code:
            logger.info(f"Skipping already processed code: {code[:20]}...")
            # Clear query parameters and redirect to clean URL
            try:
                st.query_params.clear()
            except AttributeError:
                st.experimental_set_query_params()
            st.rerun()
            return

        logger.info(f"Received OAuth callback with code: {code[:20]}...")
        logger.info(f"Callback state parameter: {state[:20] if state else 'None'}...")

        # Decode state parameter to extract CSRF token and code verifier
        # (No cookies needed - everything is encoded in the state)
        try:
            oauth_client = st.session_state.oauth_client
            csrf_token, code_verifier = oauth_client.decode_state(state)
            logger.info(f"Decoded state - CSRF: {csrf_token[:20]}..., Verifier: {code_verifier[:20]}...")
        except Exception as e:
            logger.error(f"Failed to decode state parameter: {e}")
            st.error("❌ Security error: Invalid state parameter")
            st.warning("""
                This OAuth callback appears to be from an older session or invalid format.

                Click the button below to clear the URL and start fresh.
                """)
            if st.button("🔄 Clear and Try Again", type="primary"):
                # Clear query parameters
                try:
                    st.query_params.clear()
                except AttributeError:
                    st.experimental_set_query_params()
                st.rerun()
            st.stop()

        # CSRF verification is handled by decoding the state successfully
        # (If state was tampered with, decoding would fail above)

        # Set authenticated flag BEFORE token exchange to prevent parallel execution
        # This acts as a lock - if another callback runs in parallel, it will see this and exit early
        st.session_state.authenticated = True
        st.session_state.processed_code = code

        try:
            # Exchange code for token
            oauth_client = st.session_state.oauth_client
            token_response = oauth_client.exchange_code_for_token(code, code_verifier)

            logger.info("Successfully exchanged authorization code for access token")

            # Get user info from ID token (JWT)
            # The ID token is a JWT that contains user claims (email, name, etc.)
            id_token = token_response.get("id_token")
            if id_token:
                import base64
                import json

                # Decode JWT payload (middle part of token)
                try:
                    # JWT format: header.payload.signature
                    parts = id_token.split(".")
                    if len(parts) == 3:
                        # Decode payload (base64url)
                        payload = parts[1]
                        # Add padding if needed
                        padding = len(payload) % 4
                        if padding:
                            payload += "=" * (4 - padding)
                        payload_decoded = base64.urlsafe_b64decode(payload).decode("utf-8")
                        user_info = json.loads(payload_decoded)
                        logger.info(f"Decoded ID token claims: {list(user_info.keys())}")
                        logger.info(f"User email: {user_info.get('email', 'N/A')}")
                        logger.info(f"User preferred_username: {user_info.get('preferred_username', 'N/A')}")
                    else:
                        raise ValueError("Invalid JWT format")
                except Exception as e:
                    logger.error(f"Failed to decode ID token: {e}")
                    # Fallback to userinfo endpoint
                    logger.info("Falling back to userinfo endpoint...")
                    user_info = oauth_client.get_user_info()
            else:
                # No ID token, use userinfo endpoint
                logger.info("No ID token in response, using userinfo endpoint...")
                user_info = oauth_client.get_user_info()

            # Store in session state (authenticated and processed_code already set above as lock)
            st.session_state.access_token = token_response["access_token"]
            st.session_state.refresh_token = token_response.get("refresh_token")
            st.session_state.id_token = token_response.get("id_token")
            st.session_state.user_email = user_info.get("email")
            st.session_state.username = user_info.get("preferred_username")
            st.session_state.user_full_name = user_info.get("name")  # Full name from Keycloak
            st.session_state.user_given_name = user_info.get("given_name")  # First name
            st.session_state.user_family_name = user_info.get("family_name")  # Last name

            # Save session server-side so it survives page refresh
            session_token = secrets.token_urlsafe(32)
            SESSION_STORE[session_token] = {
                "timestamp": datetime.now(UTC).timestamp(),
                "email": st.session_state.user_email,
                "username": st.session_state.username,
                "full_name": st.session_state.get("user_full_name"),
                "given_name": st.session_state.get("user_given_name"),
                "family_name": st.session_state.get("user_family_name"),
            }

            # Clear OAuth temporary data from session state
            for key in ["oauth_url", "oauth_state_value", "oauth_code_verifier"]:
                st.session_state.pop(key, None)

            # Set session token in query params (survives refresh)
            st.query_params["sid"] = session_token

            logger.info(f"User authenticated via OAuth: {st.session_state.user_email}")
            st.success("✅ Authentication successful!")
            st.rerun()

        except Exception as e:
            logger.error(f"Token exchange failed: {e}")

            # Reset authentication flag since exchange failed
            st.session_state.authenticated = False
            if "processed_code" in st.session_state:
                del st.session_state.processed_code

            # Clear query parameters immediately to prevent reuse of expired code
            try:
                st.query_params.clear()
            except AttributeError:
                st.experimental_set_query_params()

            st.error(f"❌ Authentication failed: {e}")
            st.info("""
                **Common causes:**
                - Authorization code expired (codes are valid for 60 seconds)
                - Code already used (each code can only be used once)
                - Page was refreshed after authentication

                Click the "Sign In" button below to try again.
                """)
            st.stop()


def check_authentication():
    """Check if user is authenticated via session state or server-side session store."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        sid = st.query_params.get("sid")
        if sid and sid in SESSION_STORE:
            session_data = SESSION_STORE[sid]
            elapsed = datetime.now(UTC).timestamp() - session_data.get("timestamp", 0)
            if elapsed < SESSION_TTL:
                st.session_state.authenticated = True
                st.session_state.user_email = session_data.get("email")
                st.session_state.username = session_data.get("username")
                st.session_state.user_full_name = session_data.get("full_name")
                st.session_state.user_given_name = session_data.get("given_name")
                st.session_state.user_family_name = session_data.get("family_name")
                logger.info(f"Session restored for: {session_data.get('email', 'unknown')}")
            else:
                del SESSION_STORE[sid]
                st.query_params.clear()
                logger.info("Session expired, removed")

    return st.session_state.authenticated


def login_page():
    """Display login page with redirect to Keycloak."""
    st.title("🔒 Energy Dashboard Login")
    st.markdown("Sign in to access the dashboard")

    st.info("""
        **You will be redirected to the Keycloak login page**

        ✓ Secure authentication via OAuth 2.0
        ✓ Your credentials never enter this application
        ✓ Industry-standard authentication protocol
        """)

    try:
        # Generate authorization URL only once per session
        if "oauth_url" not in st.session_state:
            oauth_client = st.session_state.oauth_client
            auth_url, state, code_verifier = oauth_client.get_authorization_url()

            # Store in session state (no cookies needed - state contains everything)
            st.session_state.oauth_url = auth_url
            st.session_state.oauth_state_value = state
            st.session_state.oauth_code_verifier = code_verifier

            logger.info(f"Generated Keycloak login URL: {auth_url[:50]}...")
            logger.info("OAuth state encoded in URL (no cookies required)")

        # Green login button
        st.markdown(
            """<style>
            a[data-testid="stLinkButton"] {
                background-color: #22c55e !important;
                color: white !important;
                border-radius: 0.5rem;
            }
            a[data-testid="stLinkButton"]:hover {
                background-color: #16a34a !important;
            }
            </style>""",
            unsafe_allow_html=True,
        )
        st.link_button("🔐 Sign In", st.session_state.oauth_url, use_container_width=True)

        st.markdown("---")
        st.caption("Click the button above to sign in. You will be redirected to the Keycloak login page.")

    except Exception as e:
        logger.error(f"Failed to generate authorization URL: {e}")
        st.error(f"❌ Error: {e}")
        st.info("Please ensure Keycloak is properly configured in the .env file")


def logout():
    """Logout user and clear local session (skip Keycloak redirect)."""
    username = st.session_state.get("username", "unknown")
    logger.info(f"Logout initiated for user: {username}")

    # End Keycloak SSO session server-side (no browser redirect needed)
    try:
        import requests

        oauth_client = st.session_state.oauth_client
        refresh_token = st.session_state.get("refresh_token")
        if refresh_token:
            data = {
                "client_id": oauth_client.client_id,
                "refresh_token": refresh_token,
            }
            if oauth_client.client_secret:
                data["client_secret"] = oauth_client.client_secret
            requests.post(oauth_client.logout_endpoint, data=data, timeout=5)
            logger.info("Keycloak SSO session ended server-side")
    except Exception as e:
        logger.warning(f"Keycloak logout failed (ignoring): {e}")

    # Clear session state
    st.session_state.authenticated = False
    for key in [
        "access_token",
        "refresh_token",
        "id_token",
        "username",
        "user_email",
        "user_full_name",
        "user_given_name",
        "user_family_name",
        "oauth_url",
        "oauth_state_value",
        "oauth_code_verifier",
        "processed_code",
    ]:
        st.session_state.pop(key, None)

    # Remove server-side session
    sid = st.query_params.get("sid")
    if sid and sid in SESSION_STORE:
        del SESSION_STORE[sid]
    st.query_params.clear()

    logger.info(f"Local session cleared for user: {username}")

    st.rerun()


# Initialize OAuth client
init_oauth_client()

# Handle OAuth callback if present
handle_oauth_callback()

# Check authentication
if not check_authentication():
    login_page()
    st.stop()

# ── Main Dashboard (only shown if authenticated) ──────────────────────────────
# Header with hamburger menu
col1, col2 = st.columns([6, 1])
with col1:
    st.title("Energy Usage Dashboard")
    st.caption("Connected Resource & Energy Intelligence Monitoring")
with col2:
    # Hamburger menu with user dropdown
    with st.popover("☰", use_container_width=True):
        st.markdown("### 👤 User Account")

        # Display full name if available
        if "user_full_name" in st.session_state and st.session_state.user_full_name:
            st.markdown(f"**{st.session_state.user_full_name}**")
        elif "user_given_name" in st.session_state and st.session_state.user_given_name:
            # Fallback to first name if full name not available
            full_name_parts = [st.session_state.user_given_name]
            if "user_family_name" in st.session_state and st.session_state.user_family_name:
                full_name_parts.append(st.session_state.user_family_name)
            st.markdown(f"**{' '.join(full_name_parts)}**")

        # Display username
        if "username" in st.session_state and st.session_state.username:
            st.caption(f"@{st.session_state.username}")

        st.markdown("---")

        # Display email
        if "user_email" in st.session_state and st.session_state.user_email:
            st.text(f"📧 {st.session_state.user_email}")

        st.markdown("---")

        # Logout button
        if st.button("🚪 Logout", type="primary", use_container_width=True):
            logout()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.header("Data Selection")
st.sidebar.info(f"Gateway ID: {GATEWAY_ID}")

# Date range selection
today = datetime.now(UTC).date()
start_of_week = today - timedelta(days=today.weekday())  # Monday

view_mode = st.sidebar.radio("Mode", ["Historical", "Live (24h)"], horizontal=True, key="view_mode")

if view_mode == "Live (24h)":
    end_date = today
    start_date = today - timedelta(days=1)
    days_back = 1
    st.sidebar.info("Showing last 24 hours — auto-refreshes every 5 minutes")
else:
    start_date = st.sidebar.date_input("Start Date", value=start_of_week)
    end_date = st.sidebar.date_input("End Date", value=today)
    if start_date > end_date:
        st.sidebar.error("Start date must be before end date")
        st.stop()
    days_back = (end_date - start_date).days + 1
    if days_back > 31:
        st.sidebar.error("Maximum date range is 31 days")
        st.stop()
    st.sidebar.info(f"Date range: {start_date} to {end_date} ({days_back} days)")

# Add a load data button to force refresh
load_data = st.sidebar.button("🔄 Refresh Data", width="stretch", type="primary")


st.sidebar.markdown("---")
st.sidebar.header("Configuration")
# Persist MIC / PF / warning across reruns (and page refresh within session)
if "cfg_MIC" not in st.session_state:
    st.session_state.cfg_MIC = float(MIC_DEFAULT)
if "cfg_demand_warning_pct" not in st.session_state:
    st.session_state.cfg_demand_warning_pct = 90
if "cfg_pf_target" not in st.session_state:
    st.session_state.cfg_pf_target = 0.90

MIC = st.sidebar.number_input(
    "MIC (Maximum Import Capacity) kVA",
    min_value=1.0,
    step=10.0,
    key="cfg_MIC",
    help="Contract MIC is in kVA — compared to rolling 15-min average kVA.",
)
demand_warning_pct = st.sidebar.slider(
    "Demand warning threshold (% of MIC)",
    70,
    95,
    key="cfg_demand_warning_pct",
)
pf_target = st.sidebar.slider(
    "Power factor target",
    0.80,
    1.00,
    step=0.01,
    key="cfg_pf_target",
)

# Tariff Information
st.sidebar.markdown("---")
with st.sidebar.expander("📋 View Tariff Rates"):
    st.markdown("### Industrial (LEU) Tariff")
    st.caption("Contract ends: 31 Oct 2025 | Max Capacity: 290 kVA")

    tariff_data = {
        "Charge Type": [
            "Energy Rate",
            "DUoS Standing Charge",
            "DUoS Capacity Charge",
            "DUoS Peak Rate",
            "DUoS Day Rate (Off-Peak)",
            "DUoS Night Rate",
            "Demand Network Capacity",
            "TUoS Day Rate",
            "TUoS Night Rate",
            "Supplier Capacity Charge",
            "Imperfections Charge",
            "Market Operator Charge",
            "PSO Levy",
            "Electricity Tax",
            "VAT",
        ],
        "Rate": [
            "€0.124178/kWh",
            "€401.41/month",
            "€2.8948/kVA",
            "€0.01513/kWh",
            "€0.01376/kWh",
            "€0.00219/kWh",
            "€7.3865/MWh",
            "€31.0312/MWh",
            "€31.0312/MWh",
            "€826.62/month",
            "€0.01462/kWh",
            "€0.000641/kWh",
            "€455.30/month",
            "€0.001/kWh",
            "9%",
        ],
    }

    tariff_df = pd.DataFrame(tariff_data)
    st.dataframe(tariff_df, width="stretch", hide_index=True)

    st.markdown("**Time Periods:**")
    st.markdown("- **Day**: 08:00 - 23:00")
    st.markdown("- **Night**: 23:00 - 08:00")
    st.markdown("- **Peak**: 08:00-11:00, 17:00-20:00 (verify)")


# ── Load data from DynamoDB (energy_v2) ──────────────────────────────────────
@st.cache_data(ttl=3600)
def load_energy_data(gateway_id: str, start_ts: int, end_ts: int):
    """Load and parse energy data from the energy_v2 DynamoDB table."""
    logger.info(f"Loading energy data for gateway {gateway_id} from {start_ts} to {end_ts}")

    items = query_energy_v2(gateway_id=gateway_id, start_ts=start_ts, end_ts=end_ts)

    if not items:
        logger.warning(f"No items found in energy_v2 for gateway {gateway_id}")
        return pd.DataFrame()

    logger.info(f"Retrieved {len(items)} items from energy_v2")

    rows = parse_v2_items(items)

    if not rows:
        logger.warning("No data rows after parsing energy_v2 items")
        return pd.DataFrame()

    logger.info(f"Successfully parsed {len(rows)} data rows from energy_v2")
    return pd.DataFrame(rows)


# Convert dates to timestamps
start_ts = int(datetime.combine(start_date, datetime.min.time()).replace(tzinfo=UTC).timestamp())
end_ts = int(datetime.combine(end_date, datetime.max.time()).replace(tzinfo=UTC).timestamp())

logger.info(f"Data range selected: {start_date} to {end_date} ({days_back} days)")

# Clear cache if refresh button is clicked or live mode auto-refresh
if load_data:
    logger.info("User clicked refresh data button - clearing cache")
    load_energy_data.clear()
    st.sidebar.success("Cache cleared - reloading data...")

if view_mode == "Live (24h)":
    import time

    if "last_live_refresh" not in st.session_state:
        st.session_state.last_live_refresh = time.time()
    elif time.time() - st.session_state.last_live_refresh > 300:
        st.session_state.last_live_refresh = time.time()
        load_energy_data.clear()
        st.rerun()

with st.spinner(f"Loading energy data from DynamoDB for {days_back} days..."):
    raw = load_energy_data(GATEWAY_ID, start_ts, end_ts)

if raw.empty:
    logger.error(f"No data found for gateway {GATEWAY_ID} between {start_date} and {end_date}")
    st.error(f"No data found for gateway {GATEWAY_ID} between {start_date} and {end_date}")
    st.info("Please adjust the date range or check if data exists in DynamoDB.")
    st.stop()

# Show data load status
logger.info(f"Successfully loaded {len(raw)} records from {start_date} to {end_date}")
st.success(f"✅ Loaded {len(raw)} records | Date range: {start_date} to {end_date}")

# ── Parse timestamps (Unix epoch seconds) ────────────────────────────────────
# DynamoDB returns Unix epoch seconds
raw["timestamp"] = pd.to_datetime(raw["timestamp"], unit="s", utc=True).dt.tz_localize(None)

# Ensure we have required columns
required_cols = {"name", "timestamp"}
if not required_cols.issubset(raw.columns):
    logger.error(f"Missing required columns: {required_cols - set(raw.columns)}")
    logger.error(f"Available columns: {list(raw.columns)}")
    st.error(f"Missing columns in DynamoDB data: {required_cols - set(raw.columns)}")
    st.error(f"Available columns: {list(raw.columns)}")
    st.stop()

logger.info(f"Data validation passed - columns: {list(raw.columns)}")

# Check if 'value' column exists, if not try to infer from other columns
if "value" not in raw.columns:
    # Try to find a numeric column that could be the value
    numeric_cols = raw.select_dtypes(include=["number"]).columns.tolist()
    if numeric_cols:
        # Use the first numeric column as value
        value_col = [col for col in numeric_cols if col != "timestamp"][0]
        raw["value"] = raw[value_col]
        st.info(f"Using column '{value_col}' as value field")
    else:
        st.error("No 'value' column found in data and no numeric columns available")
        st.dataframe(raw.head(), hide_index=True)
        st.stop()

# ── Pivot: long → wide ────────────────────────────────────────────────────────
METRICS = [
    "Total kW",
    "Total kVA",
    "Total kVAr",
    "Average PF",
    "Total kWh (Imported)",  # prefer 30096 for bill-aligned energy
    "kWh",  # fallback register 30058
    "kVAh",
    "kVArh",
]
logger.info(f"Pivoting data for metrics: {METRICS}")
df_filtered = raw[raw["name"].isin(METRICS)].copy()

df = (
    df_filtered.groupby(["timestamp", "name"])["value"]
    .mean()
    .reset_index()
    .pivot(index="timestamp", columns="name", values="value")
    .reset_index()
    .sort_values("timestamp")
    .reset_index(drop=True)
)
df.columns.name = None

core_metrics = ["Total kW", "Total kVA", "Total kVAr", "Average PF"]
missing = [m for m in core_metrics if m not in df.columns]
if missing:
    logger.warning(f"Metrics not found in data: {missing}")
    st.warning(f"Metrics not found in data: {missing}")

df = df.dropna(subset=[m for m in core_metrics if m in df.columns], how="all")
logger.info(f"Pivoted data shape: {df.shape} (after removing null rows)")

# Prefer imported kWh register (30096); fall back to 30058
if "Total kWh (Imported)" in df.columns:
    df.rename(columns={"Total kWh (Imported)": "Meter Cumulative kWh"}, inplace=True)
    kwh_source = "Total kWh (Imported) / 30096"
elif "kWh" in df.columns:
    df.rename(columns={"kWh": "Meter Cumulative kWh"}, inplace=True)
    kwh_source = "kWh / 30058"
else:
    kwh_source = None

# Cumulative apparent / reactive energy for period totals
for _src, _dst in [("kVAh", "Meter Cumulative kVAh"), ("kVArh", "Meter Cumulative kVArh")]:
    if _src in df.columns:
        df.rename(columns={_src: _dst}, inplace=True)

# ── Derive interval kWh from cumulative meter readings ───────────────────────
METER_ROLLOVER = 1_000_000.0  # Rayleigh RIF-400 rolls over at ~999,999.9 kWh
MAX_INTERVAL_KWH = 500.0  # Max plausible kWh between readings (~5 min intervals)
if "Meter Cumulative kWh" in df.columns:
    diff = df["Meter Cumulative kWh"].diff()
    # Handle rollover: only treat as rollover if reading was near max before dropping near zero
    rollover_mask = diff < 0
    if rollover_mask.any():
        prev_vals = df["Meter Cumulative kWh"].shift(1)
        curr_vals = df["Meter Cumulative kWh"]
        # True rollover: previous reading > 900k and current < 100k
        true_rollover = rollover_mask & (prev_vals > 900_000) & (curr_vals < 100_000)
        # Meter reset/config change: large drop that isn't a real rollover
        meter_reset = rollover_mask & ~true_rollover
        if true_rollover.any():
            diff[true_rollover] = diff[true_rollover] + METER_ROLLOVER
            logger.warning(f"Meter rollover detected at {true_rollover.sum()} point(s)")
        if meter_reset.any():
            diff[meter_reset] = 0.0
            logger.warning(f"Meter reset/config change detected at {meter_reset.sum()} point(s) — zeroed out")
    # Cap unreasonably large diffs (e.g. after gap in data)
    diff = diff.clip(lower=0, upper=MAX_INTERVAL_KWH)
    df["kWh"] = diff
    df.loc[df.index[0], "kWh"] = 0.0
    logger.info(f"Computed interval kWh from meter readings ({kwh_source})")
elif "Total kW" in df.columns:
    # Fallback: approximate from power if meter readings unavailable
    time_diff = df["timestamp"].diff().dt.total_seconds() / 3600
    time_diff = time_diff.clip(lower=0, upper=1)
    df["kWh"] = (df["Total kW"] * time_diff).fillna(0)
    logger.info("Approximated interval kWh from Total kW (meter readings not available)")

# Interval grain from data (median gap between readings)
_median_secs = df["timestamp"].diff().dt.total_seconds().median()
if pd.notna(_median_secs) and _median_secs > 0:
    INTERVAL_MINUTES = max(1, int(round(_median_secs / 60)))
else:
    INTERVAL_MINUTES = 5
INTERVAL_LABEL = f"~{INTERVAL_MINUTES}-min"
logger.info(f"Detected sampling interval: {INTERVAL_LABEL}")

# Rolling 15-minute average demand (utility-style MD proxy; no MD register on meter map)
if "Total kW" in df.columns:
    indexed = df.set_index("timestamp").sort_index()
    indexed["Demand 15min kW"] = indexed["Total kW"].rolling("15min", min_periods=1).mean()
    if "Total kVA" in indexed.columns:
        indexed["Demand 15min kVA"] = indexed["Total kVA"].rolling("15min", min_periods=1).mean()
    df = indexed.reset_index()
    logger.info("Computed rolling 15-minute average demand")

# TOU cost per interval (variable charges only — no monthly standing/capacity/PSO)
if "kWh" in df.columns:
    df["hour"] = df["timestamp"].dt.hour
    df["tod"] = df["hour"].map(lambda h: get_time_of_day_category(h, INDUSTRIAL_LEU_TARIFF))
    df["rate_eur_per_kwh"] = df["hour"].map(lambda h: variable_energy_rate_per_kwh(h, INDUSTRIAL_LEU_TARIFF))
    df["cost"] = df["kWh"] * df["rate_eur_per_kwh"]

# ── Store data in session state for other pages ──────────────────────────────
st.session_state.df = df
st.session_state.raw = raw
st.session_state.data_loaded = True
st.session_state.start_date = start_date
st.session_state.end_date = end_date
st.session_state.MIC = MIC
st.session_state.demand_warning_pct = demand_warning_pct
st.session_state.pf_target = pf_target
logger.info("Data stored in session state for multi-page access")

# ── Sidebar: Meter Readings ──────────────────────────────────────────────────
if "Meter Cumulative kWh" in df.columns:
    first_reading = df["Meter Cumulative kWh"].iloc[0]
    latest_reading = df["Meter Cumulative kWh"].iloc[-1]
    first_ts = df["timestamp"].iloc[0]
    latest_ts = df["timestamp"].iloc[-1]
    # Use summed interval kWh (handles rollover correctly)
    usage = df["kWh"].sum()

    # Detect meter reset: find where reading drops by more than 1000 kWh
    kwh_diff = df["Meter Cumulative kWh"].diff()
    reset_points = kwh_diff < -1000

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔢 Meter kWh Usage")
    st.sidebar.metric(
        "Usage (period)",
        f"{usage:,.1f} kWh",
    )
    if reset_points.any():
        # Show readings split by pre/post reset
        reset_idx = reset_points.idxmax()
        pre_reset_last = df["Meter Cumulative kWh"].iloc[reset_idx - 1]
        pre_reset_ts = df["timestamp"].iloc[reset_idx - 1]
        post_reset_first = df["Meter Cumulative kWh"].iloc[reset_idx]
        post_reset_ts = df["timestamp"].iloc[reset_idx]

        st.sidebar.warning(
            f"**Meter reset** on {post_reset_ts.strftime('%d %b %H:%M')} — "
            f"counter dropped from {pre_reset_last:,.1f} to {post_reset_first:,.1f} kWh. "
            f"Usage is summed from 5-min interval diffs, skipping the reset."
        )
        st.sidebar.metric(
            f"Before reset ({pre_reset_ts.strftime('%d %b %H:%M')})",
            f"{pre_reset_last:,.1f} kWh",
        )
        st.sidebar.metric(
            f"After reset ({post_reset_ts.strftime('%d %b %H:%M')})",
            f"{post_reset_first:,.1f} kWh",
        )
        st.sidebar.metric(
            f"Latest ({latest_ts.strftime('%d %b %H:%M')})",
            f"{latest_reading:,.1f} kWh",
        )
    else:
        st.sidebar.metric(
            f"First ({first_ts.strftime('%d %b %H:%M')})",
            f"{first_reading:,.1f} kWh",
        )
        st.sidebar.metric(
            f"Latest ({latest_ts.strftime('%d %b %H:%M')})",
            f"{latest_reading:,.1f} kWh",
        )

# ── Sidebar: Data Download ──────────────────────────────────────────────────
st.sidebar.markdown("---")
with st.sidebar.expander("📥 Download Data"):
    st.sidebar.caption(f"{len(raw):,} records | {start_date} to {end_date}")
    st.download_button(
        "Raw Data CSV",
        data=raw.to_csv(index=False).encode("utf-8"),
        file_name=f"energy_raw_{start_date}_{end_date}.csv",
        mime="text/csv",
        key="sidebar_download_raw",
        use_container_width=True,
    )
    st.download_button(
        "Pivoted Data CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"energy_pivoted_{start_date}_{end_date}.csv",
        mime="text/csv",
        key="sidebar_download_pivoted",
        use_container_width=True,
    )

# ── KPI tiles (sticky header) ────────────────────────────────────────────────
# MIC is contractual kVA — compare rolling 15-min average kVA (fallback: kW)
demand_kva_col = "Demand 15min kVA" if "Demand 15min kVA" in df.columns else None
demand_kw_col = "Demand 15min kW" if "Demand 15min kW" in df.columns else "Total kW"
demand_col = demand_kva_col or demand_kw_col  # used for MIC % / charts vs contract
peak_demand = df[demand_col].max() if demand_col in df.columns else None
peak_kw = df[demand_kw_col].max() if demand_kw_col in df.columns else None
peak_kva = df[demand_kva_col].max() if demand_kva_col else None
avg_pf = df["Average PF"].mean() if "Average PF" in df.columns else None
total_kwh = df["kWh"].sum() if "kWh" in df.columns else None
mic_pct = (peak_demand / MIC) * 100 if peak_demand else None
demand_risk = peak_demand >= (demand_warning_pct / 100 * MIC) if peak_demand else False
pf_risk = avg_pf < pf_target if avg_pf else False
mic_unit = "kVA" if demand_kva_col else "kW"

# Period risk summary metrics
near_mic_pct = None
below_pf_pct = None
if demand_col in df.columns and len(df):
    near_mic_pct = float((df[demand_col] >= (demand_warning_pct / 100 * MIC)).mean() * 100)
if "Average PF" in df.columns and len(df):
    below_pf_pct = float((df["Average PF"] < pf_target).mean() * 100)

peak_kw_str = f"{peak_kw:.2f}" if peak_kw else "N/A"
peak_kva_str = f"{peak_kva:.2f}" if peak_kva else "N/A"
avg_pf_str = f"{avg_pf:.3f}" if avg_pf else "N/A"
logger.info(f"KPIs - Peak 15min kW: {peak_kw_str}, Peak 15min kVA: {peak_kva_str}, Avg PF: {avg_pf_str}")
if demand_risk:
    logger.warning(
        f"Demand risk detected: {peak_demand:.1f} {mic_unit} (15-min avg) exceeds "
        f"{demand_warning_pct}% of MIC ({MIC} kVA)"
    )
if pf_risk:
    logger.warning(f"Power factor risk detected: {avg_pf:.3f} below target {pf_target}")

# Sticky KPI banner CSS
st.markdown(
    """<style>
    div[data-testid="stVerticalBlockBorderWrapper"]:has(div.sticky-kpi) {
        position: sticky;
        top: 0;
        z-index: 999;
        background: var(--background-color, #0e1117);
        padding-bottom: 0.5rem;
        border-bottom: 1px solid rgba(250, 250, 250, 0.1);
    }
    </style>""",
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown('<div class="sticky-kpi"></div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)

    # KPI 1: Total Energy with daily sparkline
    c1.metric("Total Energy", f"{total_kwh:,.0f} kWh" if total_kwh else "N/A")
    if "kWh" in df.columns:
        daily_kwh_spark = df.set_index("timestamp")["kWh"].resample("D").sum()
        if len(daily_kwh_spark) > 1:
            spark1 = go.Figure(
                go.Scatter(
                    x=daily_kwh_spark.index,
                    y=daily_kwh_spark.values,
                    mode="lines",
                    fill="tozeroy",
                    line={"color": "#3B82F6", "width": 1.5},
                    fillcolor="rgba(59,130,246,0.15)",
                )
            )
            spark1.update_layout(
                height=50, margin={"l": 0, "r": 0, "t": 0, "b": 0}, xaxis_visible=False, yaxis_visible=False
            )
            spark1.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            c1.plotly_chart(spark1, use_container_width=True, key="spark_kwh")

    # KPI 2: Peak Demand vs MIC (15-min rolling avg kVA)
    c2.metric(
        f"Peak Demand (15-min {mic_unit})",
        f"{peak_demand:.1f} {mic_unit}" if peak_demand else "N/A",
        delta=f"{mic_pct:.0f}% of MIC" if mic_pct else None,
        delta_color="inverse" if demand_risk else "normal",
    )
    if demand_col in df.columns:
        hourly_peak = df.set_index("timestamp")[demand_col].resample("h").max()
        if len(hourly_peak) > 1:
            spark2 = go.Figure(
                go.Scatter(
                    x=hourly_peak.index,
                    y=hourly_peak.values,
                    mode="lines",
                    line={"color": "#EF4444" if demand_risk else "#22c55e", "width": 1.5},
                )
            )
            spark2.update_layout(
                height=50, margin={"l": 0, "r": 0, "t": 0, "b": 0}, xaxis_visible=False, yaxis_visible=False
            )
            spark2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            c2.plotly_chart(spark2, use_container_width=True, key="spark_kw")

    # KPI 3: Power Factor gauge
    c3.metric(
        "Avg Power Factor",
        f"{avg_pf:.3f}" if avg_pf else "N/A",
        delta=(
            f"{below_pf_pct:.0f}% intervals below"
            if below_pf_pct is not None and pf_risk
            else ("On target" if not pf_risk else "Below target")
        ),
        delta_color="inverse" if pf_risk else "normal",
    )
    if avg_pf:
        gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=avg_pf,
                number={"suffix": "", "font": {"size": 20, "color": "white"}},
                gauge={
                    "axis": {"range": [0.7, 1.0], "tickwidth": 1, "tickcolor": "gray"},
                    "bar": {"color": "#3B82F6"},
                    "steps": [
                        {"range": [0.7, 0.8], "color": "#EF4444"},
                        {"range": [0.8, 0.9], "color": "#F59E0B"},
                        {"range": [0.9, 0.95], "color": "#22c55e"},
                        {"range": [0.95, 1.0], "color": "#16a34a"},
                    ],
                    "threshold": {
                        "line": {"color": "white", "width": 2},
                        "thickness": 0.8,
                        "value": pf_target,
                    },
                },
            )
        )
        gauge.update_layout(
            height=100,
            margin={"l": 10, "r": 10, "t": 10, "b": 0},
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        c3.plotly_chart(gauge, use_container_width=True, key="pf_gauge")

    # KPI 4: MIC headroom
    mic_headroom = (MIC - peak_demand) if peak_demand is not None else None
    c4.metric(
        "MIC Headroom",
        f"{mic_headroom:.0f} {mic_unit}" if mic_headroom is not None else "N/A",
        delta=f"MIC {MIC:.0f} kVA" + (f" · {near_mic_pct:.0f}% time ≥ warn" if near_mic_pct is not None else ""),
        delta_color="off",
    )

if demand_risk:
    st.warning(f"⚠️ Peak 15-min demand {peak_demand:.1f} {mic_unit} exceeds {demand_warning_pct}% of MIC ({MIC} kVA).")
if pf_risk:
    st.warning(f"⚠️ Avg PF {avg_pf:.3f} is below target {pf_target}. Reactive charges may apply.")
if near_mic_pct is not None and near_mic_pct > 0:
    st.caption(f"Demand at/above warning threshold for {near_mic_pct:.1f}% of samples this period.")
if below_pf_pct is not None and below_pf_pct > 0:
    st.caption(f"Power factor below target for {below_pf_pct:.1f}% of samples this period.")

# Phase imbalance warning
phase_currents = ["Current I1", "Current I2", "Current I3"]
phase_data = raw[raw["name"].isin(phase_currents)]
if not phase_data.empty:
    phase_avgs = phase_data.groupby("name")["value"].mean()
    if len(phase_avgs) == 3:
        phase_mean = phase_avgs.mean()
        if phase_mean > 0:
            max_deviation = ((phase_avgs - phase_mean).abs() / phase_mean * 100).max()
            if max_deviation > 10:
                st.warning(
                    f"⚠️ Phase imbalance detected: {max_deviation:.1f}% deviation "
                    f"(I1={phase_avgs.get('Current I1', 0):.1f}A, "
                    f"I2={phase_avgs.get('Current I2', 0):.1f}A, "
                    f"I3={phase_avgs.get('Current I3', 0):.1f}A)"
                )

logger.info("Dashboard fully loaded and ready for user interaction")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(
    [
        "Usage & Demand",
        "Power Factor & Quality",
        "Meter & Bill",
    ]
)

# ── Tab 1: Usage & Demand ─────────────────────────────────────────────────────
with tab1:
    st.subheader(f"Energy profile — power (MIC: {MIC} kVA)")
    st.caption(
        f"Instantaneous power at each sample ({INTERVAL_LABEL}). " f"MIC compared to rolling 15-min average {mic_unit}."
    )
    fig = go.Figure()

    for col, display_name, dash, width, color in [
        ("Total kW", "kW Real Power", "solid", 1.5, "#94A3B8"),
        ("Total kVA", "kVA Apparent", "solid", 1.5, "#64748B"),
        ("Demand 15min kVA", "Demand 15-min kVA", "solid", 2.5, "#3B82F6"),
        ("Demand 15min kW", "Demand 15-min kW", "dot", 1.5, "#22c55e"),
        ("Total kVAr", "kVAr Reactive", "solid", 1.5, None),
    ]:
        if col in df.columns:
            trace_config = {
                "x": df["timestamp"],
                "y": df[col],
                "name": display_name,
                "mode": "lines",
                "line": {"width": width, "dash": dash},
            }
            if color:
                trace_config["line"]["color"] = color
            fig.add_trace(go.Scatter(**trace_config))

    threshold = MIC * demand_warning_pct / 100
    fig.add_hline(
        y=threshold,
        line_dash="dot",
        line_color="orange",
        annotation_text=f"Warning {demand_warning_pct}%",
        annotation_position="bottom right",
    )
    fig.add_hline(
        y=MIC,
        line_dash="dash",
        line_color="red",
        annotation_text=f"MIC {MIC} kVA",
        annotation_position="top right",
    )

    # Shade where 15-min demand (vs MIC unit) exceeds warning threshold
    demand_series = df[demand_col] if demand_col in df.columns else None
    if demand_series is not None:
        in_region = False
        region_start = None
        for ts, flag in zip(df["timestamp"], demand_series >= threshold, strict=False):
            if flag and not in_region:
                region_start = ts
                in_region = True
            elif not flag and in_region:
                fig.add_vrect(
                    x0=region_start,
                    x1=ts,
                    fillcolor="red",
                    opacity=0.10,
                    layer="below",
                    line_width=0,
                )
                in_region = False
        if in_region:
            fig.add_vrect(
                x0=region_start,
                x1=df["timestamp"].iloc[-1],
                fillcolor="red",
                opacity=0.10,
                layer="below",
                line_width=0,
            )

    fig.update_layout(
        xaxis={"title": "Timestamp", "range": [df["timestamp"].iloc[0], df["timestamp"].iloc[-1]]},
        yaxis={"title": "Power (kW / kVA / kVAr)"},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
        hovermode="x unified",
    )
    st.plotly_chart(fig, width="stretch")

    # Energy usage bar chart with resolution selector
    st.markdown("---")
    st.subheader("Energy Usage")
    st.caption(
        f"Interval energy from meter diffs (sample grain {INTERVAL_LABEL}). "
        "Cost uses day/night/peak variable rates + VAT (excludes monthly standing/capacity/PSO)."
    )

    if "kWh" in df.columns:
        resolution_options = [INTERVAL_LABEL, "Daily", "Weekly"]
        resolution = st.radio(
            "Resolution",
            resolution_options,
            index=1,  # default Daily
            horizontal=True,
            key="energy_resolution",
        )

        base = (
            df[["timestamp", "kWh", "cost", "tod"]].copy() if "cost" in df.columns else df[["timestamp", "kWh"]].copy()
        )
        if "cost" not in base.columns:
            base["cost"] = 0.0
            base["tod"] = "day"

        if resolution == INTERVAL_LABEL:
            plot_df = base.copy()
            x_title = "Timestamp"
            y_label = f"kWh per {INTERVAL_LABEL}"
            color_col = "tod"
        elif resolution == "Daily":
            plot_df = (
                base.assign(date=base["timestamp"].dt.date)
                .groupby("date", as_index=False)
                .agg(kWh=("kWh", "sum"), cost=("cost", "sum"))
            )
            plot_df["timestamp"] = pd.to_datetime(plot_df["date"])
            x_title = "Date"
            y_label = "kWh per day"
            color_col = None
        else:  # Weekly
            plot_df = base.copy()
            plot_df["week_start"] = plot_df["timestamp"].dt.to_period("W").apply(lambda p: p.start_time)
            plot_df = plot_df.groupby("week_start", as_index=False).agg(kWh=("kWh", "sum"), cost=("cost", "sum"))
            plot_df["timestamp"] = plot_df["week_start"]
            x_title = "Week Starting"
            y_label = "kWh per week"
            color_col = None

        tod_colors = {"peak": "#EF4444", "day": "#3B82F6", "night": "#8B5CF6"}
        fig_interval = go.Figure()
        if color_col and color_col in plot_df.columns:
            for tod_name, tod_color in tod_colors.items():
                subset = plot_df[plot_df["tod"] == tod_name]
                if subset.empty:
                    continue
                fig_interval.add_trace(
                    go.Bar(
                        x=subset["timestamp"],
                        y=subset["kWh"],
                        name=tod_name.capitalize(),
                        marker_color=tod_color,
                    )
                )
            fig_interval.update_layout(barmode="stack")
        else:
            fig_interval.add_trace(
                go.Bar(
                    x=plot_df["timestamp"],
                    y=plot_df["kWh"],
                    name=y_label,
                    marker_color="#3B82F6",
                )
            )
        fig_interval.add_trace(
            go.Scatter(
                x=plot_df["timestamp"],
                y=plot_df["cost"],
                name="Est. Cost (€)",
                mode="lines",
                line={"color": "#F59E0B", "width": 2},
                yaxis="y2",
            )
        )
        fig_interval.update_layout(
            xaxis={"title": x_title},
            yaxis={"title": f"Energy ({y_label})"},
            yaxis2={"title": "Est. Cost (€)", "overlaying": "y", "side": "right", "showgrid": False},
            hovermode="x unified",
            bargap=0.1,
        )
        st.plotly_chart(fig_interval, use_container_width=True)

        col1, col2, col3, col4, col5 = st.columns(5)
        total_kwh_period = df["kWh"].sum()
        avg_kwh = plot_df["kWh"].mean()
        max_kwh = plot_df["kWh"].max()
        est_cost = float(df["cost"].sum()) if "cost" in df.columns else float(plot_df["cost"].sum())
        max_kwh_time = plot_df.loc[plot_df["kWh"].idxmax(), "timestamp"] if max_kwh > 0 else None
        col1.metric("Total Energy", f"{total_kwh_period:,.1f} kWh")
        col2.metric("Est. Variable Cost", f"€{est_cost:,.2f}")
        col3.metric(f"Avg per {resolution}", f"{avg_kwh:.2f} kWh")
        col4.metric(f"Peak {resolution}", f"{max_kwh:.2f} kWh")
        if resolution == INTERVAL_LABEL:
            col5.metric("Peak At", max_kwh_time.strftime("%Y-%m-%d %H:%M") if max_kwh_time else "N/A")
        else:
            col5.metric("Peak At", max_kwh_time.strftime("%Y-%m-%d") if max_kwh_time else "N/A")

        # TOU split
        if "tod" in df.columns and "cost" in df.columns:
            tou = df.groupby("tod").agg(kWh=("kWh", "sum"), cost=("cost", "sum"))
            t1, t2, t3 = st.columns(3)
            for col, key, label in [
                (t1, "peak", "Peak"),
                (t2, "day", "Day"),
                (t3, "night", "Night"),
            ]:
                if key in tou.index:
                    col.metric(
                        f"{label} kWh / €",
                        f"{tou.loc[key, 'kWh']:,.0f} kWh",
                        delta=f"€{tou.loc[key, 'cost']:,.2f}",
                        delta_color="off",
                    )
    else:
        st.warning("No kWh meter data available.")
    # Hourly Summary Table
    st.markdown("---")
    st.subheader("⏰ Hourly Energy Summary")

    if "Total kW" in df.columns:
        # Add date and hour columns
        df_summary = df.copy()
        df_summary["date"] = df_summary["timestamp"].dt.date
        df_summary["hour"] = df_summary["timestamp"].dt.hour

        # Get list of unique dates for the dropdown
        available_dates = sorted(df_summary["date"].unique())

        # Date selector
        selected_date = st.selectbox(
            "📅 Select Date:",
            options=available_dates,
            format_func=lambda x: x.strftime("%Y-%m-%d (%A)"),
            index=len(available_dates) - 1,  # Default to most recent date
        )

        # Filter data for selected date
        df_day = df_summary[df_summary["date"] == selected_date].copy()

        # Use pre-computed kWh from meter readings
        df_day["kWh_interval"] = df_day["kWh"]

        # Group by hour and calculate hourly statistics
        hourly_stats = (
            df_day.groupby("hour")
            .agg(
                {
                    "kWh_interval": "sum",  # Energy per hour from meter
                    "Total kW": "max",  # Peak demand per hour
                    "Average PF": "mean",  # Average power factor per hour
                    "Total kVA": "max",  # Peak apparent power per hour
                }
            )
            .reset_index()
        )

        # Rename columns for display
        hourly_stats.columns = [
            "Hour",
            "Total Energy (kWh)",
            "Peak Demand (kW)",
            "Avg Power Factor",
            "Peak Apparent (kVA)",
        ]

        # Round values
        hourly_stats["Total Energy (kWh)"] = hourly_stats["Total Energy (kWh)"].round(2)
        hourly_stats["Peak Demand (kW)"] = hourly_stats["Peak Demand (kW)"].round(1)
        hourly_stats["Avg Power Factor"] = hourly_stats["Avg Power Factor"].round(3)
        hourly_stats["Peak Apparent (kVA)"] = hourly_stats["Peak Apparent (kVA)"].round(1)

        # Add % of MIC column
        hourly_stats["Peak % of MIC"] = ((hourly_stats["Peak Demand (kW)"] / MIC) * 100).round(1)

        # Add time period column (Day/Night based on tariff)
        hourly_stats["Period"] = hourly_stats["Hour"].apply(
            lambda h: "Day" if h in INDUSTRIAL_LEU_TARIFF["day_hours"] else "Night"
        )

        # Calculate hourly costs based on Energia Industrial (LEU) tariff
        def calculate_hourly_cost(row):
            kwh = row["Total Energy (kWh)"]
            hour = row["Hour"]

            if kwh == 0:
                return 0.0

            # Determine if day or night
            is_day = hour in INDUSTRIAL_LEU_TARIFF["day_hours"]

            # Energy charges
            energy_cost = kwh * INDUSTRIAL_LEU_TARIFF["energy_rate"]

            # DUoS charges (prorated hourly from monthly)
            duos_standing = INDUSTRIAL_LEU_TARIFF["duos_standing_charge_monthly"] / 30 / 24
            duos_capacity = (
                (
                    INDUSTRIAL_LEU_TARIFF["max_import_capacity_kva"]
                    * INDUSTRIAL_LEU_TARIFF["duos_capacity_charge_per_kva"]
                )
                / 30
                / 24
            )

            # DUoS energy charges based on time of day
            if is_day:
                duos_energy = kwh * INDUSTRIAL_LEU_TARIFF["duos_day_rate"]
            else:
                duos_energy = kwh * INDUSTRIAL_LEU_TARIFF["duos_night_rate"]

            # TUoS charges (convert kWh to MWh)
            mwh = kwh / 1000
            demand_network = mwh * INDUSTRIAL_LEU_TARIFF["demand_network_capacity_per_mwh"]

            if is_day:
                tuos_energy = mwh * INDUSTRIAL_LEU_TARIFF["tuos_day_rate_per_mwh"]
            else:
                tuos_energy = mwh * INDUSTRIAL_LEU_TARIFF["tuos_night_rate_per_mwh"]

            # Supplier capacity charge (prorated hourly)
            supplier_capacity = INDUSTRIAL_LEU_TARIFF["supplier_capacity_charge_monthly"] / 30 / 24

            # Market charges
            capacity_social = kwh * INDUSTRIAL_LEU_TARIFF["capacity_socialisation_charge"]
            imperfections = kwh * INDUSTRIAL_LEU_TARIFF["imperfections_charge"]
            market_op = kwh * INDUSTRIAL_LEU_TARIFF["market_operator_charge"]
            currency_adj = kwh * INDUSTRIAL_LEU_TARIFF["currency_adjustment_charge"]

            # Levies (prorated hourly)
            pso_levy = INDUSTRIAL_LEU_TARIFF["pso_levy_monthly"] / 30 / 24
            eeos = kwh * (INDUSTRIAL_LEU_TARIFF["eeos_charge"] + INDUSTRIAL_LEU_TARIFF["eeos_credit"])

            # Electricity tax
            elec_tax = kwh * INDUSTRIAL_LEU_TARIFF["electricity_tax"]

            # Subtotal before VAT
            subtotal = (
                energy_cost
                + duos_standing
                + duos_capacity
                + duos_energy
                + demand_network
                + tuos_energy
                + supplier_capacity
                + capacity_social
                + imperfections
                + market_op
                + currency_adj
                + pso_levy
                + eeos
                + elec_tax
            )

            # VAT
            vat = subtotal * INDUSTRIAL_LEU_TARIFF["vat_rate"]

            # Total
            total = subtotal + vat

            return round(total, 2)

        hourly_stats["Est Cost (€)"] = hourly_stats.apply(calculate_hourly_cost, axis=1)

        # Add explanation of aggregations
        st.info(
            "ℹ️ **Hourly values:** Total Energy (sum), Peak Demand (max), Avg Power Factor (mean), Peak Apparent (max)"
        )

        # Display summary metrics for selected day
        col1, col2, col3, col4 = st.columns(4)
        total_energy = hourly_stats["Total Energy (kWh)"].sum()
        max_peak = hourly_stats["Peak Demand (kW)"].max()
        day_avg_pf = hourly_stats["Avg Power Factor"].mean()
        total_cost = hourly_stats["Est Cost (€)"].sum()

        col1.metric("Total Energy (Day)", f"{total_energy:.1f} kWh")
        col2.metric("Estimated Day Cost", f"€{total_cost:,.2f}")
        col3.metric("Highest Peak", f"{max_peak:.1f} kW", delta=f"{(max_peak / MIC) * 100:.1f}% of MIC")
        col4.metric("Avg Power Factor", f"{day_avg_pf:.3f}")

        # Display the table with styling
        display_cols = [
            "Hour",
            "Period",
            "Total Energy (kWh)",
            "Peak Demand (kW)",
            "Avg Power Factor",
            "Peak Apparent (kVA)",
            "Peak % of MIC",
            "Est Cost (€)",
        ]

        st.dataframe(
            hourly_stats[display_cols]
            .style.background_gradient(subset=["Peak % of MIC"], cmap="RdYlGn_r", vmin=50, vmax=100)
            .background_gradient(subset=["Avg Power Factor"], cmap="RdYlGn", vmin=0.85, vmax=1.0)
            .format(
                {
                    "Hour": "{:02d}:00",
                    "Total Energy (kWh)": "{:.2f}",
                    "Peak Demand (kW)": "{:.1f}",
                    "Avg Power Factor": "{:.3f}",
                    "Peak Apparent (kVA)": "{:.1f}",
                    "Peak % of MIC": "{:.1f}%",
                    "Est Cost (€)": "€{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

        # Download button for the summary
        csv = hourly_stats.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download Hourly Summary CSV",
            data=csv,
            file_name=f"hourly_energy_summary_{selected_date.strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )

        # Day/night breakdown for selected day
        day_hours = hourly_stats[hourly_stats["Period"] == "Day"]
        night_hours = hourly_stats[hourly_stats["Period"] == "Night"]
        total_day_kwh = day_hours["Total Energy (kWh)"].sum()
        total_night_kwh = night_hours["Total Energy (kWh)"].sum()
        day_pct = (total_day_kwh / total_energy * 100) if total_energy > 0 else 0
        night_pct = (total_night_kwh / total_energy * 100) if total_energy > 0 else 0

        col1, col2 = st.columns(2)
        col1.metric("Day Usage (08:00-23:00)", f"{total_day_kwh:,.1f} kWh", delta=f"{day_pct:.1f}%")
        col2.metric("Night Usage (23:00-08:00)", f"{total_night_kwh:,.1f} kWh", delta=f"{night_pct:.1f}%")

        # Highlight any hours exceeding threshold for selected day
        risk_hours = hourly_stats[hourly_stats["Peak % of MIC"] >= demand_warning_pct]
        if len(risk_hours) > 0:
            st.warning(
                f"⚠️ **{len(risk_hours)} hour(s)** on {selected_date.strftime('%Y-%m-%d')} exceeded {demand_warning_pct}% demand threshold:\n"
                + "\n".join(
                    [
                        f"- {row['Hour']:02d}:00: Peak {row['Peak Demand (kW)']:.1f} kW ({row['Peak % of MIC']:.1f}% of MIC)"
                        for _, row in risk_hours.iterrows()
                    ]
                )
            )
    else:
        st.info("No power data available for hourly summary")
    # Week-over-Week Comparison
    st.markdown("---")
    st.subheader("📊 Week-over-Week Comparison")

    if "Total kW" in df.columns and len(df) >= 7:
        # Add week information
        df_weekly = df.copy()
        df_weekly["date"] = df_weekly["timestamp"].dt.date
        df_weekly["week_start"] = df_weekly["timestamp"].dt.to_period("W").apply(lambda r: r.start_time.date())

        # Calculate weekly statistics
        weekly_stats = df_weekly.groupby("week_start").agg(
            {
                "Total kW": ["mean", "max"],
                "Average PF": "mean" if "Average PF" in df_weekly.columns else lambda x: None,
            }
        )

        # Flatten column names
        weekly_stats.columns = ["_".join(col).strip() if col[1] else col[0] for col in weekly_stats.columns.values]

        # Use pre-computed kWh from meter readings
        df_weekly["kWh_interval"] = df_weekly["kWh"]

        weekly_energy = df_weekly.groupby("week_start")["kWh_interval"].sum().reset_index()
        weekly_energy.columns = ["week_start", "Total_kWh"]

        # Merge energy data
        weekly_stats = weekly_stats.reset_index()
        weekly_stats = weekly_stats.merge(weekly_energy, on="week_start", how="left")

        # Get last two complete weeks if available
        if len(weekly_stats) >= 2:
            current_week = weekly_stats.iloc[-1]
            previous_week = weekly_stats.iloc[-2]

            # Calculate changes
            energy_change = (
                ((current_week["Total_kWh"] - previous_week["Total_kWh"]) / previous_week["Total_kWh"] * 100)
                if previous_week["Total_kWh"] > 0
                else 0
            )
            avg_kw_change = (
                (
                    (current_week["Total kW_mean"] - previous_week["Total kW_mean"])
                    / previous_week["Total kW_mean"]
                    * 100
                )
                if previous_week["Total kW_mean"] > 0
                else 0
            )
            peak_kw_change = (
                ((current_week["Total kW_max"] - previous_week["Total kW_max"]) / previous_week["Total kW_max"] * 100)
                if previous_week["Total kW_max"] > 0
                else 0
            )

            # Display comparison metrics
            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Energy",
                f"{current_week['Total_kWh']:.1f} kWh",
                delta=f"{energy_change:+.1f}%",
                delta_color="inverse",  # Red for increase (more energy used)
            )

            col2.metric(
                "Average Load",
                f"{current_week['Total kW_mean']:.1f} kW",
                delta=f"{avg_kw_change:+.1f}%",
                delta_color="inverse",
            )

            col3.metric(
                "Peak Demand",
                f"{current_week['Total kW_max']:.1f} kW",
                delta=f"{peak_kw_change:+.1f}%",
                delta_color="inverse",
            )

            if (
                "Average PF_mean" in current_week.index
                and pd.notna(current_week["Average PF_mean"])
                and pd.notna(previous_week["Average PF_mean"])
            ):
                pf_change = (
                    (
                        (current_week["Average PF_mean"] - previous_week["Average PF_mean"])
                        / previous_week["Average PF_mean"]
                        * 100
                    )
                    if previous_week["Average PF_mean"] > 0
                    else 0
                )
                col4.metric(
                    "Avg Power Factor",
                    f"{current_week['Average PF_mean']:.3f}",
                    delta=f"{pf_change:+.1f}%",
                    delta_color="normal",  # Green for increase (better PF)
                )
            else:
                col4.metric("Avg Power Factor", "N/A")

            # Week labels
            st.markdown(f"""
            **Current Week:** {current_week["week_start"]} to {current_week["week_start"] + pd.Timedelta(days=6)}
            **Previous Week:** {previous_week["week_start"]} to {previous_week["week_start"] + pd.Timedelta(days=6)}
            """)

            # Side-by-side bar chart comparison
            st.markdown("### Weekly Comparison Chart")

            comparison_data = pd.DataFrame(
                {
                    "Metric": ["Total Energy (kWh)", "Avg Load (kW)", "Peak Demand (kW)"],
                    "Previous Week": [
                        previous_week["Total_kWh"],
                        previous_week["Total kW_mean"],
                        previous_week["Total kW_max"],
                    ],
                    "Current Week": [
                        current_week["Total_kWh"],
                        current_week["Total kW_mean"],
                        current_week["Total kW_max"],
                    ],
                }
            )

            fig_comparison = go.Figure()

            fig_comparison.add_trace(
                go.Bar(
                    name="Previous Week",
                    x=comparison_data["Metric"],
                    y=comparison_data["Previous Week"],
                    marker_color="#94A3B8",
                    text=comparison_data["Previous Week"].round(1),
                    textposition="outside",
                )
            )

            fig_comparison.add_trace(
                go.Bar(
                    name="Current Week",
                    x=comparison_data["Metric"],
                    y=comparison_data["Current Week"],
                    marker_color="#3B82F6",
                    text=comparison_data["Current Week"].round(1),
                    textposition="outside",
                )
            )

            fig_comparison.update_layout(
                barmode="group",
                xaxis_title="",
                yaxis_title="Value",
                legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
                height=400,
            )

            st.plotly_chart(fig_comparison, width="stretch")

            if abs(energy_change) > 10 or abs(peak_kw_change) > 5:
                st.caption(f"WoW: energy {energy_change:+.1f}%, peak demand {peak_kw_change:+.1f}%")

        elif len(weekly_stats) == 1:
            st.info("Need at least 2 weeks of data for week-over-week comparison")
        else:
            st.info("Not enough data for weekly comparison")
    else:
        st.info("Need at least 7 days of data for week-over-week comparison")

    # Cumulative Energy Consumption
    st.markdown("---")
    st.markdown("### Cumulative Energy Consumption")

    if "kWh" in df.columns:
        df_cumulative = df.copy()
        df_cumulative["Period Cumulative kWh"] = df_cumulative["kWh"].cumsum()
        df_cumulative["date"] = df_cumulative["timestamp"].dt.date
        daily_kwh = df_cumulative.groupby("date", as_index=False)["kWh"].sum()
        daily_kwh["timestamp"] = pd.to_datetime(daily_kwh["date"])

        fig_cumulative = go.Figure()
        fig_cumulative.add_trace(
            go.Bar(
                x=daily_kwh["timestamp"],
                y=daily_kwh["kWh"],
                name="Daily kWh",
                marker_color="rgba(34, 197, 94, 0.4)",
                yaxis="y2",
            )
        )
        fig_cumulative.add_trace(
            go.Scatter(
                x=df_cumulative["timestamp"],
                y=df_cumulative["Period Cumulative kWh"],
                name="Period Cumulative kWh",
                fill="tozeroy",
                line={"color": "#3B82F6", "width": 2},
            )
        )
        if "Meter Cumulative kWh" in df_cumulative.columns:
            meter = df_cumulative["Meter Cumulative kWh"]
            # Offset meter series to start at 0 for visual compare with period cumsum
            fig_cumulative.add_trace(
                go.Scatter(
                    x=df_cumulative["timestamp"],
                    y=meter - meter.iloc[0],
                    name="Meter Delta (from period start)",
                    line={"color": "#F59E0B", "width": 2, "dash": "dot"},
                )
            )

        fig_cumulative.update_layout(
            xaxis={"title": "Date", "range": [df["timestamp"].iloc[0], df["timestamp"].iloc[-1]]},
            yaxis={"title": "Cumulative Energy (kWh)"},
            yaxis2={"title": "Daily Energy (kWh)", "overlaying": "y", "side": "right", "showgrid": False},
            height=350,
            hovermode="x unified",
            bargap=0.1,
        )
        st.plotly_chart(fig_cumulative, use_container_width=True)

        total_kwh_cum = df_cumulative["Period Cumulative kWh"].iloc[-1]
        days_elapsed = (df["timestamp"].max() - df["timestamp"].min()).days
        avg_daily_kwh = total_kwh_cum / days_elapsed if days_elapsed > 0 else 0
        est_total_cost = float(df["cost"].sum()) if "cost" in df.columns else 0.0
        avg_daily_cost = est_total_cost / days_elapsed if days_elapsed > 0 else 0.0

        today_date = datetime.now(UTC).date()
        days_in_month = calendar.monthrange(today_date.year, today_date.month)[1]
        days_remaining = days_in_month - today_date.day
        projected_kwh = total_kwh_cum + (avg_daily_kwh * days_remaining)
        projected_cost = est_total_cost + (avg_daily_cost * days_remaining)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Energy", f"{total_kwh_cum:,.0f} kWh")
        col2.metric("Est. Cost to Date", f"€{est_total_cost:,.2f}")
        col3.metric("Avg Daily", f"{avg_daily_kwh:,.0f} kWh/day")
        col4.metric(
            "Projected Month-End",
            f"€{projected_cost:,.2f}",
            delta=f"{projected_kwh:,.0f} kWh",
            delta_color="off",
        )
    # Heatmap calendar view
    st.markdown("---")
    st.markdown("### 🗓️ Daily Energy Heatmap")
    if "kWh" in df.columns:
        df_cal = df[["timestamp", "kWh"]].copy()
        df_cal["date"] = df_cal["timestamp"].dt.date
        daily_cal = df_cal.groupby("date", as_index=False)["kWh"].sum()
        daily_cal["date"] = pd.to_datetime(daily_cal["date"])
        daily_cal["weekday"] = daily_cal["date"].dt.weekday
        daily_cal["week"] = daily_cal["date"].dt.isocalendar().week.astype(int)
        daily_cal["day_label"] = daily_cal["date"].dt.strftime("%d")

        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

        fig_heat = go.Figure(
            go.Heatmap(
                x=daily_cal["week"],
                y=daily_cal["weekday"],
                z=daily_cal["kWh"],
                text=daily_cal["day_label"],
                texttemplate="%{text}",
                colorscale=[[0, "#1e3a5f"], [0.5, "#3B82F6"], [1, "#EF4444"]],
                colorbar={"title": "kWh"},
                hovertemplate="Week %{x}<br>%{text}<br>%{z:.0f} kWh<extra></extra>",
            )
        )
        fig_heat.update_layout(
            yaxis={"tickvals": list(range(7)), "ticktext": day_names, "autorange": "reversed"},
            xaxis={"title": "Week Number", "dtick": 1},
            height=250,
            margin={"l": 50, "r": 10, "t": 10, "b": 40},
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    if "Total kW" in df.columns:
        st.markdown("---")
        st.markdown("## Peak Demand Analysis")

        st.subheader(f"Hourly peak demand vs MIC (15-min avg {mic_unit})")
        if "hour" not in df.columns:
            df["hour"] = df["timestamp"].dt.hour
        hourly_peak = df.groupby("hour")[demand_col].max().reset_index()
        peak_label = f"Peak {mic_unit}"
        hourly_peak.columns = ["Hour", peak_label]
        hourly_peak["Status"] = hourly_peak[peak_label].apply(
            lambda v: "Over Warning" if v >= MIC * demand_warning_pct / 100 else "Normal"
        )
        fig3 = px.bar(
            hourly_peak,
            x="Hour",
            y=peak_label,
            color="Status",
            color_discrete_map={"Over Warning": "#EF4444", "Normal": "#3B82F6"},
        )
        fig3.add_hline(y=MIC, line_dash="dot", line_color="red", annotation_text=f"MIC {MIC} kVA")
        fig3.add_hline(
            y=MIC * demand_warning_pct / 100,
            line_dash="dot",
            line_color="orange",
            annotation_text=f"Warning {demand_warning_pct}%",
        )
        fig3.update_layout(
            xaxis={"title": "Hour of Day", "dtick": 1},
            yaxis={"title": peak_label, "range": [0, MIC * 1.15], "dtick": 50},
            legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
        )
        st.plotly_chart(fig3, width="stretch")

        with st.expander("Load profiles & duration curve", expanded=False):

            # Add time-based columns
            df_profile = df.copy()
            df_profile["hour"] = df_profile["timestamp"].dt.hour
            df_profile["day_of_week"] = df_profile["timestamp"].dt.dayofweek
            df_profile["day_name"] = df_profile["timestamp"].dt.day_name()
            df_profile["is_weekend"] = df_profile["day_of_week"].isin([5, 6])

            # 1. Average Hourly Load Profile (24-hour pattern)
            st.markdown("### 📈 24-Hour Load Profile")

            hourly_avg = df_profile.groupby("hour")["Total kW"].agg(["mean", "min", "max"]).reset_index()

            fig_hourly = go.Figure()

            # Add shaded area for min-max range
            fig_hourly.add_trace(
                go.Scatter(
                    x=hourly_avg["hour"],
                    y=hourly_avg["max"],
                    fill=None,
                    mode="lines",
                    line={"color": "rgba(59, 130, 246, 0.1)"},
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

            fig_hourly.add_trace(
                go.Scatter(
                    x=hourly_avg["hour"],
                    y=hourly_avg["min"],
                    fill="tonexty",
                    mode="lines",
                    line={"color": "rgba(59, 130, 246, 0.1)"},
                    fillcolor="rgba(59, 130, 246, 0.2)",
                    name="Min-Max Range",
                )
            )

            # Average line
            fig_hourly.add_trace(
                go.Scatter(
                    x=hourly_avg["hour"],
                    y=hourly_avg["mean"],
                    mode="lines+markers",
                    name="Average Load",
                    line={"color": "#3B82F6", "width": 3},
                    marker={"size": 6},
                )
            )

            # Add peak/off-peak background shading
            # Day hours: 8-23, Night hours: 23-8
            fig_hourly.add_vrect(
                x0=8,
                x1=23,
                fillcolor="rgba(255, 200, 0, 0.1)",
                layer="below",
                line_width=0,
                annotation_text="Day Rate (08:00-23:00)",
                annotation_position="top left",
            )

            fig_hourly.add_vrect(
                x0=23,
                x1=24,
                fillcolor="rgba(59, 130, 246, 0.1)",
                layer="below",
                line_width=0,
            )

            fig_hourly.add_vrect(
                x0=0,
                x1=8,
                fillcolor="rgba(59, 130, 246, 0.1)",
                layer="below",
                line_width=0,
                annotation_text="Night Rate (23:00-08:00)",
                annotation_position="top right",
            )

            fig_hourly.update_layout(
                xaxis={
                    "title": "Hour of Day",
                    "dtick": 1,
                    "range": [-0.5, 23.5],
                },
                yaxis={"title": "Power (kW)"},
                hovermode="x unified",
                height=400,
                legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
            )

            st.plotly_chart(fig_hourly, width="stretch")

            # Show key insights
            peak_hour = hourly_avg.loc[hourly_avg["mean"].idxmax(), "hour"]
            peak_load = hourly_avg["mean"].max()
            min_hour = hourly_avg.loc[hourly_avg["mean"].idxmin(), "hour"]
            min_load = hourly_avg["mean"].min()

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Peak Hour", f"{int(peak_hour):02d}:00")
            col2.metric("Peak Load", f"{peak_load:.1f} kW")
            col3.metric("Minimum Hour", f"{int(min_hour):02d}:00")
            col4.metric("Minimum Load", f"{min_load:.1f} kW")

            # 2. Weekday vs Weekend Comparison
            st.markdown("---")
            st.markdown("### 📊 Weekday vs Weekend Pattern")

            weekday_profile = df_profile[~df_profile["is_weekend"]].groupby("hour")["Total kW"].mean().reset_index()
            weekend_profile = df_profile[df_profile["is_weekend"]].groupby("hour")["Total kW"].mean().reset_index()

            fig_week = go.Figure()

            fig_week.add_trace(
                go.Scatter(
                    x=weekday_profile["hour"],
                    y=weekday_profile["Total kW"],
                    mode="lines+markers",
                    name="Weekday Average",
                    line={"color": "#3B82F6", "width": 3},
                    marker={"size": 6},
                )
            )

            if len(weekend_profile) > 0:
                fig_week.add_trace(
                    go.Scatter(
                        x=weekend_profile["hour"],
                        y=weekend_profile["Total kW"],
                        mode="lines+markers",
                        name="Weekend Average",
                        line={"color": "#10B981", "width": 3, "dash": "dash"},
                        marker={"size": 6},
                    )
                )

            fig_week.update_layout(
                xaxis={"title": "Hour of Day", "dtick": 1},
                yaxis={"title": "Power (kW)"},
                hovermode="x unified",
                height=400,
                legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
            )

            st.plotly_chart(fig_week, width="stretch")

            # Comparison metrics
            weekday_avg = df_profile[~df_profile["is_weekend"]]["Total kW"].mean()
            weekend_avg = df_profile[df_profile["is_weekend"]]["Total kW"].mean()

            col1, col2, col3 = st.columns(3)
            col1.metric("Avg Weekday Load", f"{weekday_avg:.1f} kW")
            col2.metric("Avg Weekend Load", f"{weekend_avg:.1f} kW")
            if weekend_avg > 0:
                diff_pct = ((weekday_avg - weekend_avg) / weekend_avg) * 100
                col3.metric("Weekday vs Weekend", f"{diff_pct:+.1f}%")

            # 3. Day-of-Week Breakdown
            st.markdown("---")
            st.markdown("### 📅 Load by Day of Week")

            day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

            fig_daily = go.Figure()

            # Add box plot for each day of week
            for day in day_order:
                day_data = df_profile[df_profile["day_name"] == day]["Total kW"]
                is_weekend = day in ["Saturday", "Sunday"]

                fig_daily.add_trace(
                    go.Box(
                        y=day_data,
                        name=day,
                        marker_color="#10B981" if is_weekend else "#3B82F6",
                        boxmean="sd",  # Show mean and standard deviation
                    )
                )

            fig_daily.update_layout(
                xaxis={"title": "Day of Week"},
                yaxis={"title": "Power (kW)"},
                height=450,
                showlegend=False,
            )

            st.plotly_chart(fig_daily, width="stretch")

            # Load Duration Curve
            st.markdown("---")
            st.markdown("### 📊 Load Duration Curve")
            st.markdown("Shows what percentage of time the facility operates at each power level.")

            # Sort kW values in descending order
            kw_sorted = df["Total kW"].sort_values(ascending=False).reset_index(drop=True)
            kw_sorted_pct = (kw_sorted.index / len(kw_sorted)) * 100

            fig_duration = go.Figure()

            fig_duration.add_trace(
                go.Scatter(
                    x=kw_sorted_pct,
                    y=kw_sorted,
                    name="Load",
                    fill="tozeroy",
                    line={"color": "#3B82F6", "width": 2},
                )
            )

            # Add MIC line
            fig_duration.add_hline(
                y=MIC,
                line_dash="dash",
                line_color="red",
                annotation_text=f"MIC ({MIC} kW)",
                annotation_position="right",
            )

            # Add quartile markers
            q1 = kw_sorted.quantile(0.75)  # 25% of time above this
            q2 = kw_sorted.quantile(0.50)  # 50% of time above this (median)
            q3 = kw_sorted.quantile(0.25)  # 75% of time above this

            fig_duration.add_hline(y=q1, line_dash="dot", line_color="gray", opacity=0.5)
            fig_duration.add_hline(y=q2, line_dash="dot", line_color="gray", opacity=0.5)
            fig_duration.add_hline(y=q3, line_dash="dot", line_color="gray", opacity=0.5)

            fig_duration.update_layout(
                xaxis={"title": "Percent of Time (%)", "range": [0, 100]},
                yaxis={"title": "Power (kW)"},
                height=400,
                hovermode="closest",
            )

            st.plotly_chart(fig_duration, use_container_width=True)

            # Show key metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Peak Load", f"{kw_sorted.max():.1f} kW")
            with col2:
                st.metric("75th %ile", f"{q1:.1f} kW", help="25% of time above this level")
            with col3:
                st.metric("Median Load", f"{q2:.1f} kW", help="50% of time above this level")
            with col4:
                st.metric("Base Load", f"{kw_sorted.min():.1f} kW")

    else:
        st.info("Total kW data not available for demand/load analysis.")

# ── Tab 2: Power Factor & Quality ─────────────────────────────────────────────
with tab2:
    st.subheader("Power Factor")
    if "Average PF" in df.columns:
        fig_pf = go.Figure()
        fig_pf.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df["Average PF"],
                name="Average PF",
                mode="lines",
                line={"color": "#3B82F6", "width": 2},
            )
        )
        fig_pf.add_hline(
            y=pf_target,
            line_dash="dash",
            line_color="orange",
            annotation_text=f"Target {pf_target:.2f}",
        )
        fig_pf.update_layout(
            xaxis={"title": "Timestamp"},
            yaxis={"title": "Power Factor", "range": [0.7, 1.05]},
            hovermode="x unified",
            height=350,
        )
        st.plotly_chart(fig_pf, use_container_width=True)

        below = (df["Average PF"] < pf_target).sum()
        total_pts = df["Average PF"].notna().sum()
        below_pct = (below / total_pts * 100) if total_pts else 0
        c1, c2, c3 = st.columns(3)
        c1.metric("Avg PF", f"{avg_pf:.3f}" if avg_pf else "N/A")
        c2.metric("Intervals Below Target", f"{below:,} ({below_pct:.1f}%)")
        c3.metric("PF Target", f"{pf_target:.2f}")

        st.markdown("---")
        st.subheader("PF Correction Estimate")
        avg_kw = float(df["Total kW"].mean()) if "Total kW" in df.columns else None
        if avg_kw is not None and avg_pf is not None:
            kvar_req = calculate_capacitor_kvar_required(avg_kw, float(avg_pf), float(pf_target))
            kva_red = calculate_kva_reduction(avg_kw, float(avg_pf), float(pf_target))
            kva_before = avg_kw / avg_pf if avg_pf > 0 else None
            kva_after = avg_kw / pf_target if pf_target > 0 else None
            monthly = (
                calculate_monthly_capacity_savings(kva_before, kva_after, INDUSTRIAL_LEU_TARIFF)
                if kva_before is not None and kva_after is not None
                else None
            )
            pc1, pc2, pc3, pc4 = st.columns(4)
            pc1.metric("Avg Load", f"{avg_kw:.1f} kW")
            pc2.metric("kVAr to Target", f"{kvar_req:.1f}" if kvar_req is not None else "N/A")
            pc3.metric("kVA Reduction", f"{kva_red:.1f}" if kva_red is not None else "N/A")
            pc4.metric(
                "Est. Monthly Capacity Save",
                f"€{monthly:,.0f}" if monthly is not None else "N/A",
            )
            st.caption("Estimate from period averages and Industrial LEU capacity charges — not a site survey.")
        else:
            st.info("Need Total kW and Average PF for correction estimate.")
    else:
        st.info("Average PF not available in loaded data.")

    st.markdown("---")
    st.subheader("Apparent / reactive energy (period)")
    e1, e2, e3 = st.columns(3)
    e1.metric("Active energy", f"{total_kwh:,.0f} kWh" if total_kwh is not None else "N/A")
    if "Meter Cumulative kVAh" in df.columns:
        kvah = float(df["Meter Cumulative kVAh"].iloc[-1] - df["Meter Cumulative kVAh"].iloc[0])
        e2.metric("Apparent energy", f"{max(kvah, 0):,.0f} kVAh")
    else:
        e2.metric("Apparent energy", "N/A")
    if "Meter Cumulative kVArh" in df.columns:
        kvarh = float(df["Meter Cumulative kVArh"].iloc[-1] - df["Meter Cumulative kVArh"].iloc[0])
        e3.metric("Reactive energy", f"{max(kvarh, 0):,.0f} kVArh")
    else:
        e3.metric("Reactive energy", "N/A")

    st.markdown("---")
    st.subheader("Phase balance")
    phase_names = {
        "current": ["Current I1", "Current I2", "Current I3"],
        "voltage": ["Voltage V1N", "Voltage V2N", "Voltage V3N"],
        "power": ["kW1", "kW2", "kW3"],
    }
    phase_tabs = st.tabs(["Current", "Voltage", "Power"])
    for tab, key in zip(phase_tabs, ["current", "voltage", "power"], strict=True):
        with tab:
            names = phase_names[key]
            pdata = raw[raw["name"].isin(names)].copy()
            if pdata.empty:
                st.info(f"No {' / '.join(names)} in loaded data.")
                continue
            wide = (
                pdata.groupby(["timestamp", "name"])["value"]
                .mean()
                .reset_index()
                .pivot(index="timestamp", columns="name", values="value")
                .sort_index()
            )
            fig_ph = go.Figure()
            for col in names:
                if col in wide.columns:
                    fig_ph.add_trace(go.Scatter(x=wide.index, y=wide[col], name=col, mode="lines"))
            fig_ph.update_layout(hovermode="x unified", height=320, legend={"orientation": "h"})
            st.plotly_chart(fig_ph, use_container_width=True)
            avgs = {c: wide[c].mean() for c in names if c in wide.columns}
            if len(avgs) == 3:
                mean_v = sum(avgs.values()) / 3
                if mean_v > 0:
                    imb = max(abs(v - mean_v) / mean_v * 100 for v in avgs.values())
                    st.caption(
                        f"Avg imbalance vs mean: {imb:.1f}% — " + ", ".join(f"{k}={v:.1f}" for k, v in avgs.items())
                    )

    st.markdown("---")
    st.header("🔬 Power Quality — Total Harmonic Distortion")
    st.markdown("""
    High THD fries electronics and overheats transformers. IEEE 519 recommends
    **voltage THD < 5%** and **current THD < 8%** for general systems.
    Values above these thresholds indicate poor power quality that can cause
    equipment damage, nuisance tripping, and increased losses.
    """)

    # THD register names
    THD_VOLTAGE = ["THD Voltage V1N", "THD Voltage V2N", "THD Voltage V3N"]
    THD_VOLTAGE_LL = ["THD Voltage V12", "THD Voltage V23", "THD Voltage V31"]
    THD_CURRENT = ["THD Current I1", "THD Current I2", "THD Current I3"]
    ALL_THD = THD_VOLTAGE + THD_VOLTAGE_LL + THD_CURRENT

    # Filter raw data for THD registers
    thd_data = raw[raw["name"].isin(ALL_THD)].copy()

    if thd_data.empty:
        st.warning(
            "No THD data found in current dataset. "
            "Try clicking **Refresh Data** in the sidebar to reload — "
            "THD registers (30124–30140) may have been added after the data was cached."
        )
    else:
        # Timestamps already parsed as datetime in raw — no conversion needed

        # Pivot to wide format
        thd_pivot = (
            thd_data.groupby(["timestamp", "name"])["value"]
            .mean()
            .reset_index()
            .pivot(index="timestamp", columns="name", values="value")
            .sort_index()
        )
        thd_pivot.columns.name = None

        # ── Radar/Spider Chart ───────────────────────────────────────────────
        st.subheader("🕸️ THD Radar — Phase Comparison")
        st.caption("Spot asymmetric distortion across phases at a glance")

        # Calculate averages for radar
        radar_metrics = THD_VOLTAGE + THD_CURRENT
        radar_available = [m for m in radar_metrics if m in thd_pivot.columns]

        if radar_available:
            avg_thd = thd_pivot[radar_available].mean()
            # Short labels for radar
            radar_labels = {
                "THD Voltage V1N": "V1",
                "THD Voltage V2N": "V2",
                "THD Voltage V3N": "V3",
                "THD Current I1": "I1",
                "THD Current I2": "I2",
                "THD Current I3": "I3",
            }
            labels = [radar_labels.get(m, m) for m in radar_available]
            values = [avg_thd[m] for m in radar_available]
            # Close the polygon
            labels_closed = labels + [labels[0]]
            values_closed = values + [values[0]]

            fig_radar = go.Figure()
            fig_radar.add_trace(
                go.Scatterpolar(
                    r=values_closed,
                    theta=labels_closed,
                    fill="toself",
                    fillcolor="rgba(59, 130, 246, 0.2)",
                    line={"color": "#3B82F6", "width": 2},
                    name="Avg THD %",
                )
            )

            # Add threshold rings
            voltage_limit = 5.0
            current_limit = 8.0
            max_val = max(max(values), current_limit) * 1.2

            fig_radar.add_trace(
                go.Scatterpolar(
                    r=[voltage_limit] * (len(labels_closed)),
                    theta=labels_closed,
                    mode="lines",
                    line={"color": "#F59E0B", "dash": "dash", "width": 1},
                    name=f"Voltage limit ({voltage_limit}%)",
                )
            )
            fig_radar.add_trace(
                go.Scatterpolar(
                    r=[current_limit] * (len(labels_closed)),
                    theta=labels_closed,
                    mode="lines",
                    line={"color": "#EF4444", "dash": "dash", "width": 1},
                    name=f"Current limit ({current_limit}%)",
                )
            )

            fig_radar.update_layout(
                polar={"radialaxis": {"visible": True, "range": [0, max_val], "ticksuffix": "%"}},
                height=400,
                legend={"orientation": "h", "yanchor": "bottom", "y": -0.15, "xanchor": "center", "x": 0.5},
            )
            st.plotly_chart(fig_radar, use_container_width=True)

            st.caption(
                "**I1/I2/I3** are the currents on each of the three phases (L1/L2/L3); "
                "**V1/V2/V3** are the phase-to-neutral voltages. "
                "Each spoke represents a phase. A perfectly balanced system would show a symmetrical shape. "
                "Spikes reaching the red (voltage) or orange (current) dashed rings indicate IEEE 519 limit breaches. "
                "A lopsided shape means one phase has worse distortion — check loads on that phase "
                "(e.g. VFDs, LED drivers, or switch-mode power supplies unevenly distributed)."
            )

            # Summary KPIs
            rc1, rc2, rc3 = st.columns(3)
            v_thd_cols = [c for c in THD_VOLTAGE if c in thd_pivot.columns]
            i_thd_cols = [c for c in THD_CURRENT if c in thd_pivot.columns]
            avg_v_thd = thd_pivot[v_thd_cols].mean().mean() if v_thd_cols else 0
            avg_i_thd = thd_pivot[i_thd_cols].mean().mean() if i_thd_cols else 0
            max_v_thd = thd_pivot[v_thd_cols].max().max() if v_thd_cols else 0
            rc1.metric(
                "Avg Voltage THD",
                f"{avg_v_thd:.2f}%",
                delta="OK" if avg_v_thd < 5 else "HIGH",
                delta_color="normal" if avg_v_thd < 5 else "inverse",
            )
            rc2.metric(
                "Avg Current THD",
                f"{avg_i_thd:.2f}%",
                delta="OK" if avg_i_thd < 8 else "HIGH",
                delta_color="normal" if avg_i_thd < 8 else "inverse",
            )
            rc3.metric(
                "Peak Voltage THD",
                f"{max_v_thd:.2f}%",
                delta="OK" if max_v_thd < 5 else "HIGH",
                delta_color="normal" if max_v_thd < 5 else "inverse",
            )
        else:
            st.info("Not enough THD metrics for radar chart")

        # ── THD Time Series ──────────────────────────────────────────────────
        st.markdown("---")
        st.subheader("📈 THD Over Time")

        thd_chart_type = st.radio("Show", ["Voltage THD", "Current THD", "All"], horizontal=True, key="thd_chart_type")

        if thd_chart_type == "Voltage THD":
            chart_cols = [c for c in THD_VOLTAGE if c in thd_pivot.columns]
        elif thd_chart_type == "Current THD":
            chart_cols = [c for c in THD_CURRENT if c in thd_pivot.columns]
        else:
            chart_cols = [c for c in THD_VOLTAGE + THD_CURRENT if c in thd_pivot.columns]

        if chart_cols:
            fig_thd_ts = go.Figure()
            colors = {
                "V1N": "#3B82F6",
                "V2N": "#22c55e",
                "V3N": "#F59E0B",
                "I1": "#EF4444",
                "I2": "#8B5CF6",
                "I3": "#EC4899",
            }
            for col in chart_cols:
                short = col.replace("THD Voltage ", "").replace("THD Current ", "")
                fig_thd_ts.add_trace(
                    go.Scatter(
                        x=thd_pivot.index,
                        y=thd_pivot[col],
                        name=col,
                        mode="lines",
                        line={"width": 1.5, "color": colors.get(short)},
                    )
                )
            # Add limit lines
            if thd_chart_type != "Current THD":
                fig_thd_ts.add_hline(y=5, line_dash="dash", line_color="#F59E0B", annotation_text="Voltage limit 5%")
            if thd_chart_type != "Voltage THD":
                fig_thd_ts.add_hline(y=8, line_dash="dash", line_color="#EF4444", annotation_text="Current limit 8%")
            fig_thd_ts.update_layout(
                xaxis_title="Timestamp",
                yaxis_title="THD (%)",
                hovermode="x unified",
                height=350,
            )
            st.plotly_chart(fig_thd_ts, use_container_width=True)

        # ── Styled Data Table ────────────────────────────────────────────────
        st.markdown("---")
        st.subheader("📋 THD Register Data")

        available_thd = [c for c in ALL_THD if c in thd_pivot.columns]
        if available_thd:
            # Resample to hourly averages for readable table
            thd_table = thd_pivot[available_thd].resample("h").mean().dropna(how="all")

            if not thd_table.empty:
                # Rename columns to shorter labels
                short_names = {
                    "THD Voltage V1N": "V1N %",
                    "THD Voltage V2N": "V2N %",
                    "THD Voltage V3N": "V3N %",
                    "THD Voltage V12": "V12 %",
                    "THD Voltage V23": "V23 %",
                    "THD Voltage V31": "V31 %",
                    "THD Current I1": "I1 %",
                    "THD Current I2": "I2 %",
                    "THD Current I3": "I3 %",
                }
                thd_display = thd_table.rename(columns=short_names)
                thd_display.index = thd_display.index.strftime("%Y-%m-%d %H:%M")
                thd_display.index.name = "Timestamp"

                # Style with gradient — high values turn red
                styled = thd_display.style.background_gradient(
                    cmap="RdYlGn_r",  # Red=high (bad), Green=low (good)
                    vmin=0,
                    vmax=10,
                ).format("{:.2f}")

                st.dataframe(styled, use_container_width=True, height=400)

                # Download
                csv_thd = thd_display.to_csv()
                st.download_button(
                    "📥 Download THD Data",
                    data=csv_thd,
                    file_name=f"thd_{start_date}_{end_date}.csv",
                    mime="text/csv",
                )
            else:
                st.info("No hourly THD data available for the selected period")
        else:
            st.info("No THD columns found in data")


# ── Tab 3: Meter & Bill ───────────────────────────────────────────────────────
with tab3:
    st.header("📋 Meter Reads - Bill Reconciliation")
    st.markdown("Daily consumption breakdown matching your Energia bill format")

    # Calculate daily consumption split by day/night periods
    # Day period: 08:00 - 23:00 (15 hours)
    # Night period: 23:00 - 08:00 (9 hours)

    df_meter = df.copy()
    df_meter["date"] = df_meter["timestamp"].dt.date
    df_meter["hour"] = df_meter["timestamp"].dt.hour

    # Classify as day or night
    # Day: 8-22 (hours 8 through 22, which is 08:00-23:00)
    # Night: 23-7 (hours 23 through 7, which is 23:00-08:00)
    df_meter["period"] = df_meter["hour"].apply(lambda h: "Day" if 8 <= h < 23 else "Night")

    # kWh already computed from meter readings in the pivoted df

    # Group by date and period
    daily_summary = df_meter.groupby(["date", "period"])["kWh"].sum().unstack(fill_value=0)

    # Ensure both columns exist
    if "Day" not in daily_summary.columns:
        daily_summary["Day"] = 0
    if "Night" not in daily_summary.columns:
        daily_summary["Night"] = 0

    # Calculate totals
    daily_summary["Total"] = daily_summary["Day"] + daily_summary["Night"]

    # Reset index and format
    daily_summary = daily_summary.reset_index()
    daily_summary["Date"] = pd.to_datetime(daily_summary["date"])
    daily_summary["Day_Num"] = daily_summary["Date"].dt.day

    # Display date range
    meter_start_date = daily_summary["Date"].min()
    meter_end_date = daily_summary["Date"].max()

    st.markdown(
        f"### Meter Readings Apply From {meter_start_date.strftime('%Y-%m-%d')} to {meter_end_date.strftime('%Y-%m-%d')}"
    )

    # Create display table
    display_df = pd.DataFrame(
        {
            "Date": [f"Day {d}" for d in daily_summary["Day_Num"]],
            "Day Units\n08:00 - 23:00": daily_summary["Day"].round(2),
            "Night Units\n23:00 - 08:00": daily_summary["Night"].round(2),
            "Total Units": daily_summary["Total"].round(2),
        }
    )

    # Add totals row
    totals_row = pd.DataFrame(
        {
            "Date": ["Totals"],
            "Day Units\n08:00 - 23:00": [daily_summary["Day"].sum()],
            "Night Units\n23:00 - 08:00": [daily_summary["Night"].sum()],
            "Total Units": [daily_summary["Total"].sum()],
        }
    )

    display_df = pd.concat([display_df, totals_row], ignore_index=True)

    # Display table
    st.dataframe(
        display_df,
        hide_index=True,
        use_container_width=True,
        height=600,
    )

    # Calculate and display footer metrics
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        total_kwh = daily_summary["Total"].sum()
        st.metric("Total billed units for this period", f"{total_kwh:,.2f} kWh")

    with col2:
        avg_pf = df["Average PF"].mean() if "Average PF" in df.columns else 0.0
        st.metric("Average Power Factor", f"{avg_pf:.2f}")

    with col3:
        # Calculate 15-min kVA maximum demand
        if "Total kVA" in df.columns:
            max_kva = df["Total kVA"].max()
            st.metric("15 min kVA Maximum Demand", f"{max_kva:.0f} kVA")
        else:
            # Estimate from kW and PF
            max_kw = df["Total kW"].max()
            est_max_kva = max_kw / avg_pf if avg_pf > 0 else 0
            st.metric("15 min kVA Maximum Demand", f"{est_max_kva:.0f} kVA (est)")

    # Visualization
    st.markdown("---")
    st.markdown("### Daily Consumption - Day vs Night")

    fig_day_night = go.Figure()

    fig_day_night.add_trace(
        go.Bar(
            x=daily_summary["Date"],
            y=daily_summary["Night"],
            name="Night (23:00-08:00)",
            marker_color="#1E3A8A",  # Dark blue
        )
    )

    fig_day_night.add_trace(
        go.Bar(
            x=daily_summary["Date"],
            y=daily_summary["Day"],
            name="Day (08:00-23:00)",
            marker_color="#3B82F6",  # Light blue
        )
    )

    fig_day_night.update_layout(
        barmode="stack",
        xaxis={"title": "Date"},
        yaxis={"title": "Energy (kWh)"},
        height=400,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "center", "x": 0.5},
    )

    st.plotly_chart(fig_day_night, use_container_width=True)

    # Day/Night split metrics
    st.markdown("### Day/Night Split Analysis")

    col1, col2, col3, col4 = st.columns(4)

    day_total = daily_summary["Day"].sum()
    night_total = daily_summary["Night"].sum()
    total = day_total + night_total

    with col1:
        st.metric("Day Units", f"{day_total:,.2f} kWh")
    with col2:
        day_pct = (day_total / total * 100) if total > 0 else 0
        st.metric("Day %", f"{day_pct:.1f}%")
    with col3:
        st.metric("Night Units", f"{night_total:,.2f} kWh")
    with col4:
        night_pct = (night_total / total * 100) if total > 0 else 0
        st.metric("Night %", f"{night_pct:.1f}%")

    # Download button for meter reads
    csv_data = display_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Meter Reads CSV",
        data=csv_data,
        file_name=f"meter_reads_{meter_start_date.strftime('%Y%m%d')}_{meter_end_date.strftime('%Y%m%d')}.csv",
        mime="text/csv",
    )
    # Bill Comparison Diagnostic
    st.markdown("---")
    st.markdown("### 🔍 Bill Comparison Diagnostic")
    st.markdown("Compare your dashboard data with your Energia bill to identify discrepancies.")

    with st.expander("📋 Enter Bill Details for Comparison"):
        col1, col2 = st.columns(2)

        with col1:
            bill_day_units = st.number_input(
                "Bill Day Units (kWh)", min_value=0.0, value=35500.25, help="From 'Day Units 08:00-23:00' on your bill"
            )
            bill_night_units = st.number_input(
                "Bill Night Units (kWh)",
                min_value=0.0,
                value=4867.43,
                help="From 'Night Units 23:00-08:00' on your bill",
            )
            bill_total_units = st.number_input(
                "Bill Total Units (kWh)", min_value=0.0, value=40367.68, help="Total from your bill"
            )

        with col2:
            bill_avg_pf = st.number_input(
                "Bill Average PF",
                min_value=0.0,
                max_value=1.0,
                value=0.98,
                format="%.2f",
                help="Average Power Factor from bill",
            )
            bill_max_kva = st.number_input(
                "Bill 15-min Max kVA", min_value=0.0, value=274.0, help="15 min kVA Maximum Demand from bill"
            )

        if st.button("Compare with Dashboard Data"):
            # Get dashboard values
            dash_day_total = daily_summary["Day"].sum()
            dash_night_total = daily_summary["Night"].sum()
            dash_total = daily_summary["Total"].sum()
            dash_avg_pf = df["Average PF"].mean() if "Average PF" in df.columns else 0.0
            dash_max_kva = df["Total kVA"].max() if "Total kVA" in df.columns else 0.0

            # Calculate differences
            day_diff = dash_day_total - bill_day_units
            night_diff = dash_night_total - bill_night_units
            total_diff = dash_total - bill_total_units
            pf_diff = dash_avg_pf - bill_avg_pf
            kva_diff = dash_max_kva - bill_max_kva

            # Calculate percentage differences
            day_diff_pct = (day_diff / bill_day_units * 100) if bill_day_units > 0 else 0
            night_diff_pct = (night_diff / bill_night_units * 100) if bill_night_units > 0 else 0
            total_diff_pct = (total_diff / bill_total_units * 100) if bill_total_units > 0 else 0
            pf_diff_pct = (pf_diff / bill_avg_pf * 100) if bill_avg_pf > 0 else 0
            kva_diff_pct = (kva_diff / bill_max_kva * 100) if bill_max_kva > 0 else 0

            st.markdown("### Comparison Results")

            # Create comparison table
            comparison_df = pd.DataFrame(
                {
                    "Metric": [
                        "Day Units (kWh)",
                        "Night Units (kWh)",
                        "Total Units (kWh)",
                        "Avg Power Factor",
                        "Max kVA Demand",
                    ],
                    "Bill": [
                        f"{bill_day_units:,.2f}",
                        f"{bill_night_units:,.2f}",
                        f"{bill_total_units:,.2f}",
                        f"{bill_avg_pf:.3f}",
                        f"{bill_max_kva:.1f}",
                    ],
                    "Dashboard": [
                        f"{dash_day_total:,.2f}",
                        f"{dash_night_total:,.2f}",
                        f"{dash_total:,.2f}",
                        f"{dash_avg_pf:.3f}",
                        f"{dash_max_kva:.1f}",
                    ],
                    "Difference": [
                        f"{day_diff:+,.2f}",
                        f"{night_diff:+,.2f}",
                        f"{total_diff:+,.2f}",
                        f"{pf_diff:+.3f}",
                        f"{kva_diff:+.1f}",
                    ],
                    "Diff %": [
                        f"{day_diff_pct:+.2f}%",
                        f"{night_diff_pct:+.2f}%",
                        f"{total_diff_pct:+.2f}%",
                        f"{pf_diff_pct:+.2f}%",
                        f"{kva_diff_pct:+.2f}%",
                    ],
                }
            )

            st.dataframe(comparison_df, hide_index=True, use_container_width=True)

            # Provide analysis
            st.markdown("### 📊 Analysis")

            if abs(total_diff_pct) < 2:
                st.success(f"✅ Total units within 2% ({total_diff_pct:+.2f}%) - Good match!")
            elif abs(total_diff_pct) < 5:
                st.warning(f"⚠️ Total units differ by {total_diff_pct:+.2f}% - Moderate difference")
            else:
                st.error(f"❌ Total units differ by {total_diff_pct:+.2f}% - Significant discrepancy")

            # Possible reasons
            reasons = []

            if abs(total_diff_pct) > 2:
                reasons.append(
                    "**Different meters**: Dashboard uses Rayleigh RIF-400 Modbus meter, bill uses Energia's official meter"
                )

            if abs(day_diff_pct) > 5 or abs(night_diff_pct) > 5:
                reasons.append("**Day/Night classification**: Timing differences in how periods are classified")

            if dash_total < bill_total_units * 0.95:
                reasons.append("**Missing data**: Dashboard may have gaps in 15-minute readings")

            if dash_total > bill_total_units * 1.05:
                reasons.append("**Data duplication**: Check for duplicate timestamps in DynamoDB")

            if abs(pf_diff_pct) > 2:
                reasons.append(
                    "**Different PF calculation**: Dashboard averages instantaneous PF, bill may use energy-weighted average"
                )

            if abs(kva_diff_pct) > 5:
                reasons.append(
                    "**Different max demand timing**: Dashboard 15-min samples may not align with Energia's measurement times"
                )

            if reasons:
                st.markdown("#### Possible Reasons for Differences:")
                for reason in reasons:
                    st.markdown(f"- {reason}")

            # Data quality check
            st.markdown("#### Data Quality Indicators:")

            # Check for data gaps
            time_diff = df["timestamp"].diff()
            expected_interval = pd.Timedelta(minutes=15)
            gaps = time_diff[time_diff > expected_interval * 1.5]

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Total Readings", f"{len(df):,}")
            with col2:
                expected_readings = (end_date - start_date).days * 24 * 4  # 15-min intervals
                coverage_pct = (len(df) / expected_readings * 100) if expected_readings > 0 else 0
                st.metric("Data Coverage", f"{coverage_pct:.1f}%")
            with col3:
                st.metric("Data Gaps Found", f"{len(gaps)}")

            if len(gaps) > 0:
                st.warning(f"⚠️ Found {len(gaps)} gaps in data longer than 15 minutes. This may explain differences.")
