"""Newsletter subscription view saving subscriber emails into MySQL."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from newsletter.models import Newsletter


@require_POST
def subscribe(request):
    """Subscribe an email address via AJAX or standard form POST."""
    email = request.POST.get('email', '').strip().lower()
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    try:
        validate_email(email)
    except ValidationError:
        msg = 'Please enter a valid email address.'
        if is_ajax:
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect(request.META.get('HTTP_REFERER', 'core:home'))

    subscriber, created = Newsletter.objects.get_or_create(
        email=email,
        defaults={'is_active': True},
    )
    if not created:
        if not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=['is_active', 'updated_at'])
            msg = 'Welcome back! Your newsletter subscription is reactivated.'
        else:
            msg = 'You are already subscribed to SHOPLUXE updates!'
    else:
        msg = 'Thanks for subscribing! Watch your inbox for exclusive offers.'

    if is_ajax:
        return JsonResponse({'success': True, 'message': msg})
    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'core:home'))
