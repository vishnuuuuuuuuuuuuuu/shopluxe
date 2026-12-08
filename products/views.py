"""Shop catalog, category filtering, search, sorting, pagination, and product details."""

from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from products.forms import ReviewForm
from products.models import Category, Product, Review
from wishlist.models import WishlistItem


def _parse_decimal(val):
    if not val:
        return None
    try:
        return Decimal(val)
    except (InvalidOperation, TypeError):
        return None


def _get_wishlist_ids(user):
    if not user.is_authenticated:
        return set()
    return set(
        WishlistItem.objects.filter(wishlist__user=user).values_list(
            'product_id', flat=True
        )
    )


def _filter_and_paginate_products(request, base_qs, active_category=None):
    """Shared ORM filtering, sorting, and pagination helper for Shop & Category views."""
    query = request.GET.get('q', '').strip()
    cat_slug = request.GET.get('category', '').strip()
    min_price = _parse_decimal(request.GET.get('min_price', '').strip())
    max_price = _parse_decimal(request.GET.get('max_price', '').strip())
    in_stock_only = request.GET.get('in_stock') == '1'
    sort = request.GET.get('sort', 'newest')

    products = base_qs.select_related('category')

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    if cat_slug and not active_category:
        products = products.filter(category__slug=cat_slug)
        active_category = Category.objects.filter(slug=cat_slug, is_active=True).first()

    if min_price is not None:
        products = products.filter(price__gte=min_price)
    if max_price is not None:
        products = products.filter(price__lte=max_price)
    if in_stock_only:
        products = products.filter(stock__gt=0)

    sort_map = {
        'newest': ('-created_at',),
        'price_asc': ('price', '-created_at'),
        'price_desc': ('-price', '-created_at'),
        'featured': ('-is_featured', '-is_trending', '-created_at'),
        'discount': ('-discount_percent', '-created_at'),
    }
    products = products.order_by(*sort_map.get(sort, ('-created_at',)))

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'categories': Category.objects.filter(is_active=True),
        'active_category': active_category,
        'query': query,
        'min_price': request.GET.get('min_price', ''),
        'max_price': request.GET.get('max_price', ''),
        'in_stock_only': in_stock_only,
        'sort': sort,
        'wishlist_product_ids': _get_wishlist_ids(request.user),
    }


def shop_view(request):
    """Display all active products with search, category, price, and sort filters."""
    base_qs = Product.objects.filter(status=Product.STATUS_ACTIVE)
    context = _filter_and_paginate_products(request, base_qs)
    return render(request, 'shop.html', context)


def category_view(request, slug):
    """Display products filtered to a specific active Category."""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    base_qs = Product.objects.filter(
        status=Product.STATUS_ACTIVE, category=category
    )
    context = _filter_and_paginate_products(
        request, base_qs, active_category=category
    )
    return render(request, 'shop.html', context)


def product_detail_view(request, slug):
    """Display full product details, gallery, reviews, and related products."""
    product = get_object_or_404(
        Product.objects.select_related('category'),
        slug=slug,
        status=Product.STATUS_ACTIVE,
    )

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.warning(request, 'Please sign in to submit a product review.')
            return redirect('accounts:login')
        form = ReviewForm(request.POST)
        if form.is_valid():
            Review.objects.update_or_create(
                product=product,
                user=request.user,
                defaults={
                    'rating': int(form.cleaned_data['rating']),
                    'title': form.cleaned_data['title'],
                    'comment': form.cleaned_data['comment'],
                    'is_approved': True,
                },
            )
            messages.success(request, 'Thank you! Your review has been published.')
            return redirect('products:product_detail', slug=product.slug)
    else:
        form = ReviewForm()

    gallery = product.gallery_images.all()
    reviews = product.reviews.filter(is_approved=True).select_related('user')
    related_products = (
        Product.objects.filter(
            status=Product.STATUS_ACTIVE,
            category=product.category,
        )
        .exclude(pk=product.pk)
        .select_related('category')[:4]
    )

    wishlist_product_ids = _get_wishlist_ids(request.user)

    return render(
        request,
        'product_detail.html',
        {
            'product': product,
            'gallery': gallery,
            'reviews': reviews,
            'review_form': form,
            'related_products': related_products,
            'in_wishlist': product.id in wishlist_product_ids,
            'wishlist_product_ids': wishlist_product_ids,
        },
    )
