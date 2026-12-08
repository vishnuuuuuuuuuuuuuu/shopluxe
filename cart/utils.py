"""Utility functions for managing guest session carts and user carts."""

from django.db import transaction
from cart.models import Cart, CartItem


def _ensure_session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_or_create_cart(request):
    """Return the active Cart for an authenticated user or guest session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    session_key = _ensure_session_key(request)
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def get_existing_cart(request):
    """Read-only lookup of the active cart without creating DB rows on GET."""
    if request.user.is_authenticated:
        return Cart.objects.filter(user=request.user).first()
    session_key = request.session.session_key
    if not session_key:
        return None
    return Cart.objects.filter(session_key=session_key, user=None).first()


@transaction.atomic
def merge_session_cart_to_user(request, user):
    """Merge guest session cart items into the user's cart upon login."""
    session_key = request.session.session_key
    if not session_key:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user=None).first()
    if not guest_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for guest_item in guest_cart.items.select_related('product'):
        product = guest_item.product
        if product.status != 'active' or product.stock <= 0:
            continue
        user_item, created = CartItem.objects.get_or_create(
            cart=user_cart,
            product=product,
            defaults={'quantity': min(guest_item.quantity, product.stock)},
        )
        if not created:
            user_item.quantity = min(
                user_item.quantity + guest_item.quantity, product.stock
            )
            user_item.save()

    guest_cart.delete()
