# Energy Dashboard Authentication Options

You now have **two authentication options** for the energy dashboard:

## Option 1: Embedded Login Form (Current) ✓

**File:** `energy_dashboard/app.py`

**How it works:**
- User enters username/password in Streamlit app
- App sends credentials to Keycloak via API
- Uses OAuth 2.0 Resource Owner Password Credentials grant

**Pros:**
- ✓ Simple to implement
- ✓ Stays within Streamlit app
- ✓ No redirect complexity

**Cons:**
- ⚠️ Credentials enter your application
- ⚠️ Requires confidential client (client secret)
- ⚠️ User account setup issues ("Account not fully set up")

**Run:**
```bash
streamlit run energy_dashboard/app.py
```

---

## Option 2: Keycloak Redirect (Recommended) ⭐

**File:** `energy_dashboard_oauth.py`

**How it works:**
- User clicks "Sign in with Keycloak" button
- Redirected to Keycloak's login page
- Keycloak handles authentication
- Redirects back to app with token
- Uses OAuth 2.0 Authorization Code flow with PKCE

**Pros:**
- ✅ More secure - credentials never enter your app
- ✅ Industry standard OAuth 2.0
- ✅ Native Keycloak UI
- ✅ No client secret needed (public client)
- ✅ Single Sign-On (SSO) support
- ✅ No "Account not fully set up" issues

**Cons:**
- ⚠️ Requires redirect configuration in Keycloak
- ⚠️ Slightly more complex setup

**Run:**
```bash
streamlit run energy_dashboard_oauth.py
```

---

## Quick Comparison

| Feature | Embedded Form | Keycloak Redirect |
|---------|--------------|-------------------|
| **Security** | Good | Better ⭐ |
| **User Experience** | In-app form | Native Keycloak page |
| **Credentials** | In app | On Keycloak only |
| **Client Type** | Confidential | Public |
| **Client Secret** | Required | Not needed |
| **SSO Support** | No | Yes ✓ |
| **Setup** | Simple | Moderate |
| **Recommended** | Development | Production ⭐ |

---

## Which Should You Use?

### Use **Embedded Form** if:
- ✓ Quick development/testing
- ✓ Don't want to configure redirects
- ✓ Simple internal tool

### Use **Keycloak Redirect** if:
- ✓ Production deployment
- ✓ Security is a priority
- ✓ Want SSO support
- ✓ Standard enterprise setup
- ✓ Avoiding "Account not fully set up" errors ⭐

---

## Setup Instructions

### Option 1: Embedded Form (Current)

Already configured! Just fix the Keycloak user account:

1. Login to Keycloak Admin Console
2. Navigate to: Realm `creim` → Users → [Your Username]
3. **Credentials tab:** Reset password with **Temporary = OFF**
4. **Details tab:** Set **Email Verified = ON**
5. **Required Actions:** Remove all actions

See `fix_keycloak_user.md` for detailed instructions.

### Option 2: Keycloak Redirect (Recommended)

1. **Update Keycloak Client:**
   - Access Type: `public`
   - Standard Flow Enabled: `ON`
   - Valid Redirect URIs: `http://localhost:8501/*`

2. **Update .env:**
   ```bash
   KEYCLOAK_REDIRECT_URI=http://localhost:8501
   ```

3. **Test:**
   ```bash
   streamlit run energy_dashboard_oauth.py
   ```

4. **Integrate:** Copy OAuth logic from `energy_dashboard_oauth.py` into `energy_dashboard/app.py`

See `OAUTH_SETUP.md` for complete setup guide.

---

## Files Reference

| File | Purpose |
|------|---------|
| `energy_dashboard/app.py` | Current embedded form version |
| `energy_dashboard_oauth.py` | OAuth redirect demo |
| `utils/auth.py` | Password grant authenticator |
| `utils/keycloak_oauth.py` | OAuth redirect authenticator |
| `AUTHENTICATION.md` | Embedded form documentation |
| `OAUTH_SETUP.md` | OAuth redirect setup guide |
| `fix_keycloak_user.md` | Fix "Account not fully set up" |

---

## Migration Path

**Quick Test:**
```bash
# Test OAuth redirect version
streamlit run energy_dashboard_oauth.py
```

**Full Migration:**
1. Configure Keycloak client for OAuth (see `OAUTH_SETUP.md`)
2. Copy authentication logic from `energy_dashboard_oauth.py`
3. Replace login form in `energy_dashboard/app.py`
4. Update redirect URIs for production
5. Deploy!

---

## Getting Help

**Embedded form issues?**
- See `fix_keycloak_user.md`
- Run `python diagnose_user_account.py`

**OAuth redirect issues?**
- See `OAUTH_SETUP.md`
- Check Keycloak client configuration
- Verify redirect URI matches exactly

**Questions?**
- Check the demo: `energy_dashboard_oauth.py`
- Read the docs: `OAUTH_SETUP.md`
