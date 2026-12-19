// Money page: deposit, withdraw and transfer. Each form calls its own API.
if (!requireLogin()) throw new Error('not logged in');

async function refreshBalance() {
    const result = await apiFetch('/api/accounts/me/');
    const balance = document.getElementById('balance');
    if (result.ok) balance.textContent = formatMoney(result.data.balance);
    else balance.textContent = 'Open an account on the dashboard first';
}

// ---- tabs ----
document.querySelectorAll('.tab').forEach((tab) => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
        document.querySelectorAll('.panel').forEach((p) => { p.hidden = true; });
        tab.classList.add('active');
        document.getElementById(tab.dataset.target).hidden = false;
    });
});

// One shared function for the three forms
function setupForm(formId, panelId, url, buildBody, onSuccess) {
    const form = document.getElementById(formId);
    const box = document.querySelector('#' + panelId + ' .alert');
    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        hideMessage(box);
        await withBusyButton(form.querySelector('button[type=submit]'), async () => {
            const { body, headers } = buildBody();
            const result = await apiFetch(url, { method: 'POST', body: body, headers: headers });
            if (result.ok) {
                showMessage(box, [result.data.message, 'Reference: ' + result.data.reference_id, 'New balance: ' + formatMoney(result.data.balance)], 'success');
                form.reset();
                if (onSuccess) onSuccess();
                refreshBalance();
            } else {
                showMessage(box, formatErrors(result.data));
            }
        });
    });
}

setupForm('depositForm', 'depositPanel', '/api/transactions/deposit/', () => ({
    body: { amount: document.getElementById('d_amount').value, remarks: document.getElementById('d_remarks').value },
    headers: {},
}));

setupForm('withdrawForm', 'withdrawPanel', '/api/transactions/withdraw/', () => ({
    body: { amount: document.getElementById('w_amount').value, pin: document.getElementById('w_pin').value, remarks: document.getElementById('w_remarks').value },
    headers: {},
}));

// The Idempotency-Key is made once for every new transfer. If the user clicks twice, or the network repeats the request,
// the server sees the same key and does the transfer only once. After a successful transfer we make a fresh key.
let transferKey = newKey();
setupForm('transferForm', 'transferPanel', '/api/transactions/transfer/', () => ({
    body: {
        to_account_number: document.getElementById('t_account').value.trim(),
        amount: document.getElementById('t_amount').value,
        pin: document.getElementById('t_pin').value,
        remarks: document.getElementById('t_remarks').value,
    },
    headers: { 'Idempotency-Key': transferKey },
}), () => { transferKey = newKey(); });

refreshBalance();
