"""Wishlist views connected strictly to authenticated users."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cart.models import CartItem
from cart.utils import get_or_create_cart
from products.models import Product
from wishlist.models import Wishlist, WishlistItem


@login_required
def wishlist_detail(request):
    """Display all products saved to the user's wishlist."""
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    items = wishlist.items.select_related('product', 'product__category')
    return render(request, 'wishlist.html', {'wishlist_items': items})


@login_required
@require_POST
def toggle_wishlist(request, product_id):
    """Add or remove a product from the authenticated user's wishlist."""
    product = get_object_or_404(Product, pk=product_id, status=Product.STATUS_ACTIVE)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    existing = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()

    if existing:
        existing.delete()
        added = False
        msg = f'Removed "{product.name}" from your wishlist.'
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        added = True
        msg = f'Saved "{product.name}" to your wishlist.'

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'added': added, 'message': msg})

    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'wishlist:wishlist_detail'))


@login_required
@require_POST
def move_to_cart(request, item_id):
    """Move a saved wishlist item into the user's cart with stock validation."""
    wishlist = get_object_or_404(Wishlist, user=request.user)
    w_item = get_object_or_404(WishlistItem, pk=item_id, wishlist=wishlist)
    product = w_item.product

    if product.status != Product.STATUS_ACTIVE or product.stock <= 0:
        messages.error(request, f'"{product.name}" is currently unavailable.')
        return redirect('wishlist:wishlist_detail')

    cart = get_or_create_cart(request)
    c_item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={'quantity': 1}
    )
    if not created:
        if c_item.quantity < product.stock:
            c_item.quantity += 1
            c_item.save()
        else:
            messages.warning(request, f'Max stock reached for "{product.name}".')
            return redirect('cart:cart_detail')

    w_item.delete()
    messages.success(request, f'Moved "{product.name}" to your shopping cart.')
    return redirect('cart:cart_detail')
