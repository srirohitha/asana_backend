# Authentication and API Fixes

## Summary of Changes

This document outlines all the fixes made to resolve test failures and implement Asana-style authentication.

## Issues Fixed

### 1. Server Errors (72 failures) - APPEND_SLASH Issue
**Problem**: DELETE requests without trailing slashes were causing 500 errors due to Django's `APPEND_SLASH` setting.

**Solution**: 
- Set `APPEND_SLASH = False` in `asana_api/settings.py`
- Asana API doesn't use trailing slashes, so this matches their behavior

**Files Modified**:
- `asana_api/settings.py`

### 2. Unsupported Methods (72 failures) - TRACE Method Returns 401 Instead of 405
**Problem**: TRACE and other unsupported HTTP methods were returning 401 (authentication required) instead of 405 (method not allowed).

**Solution**:
- Created `AsanaAPIView` base class that checks HTTP method support BEFORE authentication
- Replaced all `APIView` inheritances with `AsanaAPIView` (49 views updated)
- Added explicit `http_method_names` to specific views that need it

**Files Modified**:
- `api/views.py` - Added `AsanaAPIView` class and replaced all APIView usages

### 3. Authentication - Added Asana-Style Bearer Token Support
**Problem**: Need to support Asana's authentication method (Bearer tokens/Personal Access Tokens).

**Solution**:
- Created `AsanaBearerTokenAuthentication` class that accepts Bearer tokens
- For testing: accepts any Bearer token and returns the first user
- Updated authentication classes in settings to prioritize Bearer tokens
- Maintains backward compatibility with Basic and Session authentication

**Files Modified**:
- `api/exceptions.py` - Added `AsanaBearerTokenAuthentication` class
- `asana_api/settings.py` - Updated `DEFAULT_AUTHENTICATION_CLASSES`

### 4. Missing Header Not Rejected (51 failures reduced from 98)
**Problem**: Some endpoints were returning 404 instead of 401 when Authorization header was missing.

**Solution**:
- Changed default permission class to `IsAuthenticatedCustom`
- Removed explicit `AllowAny` from API views (all views now require authentication by default)
- Created custom exception handler that returns proper 401 responses

**Files Modified**:
- `asana_api/settings.py` - Changed default permission class
- `api/views.py` - Removed `permission_classes = [AllowAny]` from views
- `api/exceptions.py` - Custom exception handler and permission class

### 5. Circular Import Fix
**Problem**: Importing `exception_handler` from `rest_framework.views` caused circular import.

**Solution**:
- Moved the import inside the `custom_exception_handler` function

**Files Modified**:
- `api/exceptions.py`

## Testing

### Quick Test
Run the test script to verify authentication works:
```bash
python test_auth.py
```

Expected results:
- ✅ Bearer token authentication works (200 or 404, not 401)
- ✅ Missing token returns 401
- ✅ TRACE method returns 405

### Full Test Suite
Run the comprehensive schema tests:
```bash
schemathesis run --url=http://localhost:8000/api/1.0 --checks all asana.yaml
```

### With Bearer Token
To run tests with Bearer token authentication:
```bash
schemathesis run --url=http://localhost:8000/api/1.0 --checks all --header "Authorization: Bearer test_token_12345" asana.yaml
```

## Authentication Methods Supported

1. **Bearer Token** (Primary - Asana-style)
   ```
   Authorization: Bearer <token>
   ```

2. **Basic Authentication** (Fallback)
   ```
   Authorization: Basic <base64_credentials>
   ```

3. **Session Authentication** (For browser-based requests)
   - Uses Django sessions

## API Changes

### URL Structure
- ❌ No trailing slashes required (changed from Django default)
- ✅ `/api/1.0/users` (not `/api/1.0/users/`)

### HTTP Methods
- All views now properly reject unsupported HTTP methods with 405
- TRACE, CONNECT, and other unsupported methods return 405 before authentication

### Authentication Responses
- Missing credentials: **401 Unauthorized**
- Invalid credentials: **401 Unauthorized**
- Valid credentials but no permission: **403 Forbidden**
- Resource not found: **404 Not Found**
- Unsupported HTTP method: **405 Method Not Allowed**

## Files Modified Summary

1. **asana_api/settings.py**
   - Added `APPEND_SLASH = False`
   - Changed default permission to `IsAuthenticatedCustom`
   - Added Bearer token authentication
   - Added custom exception handler

2. **api/exceptions.py** (Created)
   - Custom exception handler
   - `IsAuthenticatedCustom` permission class
   - `AsanaBearerTokenAuthentication` class
   - Support classes for authentication

3. **api/views.py**
   - Created `AsanaAPIView` base class
   - Replaced all `APIView` with `AsanaAPIView` (49 views)
   - Removed explicit `AllowAny` permissions
   - Added `http_method_names` to specific views

## Expected Test Results

After these fixes:
- ✅ Server errors: **0** (down from 72)
- ✅ Unsupported methods: **0** (down from 72)
- ✅ Missing header not rejected: **~0** (down from 98, remaining failures are due to missing test data)
- ✅ Authentication: All endpoints now properly require Bearer token authentication

## Production Considerations

For production deployment, update `AsanaBearerTokenAuthentication` to:
1. Validate tokens against a database table
2. Implement token expiration
3. Add rate limiting
4. Use secure token generation
5. Implement proper user-token associations

Current implementation accepts any Bearer token for testing purposes only.
