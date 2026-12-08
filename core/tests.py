"""End-to-end integration tests for SHOPLUXE storefront and Custom Admin Dashboard."""

from datetime import timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from newsletter.models import Newsletter
from orders.models import Coupon, Order
from products.models import Category, Product, Review
from wishlist.models import WishlistItem


class ShopluxeEndToEndTests(TestCase):
    """Covers auth, catalog, cart, wishlist, checkout, stock reduction, and custom admin."""

    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Electronics', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Smart Watch Series 9',
            description='AMOLED fitness watch',
            price=Decimal('159.99'),
            original_price=Decimal('199.99'),
            discount_percent=20,
            stock=10,
            is_trending=True,
            status=Product.STATUS_ACTIVE,
        )
        self.coupon = Coupon.objects.create(
            code='LUXE10',
            discount_percentage=10,
            minimum_order_amount=Decimal('50.00'),
            expiry_date=timezone.now() + timedelta(days=30),
            is_active=True,
        )
        self.staff_user = User.objects.create_superuser(
            username='staffadmin', email='staff@shopluxe.com', password='StaffPassword123!'
        )

    def test_customer_registration_login_logout(self):
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'alice',
                'first_name': 'Alice',
                'last_name': 'Smith',
                'email': 'alice@example.com',
                'phone': '9876543210',
                'password1': 'StrongPass99!',
                'password2': 'StrongPass99!',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(username='alice').exists())

        self.client.post(reverse('accounts:logout'))
        login_resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'alice', 'password': 'StrongPass99!'},
        )
        self.assertEqual(login_resp.status_code, 302)

    def test_shop_search_and_category_filter(self):
        home_resp = self.client.get(reverse('core:home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'Smart Watch Series 9')

        shop_resp = self.client.get(reverse('products:shop'), {'q': 'Smart Watch'})
        self.assertEqual(shop_resp.status_code, 200)
        self.assertContains(shop_resp, 'Smart Watch Series 9')

        cat_resp = self.client.get(reverse('products:category', args=[self.category.slug]))
        self.assertEqual(cat_resp.status_code, 200)
        self.assertContains(cat_resp, 'Smart Watch Series 9')

    def test_cart_wishlist_checkout_and_stock_reduction(self):
        # Register & login customer
        customer = User.objects.create_user(
            username='bob', email='bob@example.com', password='BobPassword123!'
        )
        self.client.login(username='bob', password='BobPassword123!')

        # Add to wishlist then move to cart
        w_resp = self.client.post(reverse('wishlist:toggle_wishlist', args=[self.product.id]))
        self.assertEqual(w_resp.status_code, 302)
        w_item = WishlistItem.objects.get(wishlist__user=customer, product=self.product)
        move_resp = self.client.post(reverse('wishlist:move_to_cart', args=[w_item.id]))
        self.assertEqual(move_resp.status_code, 302)

        # Increase quantity to 2
        cart_resp = self.client.get(reverse('cart:cart_detail'))
        self.assertContains(cart_resp, 'Smart Watch Series 9')
        cart_item_id = cart_resp.context['cart_items'][0].id
        self.client.post(
            reverse('cart:update_cart_item', args=[cart_item_id]),
            {'action': 'increase'},
        )

        # Apply coupon
        self.client.post(reverse('orders:apply_coupon'), {'coupon_code': 'LUXE10'})

        # Place order (tampered total in POST should be ignored)
        order_resp = self.client.post(
            reverse('orders:checkout'),
            {
                'full_name': 'Bob Buyer',
                'email': 'bob@example.com',
                'phone': '5551234567',
                'address': '100 Main St',
                'city': 'New York',
                'state': 'NY',
                'pincode': '10001',
                'payment_method': 'COD',
                'total_amount': '1.00',
            },
        )
        self.assertEqual(order_resp.status_code, 302)
        order = Order.objects.get(user=customer)
        self.assertEqual(order.subtotal, Decimal('319.98'))
        self.assertEqual(order.discount_amount, Decimal('32.00'))
        self.assertEqual(order.total_amount, Decimal('287.98'))

        # Verify stock reduced from 10 to 8
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

        # Order history accessible
        hist_resp = self.client.get(reverse('orders:order_history'))
        self.assertContains(hist_resp, order.order_number)

    def test_newsletter_subscription(self):
        resp = self.client.post(
            reverse('newsletter:subscribe'),
            {'email': 'reader@shopluxe.com'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Newsletter.objects.filter(email='reader@shopluxe.com').exists())

    def test_custom_admin_security_and_operations(self):
        # Non-staff customer must be blocked from custom admin
        User.objects.create_user(username='normal', password='NormalPassword123!')
        self.client.login(username='normal', password='NormalPassword123!')
        blocked = self.client.get(reverse('dashboard:overview'))
        self.assertEqual(blocked.status_code, 403)

        # Staff login via custom admin login
        self.client.logout()
        login_resp = self.client.post(
            reverse('dashboard:login'),
            {'username': 'staffadmin', 'password': 'StaffPassword123!'},
        )
        self.assertEqual(login_resp.status_code, 302)

        # Dashboard overview and analytics JSON API
        dash_resp = self.client.get(reverse('dashboard:overview'))
        self.assertEqual(dash_resp.status_code, 200)
        api_resp = self.client.get(reverse('dashboard:analytics_api'))
        self.assertEqual(api_resp.status_code, 200)
        self.assertIn('daily', api_resp.json())

        # Admin Product CRUD
        create_resp = self.client.post(
            reverse('dashboard:product_add'),
            {
                'name': 'Moon Lamp',
                'category': self.category.id,
                'description': 'Ambient glow lamp',
                'price': '24.99',
                'discount_percent': '0',
                'stock': '15',
                'status': 'active',
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        self.assertTrue(Product.objects.filter(name='Moon Lamp').exists())

        # Admin Category CRUD
        cat_resp = self.client.post(
            reverse('dashboard:categories'),
            {'name': 'Home & Living', 'description': 'Decor', 'display_order': 2, 'is_active': True},
        )
        self.assertEqual(cat_resp.status_code, 302)
        self.assertTrue(Category.objects.filter(name='Home & Living').exists())

        # Admin Sales Report & CSV export
        rep_resp = self.client.get(reverse('dashboard:reports'))
        self.assertEqual(rep_resp.status_code, 200)
        csv_resp = self.client.get(reverse('dashboard:export_reports_csv'))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp['Content-Type'], 'text/csv')
