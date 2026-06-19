# Fixing "Account is not fully set up" Error

## Error Message
```
Authentication failed: HTTP 400 - {"error":"invalid_grant","error_description":"Account is not fully set up"}
```

## Root Cause
The Keycloak user account exists but has incomplete setup (temporary password, unverified email, or required actions).

## Solution Steps

### 1. Access Keycloak Admin Console

URL: https://lemur-10.cloud-iam.com/auth/admin
- Login with admin credentials
- Select realm: **creim**

### 2. Find Your User

1. Click **Users** in left sidebar
2. Search for your username or email
3. Click on the user to edit

### 3. Fix Account Setup

#### A. Set Permanent Password

1. Go to **Credentials** tab
2. Click **Reset Password**
3. Enter new password
4. **IMPORTANT:** Toggle "Temporary" to **OFF**
5. Click **Reset Password**

#### B. Verify Email

1. Go to **Details** tab
2. Find "Email Verified" field
3. Toggle to **ON**
4. Click **Save**

#### C. Clear Required Actions

1. Go to **Required User Actions** tab (or section in Details)
2. If you see any actions like:
   - Verify Email
   - Update Password
   - Update Profile
3. **Remove all required actions**
4. Click **Save**

#### D. Ensure User is Enabled

1. In **Details** tab
2. Find "Enabled" toggle
3. Ensure it's **ON**
4. Click **Save**

### 4. Test Authentication

1. Go back to energy dashboard: `streamlit run energy_dashboard/app.py`
2. Enter username and the new permanent password
3. Should now authenticate successfully

## Alternative: Create New User

If admin access isn't available, create a test user:

1. Keycloak Admin → Users → **Add user**
2. Fill in:
   - Username: `testuser`
   - Email: `test@example.com`
   - Email Verified: **ON**
   - Enabled: **ON**
3. Click **Save**
4. Go to **Credentials** tab
5. Set password with Temporary: **OFF**
6. Use these credentials to login

## Verification Checklist

Before attempting login, verify:

- [ ] Password is set and NOT temporary
- [ ] Email Verified is ON
- [ ] User Enabled is ON
- [ ] No required actions pending
- [ ] User exists in `creim` realm

## Testing Connection

Run diagnostic script to test:

```bash
python test_keycloak_connection.py
```

Or test directly:

```bash
python debug_keycloak_400.py
```

## Common Mistakes

❌ **Password set as temporary** - User forced to change on first login  
❌ **Email not verified** - Required action blocks authentication  
❌ **Required actions pending** - User must complete before API access  
❌ **User disabled** - Account exists but is inactive  

## Still Having Issues?

Check Keycloak server logs for more details:
- Look for authentication errors
- Check realm settings for required actions configuration
- Verify client settings allow password grant flow
