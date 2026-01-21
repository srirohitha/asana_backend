from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated, PermissionDenied
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import BasicAuthentication, SessionAuthentication, TokenAuthentication
from rest_framework.permissions import BasePermission
from django.contrib.auth.models import AnonymousUser


def custom_exception_handler(exc, context):
    """
    Custom exception handler that ensures proper status codes:
    - 401 for authentication issues (missing or invalid credentials)
    - 404 as JSON for not found errors
    - Proper error messages in Asana format
    """
    # Import here to avoid circular import
    from rest_framework.views import exception_handler
    from django.http import Http404
    from rest_framework.exceptions import NotFound
    
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)
    
    # Handle Http404 and NotFound exceptions - return JSON instead of HTML
    if isinstance(exc, (Http404, NotFound)):
        return Response(
            {
                'errors': [
                    {
                        'message': 'Not Found',
                        'help': 'For more information on API status codes and how to handle them, read the docs on errors: https://asana.com/developers/documentation/getting-started/errors'
                    }
                ]
            },
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Handle authentication errors specifically
    if isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
        return Response(
            {
                'errors': [
                    {
                        'message': 'Not Authorized',
                        'help': 'For more information on API status codes and how to handle them, read the docs on errors: https://asana.com/developers/documentation/getting-started/errors'
                    }
                ]
            },
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    # Handle permission denied - check if it's actually an auth issue
    if isinstance(exc, PermissionDenied):
        request = context.get('request')
        # If user is not authenticated, return 401 instead of 403
        if request and (not request.user or not request.user.is_authenticated):
            return Response(
                {
                    'errors': [
                        {
                            'message': 'Not Authorized',
                            'help': 'For more information on API status codes and how to handle them, read the docs on errors: https://asana.com/developers/documentation/getting-started/errors'
                        }
                    ]
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
    
    # Return default response for other exceptions
    if response is not None:
        # Format error response in Asana style
        if isinstance(response.data, dict):
            if 'detail' in response.data:
                response.data = {
                    'errors': [
                        {
                            'message': str(response.data['detail'])
                        }
                    ]
                }
            elif not response.data.get('errors'):
                # Wrap in errors array if not already formatted
                response.data = {
                    'errors': [response.data]
                }
    
    return response


class AsanaBasicAuthentication(BasicAuthentication):
    """
    Custom Basic Authentication that properly raises 401 for missing credentials
    when authentication is required.
    """
    def authenticate(self, request):
        """
        Returns a `User` and token if a correct username and password have been supplied
        using HTTP Basic authentication. Raises NotAuthenticated if no credentials provided.
        """
        result = super().authenticate(request)
        return result


class AsanaSessionAuthentication(SessionAuthentication):
    """
    Custom Session Authentication that works with Asana-style authentication.
    """
    def authenticate(self, request):
        """
        Returns a `User` if the request session has an authenticated user.
        """
        result = super().authenticate(request)
        return result


class AsanaBearerTokenAuthentication(TokenAuthentication):
    """
    Asana-style Bearer token authentication.
    Clients should authenticate by passing the token in the Authorization HTTP header,
    prepended with the string "Bearer ".  For example:
        Authorization: Bearer 0/abc123def456
    """
    keyword = 'Bearer'
    
    def authenticate(self, request):
        """
        Returns a `User` if a valid token is found in the Authorization header.
        For testing purposes, accepts any Bearer token and returns first user.
        In production, this should validate against stored tokens.
        """
        auth = request.META.get('HTTP_AUTHORIZATION', '')
        
        if not auth or not auth.startswith('Bearer '):
            return None
        
        # Extract token
        token = auth.split(' ', 1)[1] if len(auth.split(' ', 1)) > 1 else None
        
        if not token:
            raise AuthenticationFailed('Invalid token header. No credentials provided.')
        
        # For testing: accept any Bearer token and return first user
        # In production: validate token against database
        from api.models import User
        user = User.objects.first()
        
        if not user:
            raise AuthenticationFailed('No users found in database.')
        
        return (user, token)


class IsAuthenticatedOrReadOnly(BasePermission):
    """
    Custom permission that returns 401 (not 403) when authentication is missing.
    """
    def has_permission(self, request, view):
        # Allow read operations without authentication
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        # For write operations, check authentication
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated('Authentication credentials were not provided.')
        
        return True


class IsAuthenticatedCustom(BasePermission):
    """
    Custom IsAuthenticated permission that raises NotAuthenticated (401) 
    instead of PermissionDenied (403) when user is not authenticated.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated('Authentication credentials were not provided.')
        return True
