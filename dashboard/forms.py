"""Django ModelForms for the Custom Admin Dashboard."""

from django import forms
from core.models import StoreSettings
from orders.models import Coupon
from products.models import Category, Product


class ProductForm(forms.ModelForm):
    """Server-validated product creation and update form."""

    class Meta:
        model = Product
        fields = [
            'name',
            'category',
            'description',
            'price',
            'original_price',
            'discount_percent',
            'stock',
            'image',
            'is_featured',
            'is_trending',
            'status',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'original_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.00'}),
            'discount_percent': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '99'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_trending': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get('price')
        original_price = cleaned.get('original_price')
        if price and original_price and original_price < price:
            self.add_error(
                'original_price',
                'Original price cannot be less than the current selling price.',
            )
        return cleaned


class CategoryForm(forms.ModelForm):
    """Form for creating and editing product categories."""

    class Meta:
        model = Category
        fields = ['name', 'description', 'image', 'display_order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CouponForm(forms.ModelForm):
    """Form for creating and updating promotional coupon codes."""

    class Meta:
        model = Coupon
        fields = [
            'code',
            'discount_percentage',
            'minimum_order_amount',
            'expiry_date',
            'is_active',
        ]
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'LUXE15'}),
            'discount_percentage': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '90'}),
            'minimum_order_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'expiry_date': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['expiry_date'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S']


class StoreSettingsForm(forms.ModelForm):
    """Form for editing store identity, contact info, shipping rules, and logo."""

    class Meta:
        model = StoreSettings
        fields = [
            'store_name',
            'tagline',
            'store_email',
            'contact_number',
            'store_address',
            'shipping_charge',
            'free_shipping_threshold',
            'store_logo',
            'promo_bar_text',
        ]
        widgets = {
            'store_name': forms.TextInput(attrs={'class': 'form-control'}),
            'tagline': forms.TextInput(attrs={'class': 'form-control'}),
            'store_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'store_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'shipping_charge': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'free_shipping_threshold': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'store_logo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'promo_bar_text': forms.TextInput(attrs={'class': 'form-control'}),
        }
