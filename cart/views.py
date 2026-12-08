"""Shopping cart views with backend stock validation and AJAX JSON support."""

from decimal import Decimal
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cart.models import CartItem
from cart.utils import get_existing_cart, get_or_create_cart
from core.models import StoreSettings
from products.models import Product


def compute_shipping(subtotal, store_settings):
    """Calculate shipping charge from StoreSettings; free above threshold."""
    if subtotal <= Decimal('0.00'):
        return Decimal('0.00')
    if subtotal >= store_settings.free_shipping_threshold:
        return Decimal('0.00')
    return store_settings.shipping_charge


def cart_detail(request):
    """Display shopping cart items, subtotal, shipping, and grand total."""
    cart = get_existing_cart(request)
    items = (
        cart.items.select_related('product', 'product__category')
        if cart
        else []
    )
    store_settings = StoreSettings.get_settings()
    subtotal = cart.subtotal if cart else Decimal('0.00')
    shipping_charge = compute_shipping(subtotal, store_settings)
    grand_total = (subtotal + shipping_charge).quantize(Decimal('0.01'))

    return render(
        request,
        'cart.html',
        {
            'cart': cart,
            'cart_items': items,
            'subtotal': subtotal,
            'shipping_charge': shipping_charge,
            'grand_total': grand_total,
        },
    )


@require_POST
def add_to_cart(request, product_id):
    """Add a product to cart after validating active status and stock."""
    product = get_object_or_404(
        Product, pk=product_id, status=Product.STATUS_ACTIVE
    )
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, quantity)

    if product.stock <= 0:
        msg = f'"{product.name}" is currently out of stock.'
        if is_ajax:
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('products:product_detail', slug=product.slug)

    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={'quantity': 0}
    )
    requested_total = item.quantity + quantity
    if requested_total > product.stock:
        msg = f'Only {product.stock} unit(s) of "{product.name}" available in stock.'
        if created:
            item.delete()
        if is_ajax:
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.warning(request, msg)
        return redirect('cart:cart_detail')

    item.quantity = requested_total
    item.save()

    msg = f'Added "{product.name}" to your cart.'
    if is_ajax:
        return JsonResponse(
            {
                'success': True,
                'message': msg,
                'cart_count': cart.total_items,
                'cart_total': str(cart.subtotal),
            }
        )

    if request.POST.get('action') == 'buy_now':
        return redirect('orders:checkout')
    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'cart:cart_detail'))


@require_POST
def update_cart_item(request, item_id):
    """Increase, decrease, or set quantity for a cart item with stock checks."""
    cart = get_existing_cart(request)
    if not cart:
        return redirect('cart:cart_detail')

    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    action = request.POST.get('action', 'set')

    if action == 'increase':
        new_qty = item.quantity + 1
    elif action == 'decrease':
        new_qty = item.quantity - 1
    else:
        try:
            new_qty = int(request.POST.get('quantity', item.quantity))
        except (TypeError, ValueError):
            new_qty = item.quantity

    if new_qty <= 0:
        item.delete()
        messages.info(request, f'Removed "{item.product.name}" from cart.')
        return redirect('cart:cart_detail')

    if new_qty > item.product.stock:
        messages.warning(
            request,
            f'Maximum available stock for "{item.product.name}" is {item.product.stock}.',
        )
        new_qty = item.product.stock

    if new_qty <= 0:
        item.delete()
    else:
        item.quantity = new_qty
        item.save()
        messages.success(request, 'Cart updated.')

    return redirect('cart:cart_detail')


@require_POST
def remove_from_cart(request, item_id):
    """Remove an item from the active cart."""
    cart = get_existing_cart(request)
    if cart:
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        name = item.product.name
        item.delete()
        messages.info(request, f'Removed "{name}" from your cart.')
    return redirect('cart:cart_detail')
