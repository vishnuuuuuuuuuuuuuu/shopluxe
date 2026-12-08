# SHOPLUXE — Full-Stack E-Commerce Website (Django + MySQL + Bootstrap 5)

**SHOPLUXE** (`EVERYTHING YOU NEED.`) is a complete Python full-stack e-commerce web application featuring both a **Customer Storefront** and a separate **Custom Admin Dashboard**, backed by **Django ORM** and **MySQL**.

---

## Project Structure

```text
shopluxe/
├── manage.py
├── requirements.txt
├── .env
├── .env.example
├── config/          # Project settings, root URLs, WSGI/ASGI
├── core/            # Home, About, Contact, Blog, StoreSettings, seed_shopluxe
├── accounts/        # Register, Login, Logout, Profile, Password Change
├── products/        # Category, Product, ProductImage, Review, Shop filters
├── cart/            # Guest session & authenticated user Cart + stock validation
├── orders/          # Coupon, Checkout (COD), Order, OrderItem, Order History
├── wishlist/        # Authenticated Wishlist & Move to Cart
├── newsletter/      # AJAX Newsletter subscription
├── dashboard/       # Custom Admin Dashboard + Chart.js APIs + CSV Exports
├── templates/       # Customer templates + templates/admin_dashboard/
├── static/          # CSS (style.css, responsive.css, admin.css), JS, hero image
└── media/           # Uploaded category, product, and store images
```

---

## Quick Start in VS Code

1. Open this folder in VS Code:
   - `File` -> `Open Folder...` -> select `C:\Users\VISHNU.S\.gemini\antigravity\scratch\shopluxe`
   - Or from terminal:
     ```powershell
     code "C:\Users\VISHNU.S\.gemini\antigravity\scratch\shopluxe"
     ```
2. Open the VS Code integrated terminal (`Ctrl + ~`) and run:
   ```powershell
   python manage.py check
   python manage.py runserver
   ```
   *(If setting up on a fresh machine, install dependencies with `pip install -r requirements.txt`, configure `.env` from `.env.example`, then run `python manage.py migrate` and `python manage.py seed_shopluxe`.)*

3. Or press **`F5`** in VS Code using the pre-configured **SHOPLUXE: Django Runserver** launch profile.

---

## URLs & Demo Credentials

- **Customer Storefront**: `http://127.0.0.1:8000/`
- **Shop & Filters**: `http://127.0.0.1:8000/shop/`
- **Custom Admin Dashboard**: `http://127.0.0.1:8000/admin-dashboard/login/`
  - **Staff Username**: `admin`
  - **Staff Password**: `Admin@12345`
- **Sample Coupon Code**: `LUXE15` (15% off orders over `$50.00`)
