fetchDashboardData();
setupNavigation();
setInterval(fetchDashboardData, 5000);

/**
 * Fetch both orders and products in parallel and update the UI.
 */
async function fetchDashboardData() {
    await Promise.all([loadOrders(), loadProducts()]);
}

/**
 * Wire up sidebar navigation between Orders and Products views.
 */
function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-links li');
    const views = document.querySelectorAll('.view');
    const pageTitle = document.getElementById('page-title');

    navItems.forEach((item) => {
        item.addEventListener('click', () => {
            navItems.forEach((nav) => nav.classList.remove('active'));
            item.classList.add('active');

            const tabId = item.dataset.tab;
            views.forEach((view) => {
                const isActive = view.id === tabId;
                view.classList.toggle('active-view', isActive);
                view.classList.toggle('hidden-view', !isActive);
            });

            pageTitle.textContent = tabId === 'products-view' ? 'Product Catalog' : 'Recent Orders';
        });
    });
}

/**
 * Load orders from the backend and render the orders table + stats.
 */
async function loadOrders() {
    const table = document.getElementById('orders-table-body');

    try {
        const response = await fetch('/api/orders');
        if (!response.ok) {
            throw new Error(`Orders request failed: ${response.status}`);
        }

        const orders = await response.json();
        renderOrders(table, orders);
        updateOrderStats(orders);
    } catch (error) {
        table.innerHTML = '<tr><td colspan="6" class="loading-state">Unable to load orders.</td></tr>';
        document.getElementById('total-orders').textContent = '0';
        document.getElementById('pending-orders').textContent = '0';
        document.getElementById('total-revenue').textContent = '₹0';
        console.error(error);
    }
}

/**
 * Load products from the backend and render the products table.
 */
async function loadProducts() {
    const table = document.getElementById('products-table-body');

    try {
        const response = await fetch('/api/products');
        if (!response.ok) {
            throw new Error(`Products request failed: ${response.status}`);
        }

        const products = await response.json();
        renderProducts(table, products);
    } catch (error) {
        table.innerHTML = '<tr><td colspan="3" class="loading-state">Unable to load products.</td></tr>';
        console.error(error);
    }
}

/**
 * Render the orders table body.
 * @param {HTMLElement} table
 * @param {Array} orders
 */
function renderOrders(table, orders) {
    if (!orders.length) {
        table.innerHTML = '<tr><td colspan="6" class="loading-state">No orders yet.</td></tr>';
        return;
    }

    table.innerHTML = orders.map((order) => `
        <tr>
            <td>${order.order_id}</td>
            <td>${order.product}</td>
            <td>${order.qty}</td>
            <td>₹${formatCurrency(order.amount)}</td>
            <td>${order.customer}</td>
            <td>${renderStatusBadge(order.status)}</td>
        </tr>
    `).join('');
}

/**
 * Render the products table body.
 * @param {HTMLElement} table
 * @param {Array} products
 */
function renderProducts(table, products) {
    if (!products.length) {
        table.innerHTML = '<tr><td colspan="3" class="loading-state">No products found.</td></tr>';
        return;
    }

    table.innerHTML = products.map((product) => `
        <tr>
            <td>${product.id}</td>
            <td>${product.name}</td>
            <td>₹${formatCurrency(product.price)}</td>
        </tr>
    `).join('');
}

/**
 * Update the KPI cards based on the loaded orders.
 * @param {Array} orders
 */
function updateOrderStats(orders) {
    const pendingOrders = orders.filter((order) => order.status === 'Pending').length;
    const revenue = orders.reduce((sum, order) => sum + Number(order.amount || 0), 0);

    document.getElementById('total-orders').textContent = String(orders.length);
    document.getElementById('pending-orders').textContent = String(pendingOrders);
    document.getElementById('total-revenue').textContent = `₹${formatCurrency(revenue)}`;
}

/**
 * Format a number for INR display (no decimals).
 * @param {number|string} value
 * @returns {string}
 */
function formatCurrency(value) {
    return Number(value || 0).toLocaleString('en-IN', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 0,
    });
}

/**
 * Render an order status badge matching the dashboard CSS.
 * @param {string} status
 * @returns {string}
 */
function renderStatusBadge(status) {
    const normalized = String(status || '').trim().toLowerCase();
    const klass = normalized === 'paid' ? 'paid' : 'pending';
    const label = status || 'Pending';
    return `<span class="status-badge ${klass}">${label}</span>`;
}
