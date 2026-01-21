"""Custom error handlers for API"""
from django.http import JsonResponse
from rest_framework import status


def handler404(request, exception=None):
    """
    Custom 404 handler that returns JSON instead of HTML
    """
    # Check if request is for API endpoints
    if request.path.startswith('/api/'):
        return JsonResponse(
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
    # For non-API endpoints, use default Django 404 behavior
    from django.views.defaults import page_not_found
    return page_not_found(request, exception)


def handler500(request):
    """
    Custom 500 handler that returns JSON for API endpoints
    """
    if request.path.startswith('/api/'):
        return JsonResponse(
            {
                'errors': [
                    {
                        'message': 'Internal Server Error',
                        'help': 'For more information on API status codes and how to handle them, read the docs on errors: https://asana.com/developers/documentation/getting-started/errors'
                    }
                ]
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    # For non-API endpoints, use default Django 500 behavior
    from django.views.defaults import server_error
    return server_error(request)
