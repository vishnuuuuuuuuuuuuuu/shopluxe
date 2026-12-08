"""Seller Portal views: authentication, analytics, products CRUD, orders, and store profile."""

from datetime import timedelta
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce, TruncDate, TruncMonth, TruncYear
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.forms import UserUpdateForm
from accounts.models import SellerProfile
from orders.models import Order, OrderItem
from products.models import Category, Product, ProductImage
from seller.decorators import is_seller_user, seller_required
from seller.forms import (
    SellerLoginForm,
    SellerProductForm,
    SellerProfileUpdateForm,
    SellerRegisterForm,
)


# ---------- Seller Authentication ----------

def seller_register_view(request):
    """Register a new seller account and SellerProfile."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('dashboard:overview')
        if is_seller_user(request.user):
            return redirect('seller:overview')
        return redirect('core:home')

    if request.method == 'POST':
        form = SellerRegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save(commit=False)
                user.email = form.cleaned_data['email']
                user.first_name = form.cleaned_data['first_name']
                user.last_name = form.cleaned_data['last_name']
                user.is_staff = False
                user.save()

                SellerProfile.objects.create(
                    user=user,
                    store_name=form.cleaned_data['store_name'],
                    phone=form.cleaned_data.get('phone', ''),
                    business_address=form.cleaned_data.get('business_address', ''),
                    gst_or_tax_id=form.cleaned_data.get('gst_or_tax_id', ''),
                    is_approved=True,
                )

            login(request, user)
            messages.success(
                request,
                f'Welcome to SHOPLUXE Seller Portal, {user.seller_profile.store_name}!',
            )
            return redirect('seller:overview')
    else:
        form = SellerRegisterForm()

    return render(request, 'seller_dashboard/register.html', {'form': form})


def seller_login_view(request):
    """Separate login page strictly for registered Seller accounts."""
    if request.user.is_authenticated and is_seller_user(request.user) and request.user.seller_profile.is_approved:
        return redirect('seller:overview')

    if request.method == 'POST':
        form = SellerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_staff:
                messages.error(request, 'Staff accounts must sign in through the Admin Portal.')
                return redirect('dashboard:login')
            if not hasattr(user, 'seller_profile'):
                messages.error(
                    request,
                    'This account is registered as a Customer, not a Seller.',
                )
                return render(request, 'seller_dashboard/login.html', {'form': form})
            if not user.seller_profile.is_approved:
                messages.error(
                    request,
                    'Your seller account is currently suspended or pending admin approval.',
                )
                return render(request, 'seller_dashboard/login.html', {'form': form})

            login(request, user)
            messages.success(
                request,
                f'Welcome back, {user.seller_profile.store_name}.',
            )
            return redirect('seller:overview')
    else:
        form = SellerLoginForm(request)

    return render(request, 'seller_dashboard/login.html', {'form': form})


@require_POST
def seller_logout_view(request):
    """Log out of Seller Portal safely via POST."""
    logout(request)
    messages.info(request, 'Signed out of Seller Portal.')
    return redirect('seller:login')


# ---------- Seller Dashboard & Analytics ----------

def _seller_valid_items(user):
    return OrderItem.objects.filter(
        product__seller=user
    ).exclude(order__status=Order.STATUS_CANCELLED)


@seller_required
def seller_overview(request):
    """Render live KPIs and recent orders strictly scoped to the logged-in seller."""
    seller_items = _seller_valid_items(request.user)
    total_revenue = seller_items.aggregate(
        total=Coalesce(Sum('line_total'), Decimal('0.00'))
    )['total']
    units_sold = seller_items.aggregate(units=Coalesce(Sum('quantity'), 0))['units']

    seller_orders = (
        Order.objects.filter(items__product__seller=request.user)
        .distinct()
        .order_by('-created_at')
    )
    total_orders = seller_orders.count()
    pending_orders = seller_orders.filter(status=Order.STATUS_PENDING).count()
    delivered_orders = seller_orders.filter(status=Order.STATUS_DELIVERED).count()

    my_products = Product.objects.filter(seller=request.user)
    total_products = my_products.count()
    low_stock_count = my_products.filter(stock__lte=5).count()

    recent_orders = []
    for order in seller_orders[:6]:
        own_total = (
            OrderItem.objects.filter(order=order, product__seller=request.user)
            .aggregate(total=Coalesce(Sum('line_total'), Decimal('0.00')))['total']
        )
        order.seller_subtotal = own_total
        recent_orders.append(order)

    return render(
        request,
        'seller_dashboard/dashboard.html',
        {
            'total_revenue': total_revenue,
            'units_sold': units_sold,
            'total_orders': total_orders,
            'total_products': total_products,
            'low_stock_count': low_stock_count,
            'pending_orders': pending_orders,
            'delivered_orders': delivered_orders,
            'recent_orders': recent_orders,
        },
    )


@seller_required
def seller_analytics_api(request):
    """JSON endpoint returning Chart.js series scoped to this seller's items."""
    valid_items = _seller_valid_items(request.user)
    now = timezone.now()

    daily_qs = (
        valid_items.filter(order__created_at__gte=now - timedelta(days=30))
        .annotate(day=TruncDate('order__created_at'))
        .values('day')
        .annotate(revenue=Sum('line_total'))
        .order_by('day')
    )
    monthly_qs = (
        valid_items.filter(order__created_at__gte=now - timedelta(days=365))
        .annotate(month=TruncMonth('order__created_at'))
        .values('month')
        .annotate(revenue=Sum('line_total'))
        .order_by('month')
    )
    yearly_qs = (
        valid_items.annotate(year=TruncYear('order__created_at'))
        .values('year')
        .annotate(revenue=Sum('line_total'))
        .order_by('year')
    )

    top_products = list(
        valid_items.values('product_name')
        .annotate(units=Sum('quantity'))
        .order_by('-units')[:5]
    )

    return JsonResponse(
        {
            'daily': {
                'labels': [r['day'].strftime('%b %d') for r in daily_qs if r['day']],
                'revenue': [float(r['revenue']) for r in daily_qs],
            },
            'monthly': {
                'labels': [r['month'].strftime('%b %Y') for r in monthly_qs if r['month']],
                'revenue': [float(r['revenue']) for r in monthly_qs],
            },
            'yearly': {
                'labels': [r['year'].strftime('%Y') for r in yearly_qs if r['year']],
                'revenue': [float(r['revenue']) for r in yearly_qs],
            },
            'top_products': {
                'labels': [p['product_name'] for p in top_products],
                'units': [int(p['units']) for p in top_products],
            },
        }
    )


