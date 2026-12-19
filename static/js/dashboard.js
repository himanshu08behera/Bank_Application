// Dashboard: shows what the user has to do next (KYC -> open account -> set PIN) and then the account summary.
if (!requireLogin()) throw new Error('not logged in');

const messageBox = document.getElementById('message');
const sections = {
    kyc: document.getElementById('kycSection'),
    open: document.getElementById('openSection'),
    pin: document.getElementById('pinSection'),
    account: document.getElementById('accountSection'),
};

async function loadDashboard() {
    const me = await apiFetch('/api/auth/profile/');
    if (me.ok) document.getElementById('welcomeName').textContent = me.data.username;

    Object.values(sections).forEach((section) => { section.hidden = true; });

    // Ask the server what exists for this user. 404 means "not created yet" (so we show the next step).
    // Any other failure (for example 500) is a real problem, so we show a clear message and never leave the page blank.
    const customer = await apiFetch('/api/customers/profile/');
    if (customer.status === 404) { sections.kyc.hidden = false; return; }
    if (!customer.ok) { showServerProblem('customer profile', customer.status); return; }

    const account = await apiFetch('/api/accounts/me/');
    if (account.status === 404) { sections.open.hidden = false; return; }
    if (!account.ok) { showServerProblem('bank account', account.status); return; }

    if (!account.data.has_pin) sections.pin.hidden = false;
    showAccount(account.data, customer.data);
}

function showServerProblem(what, status) {
    showMessage(messageBox, [
        'Could not load your ' + what + ' (the server answered with status ' + status + ').',
        'On a new setup run:  python manage.py migrate   then restart the server and refresh this page.',
        'The terminal where runserver is running shows the exact error.',
    ]);
}

function showAccount(account, customer) {
    sections.account.hidden = false;
    document.getElementById('balance').textContent = formatMoney(account.balance);
    document.getElementById('holder').textContent = account.holder_name;
    document.getElementById('accountNumber').textContent = account.account_number;
    document.getElementById('accountMeta').textContent = account.account_type + ' / ' + account.status;
    document.getElementById('kycStatus').textContent = customer.kyc_status;
    loadRecent();
}

async function loadRecent() {
    const box = document.getElementById('recent');
    const result = await apiFetch('/api/transactions/history/?page=1');
    box.textContent = '';
    if (!result.ok || result.data.results.length === 0) {
        box.textContent = 'No transactions yet.';
        return;
    }
    const list = document.createElement('ul');
    list.className = 'recent-list';
    result.data.results.slice(0, 5).forEach((txn) => {
        const li = document.createElement('li');
        const left = document.createElement('span');
        left.textContent = txn.transaction_type + ' - ' + formatDate(txn.created_at);
        const right = document.createElement('strong');
        right.className = txn.direction === 'CREDIT' ? 'credit' : 'debit';
        right.textContent = (txn.direction === 'CREDIT' ? '+ ' : '- ') + formatMoney(txn.amount);
        li.append(left, right);
        list.appendChild(li);
    });
    box.appendChild(list);
}

// Step 1: save the customer (KYC) profile
document.getElementById('kycForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    hideMessage(messageBox);
    const result = await apiFetch('/api/customers/profile/', {
        method: 'POST',
        body: {
            full_name: document.getElementById('full_name').value.trim(),
            phone: document.getElementById('phone').value.trim(),
            date_of_birth: document.getElementById('date_of_birth').value,
            address: document.getElementById('address').value.trim(),
        },
    });
    if (result.ok) { showMessage(messageBox, 'Profile saved.', 'success'); loadDashboard(); }
    else showMessage(messageBox, formatErrors(result.data));
});

// Step 2: open the account
document.getElementById('openForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    hideMessage(messageBox);
    const result = await apiFetch('/api/accounts/open/', { method: 'POST', body: { account_type: document.getElementById('account_type').value } });
    if (result.ok) { showMessage(messageBox, 'Your bank account is ready.', 'success'); loadDashboard(); }
    else showMessage(messageBox, formatErrors(result.data));
});

// Step 3: set the transaction PIN
document.getElementById('pinForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    hideMessage(messageBox);
    const result = await apiFetch('/api/accounts/set-pin/', {
        method: 'POST',
        body: { pin: document.getElementById('pin').value, confirm_pin: document.getElementById('confirm_pin').value },
    });
    if (result.ok) {
        document.getElementById('pinForm').reset();
        showMessage(messageBox, 'Transaction PIN set successfully.', 'success');
        loadDashboard();
    } else showMessage(messageBox, formatErrors(result.data));
});

loadDashboard();
