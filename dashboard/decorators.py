"""Security decorators protecting all Custom Admin Dashboard routes."""

from functools import wraps
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect


def staff_required(view_func):
    """Restrict access strictly to authenticated active staff/superusers."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Authentication required'}, status=401)
            return redirect('dashboard:login')

        if not (request.user.is_active and request.user.is_staff):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Forbidden: Staff access only'}, status=403)
            messages.error(request, 'Access denied. Authorized staff accounts only.')
            return HttpResponseForbidden('403 Forbidden: Staff authorization required.')

        return view_func(request, *args, **kwargs)

    return _wrapped
