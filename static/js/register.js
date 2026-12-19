// Register page: sends the form to POST /api/auth/register/. On success the user goes to the login page.
if (isLoggedIn()) window.location.href = '/dashboard/';

const registerForm = document.getElementById('registerForm');
const messageBox = document.getElementById('message');

registerForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    hideMessage(messageBox);
    const button = document.getElementById('submitBtn');

    await withBusyButton(button, async () => {
        const result = await apiFetch('/api/auth/register/', {
            method: 'POST',
            auth: false,
            body: {
                username: document.getElementById('username').value.trim(),
                email: document.getElementById('email').value.trim(),
                password: document.getElementById('password').value,
                re_password: document.getElementById('re_password').value,
            },
        });
        if (result.ok) {
            showMessage(messageBox, 'Registration successful. Taking you to the login page...', 'success');
            setTimeout(() => { window.location.href = '/login/'; }, 1500);
        } else {
            showMessage(messageBox, formatErrors(result.data));
        }
    });
});