# ---------- Seller Product Management ----------

@seller_required
def seller_product_list(request):
    """List, search, filter, and paginate only this seller's products."""
    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('category', '').strip()
    status_filter = request.GET.get('status', '').strip()

    products = (
        Product.objects.filter(seller=request.user)
        .select_related('category')
        .order_by('-created_at')
    )
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat_id:
        products = products.filter(category_id=cat_id)
    if status_filter:
        products = products.filter(status=status_filter)

    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'seller_dashboard/products.html',
        {
            'page_obj': page_obj,
            'products': page_obj.object_list,
            'categories': Category.objects.filter(is_active=True),
            'q': q,
            'cat_id': cat_id,
            'status_filter': status_filter,
        },
    )


def _save_seller_gallery(request, product):
    for uploaded in request.FILES.getlist('gallery_images'):
        ProductImage.objects.create(product=product, image=uploaded)


@seller_required
def seller_product_create(request):
    """Create a product owned by the current seller."""
    if request.method == 'POST':
        form = SellerProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user
            product.save()
            _save_seller_gallery(request, product)
            messages.success(request, f'Product "{product.name}" published to your store.')
            return redirect('seller:products')
    else:
        form = SellerProductForm()
    return render(request, 'seller_dashboard/add_product.html', {'form': form})


@seller_required
def seller_product_edit(request, pk):
    """Edit only a product owned by the current seller."""
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if request.method == 'POST':
        form = SellerProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            _save_seller_gallery(request, product)
            messages.success(request, f'Product "{product.name}" updated.')
            return redirect('seller:products')
    else:
        form = SellerProductForm(instance=product)

    return render(
        request,
        'seller_dashboard/edit_product.html',
        {'form': form, 'product': product, 'gallery': product.gallery_images.all()},
    )


@seller_required
@require_POST
def seller_product_delete(request, pk):
    """Delete only a product owned by the current seller."""
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    name = product.name
    product.delete()
    messages.info(request, f'Product "{name}" deleted.')
    return redirect('seller:products')


@seller_required
@require_POST
def seller_product_image_delete(request, image_id):
    """Remove a gallery image belonging to this seller's product."""
    img = get_object_or_404(ProductImage, pk=image_id, product__seller=request.user)
    product_id = img.product_id
    img.delete()
    messages.info(request, 'Gallery image removed.')
    return redirect('seller:product_edit', pk=product_id)


# ---------- Seller Orders (Scoped to Seller Items) ----------

@seller_required
def seller_order_list(request):
    """List orders that include at least one product owned by this seller."""
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    orders = (
        Order.objects.filter(items__product__seller=request.user)
        .distinct()
        .order_by('-created_at')
    )
    if q:
        orders = orders.filter(
            Q(order_number__icontains=q)
            | Q(full_name__icontains=q)
            | Q(email__icontains=q)
        )
    if status_filter:
        orders = orders.filter(status=status_filter)

    paginator = Paginator(orders, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    order_rows = []
    for order in page_obj.object_list:
        seller_items = OrderItem.objects.filter(order=order, product__seller=request.user)
        seller_subtotal = seller_items.aggregate(
            total=Coalesce(Sum('line_total'), Decimal('0.00'))
        )['total']
        seller_units = seller_items.aggregate(units=Coalesce(Sum('quantity'), 0))['units']
        order_rows.append(
            {
                'order': order,
                'seller_subtotal': seller_subtotal,
                'seller_units': seller_units,
            }
        )

    return render(
        request,
        'seller_dashboard/orders.html',
        {
            'page_obj': page_obj,
            'order_rows': order_rows,
            'status_choices': Order.STATUS_CHOICES,
            'q': q,
            'status_filter': status_filter,
        },
    )


@seller_required
def seller_order_detail(request, pk):
    """Display an order's shipping info and only this seller's purchased items."""
    order = get_object_or_404(
        Order.objects.filter(items__product__seller=request.user).distinct(),
        pk=pk,
    )
    seller_items = OrderItem.objects.filter(
        order=order, product__seller=request.user
    ).select_related('product')
    seller_subtotal = seller_items.aggregate(
        total=Coalesce(Sum('line_total'), Decimal('0.00'))
    )['total']

    return render(
        request,
        'seller_dashboard/order_detail.html',
        {
            'order': order,
            'seller_items': seller_items,
            'seller_subtotal': seller_subtotal,
        },
    )


# ---------- Seller Store Profile ----------

@seller_required
def seller_profile_view(request):
    """Update seller contact details and SellerProfile store settings."""
    seller_profile = request.user.seller_profile
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = SellerProfileUpdateForm(request.POST, instance=seller_profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Seller store profile updated.')
            return redirect('seller:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = SellerProfileUpdateForm(instance=seller_profile)

    return render(
        request,
        'seller_dashboard/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'seller_profile': seller_profile,
        },
    )
