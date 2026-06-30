const TOKEN_KEY = "dashboard_auth_token";
const REFRESH_INTERVAL_MS = 5000;
let authToken = localStorage.getItem(TOKEN_KEY);
let refreshTimerId = null;

function authHeaders() {
    const headers = { "Content-Type": "application/json" };
    if (authToken) {
        headers["Authorization"] = `Bearer ${authToken}`;
    }
    return headers;
}

async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
        ...options,
        headers: { ...authHeaders(), ...options.headers },
    });
    if (res.status === 401) {
        authToken = null;
        localStorage.removeItem(TOKEN_KEY);
        if (refreshTimerId) { clearInterval(refreshTimerId); refreshTimerId = null; }
        showLogin();
        throw new Error("Unauthorized");
    }
    return res;
}

// --- Login ---
function showLogin() {
    document.getElementById("login-overlay").classList.add("visible");
}

function hideLogin() {
    document.getElementById("login-overlay").classList.remove("visible");
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;
    const btn = document.getElementById("login-button");
    const errorEl = document.getElementById("login-error");

    btn.disabled = true;
    btn.textContent = "Signing in...";
    errorEl.textContent = "";

    try {
        const res = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || "Login failed");
        }
        const data = await res.json();
        authToken = data.access_token;
        localStorage.setItem(TOKEN_KEY, authToken);
        hideLogin();
        if (refreshTimerId) { clearInterval(refreshTimerId); }
        refreshTimerId = setInterval(fetchDashboardData, REFRESH_INTERVAL_MS);
        fetchDashboardData();
    } catch (err) {
        errorEl.textContent = err.message;
    } finally {
        btn.disabled = false;
        btn.textContent = "Sign In";
    }
});

// Auto-show login if no token
if (!authToken) {
    showLogin();
} else {
    fetchDashboardData();
}

setupNavigation();
setupDashboardControls();
refreshTimerId = setInterval(fetchDashboardData, REFRESH_INTERVAL_MS);

async function fetchDashboardData() {
    if (!authToken) return;
    setSyncStatus("Refreshing data...", "loading");
    const [ordersOk, productsOk] = await Promise.all([loadOrders(), loadProducts()]);
    setSyncStatus(
        ordersOk && productsOk
            ? `Last updated ${new Date().toLocaleTimeString()}`
            : "Partial sync failure, retrying automatically",
        ordersOk && productsOk ? "ready" : "error"
    );
}

document.addEventListener("DOMContentLoaded", () => {
    const prodForm = document.getElementById("add-product-form");
    if (prodForm) {
        prodForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const name = document.getElementById("new-product-name").value.trim();
            const price = parseFloat(document.getElementById("new-product-price").value);
            const stock = parseInt(document.getElementById("new-product-stock").value, 10) || 0;
            const errEl = document.getElementById("add-product-error");
            if (!name || isNaN(price)) { errEl.textContent = "Name and price required."; errEl.style.display = "block"; return; }
            errEl.style.display = "none";
            try {
                const res = await apiFetch("/api/products", {
                    method: "POST",
                    body: JSON.stringify({ name, price, stock }),
                });
                if (!res.ok) throw new Error((await res.json()).detail || "Failed to create product");
                prodForm.reset();
                loadProducts();
            } catch (err) {
                errEl.textContent = err.message;
                errEl.style.display = "block";
            }
        });
    }
    const orderForm = document.getElementById("add-order-form");
    if (orderForm) {
        orderForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const productName = document.getElementById("new-order-product").value.trim();
            const qty = parseInt(document.getElementById("new-order-qty").value, 10);
            const amount = parseFloat(document.getElementById("new-order-amount").value);
            const customer = document.getElementById("new-order-customer").value.trim();
            const errEl = document.getElementById("add-order-error");
            if (!productName || !qty || isNaN(amount) || !customer) {
                errEl.textContent = "All fields required."; errEl.style.display = "block"; return;
            }
            errEl.style.display = "none";
            try {
                const res = await apiFetch("/api/orders", {
                    method: "POST",
                    body: JSON.stringify({ product_name: productName, quantity: qty, amount, customer_phone: customer }),
                });
                if (!res.ok) throw new Error((await res.json()).detail || "Failed to create order");
                orderForm.reset();
                loadOrders();
            } catch (err) {
                errEl.textContent = err.message;
                errEl.style.display = "block";
            }
        });
    }
});

