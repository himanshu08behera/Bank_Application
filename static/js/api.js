// api.js = the helper file used by every page. It keeps the JWT tokens and calls the REST APIs with fetch().
// Rule: the browser never talks to the database. For every action it sends a request to an API and shows the answer.

const ACCESS_KEY = 'bank_access';
const REFRESH_KEY = 'bank_refresh';
// Tokens are kept in localStorage (simple for this project). A safer production way is an httpOnly cookie,
// because localStorage can be read by JavaScript if the site ever has an XSS bug.

function getAccess() { return localStorage.getItem(ACCESS_KEY); }
function getRefresh() { return localStorage.getItem(REFRESH_KEY); }
function setTokens(access, refresh) {
    if (access) localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);  // with rotation a NEW refresh token comes every time
}
function clearTokens() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
}
function isLoggedIn() { return Boolean(getAccess()); }

// If the user is not logged in, send him to the login page.
function requireLogin() {
    if (!isLoggedIn()) {
        window.location.href = '/login/';
        return false;
    }
    return true;
}

// The access token lives only 5 minutes. When an API says 401, we use the refresh token to get a new access token.
let refreshPromise = null;  // if many requests fail together, only ONE refresh call is made (the old refresh token is cancelled after use)
function refreshAccessToken() {
    if (refreshPromise) return refreshPromise;
    refreshPromise = (async () => {
        const refresh = getRefresh();
        if (!refresh) return false;
        try {
            const response = await fetch('/api/auth/token/refresh/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh: refresh }),
            });
            if (!response.ok) return false;
            const data = await response.json();
            setTokens(data.access, data.refresh);
            return true;
        } catch (error) {
            return false;
        } finally {
            refreshPromise = null;
        }
    })();
    return refreshPromise;
}

// apiFetch = one function for ALL API calls. It adds the token header, reads the JSON, and retries once after a refresh.
async function apiFetch(url, { method = 'GET', body = null, headers = {}, auth = true } = {}) {
    const makeRequest = () => {
        const allHeaders = { 'Content-Type': 'application/json', ...headers };
        if (auth && getAccess()) allHeaders['Authorization'] = 'Bearer ' + getAccess();
        return fetch(url, { method, headers: allHeaders, body: body ? JSON.stringify(body) : null });
    };

    let response = await makeRequest();
    if (response.status === 401 && auth) {
        const refreshed = await refreshAccessToken();
        if (refreshed) {
            response = await makeRequest();  // try again with the new access token
        } else {
            clearTokens();
            window.location.href = '/login/';
            return { ok: false, status: 401, data: {} };
        }
    }

    let data = {};
    try { data = await response.json(); } catch (error) { /* some answers have no body */ }
    return { ok: response.ok, status: response.status, data: data };
}

async function logout() {
    const refresh = getRefresh();
    if (refresh) {
        // this cancels (blacklists) the refresh token on the server, so it can never be used again
        await apiFetch('/api/auth/logout/', { method: 'POST', body: { refresh: refresh }, auth: false });
    }
    clearTokens();
    window.location.href = '/login/';
}

// ---------- small helpers for showing things ----------

// The APIs send errors in different shapes: {"detail": "..."} or {"field": ["error1", "error2"]}. This turns all of them into text lines.
function formatErrors(data) {
    if (!data || typeof data !== 'object') return ['Something went wrong. Please try again.'];
    const lines = [];
    for (const [key, value] of Object.entries(data)) {
        const text = Array.isArray(value) ? value.join(' ') : String(value);
        lines.push(key === 'detail' || key === 'non_field_errors' ? text : key.replace(/_/g, ' ') + ': ' + text);
    }
    return lines.length ? lines : ['Something went wrong. Please try again.'];
}

// textContent (not innerHTML) is used everywhere, so text coming from the server can never run as HTML or JavaScript (XSS protection).
function showMessage(box, lines, type = 'error') {
    box.className = 'alert ' + type;
    box.textContent = '';
    (Array.isArray(lines) ? lines : [lines]).forEach((line) => {
        const p = document.createElement('div');
        p.textContent = line;
        box.appendChild(p);
    });
    box.hidden = false;
}
function hideMessage(box) { box.hidden = true; }

function formatMoney(value) {
    const number = Number(value);
    return '\u20B9' + number.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatDate(isoString) {
    return new Date(isoString).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

// A random key for every NEW transfer (Idempotency-Key). The same key sent twice can never move the money twice.
function newKey() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return 'key-' + Date.now() + '-' + Math.random().toString(36).slice(2, 12);
}

// Disable the button while a request is running, so the user cannot click twice.
async function withBusyButton(button, work) {
    button.disabled = true;
    try { return await work(); } finally { button.disabled = false; }
}

function makeCell(text, className) {
    const td = document.createElement('td');
    td.textContent = text;
    if (className) td.className = className;
    return td;
}

// The menu at the top: different links for a logged in and a logged out visitor.
function renderNav() {
    const nav = document.getElementById('nav');
    if (!nav) return;
    const links = isLoggedIn()
        ? [['Dashboard', '/dashboard/'], ['Money', '/money/'], ['History', '/history/']]
        : [['Login', '/login/'], ['Register', '/register/']];
    links.forEach(([label, href]) => {
        const a = document.createElement('a');
        a.href = href;
        a.textContent = label;
        if (window.location.pathname === href) a.className = 'active';
        nav.appendChild(a);
    });
    if (isLoggedIn()) {
        const button = document.createElement('button');
        button.className = 'btn small';
        button.textContent = 'Logout';
        button.addEventListener('click', logout);
        nav.appendChild(button);
    }
}
document.addEventListener('DOMContentLoaded', renderNav);
