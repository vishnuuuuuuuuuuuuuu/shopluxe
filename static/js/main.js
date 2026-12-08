/* ==========================================================================
   SHOPLUXE - Main Frontend JavaScript (Hero Carousel, Search Drawer, Newsletter)
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    // 1. Navbar Search Toggle
    const searchToggleBtn = document.getElementById('slSearchToggle');
    const searchDrawer = document.getElementById('slSearchDrawer');
    const searchInput = document.getElementById('slSearchInput');

    if (searchToggleBtn && searchDrawer) {
        searchToggleBtn.addEventListener('click', () => {
            searchDrawer.classList.toggle('show');
            if (searchDrawer.classList.contains('show') && searchInput) {
                searchInput.focus();
            }
        });
    }

    // 2. Hero Carousel
    const slides = Array.from(document.querySelectorAll('.sl-hero-slide'));
    const dots = Array.from(document.querySelectorAll('.sl-carousel-dot'));
    const prevBtn = document.getElementById('slHeroPrev');
    const nextBtn = document.getElementById('slHeroNext');

    if (slides.length > 0) {
        let currentIndex = 0;
        let autoTimer = null;

        const showSlide = (idx) => {
            currentIndex = (idx + slides.length) % slides.length;
            slides.forEach((s, i) => s.classList.toggle('active', i === currentIndex));
            dots.forEach((d, i) => d.classList.toggle('active', i === currentIndex));
        };

        const restartAuto = () => {
            if (autoTimer) clearInterval(autoTimer);
            autoTimer = setInterval(() => showSlide(currentIndex + 1), 6000);
        };

        if (prevBtn) {
            prevBtn.addEventListener('click', () => {
                showSlide(currentIndex - 1);
                restartAuto();
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener('click', () => {
                showSlide(currentIndex + 1);
                restartAuto();
            });
        }
        dots.forEach((dot, idx) => {
            dot.addEventListener('click', () => {
                showSlide(idx);
                restartAuto();
            });
        });

        restartAuto();
    }

    // 3. AJAX Newsletter Subscription
    const newsletterForm = document.getElementById('slNewsletterForm');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const feedbackEl = document.getElementById('slNewsletterFeedback');
            const formData = new FormData(newsletterForm);

            try {
                const resp = await fetch(newsletterForm.action, {
                    method: 'POST',
                    headers: { 'X-Requested-With': 'XMLHttpRequest' },
                    body: formData,
                });
                const data = await resp.json();
                if (feedbackEl) {
                    feedbackEl.textContent = data.message;
                    feedbackEl.className = data.success
                        ? 'small mt-2 text-success fw-semibold'
                        : 'small mt-2 text-danger fw-semibold';
                }
                if (data.success) {
                    newsletterForm.reset();
                }
            } catch (err) {
                if (feedbackEl) {
                    feedbackEl.textContent = 'Could not subscribe right now. Please try again.';
                    feedbackEl.className = 'small mt-2 text-danger';
                }
            }
        });
    }
});

// Helper: Global Toast notification
window.showShopluxeToast = function (message, isError = false) {
    const container = document.getElementById('slToastContainer');
    if (!container) return;

    const toastEl = document.createElement('div');
    toastEl.className = `toast align-items-center text-white border-0 ${isError ? 'bg-danger' : 'bg-dark'}`;
    toastEl.setAttribute('role', 'alert');
    toastEl.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    container.appendChild(toastEl);
    const toast = new bootstrap.Toast(toastEl, { delay: 3000 });
    toast.show();
    toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
};
