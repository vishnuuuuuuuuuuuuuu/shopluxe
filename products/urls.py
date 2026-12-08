"""URL routes for shop catalog, categories, and product details."""

from django.urls import path
from products import views

app_name = 'products'

urlpatterns = [
    path('shop/', views.shop_view, name='shop'),
    path('category/<slug:slug>/', views.category_view, name='category'),
    path('product/<slug:slug>/', views.product_detail_view, name='product_detail'),
]
