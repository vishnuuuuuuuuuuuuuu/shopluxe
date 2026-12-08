"""Custom Admin Dashboard views, Chart.js JSON analytics APIs, and CSV exports."""

import csv
from datetime import timedelta
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, Count, DecimalField, F, ProtectedError, Q, Sum, Value, When
from django.db.models.functions import Coalesce, TruncDate, TruncMonth, TruncYear
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.models import SellerProfile
from core.models import StoreSettings
from dashboard.decorators import staff_required
from dashboard.forms import CategoryForm, CouponForm, ProductForm, StoreSettingsForm
from newsletter.models import Newsletter
from orders.models import Coupon, Order, OrderItem
from products.models import Category, Product, ProductImage, Review


# ---------- Admin Authentication ----------

def admin_login_view(request):
    """Separate custom login page strictly for staff/superusers."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard:overview')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active and user.is_staff:
            login(request, user)
            messages.success(request, f'Welcome to SHOPLUXE Admin, {user.username}.')
            return redirect('dashboard:overview')
        if user is not None and hasattr(user, 'seller_profile'):
            messages.error(request, 'Seller accounts must sign in through the Seller Portal.')
        else:
            messages.error(request, 'Invalid staff credentials or insufficient permissions.')

    return render(request, 'admin_dashboard/login.html')


@require_POST
def admin_logout_view(request):
    """Log out of Custom Admin Dashboard safely via POST."""
    logout(request)
    messages.info(request, 'Signed out of Custom Admin Dashboard.')
    return redirect('dashboard:login')


# ---------- Overview & Live Analytics APIs ----------

@staff_required
def overview(request):
    """Render main admin KPIs calculated directly from MySQL records."""
    valid_orders = Order.objects.exclude(status=Order.STATUS_CANCELLED)
    total_revenue = valid_orders.aggregate(
        total=Coalesce(Sum('total_amount'), Decimal('0.00'))
    )['total']
    total_orders = Order.objects.count()
    total_products = Product.objects.count()
    total_customers = User.objects.filter(is_staff=False, seller_profile__isnull=True).count()
    pending_orders = Order.objects.filter(status=Order.STATUS_PENDING).count()
    delivered_orders = Order.objects.filter(status=Order.STATUS_DELIVERED).count()

    recent_orders = Order.objects.order_by('-created_at')[:8]
    best_sellers = (
        OrderItem.objects.exclude(order__status=Order.STATUS_CANCELLED)
        .values('product_name')
        .annotate(units_sold=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-units_sold')[:5]
    )

    return render(
        request,
        'admin_dashboard/dashboard.html',
        {
            'total_revenue': total_revenue,
            'total_orders': total_orders,
            'total_products': total_products,
            'total_customers': total_customers,
            'pending_orders': pending_orders,
            'delivered_orders': delivered_orders,
            'recent_orders': recent_orders,
            'best_sellers': best_sellers,
        },
    )


@staff_required
def analytics_api(request):
    """Provide real-time MySQL sales and order metrics as JSON for Chart.js."""
    now = timezone.now()
    valid_orders = Order.objects.exclude(status=Order.STATUS_CANCELLED)

    # Daily Sales (last 14 days)
    start_14 = now - timedelta(days=13)
    daily_qs = (
        valid_orders.filter(created_at__gte=start_14)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(revenue=Coalesce(Sum('total_amount'), Decimal('0.00')), orders=Count('id'))
        .order_by('day')
    )
    daily_map = {row['day']: row for row in daily_qs}
    daily_labels, daily_revenue, daily_orders = [], [], []
    for offset in range(14):
        d = (start_14 + timedelta(days=offset)).date()
        row = daily_map.get(d)
        daily_labels.append(d.strftime('%b %d'))
        daily_revenue.append(float(row['revenue']) if row else 0.0)
        daily_orders.append(row['orders'] if row else 0)

    # Monthly Sales (last 12 months)
    start_year = now - timedelta(days=365)
    monthly_qs = (
        valid_orders.filter(created_at__gte=start_year)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(revenue=Coalesce(Sum('total_amount'), Decimal('0.00')), orders=Count('id'))
        .order_by('month')
    )
    monthly_labels = [row['month'].strftime('%b %Y') for row in monthly_qs if row['month']]
    monthly_revenue = [float(row['revenue']) for row in monthly_qs if row['month']]

    # Yearly Sales
    yearly_qs = (
        valid_orders.annotate(year=TruncYear('created_at'))
        .values('year')
        .annotate(revenue=Coalesce(Sum('total_amount'), Decimal('0.00')), orders=Count('id'))
        .order_by('year')
    )
    yearly_labels = [row['year'].strftime('%Y') for row in yearly_qs if row['year']]
    yearly_revenue = [float(row['revenue']) for row in yearly_qs if row['year']]

    # Order Status Breakdown
    status_qs = Order.objects.values('status').annotate(count=Count('id'))
    status_map = {s['status']: s['count'] for s in status_qs}
    status_labels = [choice[0] for choice in Order.STATUS_CHOICES]
    status_counts = [status_map.get(lbl, 0) for lbl in status_labels]

    # Best Selling Products
    best_qs = (
        OrderItem.objects.exclude(order__status=Order.STATUS_CANCELLED)
        .values('product_name')
        .annotate(units=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-units')[:6]
    )
    best_labels = [b['product_name'] for b in best_qs]
    best_units = [int(b['units']) for b in best_qs]

    return JsonResponse(
        {
            'daily': {'labels': daily_labels, 'revenue': daily_revenue, 'orders': daily_orders},
            'monthly': {'labels': monthly_labels, 'revenue': monthly_revenue},
            'yearly': {'labels': yearly_labels, 'revenue': yearly_revenue},
            'order_status': {'labels': status_labels, 'counts': status_counts},
            'best_sellers': {'labels': best_labels, 'units': best_units},
        }
    )


# ---------- Product Management ----------

@staff_required
def product_list(request):
    """List, search, filter, and paginate products for admin management."""
    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('category', '').strip()
    status_filter = request.GET.get('status', '').strip()

    products = Product.objects.select_related('category', 'seller__seller_profile').order_by('-created_at')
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
        'admin_dashboard/products.html',
        {
            'page_obj': page_obj,
            'products': page_obj.object_list,
            'categories': Category.objects.all(),
            'q': q,
            'cat_id': cat_id,
            'status_filter': status_filter,
        },
    )


def _save_gallery_uploads(request, product):
    for uploaded in request.FILES.getlist('gallery_images'):
        ProductImage.objects.create(product=product, image=uploaded)


@staff_required
def product_create(request):
    """Create a new product and optional gallery images."""
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            _save_gallery_uploads(request, product)
            messages.success(request, f'Product "{product.name}" created.')
            return redirect('dashboard:products')
    else:
        form = ProductForm()
    return render(request, 'admin_dashboard/add_product.html', {'form': form})


@staff_required
def product_edit(request, pk):
    """Update product fields, stock, discount, and gallery images."""
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            _save_gallery_uploads(request, product)
            messages.success(request, f'Product "{product.name}" updated.')
            return redirect('dashboard:products')
    else:
        form = ProductForm(instance=product)

    return render(
        request,
        'admin_dashboard/edit_product.html',
        {'form': form, 'product': product, 'gallery': product.gallery_images.all()},
    )


@staff_required
@require_POST
def product_delete(request, pk):
    """Delete a product safely."""
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.info(request, f'Product "{name}" deleted.')
    return redirect('dashboard:products')


@staff_required
@require_POST
def product_image_delete(request, image_id):
    """Remove a single gallery image from a product."""
    img = get_object_or_404(ProductImage, pk=image_id)
    product_id = img.product_id
    img.delete()
    messages.info(request, 'Gallery image removed.')
    return redirect('dashboard:product_edit', pk=product_id)


# ---------- Category Management ----------

@staff_required
def category_list(request):
    """Manage categories: view, search, create, and edit."""
    q = request.GET.get('q', '').strip()
    edit_id = request.GET.get('edit')
    edit_instance = Category.objects.filter(pk=edit_id).first() if edit_id else None

    if request.method == 'POST':
        target_id = request.POST.get('category_id')
        instance = Category.objects.filter(pk=target_id).first() if target_id else None
        form = CategoryForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f'Category "{cat.name}" saved.')
            return redirect('dashboard:categories')
    else:
        form = CategoryForm(instance=edit_instance)

    categories = Category.objects.annotate(product_count=Count('products')).order_by('display_order', 'name')
    if q:
        categories = categories.filter(name__icontains=q)

    return render(
        request,
        'admin_dashboard/categories.html',
        {
            'categories': categories,
            'form': form,
            'edit_instance': edit_instance,
            'q': q,
        },
    )


@staff_required
@require_POST
def category_delete(request, pk):
    """Delete an empty category; protect categories with existing products."""
    cat = get_object_or_404(Category, pk=pk)
    try:
        name = cat.name
        cat.delete()
        messages.info(request, f'Category "{name}" deleted.')
    except ProtectedError:
        messages.error(
            request,
            f'Cannot delete "{cat.name}" because products are still assigned to it.',
        )
    return redirect('dashboard:categories')


# ---------- Order Management ----------

@staff_required
def order_list(request):
    """List all customer orders with status filtering and search."""
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    orders = Order.objects.select_related('user').order_by('-created_at')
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

    return render(
        request,
        'admin_dashboard/orders.html',
        {
            'page_obj': page_obj,
            'orders': page_obj.object_list,
            'status_choices': Order.STATUS_CHOICES,
            'q': q,
            'status_filter': status_filter,
        },
    )


def _apply_order_status_change(order, new_status):
    """Update order status atomically and restore stock if newly cancelled."""
    valid_statuses = {s[0] for s in Order.STATUS_CHOICES}
    if new_status not in valid_statuses or new_status == order.status:
        return False

    with transaction.atomic():
        if new_status == Order.STATUS_CANCELLED and order.status != Order.STATUS_CANCELLED:
            for item in order.items.select_related('product'):
                if item.product:
                    Product.objects.filter(pk=item.product_id).update(
                        stock=F('stock') + item.quantity
                    )
        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])
    return True


@staff_required
def order_detail_admin(request, pk):
    """View order details and update order status in MySQL immediately."""
    order = get_object_or_404(Order.objects.prefetch_related('items__product'), pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if _apply_order_status_change(order, new_status):
            messages.success(request, f'Order {order.order_number} marked as {new_status}.')
            return redirect('dashboard:order_detail', pk=order.pk)

    return render(
        request,
        'admin_dashboard/order_detail.html',
        {'order': order, 'status_choices': Order.STATUS_CHOICES},
    )


@staff_required
@require_POST
def order_status_update(request, pk):
    """Quick status update action from the orders table."""
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    if _apply_order_status_change(order, new_status):
        messages.success(request, f'Order {order.order_number} updated to {new_status}.')
    return redirect(request.META.get('HTTP_REFERER', 'dashboard:orders'))


# ---------- Customer Management ----------

@staff_required
def customer_list(request):
    """Display non-staff customers with order counts and spending totals (never passwords)."""
    q = request.GET.get('q', '').strip()
    filter_type = request.GET.get('filter', '').strip()

    customers = (
        User.objects.filter(is_staff=False, seller_profile__isnull=True)
        .select_related('profile')
        .annotate(
            total_orders=Count('orders', distinct=True),
            total_spending=Coalesce(
                Sum(
                    Case(
                        When(~Q(orders__status=Order.STATUS_CANCELLED), then='orders__total_amount'),
                        default=Value(Decimal('0.00')),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    )
                ),
                Decimal('0.00'),
            ),
        )
        .order_by('-date_joined')
    )

    if q:
        customers = customers.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(profile__phone__icontains=q)
        )

    if filter_type == 'buyers':
        customers = customers.filter(total_orders__gt=0)
    elif filter_type == 'no_orders':
        customers = customers.filter(total_orders=0)

    selected_customer = None
    selected_orders = []
    detail_id = request.GET.get('detail')
    if detail_id:
        selected_customer = User.objects.filter(
            pk=detail_id, is_staff=False, seller_profile__isnull=True
        ).select_related('profile').first()
        if selected_customer:
            selected_orders = Order.objects.filter(user=selected_customer).order_by('-created_at')

    return render(
        request,
        'admin_dashboard/customers.html',
        {
            'customers': customers,
            'q': q,
            'filter_type': filter_type,
            'selected_customer': selected_customer,
            'selected_orders': selected_orders,
        },
    )


# ---------- Review Management ----------

@staff_required
def review_list(request):
    """View, approve, hide, or delete customer reviews."""
    reviews = Review.objects.select_related('product', 'user').order_by('-created_at')
    return render(request, 'admin_dashboard/reviews.html', {'reviews': reviews})


@staff_required
@require_POST
def review_toggle(request, pk):
    """Toggle review approval visibility."""
    review = get_object_or_404(Review, pk=pk)
    review.is_approved = not review.is_approved
    review.save(update_fields=['is_approved', 'updated_at'])
    state = 'approved' if review.is_approved else 'hidden'
    messages.success(request, f'Review #{review.pk} is now {state}.')
    return redirect('dashboard:reviews')


@staff_required
@require_POST
def review_delete(request, pk):
    """Permanently remove an inappropriate review."""
    review = get_object_or_404(Review, pk=pk)
    review.delete()
    messages.info(request, 'Review deleted.')
    return redirect('dashboard:reviews')


# ---------- Coupon Management ----------

@staff_required
def coupon_list(request):
    """Create, edit, and view promotional coupons."""
    edit_id = request.GET.get('edit')
    edit_instance = Coupon.objects.filter(pk=edit_id).first() if edit_id else None

    if request.method == 'POST':
        target_id = request.POST.get('coupon_id')
        instance = Coupon.objects.filter(pk=target_id).first() if target_id else None
        form = CouponForm(request.POST, instance=instance)
        if form.is_valid():
            coupon = form.save()
            messages.success(request, f'Coupon "{coupon.code}" saved.')
            return redirect('dashboard:coupons')
    else:
        form = CouponForm(instance=edit_instance)

    coupons = Coupon.objects.all().order_by('-created_at')
    return render(
        request,
        'admin_dashboard/coupons.html',
        {'coupons': coupons, 'form': form, 'edit_instance': edit_instance},
    )


@staff_required
@require_POST
def coupon_delete(request, pk):
    """Delete a coupon."""
    coupon = get_object_or_404(Coupon, pk=pk)
    code = coupon.code
    coupon.delete()
    messages.info(request, f'Coupon "{code}" deleted.')
    return redirect('dashboard:coupons')


# ---------- Newsletter Subscribers ----------

@staff_required
def subscriber_list(request):
    """View and search newsletter subscribers."""
    q = request.GET.get('q', '').strip()
    subscribers = Newsletter.objects.all().order_by('-created_at')
    if q:
        subscribers = subscribers.filter(email__icontains=q)
    return render(
        request,
        'admin_dashboard/subscribers.html',
        {'subscribers': subscribers, 'q': q},
    )


@staff_required
def export_subscribers_csv(request):
    """Export newsletter subscribers to CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="shopluxe_subscribers.csv"'
    writer = csv.writer(response)
    writer.writerow(['ID', 'Email', 'Active', 'Subscribed At'])
    for sub in Newsletter.objects.order_by('-created_at'):
        writer.writerow([sub.id, sub.email, 'Yes' if sub.is_active else 'No', sub.created_at.strftime('%Y-%m-%d %H:%M')])
    return response


