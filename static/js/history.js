// History page: shows the transactions page by page, with filters (type and dates).
if (!requireLogin()) throw new Error('not logged in');

const messageBox = document.getElementById('message');
const rows = document.getElementById('rows');
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
let page = 1;

async function loadHistory() {
    hideMessage(messageBox);
    const params = new URLSearchParams({ page: page });
    const type = document.getElementById('f_type').value;
    const from = document.getElementById('f_from').value;
    const to = document.getElementById('f_to').value;
    if (type) params.set('type', type);
    if (from) params.set('from', from);
    if (to) params.set('to', to);

    const result = await apiFetch('/api/transactions/history/?' + params.toString());
    rows.textContent = '';

    if (!result.ok) {
        showMessage(messageBox, formatErrors(result.data));
        prevBtn.disabled = nextBtn.disabled = true;
        return;
    }
    if (result.data.results.length === 0) {
        const tr = document.createElement('tr');
        const td = makeCell('No transactions found.', 'muted');
        td.colSpan = 6;
        tr.appendChild(td);
        rows.appendChild(tr);
    }
    result.data.results.forEach((txn) => {
        const tr = document.createElement('tr');
        const credit = txn.direction === 'CREDIT';
        tr.append(
            makeCell(formatDate(txn.created_at)),
            makeCell(txn.reference_id),
            makeCell(txn.transaction_type + (txn.transaction_type === 'TRANSFER' ? (credit ? ' (received)' : ' (sent)') : '')),
            makeCell(txn.counterparty_account || '-'),
            makeCell((credit ? '+ ' : '- ') + formatMoney(txn.amount), 'num ' + (credit ? 'credit' : 'debit')),
            makeCell(txn.balance_after ? formatMoney(txn.balance_after) : '-', 'num'),
        );
        rows.appendChild(tr);
    });

    prevBtn.disabled = !result.data.previous;
    nextBtn.disabled = !result.data.next;
    document.getElementById('pageInfo').textContent = 'Page ' + page + ' (' + result.data.count + ' transactions)';
}

prevBtn.addEventListener('click', () => { page -= 1; loadHistory(); });
nextBtn.addEventListener('click', () => { page += 1; loadHistory(); });
document.getElementById('filterForm').addEventListener('submit', (event) => { event.preventDefault(); page = 1; loadHistory(); });
document.getElementById('resetBtn').addEventListener('click', () => {
    document.getElementById('filterForm').reset();
    page = 1;
    loadHistory();
});

loadHistory();
