"""Customer storefront core views: Home, About Us, Contact Us, and Blog."""

from django.contrib import messages
from django.shortcuts import redirect, render
from core.forms import ContactForm
from products.models import Category, Product
from wishlist.models import WishlistItem


def home(request):
    """Render the SHOPLUXE homepage with dynamic MySQL categories and products."""
    categories = Category.objects.filter(is_active=True)[:8]
    trending_products = (
        Product.objects.filter(status=Product.STATUS_ACTIVE, is_trending=True)
        .select_related('category')[:5]
    )
    if not trending_products.exists():
        trending_products = (
            Product.objects.filter(status=Product.STATUS_ACTIVE)
            .select_related('category')[:5]
        )

    wishlist_product_ids = set()
    if request.user.is_authenticated:
        wishlist_product_ids = set(
            WishlistItem.objects.filter(wishlist__user=request.user).values_list(
                'product_id', flat=True
            )
        )

    return render(
        request,
        'home.html',
        {
            'categories': categories,
            'trending_products': trending_products,
            'wishlist_product_ids': wishlist_product_ids,
        },
    )


def about(request):
    """Render the About Us page."""
    return render(request, 'about.html')


def contact(request):
    """Handle Contact Us page rendering and MySQL submission storage."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Thank you for reaching out! Our team has received your message.',
            )
            return redirect('core:contact')
    else:
        form = ContactForm()
    return render(request, 'contact.html', {'form': form})


def blog(request):
    """Render the SHOPLUXE Blog / Journal page."""
    posts = [
        {
            'category': 'TECH & WEARABLES',
            'title': '5 Ways Smart Watch Series 9 Streamlines Your Daily Routine',
            'excerpt': 'From health tracking to quick notifications, see why minimalist smart wearables lead modern productivity.',
            'date': 'Nov 2026',
        },
        {
            'category': 'TRAVEL ESSENTIALS',
            'title': 'Packing Light: Choosing the Right Everyday Travel Backpack',
            'excerpt': 'Water-resistant fabrics, ergonomic straps, and organized tech sleeves make commuting effortless.',
            'date': 'Nov 2026',
        },
        {
            'category': 'HOME & LIVING',
            'title': 'Warm Ambient Lighting with the Handcrafted Moon Lamp',
            'excerpt': 'Transform your workspace or bedroom corner with soft 3D-textured glow and minimalist wooden stands.',
            'date': 'Oct 2026',
        },
    ]
    return render(request, 'blog.html', {'posts': posts})