# ---------- Sales Reports & CSV Export ----------

def _filtered_report_orders(request):
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    orders = Order.objects.exclude(status=Order.STATUS_CANCELLED)
    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)
    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)
    return orders, start_date, end_date


@staff_required
def sales_reports(request):
    """Render filterable sales reports calculated from MySQL orders."""
    orders, start_date, end_date = _filtered_report_orders(request)

    total_revenue = orders.aggregate(total=Coalesce(Sum('total_amount'), Decimal('0.00')))['total']
    total_orders = orders.count()

    now = timezone.now()
    monthly_revenue = (
        orders.filter(created_at__year=now.year, created_at__month=now.month)
        .aggregate(total=Coalesce(Sum('total_amount'), Decimal('0.00')))['total']
    )

    best_products = (
        OrderItem.objects.filter(order__in=orders)
        .values('product_name')
        .annotate(units=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-revenue')[:10]
    )

    category_sales = (
        OrderItem.objects.filter(order__in=orders, product__isnull=False)
        .values(category_name=F('product__category__name'))
        .annotate(units=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-revenue')
    )

    return render(
        request,
        'admin_dashboard/reports.html',
        {
            'total_revenue': total_revenue,
            'total_orders': total_orders,
            'monthly_revenue': monthly_revenue,
            'best_products': best_products,
            'category_sales': category_sales,
            'start_date': start_date,
            'end_date': end_date,
        },
    )


@staff_required
def export_reports_csv(request):
    """Export filtered sales order summary as CSV."""
    orders, _, _ = _filtered_report_orders(request)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="shopluxe_sales_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Order ID', 'Customer', 'Email', 'Date', 'Subtotal', 'Discount', 'Shipping', 'Total', 'Status'])
    for order in orders.order_by('-created_at'):
        writer.writerow([
            order.order_number,
            order.full_name,
            order.email,
            order.created_at.strftime('%Y-%m-%d %H:%M'),
            order.subtotal,
            order.discount_amount,
            order.shipping_charge,
            order.total_amount,
            order.status,
        ])
    return response


# ---------- Store Settings ----------

@staff_required
def settings_view(request):
    """Update global StoreSettings stored in MySQL."""
    settings_obj = StoreSettings.get_settings()
    if request.method == 'POST':
        form = StoreSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Store settings updated successfully.')
            return redirect('dashboard:settings')
    else:
        form = StoreSettingsForm(instance=settings_obj)

    return render(
        request,
        'admin_dashboard/settings.html',
        {'form': form, 'settings_obj': settings_obj},
    )


# ---------- Seller Management ----------

@staff_required
def seller_list(request):
    """List registered sellers with product counts, revenue, and approval controls."""
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    sellers = (
        SellerProfile.objects.select_related('user')
        .annotate(
            product_count=Count('user__seller_products', distinct=True),
            total_sales=Coalesce(
                Sum(
                    Case(
                        When(
                            ~Q(user__seller_products__order_items__order__status=Order.STATUS_CANCELLED),
                            then='user__seller_products__order_items__line_total',
                        ),
                        default=Value(Decimal('0.00')),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    )
                ),
                Decimal('0.00'),
            ),
        )
        .order_by('-created_at')
    )

    if q:
        sellers = sellers.filter(
            Q(store_name__icontains=q)
            | Q(user__username__icontains=q)
            | Q(user__email__icontains=q)
            | Q(phone__icontains=q)
        )
    if status_filter == 'approved':
        sellers = sellers.filter(is_approved=True)
    elif status_filter == 'suspended':
        sellers = sellers.filter(is_approved=False)

    return render(
        request,
        'admin_dashboard/sellers.html',
        {'sellers': sellers, 'q': q, 'status_filter': status_filter},
    )


@staff_required
@require_POST
def seller_toggle_approval(request, pk):
    """Approve or suspend a Seller account."""
    seller_profile = get_object_or_404(SellerProfile, pk=pk)
    seller_profile.is_approved = not seller_profile.is_approved
    seller_profile.save(update_fields=['is_approved', 'updated_at'])
    state = 'approved' if seller_profile.is_approved else 'suspended'
    messages.success(request, f'Seller "{seller_profile.store_name}" is now {state}.')
    return redirect('dashboard:sellers')
