"""Customer authentication and profile views."""

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from accounts.forms import (
    CustomerLoginForm,
    CustomerRegisterForm,
    CustomPasswordChangeForm,
    ProfileUpdateForm,
    UserUpdateForm,
)
from accounts.models import UserProfile
from cart.utils import merge_session_cart_to_user


def register_view(request):
    """Register a new customer, create profile, and merge any guest cart."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('dashboard:overview')
        if hasattr(request.user, 'seller_profile'):
            return redirect('seller:overview')
        return redirect('core:home')

    if request.method == 'POST':
        form = CustomerRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.phone = form.cleaned_data.get('phone', '')
            profile.save()

            merge_session_cart_to_user(request, user)
            login(request, user)
            messages.success(request, f'Welcome to SHOPLUXE, {user.first_name or user.username}!')
            return redirect(request.GET.get('next') or 'core:home')
    else:
        form = CustomerRegisterForm()

    return render(request, 'register.html', {'form': form})


def login_view(request):
    """Authenticate customer and merge guest session cart into user cart."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('dashboard:overview')
        if hasattr(request.user, 'seller_profile'):
            return redirect('seller:overview')
        return redirect('core:home')

    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_staff:
                messages.error(
                    request,
                    'Staff accounts must sign in through the Admin Portal.',
                )
                return redirect('dashboard:login')
            if hasattr(user, 'seller_profile'):
                messages.error(
                    request,
                    'Seller accounts must sign in through the Seller Portal.',
                )
                return redirect('seller:login')
            merge_session_cart_to_user(request, user)
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect(request.POST.get('next') or request.GET.get('next') or 'core:home')
    else:
        form = CustomerLoginForm(request)

    return render(request, 'login.html', {'form': form})


@require_POST
def logout_view(request):
    """Log out the current user safely via POST."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('core:home')


@login_required
def profile_view(request):
    """Display and update customer profile details."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile)

    return render(
        request,
        'profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
        },
    )


@login_required
def change_password_view(request):
    """Allow authenticated users to change their password securely."""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was updated successfully.')
            return redirect('accounts:profile')
    else:
        form = CustomPasswordChangeForm(request.user)

    return render(request, 'change_password.html', {'form': form})
