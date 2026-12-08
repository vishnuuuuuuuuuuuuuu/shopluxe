/* ==========================================================================
   SHOPLUXE - Seller Portal JS (Sidebar Toggle & Chart.js Analytics)
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    const toggleBtn = document.getElementById('slrSidebarToggle');
    const sidebar = document.getElementById('slrSidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
    }

    const analyticsEndpoint = document.getElementById('slrAnalyticsUrl')?.dataset.url;
    if (!analyticsEndpoint || typeof Chart === 'undefined') return;

    fetch(analyticsEndpoint, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
        .then((res) => res.json())
        .then((data) => {
            initSellerRevenueChart(data);
            initSellerTopProductsChart(data);
        })
        .catch((err) => console.error('Failed to load seller analytics:', err));
});

let sellerRevenueChart = null;

function initSellerRevenueChart(data) {
    const ctx = document.getElementById('slrRevenueChart');
    if (!ctx) return;

    const renderMode = (mode) => {
        const series = data[mode] || data.daily;
        const labels = series.labels.length ? series.labels : ['No Sales Yet'];
        const values = series.revenue.length ? series.revenue : [0];

        if (sellerRevenueChart) sellerRevenueChart.destroy();
        sellerRevenueChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels,
                datasets: [{
                    label: 'Seller Revenue ($)',
                    data: values,
                    borderColor: '#0F2D2E',
                    backgroundColor: 'rgba(215, 185, 149, 0.30)',
                    fill: true,
                    tension: 0.35,
                    borderWidth: 2.5,
                    pointBackgroundColor: '#0F2D2E',
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { callback: (val) => `$${val}` },
                    },
                },
            },
        });
    };

    renderMode('daily');
    document.querySelectorAll('[data-slr-revenue-mode]').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('[data-slr-revenue-mode]').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            renderMode(btn.dataset.slrRevenueMode);
        });
    });
}

function initSellerTopProductsChart(data) {
    const ctx = document.getElementById('slrTopProductsChart');
    if (!ctx) return;

    const labels = data.top_products.labels.length ? data.top_products.labels : ['No Sales Yet'];
    const units = data.top_products.units.length ? data.top_products.units : [0];

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Units Sold',
                data: units,
                backgroundColor: '#0F2D2E',
                borderRadius: 6,
            }],
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { beginAtZero: true } },
        },
    });
}
