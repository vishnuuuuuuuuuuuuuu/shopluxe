"""Tests for 3-role authentication isolation (Admin, Seller, Customer) and Seller Portal."""

from decimal import Decimal
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from accounts.models import SellerProfile
from orders.models import Order, OrderItem
from products.models import Category, Product


class ThreeRolePortalTests(TestCase):
    """Verify separate logins, interfaces, ownership isolation, and admin controls."""

    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Accessories', is_active=True)

        self.admin_user = User.objects.create_superuser(
            username='admin1', email='admin1@shopluxe.com', password='Password123!'
        )
        self.customer_user = User.objects.create_user(
            username='cust1', email='cust1@shopluxe.com', password='Password123!'
        )
        self.seller_a = User.objects.create_user(
            username='sellera', email='sellera@shopluxe.com', password='Password123!'
        )
        self.seller_a_profile = SellerProfile.objects.create(
            user=self.seller_a, store_name='Alpha Studio', is_approved=True
        )
        self.seller_b = User.objects.create_user(
            username='sellerb', email='sellerb@shopluxe.com', password='Password123!'
        )
        self.seller_b_profile = SellerProfile.objects.create(
            user=self.seller_b, store_name='Beta Goods', is_approved=True
        )

    def test_seller_registration_creates_profile_and_allows_dashboard(self):
        resp = self.client.post(
            reverse('seller:register'),
            {
                'username': 'newseller',
                'first_name': 'Nadia',
                'last_name': 'Khan',
                'email': 'nadia@store.com',
                'store_name': 'Nadia Crafts',
                'phone': '9998887776',
                'business_address': '42 Craft Ave',
                'gst_or_tax_id': 'GST123',
                'password1': 'StrongPass99!',
                'password2': 'StrongPass99!',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('seller:overview'))
        user = User.objects.get(username='newseller')
        self.assertFalse(user.is_staff)
        self.assertEqual(user.seller_profile.store_name, 'Nadia Crafts')

        dash = self.client.get(reverse('seller:overview'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Nadia Crafts')

    def test_three_role_login_and_access_isolation(self):
        # Customer blocked from Seller Portal and Admin Portal
        self.client.login(username='cust1', password='Password123!')
        self.assertEqual(self.client.get(reverse('seller:overview')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:overview')).status_code, 403)
        self.client.logout()

        # Customer cannot sign in via seller login form
        resp = self.client.post(
            reverse('seller:login'),
            {'username': 'cust1', 'password': 'Password123!'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'not a Seller')

        # Seller cannot sign in via Customer login or Admin login
        resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'sellera', 'password': 'Password123!'},
        )
        self.assertRedirects(resp, reverse('seller:login'), fetch_redirect_response=False)

        resp = self.client.post(
            reverse('dashboard:login'),
            {'username': 'sellera', 'password': 'Password123!'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Seller Portal')

        # Seller signed in via Seller login gets Seller dashboard, blocked from Admin
        resp = self.client.post(
            reverse('seller:login'),
            {'username': 'sellera', 'password': 'Password123!'},
        )
        self.assertRedirects(resp, reverse('seller:overview'))
        self.assertEqual(self.client.get(reverse('dashboard:overview')).status_code, 403)
        self.client.logout()

        # Admin blocked from Seller dashboard and redirected from Customer login
        resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'admin1', 'password': 'Password123!'},
        )
        self.assertRedirects(resp, reverse('dashboard:login'), fetch_redirect_response=False)

        self.client.login(username='admin1', password='Password123!')
        self.assertEqual(self.client.get(reverse('seller:overview')).status_code, 403)

    def test_seller_product_ownership_and_scoped_orders_analytics(self):
        self.client.login(username='sellera', password='Password123!')
        create_resp = self.client.post(
            reverse('seller:product_add'),
            {
                'name': 'Alpha Leather Tote',
                'category': self.category.id,
                'description': 'Handcrafted leather tote',
                'price': '80.00',
                'discount_percent': '0',
                'stock': '12',
                'status': Product.STATUS_ACTIVE,
            },
        )
        self.assertRedirects(create_resp, reverse('seller:products'))
        prod_a = Product.objects.get(name='Alpha Leather Tote')
        self.assertEqual(prod_a.seller, self.seller_a)

        prod_b = Product.objects.create(
            category=self.category,
            seller=self.seller_b,
            name='Beta Silk Scarf',
            description='Pure silk scarf',
            price=Decimal('50.00'),
            stock=10,
            status=Product.STATUS_ACTIVE,
        )

        # Storefront product detail shows Seller's store name
        detail_resp = self.client.get(reverse('products:product_detail', args=[prod_a.slug]))
        self.assertContains(detail_resp, 'Alpha Studio')

        # Seller A cannot edit or delete Seller B's product
        self.assertEqual(
            self.client.get(reverse('seller:product_edit', args=[prod_b.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('seller:product_delete', args=[prod_b.pk])).status_code,
            404,
        )

        # Order containing both sellers' items: Seller A sees only Alpha Leather Tote
        order = Order.objects.create(
            user=self.customer_user,
            full_name='Cust One',
            email='cust1@shopluxe.com',
            phone='1234567890',
            address='1 Road',
            city='City',
            state='ST',
            pincode='12345',
            subtotal=Decimal('210.00'),
            total_amount=Decimal('210.00'),
        )
        OrderItem.objects.create(
            order=order,
            product=prod_a,
            product_name=prod_a.name,
            unit_price=Decimal('80.00'),
            quantity=2,
            line_total=Decimal('160.00'),
        )
        OrderItem.objects.create(
            order=order,
            product=prod_b,
            product_name=prod_b.name,
            unit_price=Decimal('50.00'),
            quantity=1,
            line_total=Decimal('50.00'),
        )

        orders_resp = self.client.get(reverse('seller:orders'))
        self.assertContains(orders_resp, order.order_number)
        self.assertContains(orders_resp, '$160.00')

        order_detail = self.client.get(reverse('seller:order_detail', args=[order.pk]))
        self.assertContains(order_detail, 'Alpha Leather Tote')
        self.assertNotContains(order_detail, 'Beta Silk Scarf')

        analytics = self.client.get(reverse('seller:analytics_api')).json()
        self.assertEqual(analytics['top_products']['labels'], ['Alpha Leather Tote'])
        self.assertEqual(analytics['top_products']['units'], [2])

    def test_admin_seller_management_and_customer_exclusion(self):
        self.client.login(username='admin1', password='Password123!')

        # Customers page excludes sellers
        cust_page = self.client.get(reverse('dashboard:customers'))
        self.assertContains(cust_page, 'cust1')
        self.assertNotContains(cust_page, 'sellera')

        # Sellers page lists sellers and allows suspension
        sellers_page = self.client.get(reverse('dashboard:sellers'))
        self.assertContains(sellers_page, 'Alpha Studio')

        toggle_resp = self.client.post(
            reverse('dashboard:seller_toggle', args=[self.seller_a_profile.pk])
        )
        self.assertRedirects(toggle_resp, reverse('dashboard:sellers'))
        self.seller_a_profile.refresh_from_db()
        self.assertFalse(self.seller_a_profile.is_approved)

        # Suspended seller is blocked from Seller Portal
        self.client.logout()
        self.client.login(username='sellera', password='Password123!')
        self.assertEqual(self.client.get(reverse('seller:overview')).status_code, 403)
