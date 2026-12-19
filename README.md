# Bank Application

A secure banking system built with **Django, Django REST Framework, PostgreSQL and JWT**.
The existing application functionality and frontend are preserved.

## Requirements

- Python 3.12 or newer (required by Django 6)
- PostgreSQL installed and running
- A PostgreSQL database and database user

## Setup on Windows (PowerShell)

Run these commands one by one from the project root folder (the folder containing `manage.py`).

### 1. Create and activate a virtual environment

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### 2. Install Python packages

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Create the PostgreSQL database

Make sure the PostgreSQL service is running. Using pgAdmin, create:

- Database: `bankdb`
- Owner/user: `bankuser`

Alternatively, open the PostgreSQL SQL Shell (`psql`) as a PostgreSQL administrator and run:

```sql
CREATE USER bankuser WITH PASSWORD 'your_database_password';
CREATE DATABASE bankdb OWNER bankuser;
```

Use your chosen password in the `.env` file in the next step. If the user or database already exists, do not create it again; use the existing details.

### 4. Create the environment file

```powershell
Copy-Item .env.example .env
```

Open `.env` and update `SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` to match your local setup. For a standard local PostgreSQL installation, the database host and port are usually `127.0.0.1` and `5432`.

Keep `DEBUG=True` for local development. Do not share your real `.env` file.

### 5. Create fresh migrations

All migration files for the project's custom apps have been removed from this package. Generate new ones with:

```powershell
python manage.py makemigrations authentication customers bank_accounts transactions audit
```

### 6. Create the database tables

```powershell
python manage.py migrate
```

### 7. Create an administrator account

```powershell
python manage.py createsuperuser
```

Follow the prompts to set the admin username, email and password.

### 8. Start the development server

```powershell
python manage.py runserver
```

Open the application at:

- http://127.0.0.1:8000/
- Registration: http://127.0.0.1:8000/register/
- Login: http://127.0.0.1:8000/login/
- Admin: http://127.0.0.1:8000/admin/

## Setup on macOS / Linux

Run from the project root:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the PostgreSQL database/user and configure `.env` as described above. Then run:

```bash
python manage.py makemigrations authentication customers bank_accounts transactions audit
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Existing application features

- Register and log in using username or email with JWT access and refresh tokens
- Customer profile and KYC details
- Open a savings or current account with a generated 12-digit account number
- Transaction PIN hashing and temporary lock after repeated incorrect attempts
- Deposit, withdrawal and account-to-account transfer
- Transaction history, filters and pagination
- Audit logs
- HTML/CSS/JavaScript pages for login, registration, dashboard, money operations and history

## API endpoints

Authentication:
- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `GET /api/auth/profile/`
- `POST /api/auth/token/refresh/`
- `POST /api/auth/logout/`

Customer and account:
- `GET / POST / PATCH /api/customers/profile/`
- `POST /api/accounts/open/`
- `GET /api/accounts/me/`
- `GET /api/accounts/<account_number>/`
- `POST /api/accounts/set-pin/`
- `POST /api/accounts/change-pin/`

Transactions:
- `POST /api/transactions/deposit/`
- `POST /api/transactions/withdraw/`
- `POST /api/transactions/transfer/`
- `GET /api/transactions/history/`
- `GET /api/transactions/<reference_id>/`

## Tests

After completing database setup, run:

```powershell
python manage.py test
```

The parallel transaction tests require PostgreSQL.

## Important

- This package intentionally contains no migration files for the project's custom apps. Generate them using the `makemigrations` command above before running `migrate`.
- PostgreSQL is retained; this project has transaction and row-locking behavior that should not be switched to SQLite.
- No application features were intentionally removed or rewritten as part of migration cleanup.
