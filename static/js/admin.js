/* ==========================================================================
   SHOPLUXE - Custom Admin Dashboard JS (Sidebar Toggle & Chart.js Analytics)
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    // Mobile sidebar toggle
    const toggleBtn = document.getElementById('admSidebarToggle');
    const sidebar = document.getElementById('admSidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
    }

    // Load live MySQL analytics into Chart.js if on Dashboard Overview
    const analyticsEndpoint = document.getElementById('admAnalyticsUrl')?.dataset.url;
    if (!analyticsEndpoint || typeof Chart === 'undefined') return;

    fetch(analyticsEndpoint, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
        .then((res) => res.json())
        .then((data) => {
            initRevenueChart(data);
            initOrderStatusChart(data);
            initBestSellersChart(data);
        })
        .catch((err) => console.error('Failed to load analytics:', err));
});

let revenueChartInstance = null;

function initRevenueChart(data) {
    const ctx = document.getElementById('admRevenueChart');
    if (!ctx) return;

    const renderMode = (mode) => {
        const series = data[mode] || data.daily;
        const labels = series.labels.length ? series.labels : ['No Data'];
        const values = series.revenue.length ? series.revenue : [0];

        if (revenueChartInstance) revenueChartInstance.destroy();
        revenueChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels,
                datasets: [{
                    label: 'Revenue ($)',
                    data: values,
                    borderColor: '#101B32',
                    backgroundColor: 'rgba(215, 185, 149, 0.28)',
                    fill: true,
                    tension: 0.35,
                    borderWidth: 2.5,
                    pointBackgroundColor: '#101B32',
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
    document.querySelectorAll('[data-revenue-mode]').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('[data-revenue-mode]').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            renderMode(btn.dataset.revenueMode);
        });
    });
}

function initOrderStatusChart(data) {
    const ctx = document.getElementById('admOrderStatusChart');
    if (!ctx) return;

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.order_status.labels,
            datasets: [{
                data: data.order_status.counts,
                backgroundColor: ['#F59E0B', '#3B82F6', '#06B6D4', '#10B981', '#EF4444'],
                borderWidth: 0,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom' } },
        },
    });
}

function initBestSellersChart(data) {
    const ctx = document.getElementById('admBestSellersChart');
    if (!ctx) return;

    const labels = data.best_sellers.labels.length ? data.best_sellers.labels : ['No Sales Yet'];
    const units = data.best_sellers.units.length ? data.best_sellers.units : [0];

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Units Sold',
                data: units,
                backgroundColor: '#101B32',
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
