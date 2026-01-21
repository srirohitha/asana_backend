"""Middleware for API authentication"""
from django.http import JsonResponse
from rest_framework import status


class AuthenticationCheckMiddleware:
    """
    Middleware that checks authentication BEFORE resource lookup.
    This ensures 401 is returned for missing auth even when resource doesn't exist.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only apply to API endpoints
        if request.path.startswith('/api/1.0/'):
            # Skip authentication check for public documentation endpoints
            if any(skip in request.path for skip in ['/swagger', '/redoc']):
                return self.get_response(request)
            
            # Check if Authorization header exists
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            
            # If no authorization header, return 401 immediately
            if not auth_header:
                return JsonResponse(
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
        
        # Continue with normal request processing
        response = self.get_response(request)
        return response
