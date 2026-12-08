"""URL routes for the Seller Portal."""

from django.urls import path
from seller import views

app_name = 'seller'

urlpatterns = [
    path('register/', views.seller_register_view, name='register'),
    path('login/', views.seller_login_view, name='login'),
    path('logout/', views.seller_logout_view, name='logout'),
    path('', views.seller_overview, name='overview'),
    path('api/analytics/', views.seller_analytics_api, name='analytics_api'),
    path('products/', views.seller_product_list, name='products'),
    path('products/add/', views.seller_product_create, name='product_add'),
    path('products/<int:pk>/edit/', views.seller_product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.seller_product_delete, name='product_delete'),
    path('products/image/<int:image_id>/delete/', views.seller_product_image_delete, name='product_image_delete'),
    path('orders/', views.seller_order_list, name='orders'),
    path('orders/<int:pk>/', views.seller_order_detail, name='order_detail'),
    path('profile/', views.seller_profile_view, name='profile'),
]
