# Energy Dashboard Authentication

## 🔒 Keycloak Authentication

The energy dashboard is protected with **Keycloak** authentication via the CloudIAM instance.

**Authentication Method:** OpenID Connect (OIDC) with password grant flow

## ⚙️ Configuration

### Required Environment Variables

Add the following to your `.env` file:

```bash
# Keycloak Configuration
KEYCLOAK_SERVER_URL=https://lemur-10.cloud-iam.com/auth
KEYCLOAK_REALM=creim
KEYCLOAK_CLIENT_ID=localhost
KEYCLOAK_CLIENT_SECRET=your-client-secret-here
```

See `.env.keycloak.example` for a template.

### Keycloak Client Setup

The energy dashboard requires a Keycloak client configured with:

1. **Client ID:** `localhost` (or your custom client ID)
2. **Client Type:** Confidential (requires client secret)
3. **Access Type:** Confidential
4. **Direct Access Grants:** Enabled (for password grant flow)
5. **Valid Redirect URIs:** Configure as needed for your deployment

See `KEYCLOAK_README.md` for detailed Keycloak setup instructions.

## 🚀 Usage

1. Run the energy dashboard:
   ```bash
   streamlit run energy_dashboard/app.py
   ```

2. You will see a login page with username and password fields

3. Enter your Keycloak credentials:
   - Username: Your Keycloak username or email
   - Password: Your Keycloak password

4. Click "Login"

5. The dashboard will:
   - Authenticate with Keycloak using the password grant flow
   - Retrieve an access token
   - Display your email/username in the sidebar
   - Grant full access to all dashboard features

6. Click "Logout" button in the sidebar to sign out (revokes Keycloak tokens)

## 🔐 Security Features

### Current Implementation:

✅ **OAuth 2.0 / OpenID Connect** - Industry-standard authentication protocol  
✅ **JWT Tokens** - Secure token-based authentication  
✅ **Session Management** - 60-minute cookie expiration  
✅ **Token Revocation** - Tokens are revoked on logout  
✅ **User Information** - Displays authenticated user email/username  

### Authentication Flow:

1. User enters credentials on login page
2. Dashboard sends credentials to Keycloak token endpoint via HTTPS
3. Keycloak validates credentials and returns access token + refresh token
4. Dashboard stores tokens in session state (memory only, not persisted)
5. User email/username is retrieved from Keycloak and displayed
6. On logout, tokens are revoked via Keycloak logout endpoint

### Security Best Practices:

- **Never commit credentials** - `.env` file is in `.gitignore`
- **HTTPS Required** - CloudIAM uses HTTPS for all token exchanges
- **Short-lived tokens** - Access tokens expire in 5 minutes (300 seconds)
- **Token refresh** - Refresh tokens can extend sessions (if implemented)
- **Secure storage** - Tokens stored in session state only (not cookies or localStorage)
- **Logout revocation** - Tokens are properly revoked on logout

## 📝 Session Management

- **Session State:** Managed using Streamlit's `session_state`
- **Cookie Duration:** 60 minutes (1 hour)
- **Token Expiration:** Access token expires in 5 minutes
- **Refresh Capability:** Refresh tokens available (can be implemented for auto-renewal)
- **Logout:** Clears session state, revokes tokens, deletes cookies

### Session Data Stored:

```python
st.session_state.authenticated        # Boolean flag
st.session_state.keycloak_auth        # KeycloakAuthenticator instance
st.session_state.access_token         # JWT access token
st.session_state.username             # Keycloak username
st.session_state.user_email           # User's email from Keycloak
```

## 🔧 Troubleshooting

### "Configuration error: KEYCLOAK_SERVER_URL not configured"

**Solution:** Add Keycloak environment variables to `.env` file:
```bash
cp .env.keycloak.example .env
# Edit .env with your actual values
```

### "Authentication failed: HTTP 400 - Bad Request"

**Possible causes:**
1. Incorrect client ID or client secret
2. Client not configured for password grant flow
3. Missing required environment variables

**Solution:** 
- Check Keycloak client settings (Direct Access Grants must be enabled)
- Verify client credentials in `.env` match Keycloak configuration

### "Authentication failed: HTTP 401 - Unauthorized"

**Possible causes:**
1. Incorrect username or password
2. User account disabled in Keycloak
3. User doesn't exist in `creim` realm

**Solution:**
- Verify credentials are correct
- Check user exists and is enabled in Keycloak admin console

### Testing Connection

Use the diagnostic scripts to test Keycloak connectivity:

```bash
# Test connection and configuration
python test_keycloak_connection.py

# Debug 400 errors
python debug_keycloak_400.py
```

See `KEYCLOAK_README.md` for more troubleshooting tips.

## 🧪 Testing

The authentication can be tested by:

1. **Without credentials:**
   - Run the dashboard
   - Should show login page with Keycloak branding

2. **With wrong credentials:**
   - Enter invalid username/password
   - Should show "Authentication failed" error with details

3. **With valid credentials:**
   - Enter correct Keycloak credentials
   - Should authenticate and show dashboard
   - Sidebar should display user email/username

4. **Session persistence:**
   - Refresh the page
   - Should remain authenticated (cookie-based)
   - Access token still valid in session state

5. **Logout:**
   - Click "Logout" in sidebar
   - Should return to login page
   - Tokens should be revoked in Keycloak

## 🔗 Related Documentation

- `KEYCLOAK_README.md` - Keycloak setup and usage guide
- `keycloak_authentication.ipynb` - Interactive examples and testing
- `utils/auth.py` - KeycloakAuthenticator implementation
- `.env.keycloak.example` - Environment variable template

## 📚 API Reference

### KeycloakAuthenticator Class

Located in `utils/auth.py`:

```python
from utils.auth import KeycloakAuthenticator

auth = KeycloakAuthenticator()

# Authenticate with username/password
token = auth.authenticate_password(username, password)

# Get user information
user_info = auth.get_user_info()

# Check token validity
is_valid = auth.is_token_valid()

# Get authorization header for API calls
headers = auth.get_authorization_header()

# Logout and revoke tokens
auth.logout()
```

See `keycloak_authentication.ipynb` for complete examples.