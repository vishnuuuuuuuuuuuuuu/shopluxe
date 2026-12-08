/* ==========================================================================
   SHOPLUXE - Cart & Wishlist AJAX Handlers (CSRF-Protected)
   ========================================================================== */

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function updateNavbarCart(count, total) {
    const countEl = document.getElementById('slNavCartCount');
    const countMobileEl = document.getElementById('slNavCartCountMobile');
    const totalEl = document.getElementById('slNavCartTotal');
    if (countEl) countEl.textContent = count;
    if (countMobileEl) countMobileEl.textContent = count;
    if (totalEl) totalEl.textContent = `$${parseFloat(total).toFixed(2)}`;
}

document.addEventListener('DOMContentLoaded', () => {
    const csrftoken = getCookie('csrftoken');

    // Add to Cart forms (product cards & detail page)
    document.querySelectorAll('.sl-add-to-cart-form').forEach((form) => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalHtml = submitBtn ? submitBtn.innerHTML : '';
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Adding...';
            }

            try {
                const resp = await fetch(form.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrftoken,
                    },
                    body: new FormData(form),
                });
                const data = await resp.json();
                if (data.success) {
                    updateNavbarCart(data.cart_count, data.cart_total);
                    window.showShopluxeToast(data.message || 'Added to cart!');
                } else {
                    window.showShopluxeToast(data.message || 'Unable to add item.', true);
                }
            } catch (err) {
                window.showShopluxeToast('Network error while adding to cart.', true);
            } finally {
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalHtml;
                }
            }
        });
    });

    // Wishlist toggle buttons
    document.querySelectorAll('.sl-wishlist-btn').forEach((btn) => {
        btn.addEventListener('click', async (e) => {
            e.preventDefault();
            const url = btn.dataset.url;
            if (!url) return;

            try {
                const resp = await fetch(url, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrftoken,
                    },
                });
                if (resp.status === 401 || resp.redirected) {
                    window.location.href = btn.dataset.loginUrl || '/accounts/login/';
                    return;
                }
                const data = await resp.json();
                if (data.success) {
                    btn.classList.toggle('in-wishlist', data.added);
                    const icon = btn.querySelector('i');
                    if (icon) {
                        icon.className = data.added ? 'bi bi-heart-fill' : 'bi bi-heart';
                    }
                    window.showShopluxeToast(data.message);
                } else {
                    window.showShopluxeToast(data.message || 'Could not update wishlist.', true);
                }
            } catch (err) {
                window.showShopluxeToast('Unable to update wishlist.', true);
            }
        });
    });
});
