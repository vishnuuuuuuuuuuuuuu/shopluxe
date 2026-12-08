"""Order, OrderItem, and Coupon models for checkout and order management."""

import uuid
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from products.models import Product


class Coupon(models.Model):
    """Discount coupon managed in the Custom Admin Dashboard."""

    code = models.CharField(max_length=40, unique=True)
    discount_percentage = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    minimum_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00')
    )
    expiry_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def is_valid_for_subtotal(self, subtotal):
        """Verify coupon is active, unexpired, and meets minimum order value."""
        if not self.is_active:
            return False, 'This coupon is currently inactive.'
        if self.expiry_date < timezone.now():
            return False, 'This coupon has expired.'
        if subtotal < self.minimum_order_amount:
            return (
                False,
                f'Minimum order of ${self.minimum_order_amount} required for this coupon.',
            )
        return True, 'Coupon applied successfully.'

    def calculate_discount(self, subtotal):
        discount = (subtotal * Decimal(self.discount_percentage)) / Decimal('100')
        return discount.quantize(Decimal('0.01'))

    def __str__(self):
        return f'{self.code} ({self.discount_percentage}% OFF)'


class Order(models.Model):
    """Customer order with server-calculated totals and status tracking."""

    STATUS_PENDING = 'Pending'
    STATUS_CONFIRMED = 'Confirmed'
    STATUS_SHIPPED = 'Shipped'
    STATUS_DELIVERED = 'Delivered'
    STATUS_CANCELLED = 'Cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_SHIPPED, 'Shipped'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    PAYMENT_COD = 'COD'
    PAYMENT_CHOICES = [
        (PAYMENT_COD, 'Cash on Delivery'),
    ]

    order_number = models.CharField(
        max_length=32, unique=True, editable=False, db_index=True
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=20)
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00')
    )
    shipping_charge = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('0.00')
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(
        max_length=30, choices=PAYMENT_CHOICES, default=PAYMENT_COD
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = timezone.now().strftime('%Y%m%d')
            token = uuid.uuid4().hex[:6].upper()
            self.order_number = f'SLX-{stamp}-{token}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.order_number} ({self.status})'


class OrderItem(models.Model):
    """Immutable snapshot of each purchased item inside an Order."""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        related_name='order_items',
    )
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    line_total = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.line_total = (self.unit_price * self.quantity).quantize(
            Decimal('0.01')
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.quantity} x {self.product_name} ({self.order.order_number})'
