import os
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row
from flask import Flask, request, jsonify, abort
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
fields = {
    'employees': 'employee_id employee_name email department employment_status'.split(),
    'assets': 'asset_code asset_name asset_category brand model serial_number purchase_date purchase_price warranty_expiry_date asset_status notes'.split(),
    'subscriptions': 'subscription_name service_provider subscription_category subscription_cost billing_cycle subscription_start_date next_renewal_date total_licenses used_licenses subscription_status auto_renewal notes'.split()
}
months = {'Monthly': 1, 'Quarterly': 3, 'Half-Yearly': 6, 'Yearly': 12}


def connect():
    return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row)


def json_row(row):
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in row.items()}


def enrich(row):
    if 'billing_cycle' in row:
        monthly = row['subscription_cost'] / months[row['billing_cycle']]
        unused = row['total_licenses'] - row['used_licenses']
        row.update(monthly_cost=monthly, annual_cost=row['subscription_cost'] * (12 // months[row['billing_cycle']]),
                   unused_licenses=unused, utilization=100 * Decimal(row['used_licenses']) / row['total_licenses'],
                   unused_monthly_cost=monthly * unused / row['total_licenses'])
    return json_row(row)


@app.errorhandler(HTTPException)
def http_error(e):
    return jsonify(error=e.description), e.code


@app.errorhandler(psycopg.IntegrityError)
@app.errorhandler(psycopg.DataError)
def invalid(e):
    duplicate = isinstance(e, psycopg.errors.UniqueViolation)
    return jsonify(error='This identifier or email already exists.' if duplicate else 'Invalid field value. Check required fields, dates, counts and status.'), 409 if duplicate else 422


@app.route('/<table>', methods=['GET','POST'])
@app.route('/<table>/<int:id>', methods=['GET','PATCH'])
def records(table, id=None):
    if table not in fields:
        abort(404)
    with connect() as db:
        if request.method == 'GET':
            filters, args = [], []
            if id is not None:
                filters.append('id=%s')
                args.append(id)
            aliases = {'category': {'assets':'asset_category','subscriptions':'subscription_category'}.get(table),
                       'status': {'assets':'asset_status','subscriptions':'subscription_status','employees':'employment_status'}[table]}
            for key, value in request.args.items():
                col = aliases.get(key,key)
                if col in fields[table] or (table=='assets' and col=='assigned_employee_id'):
                    filters.append(f'{col}=%s')
                    args.append(value)
                elif key=='search' and table=='assets':
                    filters.append('(asset_name ILIKE %s OR asset_code ILIKE %s OR serial_number ILIKE %s)')
                    args.extend(['%'+value+'%']*3)
            sort = request.args.get('sort','id')
            if sort not in ['id']+fields[table]:
                abort(400,'Unknown sort field.')
            direction = 'DESC' if request.args.get('order')=='desc' else 'ASC'
            where = ' WHERE '+' AND '.join(filters) if filters else ''
            rows = [enrich(r) for r in db.execute(f'SELECT * FROM {table}{where} ORDER BY {sort} {direction}, id', args)]
            if id is not None and not rows:
                abort(404)
            return jsonify(rows if id is None else rows[0])
        body = request.get_json()
        if not isinstance(body,dict) or not body or set(body)-set(fields[table]):
            abort(422,'Provide supported fields.')
        for k,v in body.items():
            if k!='notes' and (v is None or isinstance(v,str) and not v.strip()):
                abort(422,f'{k} is required.')
        if 'email' in body and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',str(body['email'])):
            abort(422,'Enter a valid email address.')
        if id is None:
            cols = ','.join(body)
            row = db.execute(f"INSERT INTO {table} ({cols}) VALUES ({','.join(['%s']*len(body))}) RETURNING *",list(body.values())).fetchone()
        else:
            setters = ','.join(f'{k}=%s' for k in body)
            row = db.execute(f'UPDATE {table} SET {setters},updated_at=now() WHERE id=%s RETURNING *',[*body.values(),id]).fetchone()
        if row is None:
            abort(404)
        return jsonify(enrich(row)), 201 if id is None else 200


@app.post('/assets/<int:id>/<action>')
def assign(id,action):
    if action not in ('assign','unassign'):
        abort(404)
    with connect() as db:
        asset=db.execute('SELECT * FROM assets WHERE id=%s FOR UPDATE',[id]).fetchone()
        if not asset:
            abort(404)
        owner=None
        if action=='assign':
            if asset['asset_status']!='Available':
                abort(409,'Only available assets can be assigned.')
            data=request.get_json()
            owner=data.get('employee_id') if isinstance(data,dict) else None
            active=db.execute("SELECT id FROM employees WHERE id=%s AND employment_status='Active' FOR SHARE",[owner]).fetchone()
            if not active:
                abort(422,'Select an active employee.')
        elif asset['asset_status']!='Assigned':
            abort(409,'Asset has no assignment.')
        row=db.execute('UPDATE assets SET asset_status=%s,assigned_employee_id=%s,updated_at=now() WHERE id=%s RETURNING *',
                       ['Assigned' if owner else 'Available',owner,id]).fetchone()
        return jsonify(enrich(row))


@app.post('/subscriptions/<int:id>/renew')
def renew(id):
    with connect() as db:
        row=db.execute('SELECT * FROM subscriptions WHERE id=%s FOR UPDATE',[id]).fetchone()
        if not row:
            abort(404)
        if row['subscription_status']!='Active':
            abort(409,'Only active subscriptions can renew.')
        return jsonify(enrich(db.execute('UPDATE subscriptions SET next_renewal_date=next_renewal_date+make_interval(months => %s), updated_at=now() WHERE id=%s RETURNING *',[months[row['billing_cycle']],id]).fetchone()))


@app.get('/dashboard/<section>')
def dashboard(section):
    today=datetime.now(ZoneInfo('Asia/Kolkata')).date()
    end=today+timedelta(days=30)
    with connect() as db:
        assets=db.execute('SELECT * FROM assets ORDER BY warranty_expiry_date').fetchall()
        subs=[enrich(r) for r in db.execute("SELECT * FROM subscriptions WHERE subscription_status='Active' ORDER BY next_renewal_date")]
    renewals=[s for s in subs if today.isoformat()<=s['next_renewal_date']<=end.isoformat()]
    warranties=[json_row(a) for a in assets if a['asset_status']!='Retired' and today<=a['warranty_expiry_date']<=end]
    statuses={s:sum(a['asset_status']==s for a in assets) for s in ('Available','Assigned','Under Maintenance','Retired')}
    if section=='upcoming-renewals':
        return jsonify(renewals=renewals,warranties=warranties)
    if section=='expenses':
        categories={}
        for s in subs:
            k=s['subscription_category']
            categories[k]=categories.get(k,0)+s['monthly_cost']
        return jsonify(categories=categories,statuses=statuses)
    if section!='summary':
        abort(404)
    return jsonify(total_assets=len(assets),assigned= statuses['Assigned'],available=statuses['Available'],maintenance=statuses['Under Maintenance'],
                   purchase_value=sum(a['purchase_price'] for a in assets),active_subscriptions=len(subs),monthly_expenses=sum(s['monthly_cost'] for s in subs),
                   annual_expenses=sum(s['annual_cost'] for s in subs),renewals=len(renewals),warranties=len(warranties),
                   unused_licenses=sum(s['unused_licenses'] for s in subs),unused_monthly_cost=sum(s['unused_monthly_cost'] for s in subs))


if __name__=='__main__':
    app.run(port=int(os.getenv('API_PORT','8000')))
