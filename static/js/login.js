// Login page: sends the username/email and password to POST /api/auth/login/ and keeps the two tokens.
if (isLoggedIn()) window.location.href = '/dashboard/';

const loginForm = document.getElementById('loginForm');
const messageBox = document.getElementById('message');

loginForm.addEventListener('submit', async (event) => {
    event.preventDefault();  // stop the normal page reload of the form
    hideMessage(messageBox);
    const button = document.getElementById('submitBtn');

    await withBusyButton(button, async () => {
        const result = await apiFetch('/api/auth/login/', {
            method: 'POST',
            auth: false,  // the user has no token yet
            body: {
                identifier: document.getElementById('identifier').value.trim(),
                password: document.getElementById('password').value,
            },
        });
        if (result.ok) {
            setTokens(result.data.access, result.data.refresh);
            window.location.href = '/dashboard/';
        } else {
            showMessage(messageBox, formatErrors(result.data));
        }
    });
});