function setupNavigation() {
    document.querySelectorAll(".nav-links li").forEach((item) => {
        item.addEventListener("click", () => {
            document.querySelectorAll(".nav-links li").forEach((n) => n.classList.remove("active"));
            item.classList.add("active");
            const tabId = item.dataset.tab;
            document.querySelectorAll(".view").forEach((v) => {
                v.classList.toggle("active-view", v.id === tabId);
                v.classList.toggle("hidden-view", v.id !== tabId);
            });
            document.getElementById("page-title").textContent =
                tabId === "products-view" ? "Product Catalog" : "Recent Orders";
        });
    });
}

function setupDashboardControls() {
    const btn = document.getElementById("refresh-dashboard");
    if (btn) {
        btn.addEventListener("click", () => {
            btn.disabled = true;
            fetchDashboardData().finally(() => (btn.disabled = false));
        });
    }
}

async function loadOrders() {
    const table = document.getElementById("orders-table-body");
    try {
        const response = await apiFetch("/api/orders");
        const data = await response.json();
        const orders = data.orders || data;
        renderOrders(table, orders);
        updateOrderStats(orders);
        return true;
    } catch (err) {
        table.innerHTML = '<tr><td colspan="6" class="loading-state">Unable to load orders.</td></tr>';
        document.getElementById("total-orders").textContent = "0";
        document.getElementById("pending-orders").textContent = "0";
        document.getElementById("total-revenue").textContent = "₹0";
        return false;
    }
}

async function loadProducts() {
    const table = document.getElementById("products-table-body");
    try {
        const response = await apiFetch("/api/products");
        const data = await response.json();
        const products = data.products || data;
        renderProducts(table, products);
        return true;
    } catch (err) {
        table.innerHTML = '<tr><td colspan="3" class="loading-state">Unable to load products.</td></tr>';
        return false;
    }
}

function renderOrders(table, orders) {
    if (!orders || !orders.length) {
        table.innerHTML = '<tr><td colspan="6" class="loading-state">No orders yet.</td></tr>';
        return;
    }
    table.innerHTML = orders.map((o) => `
        <tr>
            <td>${esc(o.order_id)}</td>
            <td>${esc(o.product)}</td>
            <td>${esc(o.qty)}</td>
            <td>₹${fmt(o.amount)}</td>
            <td>${esc(o.customer)}</td>
            <td>${statusBadge(o.status)}</td>
        </tr>
    `).join("");
}

function renderProducts(table, products) {
    if (!products || !products.length) {
        table.innerHTML = '<tr><td colspan="3" class="loading-state">No products found.</td></tr>';
        return;
    }
    table.innerHTML = products.map((p) => `
        <tr>
            <td>${esc(p.id)}</td>
            <td>${esc(p.name)}</td>
            <td>₹${fmt(p.price)}</td>
            <td>${esc(p.stock != null ? p.stock : "-")}</td>
        </tr>
    `).join("");
}

function updateOrderStats(orders) {
    const pending = orders.filter((o) => o.status === "Pending").length;
    const revenue = orders.reduce((s, o) => s + Number(o.amount || 0), 0);
    document.getElementById("total-orders").textContent = String(orders.length);
    document.getElementById("pending-orders").textContent = String(pending);
    document.getElementById("total-revenue").textContent = `₹${fmt(revenue)}`;
}

function fmt(v) {
    return Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 0 });
}

function statusBadge(s) {
    const cls = String(s || "").toLowerCase() === "paid" ? "paid" : "pending";
    return `<span class="status-badge ${cls}">${esc(s || "Pending")}</span>`;
}

function setSyncStatus(msg, state) {
    const el = document.getElementById("sync-status");
    if (el) {
        el.textContent = msg;
        el.dataset.state = state;
    }
}

function esc(v) {
    return String(v ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}