# Balaji Blossom Apartment Management System

A new Django + PyMongo residential portal for Balaji Blossom Apartment, Vinayak Nagar, Opposite PVG's College, Dindori Road, Nashik, Maharashtra 422004.

**Important:** This is a production-structured application, not production-secure authentication. Access is deliberately based only on a known 10-digit mobile number, without password or OTP, as requested. Anyone who knows a registered number could impersonate an owner, chairman, or admin. Use only in isolated demonstrations or a controlled trusted network, with synthetic data. Do not publicly expose real residents' contact information, payments, or administrative access. The deployed configuration disables phone-only login by default. Replace authentication with verified identity before any real production deployment.

## Quick start on Windows (without Atlas — disposable demo)

This mode uses an in-process mock database and does not contact MongoDB Atlas. Data resets when the process stops. Install Python 3.12 (3.11+ supported) and extract this ZIP. Open Command Prompt inside the project root (the folder containing `manage.py`).

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
copy .env.example .env
```

Open `.env` in VS Code. For the disposable offline demo set:

```dotenv
DEBUG=true
DJANGO_SECRET_KEY=local-demo-replace-with-a-long-random-value
DEMO_LOGIN_ENABLED=true
MONGO_MOCK=true
MONGO_DB=balaji_blossom
ALLOWED_HOSTS=localhost,127.0.0.1
```

Run:

```bat
python manage.py run_demo
```

Open http://127.0.0.1:8000/ . Use the demo numbers below. **Do not call them.** They are illustrative, not verified to belong to anyone. Stop with Ctrl+C. The offline database is temporary.

## Persistent setup — MongoDB Atlas

1. Create an Atlas cluster and database user with read/write access to the target database.
2. In Atlas Network Access, allow your machine's specific IP (or an appropriate restricted network for your trusted environment). Do not use unrestricted network access for sensitive data.
3. Obtain the Python driver connection string. URL-encode special characters in username/password. Never put credentials in HTML or source control.
4. Create `.env` from `.env.example`. Replace the sample URI with your actual URI, use a unique database name (for demo use e.g. `balaji_demo`), set `MONGO_MOCK=false`, choose a strong secret and set `DEMO_LOGIN_ENABLED=true` only for your controlled demonstration.
5. In Windows Command Prompt after activating your venv, install dependencies and initialize the database:

```bat
pip install -r requirements.txt
python manage.py check
python manage.py seed_mongodb
```

This creates indexes and all 48 flats, without inserting fake accounts. To seed the sample accounts, contacts and notice in a **separate disposable demonstration database**:

```bat
python manage.py seed_mongodb --demo
python manage.py runserver
```

The standalone equivalent is `python scripts/seed_mongodb.py --demo`. The script never updates existing account records and skips conflicts. Existing IDs are retained. Demo contact phone numbers are placeholders, not for calling. If you want to initialize a trusted installation with real management numbers without demo accounts, use:

```bat
python manage.py create_manager --name "Apartment Admin" --phone YOUR10DIGITNUMBER --role admin
python manage.py runserver
```

Replace the placeholder with the actual registered ten-digit number. Then use the management-account screen to register the two chairmen. For a real deployment, implement stronger authentication before enabling access.

Django SQL migrations are unnecessary: MongoDB is the application database, and Django uses signed cookie sessions. Session versions are checked against each active user per request; logout and account changes revoke sessions as appropriate. The portal issues a one-hour session cookie and expires it on browser close.

## Demo logins

| Role | Placeholder mobile number |
| --- | --- |
| Admin | 9000000001 |
| Chairman 1 | 9000000002 |
| Chairman 2 | 9000000003 |
| Resident (A-101) | 9000000004 |

No OTP or password. Demo resident liability starts in January of the current year so the due ledger is visible. Demo data has no fake paid transactions; submit and verify one to see collection totals.

## Add all owners

1. Sign in as admin. Open Residents → Add resident.
2. Enter name, unique 10-digit mobile, optional email and select a flat. Set the first month of maintenance liability.
3. Save. Repeat for each owner. The 48 flats already exist: A-101…A-106, A-201…A-206, A-301…A-306, A-401…A-406, and corresponding B flats.
4. A flat can have one active resident. The apartment grid derives occupancy from active accounts.
5. Deactivation preserves the account and its payment history; reactivation will fail if another owner occupies the flat. Admin may edit the name, phone, email, and management role. Existing flat identity and liability start are immutable to avoid rewriting financial history. For a transfer, deactivate the prior owner and register a new account with the new owner's unique number. Existing outstanding dues remain attached to the flat. Reactivating an old account backfills from its original liability start, including inactive months. If the real society waives vacant-period dues or needs transfer-specific liability adjustments, adapt the ledger policy before deployment.

## Maintenance policy

- Each applicable flat/month costs INR 800. Monthly dues materialize from the registered owner's start month on **day 11**, in Asia/Kolkata (not day 10).
- Owners can submit for their liability period through the current month, including prepayment before day 11. Future months cannot be submitted.
- Unique indexes guarantee one due per flat/month and one active payment per flat/month. Pending/verified attempts block duplicates. Rejected attempts remain in history and release the active slot; another submission is allowed.
- Outstanding includes due/unpaid, rejected and pending applicable entries. Only verified entries settle a due. Pending before the due date is not yet outstanding.
- A chairman/admin can review only pending submissions. Rejection requires a note. Conditional update plus embedded audit record stores decision, timestamp and reviewer atomically.
- Dues never duplicate. On login/dashboard, history, layout and reports, synchronization materializes applicable months. Schedule `python manage.py sync_dues` daily if you want proactive sync without visits.
- Collection dashboard by verification time (month/year) vs comparison/report by billed maintenance month are intentionally different. Both derive from MongoDB. Month-wise ledger uses latest/active state; date-wise history retains all attempts. Resident date-wise history shows their submissions, while month-wise financial status and statements follow their flat (no prior owner personal details).
- Date-wise records use payment date when supplied, falling back to submission time for ordering ties; dates can be missing. Payment references are optional. The portal records submitted details only; it does not initiate a bank transfer or guarantee the payment actually occurred.
- PDF statements are for the selected range. Months without a ledger entry show not applicable, with zero charge. Reports can be filtered by year, month, wing, flat, status and outstanding; CSV exports use filters and spreadsheet formula protection.

## Roles

- Admin: all management views, resident/staff creation and account editing/deactivation, apartment settings, contacts and announcements, verification and reports.
- Chairman: read resident and layout, verify/reject, see reports, manage announcements, view contacts. Resident/phone/contact writes are admin-only by conservative default (not delegated to chairmen).
- Resident: own profile (name/email), own flat's maintenance ledger, submit details, date-wise own submissions, statement, published announcements and contact cards. Phone is never editable by a resident.

All role checks happen in view decorators; protected actions accept POST and require CSRF tokens. Django error handling returns controlled database errors. The application has no exposed raw MongoDB endpoint.

## Layout and code organization

- `config/`: Django settings, routes, WSGI and ASGI.
- `apps/core/`: DB connection/indexes, auth decorators/middleware, shared validation, setup commands.
- `apps/accounts/`, `dashboard/`, `residents/`, `maintenance/`, `apartment/`, `contacts/`, `announcements/`, `reports/`: separate functional modules. Financial business rules live in `apps/maintenance/services.py`; PDF in `pdf.py`.
- `templates/`: responsive pages and reusable components.
- `static/`: custom CSS, interactions, local Bootstrap 5, Lucide, Chart.js (license files included).
- `scripts/`: seed entry point.
- `tests/`: automated portal and business-rule tests.
- `render.yaml`: deployment blueprint; no credentials.

### MongoDB collections

| Collection | Purpose / indexes |
| --- | --- |
| users | Unique phone; unique active resident flat (partial index); role + active lookup; session version |
| flats | Unique flat number; wing and floor |
| payments | Immutable identity snapshot; active submission unique partial flat/year/month; user/period and status/payment date; review audit array |
| maintenance_dues | Unique flat/year/month; amount, due date, originating user ID; status derived from payment ledger |
| contacts | Role lookup; directory data |
| announcements | Publication date index, author, content |
| settings | Unique key; editable apartment name/address |

Dates representing calendar days use ISO YYYY-MM-DD strings; audit timestamps use UTC datetime. MongoDB indexes enforce uniqueness. The due document stores the charge and due date; effective status is derived from payment attempts rather than duplicating mutable status.

## Testing

Install development requirements, set `DEBUG=true`, `MONGO_MOCK=true`, `DEMO_LOGIN_ENABLED=true`, and run:

```bat
python manage.py check
python manage.py test tests -v 2
python manage.py collectstatic --noinput
```

See TEST_REPORT.md for checks actually performed and limitations. No actual Atlas credentials are included or required by the tests. Atlas must be validated with your own connection and data before use.

## Render / hosting

The blueprint uses Gunicorn, WhiteNoise and a secret generated or supplied through environment configuration. Set MONGO_URI, MONGO_DB, ALLOWED_HOSTS to your actual hostname (without protocol) and CSRF_TRUSTED_ORIGINS to its HTTPS origin. DEBUG=false enables SSL redirection and secure cookies. Set a strong secret, use a restricted Atlas connection, create indexes using the management command, and check the logs. Do **not** enable the phone-only login for a public site. Use a private demonstration environment or replace authentication. No deployment has been performed. Static assets are collected at build time.

## User-facing limitations and operational assumptions

- No OTP/password, by explicit request; not identity verification. No real payment gateway, bank reconciliation or SMS.
- Forms provide validation; login uses synthetic records in demo only. No actual contact numbers are supplied by the apartment.
- A single maintenance amount and due day are defined in `services.py`. Flat topology is fixed to the requested 48 units. Editing this topology requires migrations/index-aware data migration, not just renaming IDs.
- Review decisions are final through the portal; management correction/reversal requires a specifically designed audited accounting workflow. Do not manually rewrite records.
- Ledger queries materialize dues on demand and aggregate in Python for a small 48-flat community. For very long data retention, add paginated management views and database aggregation. The in-memory demo is not a substitute for an Atlas integration test.
