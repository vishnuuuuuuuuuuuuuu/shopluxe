"""Checkout, coupon application, atomic order creation, and order history views."""

from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cart.utils import get_existing_cart
from cart.views import compute_shipping
from core.models import StoreSettings
from orders.forms import CheckoutForm
from orders.models import Coupon, Order, OrderItem
from products.models import Product


def _calculate_order_totals(cart, coupon_code=None):
    """Calculate subtotal, coupon discount, shipping, and grand total strictly server-side."""
    subtotal = cart.subtotal.quantize(Decimal('0.01'))
    store_settings = StoreSettings.get_settings()
    shipping_charge = compute_shipping(subtotal, store_settings).quantize(Decimal('0.01'))

    coupon = None
    discount_amount = Decimal('0.00')
    if coupon_code:
        candidate = Coupon.objects.filter(code__iexact=coupon_code).first()
        if candidate:
            is_valid, _ = candidate.is_valid_for_subtotal(subtotal)
            if is_valid:
                coupon = candidate
                discount_amount = candidate.calculate_discount(subtotal)

    discounted_subtotal = max(Decimal('0.00'), subtotal - discount_amount)
    total_amount = (discounted_subtotal + shipping_charge).quantize(Decimal('0.01'))
    return subtotal, discount_amount, shipping_charge, total_amount, coupon


@require_POST
def apply_coupon(request):
    """Validate coupon code against cart subtotal and store it in the session."""
    cart = get_existing_cart(request)
    if not cart or cart.total_items == 0:
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart:cart_detail')

    code = request.POST.get('coupon_code', '').strip().upper()
    coupon = Coupon.objects.filter(code=code).first()
    if not coupon:
        messages.error(request, 'Invalid coupon code.')
        return redirect('orders:checkout')

    is_valid, msg = coupon.is_valid_for_subtotal(cart.subtotal)
    if not is_valid:
        messages.error(request, msg)
        return redirect('orders:checkout')

    request.session['applied_coupon_code'] = coupon.code
    messages.success(request, f'Coupon "{coupon.code}" ({coupon.discount_percentage}% OFF) applied!')
    return redirect('orders:checkout')


@require_POST
def remove_coupon(request):
    """Remove any applied coupon from the user's session."""
    request.session.pop('applied_coupon_code', None)
    messages.info(request, 'Coupon removed.')
    return redirect('orders:checkout')


def checkout_view(request):
    """Render checkout form and process Cash on Delivery orders atomically."""
    cart = get_existing_cart(request)
    if not cart or not cart.items.exists():
        messages.warning(request, 'Add items to your cart before checking out.')
        return redirect('products:shop')

    coupon_code = request.session.get('applied_coupon_code')
    subtotal, discount_amount, shipping_charge, total_amount, coupon = _calculate_order_totals(
        cart, coupon_code
    )
    if coupon_code and coupon is None:
        request.session.pop('applied_coupon_code', None)

    initial_data = {}
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        initial_data = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
            'phone': profile.phone if profile else '',
            'address': profile.address if profile else '',
            'city': profile.city if profile else '',
            'state': profile.state if profile else '',
            'pincode': profile.pincode if profile else '',
        }

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    cart_items = list(cart.items.select_related('product'))
                    if not cart_items:
                        raise ValueError('Your cart is empty.')

                    # Lock product rows and verify stock before creating order
                    product_ids = [ci.product_id for ci in cart_items]
                    locked_products = {
                        p.id: p
                        for p in Product.objects.select_for_update().filter(id__in=product_ids)
                    }

                    for ci in cart_items:
                        prod = locked_products.get(ci.product_id)
                        if not prod or prod.status != Product.STATUS_ACTIVE:
                            raise ValueError(f'"{ci.product.name}" is no longer available.')
                        if ci.quantity > prod.stock:
                            raise ValueError(
                                f'Insufficient stock for "{prod.name}". Only {prod.stock} remaining.'
                            )

                    # Recompute totals strictly from locked DB prices
                    subtotal, discount_amount, shipping_charge, total_amount, coupon = _calculate_order_totals(
                        cart, request.session.get('applied_coupon_code')
                    )

                    order = form.save(commit=False)
                    order.user = request.user if request.user.is_authenticated else None
                    order.coupon = coupon
                    order.subtotal = subtotal
                    order.discount_amount = discount_amount
                    order.shipping_charge = shipping_charge
                    order.total_amount = total_amount
                    order.status = Order.STATUS_PENDING
                    order.save()

                    for ci in cart_items:
                        prod = locked_products[ci.product_id]
                        OrderItem.objects.create(
                            order=order,
                            product=prod,
                            product_name=prod.name,
                            unit_price=prod.price,
                            quantity=ci.quantity,
                            line_total=(prod.price * ci.quantity).quantize(Decimal('0.01')),
                        )
                        prod.stock -= ci.quantity
                        prod.save(update_fields=['stock', 'updated_at'])

                    # Clear cart and applied coupon
                    cart.items.all().delete()
                    request.session.pop('applied_coupon_code', None)
                    request.session['last_order_number'] = order.order_number

                messages.success(request, f'Order {order.order_number} placed successfully!')
                return redirect('orders:order_success', order_number=order.order_number)
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('cart:cart_detail')
    else:
        form = CheckoutForm(initial=initial_data)

    return render(
        request,
        'checkout.html',
        {
            'form': form,
            'cart_items': cart.items.select_related('product'),
            'subtotal': subtotal,
            'discount_amount': discount_amount,
            'shipping_charge': shipping_charge,
            'total_amount': total_amount,
            'coupon': coupon,
        },
    )


def order_success(request, order_number):
    """Display confirmation page for a newly placed order."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items'), order_number=order_number
    )
    is_owner = request.user.is_authenticated and (
        order.user == request.user or request.user.is_staff
    )
    is_recent_guest = request.session.get('last_order_number') == order.order_number
    if not (is_owner or is_recent_guest):
        messages.error(request, 'You do not have permission to view that order.')
        return redirect('core:home')

    return render(request, 'order_success.html', {'order': order})


@login_required
def order_history(request):
    """Display all orders placed by the logged-in customer."""
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related('items')
        .order_by('-created_at')
    )
    return render(request, 'order_history.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    """Display full order details for the owning customer."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'order_detail.html', {'order': order})
