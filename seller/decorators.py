"""Security decorators protecting all Seller Portal routes."""

from functools import wraps
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect


def is_seller_user(user):
    """Return True if user is an active, non-staff account with a SellerProfile."""
    return (
        user.is_authenticated
        and user.is_active
        and not user.is_staff
        and hasattr(user, 'seller_profile')
    )


def seller_required(view_func):
    """Restrict access strictly to authenticated and approved seller accounts."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Authentication required'}, status=401)
            return redirect('seller:login')

        if not is_seller_user(request.user):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Forbidden: Seller access only'}, status=403)
            messages.error(request, 'Access denied. Registered seller accounts only.')
            return HttpResponseForbidden('403 Forbidden: Seller authorization required.')

        if not request.user.seller_profile.is_approved:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Seller account suspended or pending approval'}, status=403)
            messages.warning(
                request,
                'Your seller store is currently suspended or pending admin approval.',
            )
            return HttpResponseForbidden('403 Forbidden: Seller account is pending approval or suspended.')

        return view_func(request, *args, **kwargs)

    return _wrapped
