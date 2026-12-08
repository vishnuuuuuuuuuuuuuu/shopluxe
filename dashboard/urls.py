"""URL routes for the Custom Admin Dashboard."""

from django.urls import path
from dashboard import views

app_name = 'dashboard'

urlpatterns = [
    path('login/', views.admin_login_view, name='login'),
    path('logout/', views.admin_logout_view, name='logout'),
    path('', views.overview, name='overview'),
    path('api/analytics/', views.analytics_api, name='analytics_api'),
    # Products
    path('products/', views.product_list, name='products'),
    path('products/add/', views.product_create, name='product_add'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('products/image/<int:image_id>/delete/', views.product_image_delete, name='product_image_delete'),
    # Categories
    path('categories/', views.category_list, name='categories'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    # Orders
    path('orders/', views.order_list, name='orders'),
    path('orders/<int:pk>/', views.order_detail_admin, name='order_detail'),
    path('orders/<int:pk>/status/', views.order_status_update, name='order_status_update'),
    # Customers
    path('customers/', views.customer_list, name='customers'),
    # Sellers
    path('sellers/', views.seller_list, name='sellers'),
    path('sellers/<int:pk>/toggle/', views.seller_toggle_approval, name='seller_toggle'),
    # Reviews
    path('reviews/', views.review_list, name='reviews'),
    path('reviews/<int:pk>/toggle/', views.review_toggle, name='review_toggle'),
    path('reviews/<int:pk>/delete/', views.review_delete, name='review_delete'),
    # Coupons
    path('coupons/', views.coupon_list, name='coupons'),
    path('coupons/<int:pk>/delete/', views.coupon_delete, name='coupon_delete'),
    # Newsletter Subscribers
    path('subscribers/', views.subscriber_list, name='subscribers'),
    path('subscribers/export/', views.export_subscribers_csv, name='export_subscribers_csv'),
    # Sales Reports
    path('reports/', views.sales_reports, name='reports'),
    path('reports/export/', views.export_reports_csv, name='export_reports_csv'),
    # Store Settings
    path('settings/', views.settings_view, name='settings'),
]
