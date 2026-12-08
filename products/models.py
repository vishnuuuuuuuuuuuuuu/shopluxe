"""Catalog models: Category, Product, ProductImage, and Review."""

from decimal import Decimal
from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Q
from django.utils.text import slugify


def _generate_unique_slug(instance, source_text, model_cls):
    """Generate a unique slug for Category or Product."""
    base_slug = slugify(source_text) or 'item'
    slug = base_slug
    counter = 1
    qs = model_cls.objects.exclude(pk=instance.pk)
    while qs.filter(slug=slug).exists():
        slug = f'{base_slug}-{counter}'
        counter += 1
    return slug


class Category(models.Model):
    """Product category displayed on Browse by Category and Shop filters."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _generate_unique_slug(self, self.name, Category)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    """Core sellable product stored in MySQL."""

    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
    ]

    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products'
    )
    seller = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='seller_products',
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    original_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )
    discount_percent = models.PositiveIntegerField(
        default=0, validators=[MaxValueValidator(99)]
    )
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    is_trending = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name='product_price_gt_zero',
            ),
            models.CheckConstraint(
                condition=Q(discount_percent__lte=99),
                name='product_discount_lte_99',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _generate_unique_slug(self, self.name, Product)
        # Auto-calculate discount_percent from original_price when omitted
        if (
            self.original_price
            and self.original_price > self.price
            and self.discount_percent == 0
        ):
            pct = ((self.original_price - self.price) / self.original_price) * 100
            self.discount_percent = min(99, max(0, round(pct)))
        super().save(*args, **kwargs)

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def seller_store_name(self):
        """Return the owning seller's store name, or None for store-owned items."""
        if self.seller_id and hasattr(self.seller, 'seller_profile'):
            return self.seller.seller_profile.store_name
        return None

    @property
    def approved_reviews(self):
        return self.reviews.filter(is_approved=True)

    @property
    def average_rating(self):
        avg = self.approved_reviews.aggregate(avg=Avg('rating'))['avg']
        return round(avg, 1) if avg is not None else 5.0

    @property
    def review_count(self):
        return self.approved_reviews.count()

    @property
    def star_icons(self):
        """Return 5 Bootstrap Icon classes representing average_rating."""
        rating = self.average_rating
        icons = []
        for idx in range(1, 6):
            if rating >= idx:
                icons.append('bi-star-fill')
            elif rating >= idx - 0.5:
                icons.append('bi-star-half')
            else:
                icons.append('bi-star')
        return icons

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    """Additional gallery images for a Product."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='gallery_images'
    )
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=150, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_primary', 'id']

    def __str__(self):
        return f'Image for {self.product.name}'


class Review(models.Model):
    """Customer rating and review for a Product, moderated in Custom Admin."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='reviews'
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='reviews'
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=150, blank=True)
    comment = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'user'],
                name='unique_review_per_user_product',
            )
        ]

    def __str__(self):
        return f'{self.product.name} ({self.rating}/5) by {self.user.username}'
