"""Checkout form capturing shipping details and Cash on Delivery selection."""

from django import forms
from orders.models import Order


class CheckoutForm(forms.ModelForm):
    """Server-validated checkout form (never accepts prices or totals from client)."""

    class Meta:
        model = Order
        fields = [
            'full_name',
            'email',
            'phone',
            'address',
            'city',
            'state',
            'pincode',
            'payment_method',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'John Doe'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1 234 567 8900'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Street address, apt/suite'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'New York'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'NY'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10001'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
        }
