"""Management command to seed MySQL with SHOPLUXE catalog, images, and demo data."""

from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw
from core.models import StoreSettings
from orders.models import Coupon
from products.models import Category, Product


def _create_placeholder_png(bg_hex, accent_hex, label):
    """Create a clean minimalist studio-style PNG thumbnail using Pillow."""
    img = Image.new('RGB', (600, 600), bg_hex)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([90, 90, 510, 510], radius=36, outline=accent_hex, width=6)
    draw.ellipse([210, 180, 390, 360], fill=accent_hex)
    draw.text((150, 420), label[:24], fill='#101B32')
    buf = BytesIO()
    img.save(buf, format='PNG')
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = 'Seed MySQL database with SHOPLUXE categories, products, coupon, and staff user.'

    def handle(self, *args, **options):
        StoreSettings.get_settings()

        categories_data = [
            ('Accessories', 1, '#F7F6F4', '#D7B995'),
            ('Electronics', 2, '#F7F6F4', '#101B32'),
            ('Home & Living', 3, '#F7F6F4', '#A9845B'),
            ('Fashion', 4, '#F7F6F4', '#C7A882'),
            ('Beauty', 5, '#F7F6F4', '#D7B995'),
            ('Sports', 6, '#F7F6F4', '#101B32'),
            ('Toys & Games', 7, '#F7F6F4', '#C2A076'),
        ]

        cat_objs = {}
        for name, order, bg, accent in categories_data:
            cat, created = Category.objects.get_or_create(
                name=name,
                defaults={'display_order': order, 'is_active': True},
            )
            if not cat.image:
                cat.image.save(
                    f'{cat.slug}.png',
                    _create_placeholder_png(bg, accent, name.upper()),
                    save=True,
                )
            cat_objs[name] = cat

        products_data = [
            {
                'name': 'Smart Watch Series 9',
                'category': 'Electronics',
                'price': Decimal('159.99'),
                'original_price': Decimal('199.99'),
                'discount_percent': 20,
                'stock': 25,
                'is_trending': True,
                'is_featured': True,
                'description': 'AMOLED always-on display, heart rate & sleep tracking, 7-day battery life, and water resistance.',
            },
            {
                'name': 'Travel Backpack',
                'category': 'Accessories',
                'price': Decimal('49.99'),
                'original_price': Decimal('59.00'),
                'discount_percent': 15,
                'stock': 40,
                'is_trending': True,
                'is_featured': True,
                'description': 'Water-resistant minimalist travel backpack with padded 16-inch laptop sleeve and ergonomic straps.',
            },
            {
                'name': 'Wireless Earbuds',
                'category': 'Electronics',
                'price': Decimal('29.99'),
                'original_price': None,
                'discount_percent': 0,
                'stock': 60,
                'is_trending': True,
                'is_featured': True,
                'description': 'Active noise cancellation, crystal-clear call quality, and 28 hours of charging case playback.',
            },
            {
                'name': 'Perfume For Men',
                'category': 'Beauty',
                'price': Decimal('69.99'),
                'original_price': Decimal('89.99'),
                'discount_percent': 22,
                'stock': 30,
                'is_trending': True,
                'is_featured': True,
                'description': 'Woody aromatic Eau de Parfum blending citrus zest, cedarwood, and warm amber notes.',
            },
            {
                'name': 'Moon Lamp',
                'category': 'Home & Living',
                'price': Decimal('24.99'),
                'original_price': None,
                'discount_percent': 0,
                'stock': 50,
                'is_trending': True,
                'is_featured': True,
                'description': '3D-printed lunar ambient night lamp with touch dimmer, warm/cool light modes, and wooden stand.',
            },
            {
                'name': 'Classic Aviator Sunglasses',
                'category': 'Accessories',
                'price': Decimal('39.99'),
                'original_price': Decimal('49.99'),
                'discount_percent': 20,
                'stock': 35,
                'is_trending': False,
                'is_featured': True,
                'description': 'Polarized UV400 lenses with lightweight matte acetate frames.',
            },
            {
                'name': 'Minimalist Leather Sneakers',
                'category': 'Fashion',
                'price': Decimal('79.99'),
                'original_price': Decimal('99.99'),
                'discount_percent': 20,
                'stock': 22,
                'is_trending': False,
                'is_featured': True,
                'description': 'Crisp white full-grain leather sneakers with cushioned comfort insole.',
            },
            {
                'name': 'Cast Iron Dumbbell Set',
                'category': 'Sports',
                'price': Decimal('54.99'),
                'original_price': None,
                'discount_percent': 0,
                'stock': 18,
                'is_trending': False,
                'is_featured': False,
                'description': 'Anti-roll hex dumbbells with textured non-slip grip for home strength workouts.',
            },
            {
                'name': 'Plush Teddy Bear',
                'category': 'Toys & Games',
                'price': Decimal('19.99'),
                'original_price': Decimal('24.99'),
                'discount_percent': 20,
                'stock': 45,
                'is_trending': False,
                'is_featured': False,
                'description': 'Ultra-soft hypoallergenic plush companion perfect for gifts and nurseries.',
            },
        ]

        for p_data in products_data:
            cat = cat_objs[p_data['category']]
            prod, _ = Product.objects.get_or_create(
                name=p_data['name'],
                defaults={
                    'category': cat,
                    'description': p_data['description'],
                    'price': p_data['price'],
                    'original_price': p_data['original_price'],
                    'discount_percent': p_data['discount_percent'],
                    'stock': p_data['stock'],
                    'is_trending': p_data['is_trending'],
                    'is_featured': p_data['is_featured'],
                    'status': Product.STATUS_ACTIVE,
                },
            )
            if not prod.image:
                prod.image.save(
                    f'{prod.slug}.png',
                    _create_placeholder_png('#F7F6F4', '#101B32', prod.name.upper()),
                    save=True,
                )

        Coupon.objects.get_or_create(
            code='LUXE15',
            defaults={
                'discount_percentage': 15,
                'minimum_order_amount': Decimal('50.00'),
                'expiry_date': timezone.now() + timedelta(days=90),
                'is_active': True,
            },
        )

        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@shopluxe.com', 'Admin@12345')

        self.stdout.write(self.style.SUCCESS('SHOPLUXE sample data seeded successfully into MySQL!'))
