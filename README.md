# PayAssured technology management

Track employees, equipment assignments, software subscriptions, upcoming warranties and recurring costs in INR. The overview reads all twelve metrics and both charts from PostgreSQL through Flask. The Node.js frontend serves responsive HTML and JavaScript and proxies REST requests on the same origin.

## Run locally

Install PostgreSQL 16+, Python 3.11+ and Node.js 20+. Start PostgreSQL with a local role that can create a database. From the project root run:

```sh
cp .env.example .env
# Edit DATABASE_URL for your PostgreSQL host and user.
set -a
. ./.env
set +a
createdb payassured
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/schema.sql -f db/seed.sql
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/python backend/app.py
```

In another terminal at the project root run:

```sh
set -a
. ./.env
set +a
node frontend/server.mjs
```

Open http://127.0.0.1:5173. Change PORT and API_PORT in .env to override defaults. Apply schema and seed once to an empty database. Sample dates use the date of installation in India. The seed includes five fictional employees, ten assets and eight subscriptions.

## Structure and API

The frontend directory contains the Node server, browser views and stylesheet. backend/app.py contains the Flask endpoints. db contains the PostgreSQL schema and sample data. screenshots contains five views from the seeded application.

| Resource | Endpoints |
|---|---|
| Employees | POST and GET /employees, GET and PATCH /employees/{id} |
| Assets | POST and GET /assets, GET and PATCH /assets/{id}, POST /assets/{id}/assign and /unassign |
| Subscriptions | POST and GET /subscriptions, GET and PATCH /subscriptions/{id}, POST /subscriptions/{id}/renew |
| Dashboard | GET /dashboard/summary, /dashboard/expenses and /dashboard/upcoming-renewals |

Send JSON using the column names in db/schema.sql. The assign action takes the numeric employee primary key as employee_id. Renew and unassign take no body. Lists return arrays, detail and mutation endpoints return objects. Creation returns 201. Errors contain an error message and HTTP status. Filter using department, status, category, billing_cycle or assigned_employee_id where applicable. For assets use search for name, code or serial. Set sort=purchase_price or purchase_date and order=asc or desc.

## Business rules

Assignment locks the asset and checks the employee is active. Unassign before changing an assigned asset to maintenance or retired. Employee deactivation preserves existing assignments. Database constraints enforce unique identifiers, consistent assignment status, positive costs, valid date ordering and license counts.

Subscription cost covers the full cycle. Monthly cost divides the cycle amount by 1, 3, 6 or 12. Annual cost multiplies by 12, 4, 2 or 1. Only active subscriptions count toward recurring expenses and unused seats. Utilization is used seats divided by purchased seats. Values below 50% are highlighted. Estimated unused monthly cost scales monthly cost by the unused fraction. PostgreSQL numeric and Python Decimal preserve monetary precision before display rounding.

Renewal advances the stored renewal date by calendar months and clamps to the last valid day. Auto-renewal records a preference. Both upcoming lists include today through today plus 30 days in Asia/Kolkata. Retired assets and inactive subscriptions are excluded from their respective upcoming lists.

## Verification and limits

With Chrome installed, install playwright in the virtual environment and run `.venv/bin/python tests/browser.py` from the project root against a fresh **disposable seeded database** with both servers running. The script captures screenshots and writes test records. BASE_URL overrides the frontend URL.

This local demonstration has no authentication, automated payments or reminder delivery. Subscription status is maintained explicitly. Dashboard aggregation reads inventory into memory and is intended for a small internal dataset.

## Hosted demo

[Open the Vercel demo](https://payassured-it-management.vercel.app/). The demo is public and editable. Use fictional records only.

Vercel runs the root app.py entry point, which serves the frontend and mounts the Flask API under /api. Production uses a separate Neon PostgreSQL database configured through DATABASE_URL. Apply the schema and seed once when provisioning a new database.
