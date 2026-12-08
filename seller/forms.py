"""Forms for Seller registration, login, product CRUD, and store profile."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from accounts.models import SellerProfile
from products.models import Product


class SellerRegisterForm(UserCreationForm):
    """Registration form for new Seller accounts and their SellerProfile."""

    first_name = forms.CharField(
        max_length=80,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=80,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seller@example.com'}),
    )
    store_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your store or brand name'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1 234 567 8900'}),
    )
    business_address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Warehouse / business address'}),
    )
    gst_or_tax_id = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional Tax / GST ID'}),
    )

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'store_name',
            'phone',
            'business_address',
            'gst_or_tax_id',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Choose seller username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Create password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm password'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_store_name(self):
        store_name = self.cleaned_data['store_name'].strip()
        if SellerProfile.objects.filter(store_name__iexact=store_name).exists():
            raise forms.ValidationError('This store name is already taken.')
        return store_name


class SellerLoginForm(AuthenticationForm):
    """Bootstrap-styled authentication form for Sellers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Seller username'})
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})


class SellerProductForm(forms.ModelForm):
    """Product creation and edit form scoped to Seller-manageable fields."""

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


class SellerProfileUpdateForm(forms.ModelForm):
    """Allows sellers to update their store details."""

    class Meta:
        model = SellerProfile
        fields = ['store_name', 'phone', 'business_address', 'gst_or_tax_id']
        widgets = {
            'store_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'business_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'gst_or_tax_id': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_store_name(self):
        store_name = self.cleaned_data['store_name'].strip()
        if (
            SellerProfile.objects.filter(store_name__iexact=store_name)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError('Another seller already uses this store name.')
        return store_name
