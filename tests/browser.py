"""Run against a freshly seeded disposable database with both servers running."""
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright

base=os.getenv('BASE_URL','http://127.0.0.1:5173')
tag=uuid4().hex[:8]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def go(route):
        page.goto(base+'/#'+route)
        page.locator('h1').wait_for()
    def get(path):
        res=page.request.get(base+'/api/'+path)
        assert res.ok,res.text()
        return res.json()
    def post(path,body,code):
        res=page.request.post(base+'/api/'+path,data=body)
        assert res.status==code,(res.status,res.text())
    for route,name in [('dashboard','dashboard'),('assets','asset-list'),('assets/1','asset-detail'),('subscriptions','subscription-list'),('subscriptions/2','subscription-detail')]:
        go(route)
        if route in ('assets','subscriptions'):page.locator('tbody tr').first.wait_for()
        page.screenshot(path=str(Path('screenshots')/(name+'.png')),full_page=True)
    summary=get('dashboard/summary')
    go('employees/new')
    def fill(values):
        for key,value in values.items():page.locator('[name='+key+']').fill(str(value))
        page.locator('form button').click()
        page.wait_for_url(lambda url:not url.endswith('/new'))
    fill(dict(employee_name='Test Engineer',employee_id=tag,email=tag+'@example.org',department='QA'))
    owner=int(page.url.split('/')[-1])
    go('assets/new')
    fill(dict(asset_name='QA laptop',asset_code=tag,brand='Sample',model='Test',serial_number=tag,purchase_price=100,warranty_expiry_date='2030-01-01',purchase_date='2026-01-01'))
    asset=int(page.url.split('/')[-1])
    page.locator('#owner').select_option(str(owner))
    page.locator('#assign').click()
    page.locator('#unassign').wait_for()
    assert get('dashboard/summary')['assigned']==summary['assigned']+1
    post(f'assets/{asset}/assign',{'employee_id':owner},409)
    page.locator('#unassign').click()
    page.locator('#assign').wait_for()
    post(f'assets/{asset}/assign',{'employee_id':5},422)
    go('assets')
    page.locator('[name=search]').fill(tag)
    page.get_by_role('link',name='QA laptop').first.wait_for()
    page.wait_for_function("document.querySelectorAll('tbody tr').length===1")
    go('subscriptions/new')
    fill(dict(subscription_name='QA subscription',service_provider='Example',subscription_cost=1200,subscription_start_date='2026-01-01',next_renewal_date='2027-01-31',total_licenses=10,used_licenses=4))
    sub=int(page.url.split('/')[-1])
    page.locator('#renew').click()
    page.wait_for_function("document.querySelector('[name=next_renewal_date]')?.value==='2027-02-28'")
    record=get(f'subscriptions/{sub}')
    assert float(record['unused_monthly_cost'])==720 and float(record['annual_cost'])==14400
    page.locator('[name=subscription_status]').select_option('Cancelled')
    page.locator('form button').click()
    page.locator('#renew').wait_for(state='detached')
    assert get('dashboard/summary')['monthly_expenses']==summary['monthly_expenses']
    post(f'subscriptions/{sub}/renew',{},409)
    page.set_viewport_size({'width':390,'height':844})
    go('dashboard')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('Browser flows, API rules, dashboard reconciliation and mobile viewport passed.')
    browser.close()
