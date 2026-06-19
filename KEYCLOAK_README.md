# Keycloak Authentication for CloudIAM (creim realm)

This directory contains a Jupyter notebook for authenticating with Keycloak on CloudIAM.

## Quick Start

### 1. Install Dependencies

```bash
pip install python-keycloak requests python-dotenv jupyter
```

### 2. Configure Environment

Copy the example environment file:

```bash
cp .env.keycloak.example .env
```

Edit `.env` and fill in your actual values:

```bash
KEYCLOAK_SERVER_URL=https://your-cloudiam-instance.com/auth
KEYCLOAK_REALM=creim[.env.keycloak.example](.env.keycloak.example)
KEYCLOAK_CLIENT_ID=your-app-client
KEYCLOAK_CLIENT_SECRET=your-client-secret
```

### 3. Open the Notebook

```bash
jupyter notebook keycloak_authentication.ipynb
```

## Keycloak Setup Guide

The notebook includes a comprehensive setup guide covering:

1. **Creating a Client in Keycloak**
   - Client ID and protocol configuration
   - Access type (confidential vs public)
   - Valid redirect URIs and web origins
   - Getting client credentials

2. **Creating Test Users**
   - User creation and configuration
   - Setting passwords
   - Email verification

3. **Configuring Realm Settings**
   - Token lifespans
   - User registration options
   - Session settings

4. **Getting Configuration Values**
   - Server URL
   - Realm name (creim)
   - Client credentials
   - OpenID configuration endpoints

## Features

The `KeycloakAuthenticator` class supports:

### Authentication Methods
- ✅ **Password Grant** - Username/password authentication
- ✅ **Client Credentials** - Service account authentication
- ✅ **Token Refresh** - Automatic token renewal
- ✅ **Token Introspection** - Validate and inspect tokens

### User Management
- Get user information from tokens
- Check user roles and permissions
- Retrieve user profile data

### Token Management
- Automatic token storage
- Token validity checking
- Secure logout and token revocation
- Authorization header generation for API calls

## Usage Examples

### Basic Password Authentication

```python
from keycloak_auth import KeycloakAuthenticator

auth = KeycloakAuthenticator(
    server_url="https://your-cloudiam.com/auth",
    realm="creim",
    client_id="your-client-id",
    client_secret="your-client-secret"
)

# Authenticate
token = auth.authenticate_password("username", "password")

# Get user info
user_info = auth.get_user_info()
print(f"Logged in as: {user_info['email']}")

# Make authenticated API request
headers = auth.get_authorization_header()
response = requests.get("https://api.example.com/data", headers=headers)
```

### Service Account Authentication

```python
# Client credentials flow (no user login)
auth = KeycloakAuthenticator()
token = auth.authenticate_client_credentials()

# Use for service-to-service authentication
headers = auth.get_authorization_header()
```

### Token Management

```python
# Check if token is valid
if auth.is_token_valid():
    print("Token is valid")
else:
    # Refresh token if expired
    auth.refresh_token_if_needed()

# Logout when done
auth.logout()
```

## Security Best Practices

🔒 **Important Security Notes:**

1. **Never commit credentials** - The `.env` file is in `.gitignore`
2. **Use environment variables** - Don't hardcode secrets
3. **HTTPS only** - Always use secure connections in production
4. **Store tokens securely** - Use encrypted storage or secure cookies
5. **Implement token refresh** - Handle expired tokens gracefully
6. **Logout when done** - Revoke tokens to prevent misuse
7. **Minimum permissions** - Grant only required roles/scopes
8. **Rotate secrets** - Change client secrets regularly

## Troubleshooting

### Common Issues

**401 Unauthorized**
- Verify username/password are correct
- Check user exists and is enabled in Keycloak
- Confirm client ID and secret match Keycloak configuration

**403 Forbidden**
- User may lack required roles/permissions
- Check client scope configuration in Keycloak

**Invalid Grant Error**
- Token may have expired - try re-authenticating
- Refresh token may be invalid - login again

**Client Not Found**
- Verify client ID is correct
- Confirm client exists in the `creim` realm

**Connection Refused**
- Check KEYCLOAK_SERVER_URL is correct
- Verify network connectivity to CloudIAM instance
- Ensure CloudIAM is running and accessible

### Getting Help

1. Check the Keycloak admin console for client/user configuration
2. Review CloudIAM logs for authentication errors
3. Test with the OpenID configuration endpoint:
   ```
   https://your-cloudiam.com/auth/realms/creim/.well-known/openid-configuration
   ```

## Files

- `keycloak_authentication.ipynb` - Main Jupyter notebook with code and examples
- `.env.keycloak.example` - Example environment configuration
- `.env` - Your actual configuration (not committed to git)
- `KEYCLOAK_README.md` - This file

## Resources

- [Keycloak Documentation](https://www.keycloak.org/documentation)
- [python-keycloak Library](https://python-keycloak.readthedocs.io/)
- [OAuth 2.0 / OpenID Connect Specs](https://oauth.net/2/)

## License

Use in accordance with your organization's policies.
