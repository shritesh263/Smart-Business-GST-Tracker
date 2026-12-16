// Utility functions for GST Tracker App

const API_BASE_URL = '/api';

function formatRupee(amount) {
    if (amount === undefined || amount === null || isNaN(parseFloat(amount))) return '₹0.00';
    return '₹' + parseFloat(amount).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function escapeHtml(str) {
    if (str === undefined || str === null) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function formatIndianDate(iso) {
    if (!iso) return '';
    const normalized = /^\d{4}-\d{2}-\d{2}$/.test(iso) ? `${iso}T00:00:00` : iso;
    const d = new Date(normalized);
    if (isNaN(d.getTime())) return iso;
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

function showToast(message, type = 'success') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function checkAuth(requireAuth = true) {
    const userId = localStorage.getItem('gst_user_id');
    const path = window.location.pathname;

    if (requireAuth && !userId) {
        if (path !== '/') {
            window.location.href = '/';
        }
    } else if (!requireAuth && userId) {
        if (path === '/') {
            window.location.href = '/dashboard';
        }
    }
    return userId;
}

function logout() {
    localStorage.removeItem('gst_user_id');
    localStorage.removeItem('gst_user_name');
    localStorage.removeItem('gst_business_name');
    window.location.href = '/';
}

function getUserId() {
    return localStorage.getItem('gst_user_id');
}

function isDarkMode() {
    return document.documentElement.classList.contains('dark');
}

function applyTheme(theme) {
    const dark = theme === 'dark';
    document.documentElement.classList.toggle('dark', dark);
    try {
        localStorage.setItem('gst_theme', dark ? 'dark' : 'light');
    } catch (e) {}
    updateThemeButtons(dark);
    window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: dark ? 'dark' : 'light' } }));
}

function toggleTheme() {
    applyTheme(isDarkMode() ? 'light' : 'dark');
}

function updateThemeButtons(dark) {
    document.querySelectorAll('[data-theme-toggle]').forEach(btn => {
        const icon = btn.querySelector('[data-theme-icon]');
        const label = btn.querySelector('[data-theme-label]');
        if (icon) {
            icon.className = dark ? 'ph ph-sun text-lg text-amber-400' : 'ph ph-moon text-lg';
        }
        if (label) {
            label.textContent = dark ? 'Light Mode' : 'Dark Mode';
        }
        btn.setAttribute('aria-label', dark ? 'Switch to Light Mode' : 'Switch to Dark Mode');
        btn.title = dark ? 'Switch to Light Mode' : 'Switch to Dark Mode';
    });
}

// Ensure mobile sidebar toggle and theme toggle work
document.addEventListener('DOMContentLoaded', () => {
    updateThemeButtons(isDarkMode());

    // Set active nav link
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-item');
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });

    // Attach logout event
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }
});
