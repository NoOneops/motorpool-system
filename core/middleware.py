from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlencode


class AdminRedirectMiddleware:
    """Redirect admin access to the site login and protect admin for non-staff users.

    - Unauthenticated users requesting any /admin/ URL are redirected to the main
      site login page with a safe `next` parameter.
    - Authenticated users without `is_staff` are redirected to homepage with
      a permission error.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        # Only act on admin URLs
        if path.startswith('/admin/'):
            # Allow access to admin media/static assets if needed
            # If user is not authenticated, send to site login with next
            if not request.user.is_authenticated:
                login_url = reverse('login')
                # Ensure /admin/login/ and similar map back to /admin/ for the next param
                if path.startswith('/admin/login'):
                    next_url = '/admin/'
                else:
                    next_url = request.get_full_path()

                # Validate next to avoid open redirect; allow relative paths
                if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    next_url = '/admin/'

                query = urlencode({'next': next_url})
                return redirect(f"{login_url}?{query}")

            # If user is authenticated but not staff, deny access
            if not request.user.is_staff:
                messages.error(request, 'You do not have permission to access the Admin Panel.')
                return redirect('homepage')

        return self.get_response(request)
