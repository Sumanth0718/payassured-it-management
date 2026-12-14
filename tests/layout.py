"""Check all views without changing application data."""
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel='chrome')
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    captures = {'dashboard':'dashboard','assets':'asset-list','assets/1':'asset-detail',
                'subscriptions':'subscription-list','subscriptions/2':'subscription-detail'}
    for route in [*captures, 'employees','employees/new','employees/1','assets/new','subscriptions/new']:
        page.goto('http://127.0.0.1:5173/#'+route)
        page.locator('h1').wait_for(timeout=5000)
        if route in ['employees','assets','subscriptions']:
            page.locator('tbody tr').first.wait_for()
        for width in [320,390,421,768,1001,1280,1470,1440]:
            page.set_viewport_size({'width':width,'height':1000})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (route,width)
            if route=='dashboard':
                assert page.locator('article b').count()==4
                assert page.evaluate("""[...document.querySelectorAll('article b')].every(b=>{
                    const range=document.createRange()
                    range.selectNodeContents(b)
                    return range.getClientRects().length===1 && b.scrollWidth<=b.clientWidth
                })"""),width
        if route in captures:
            height = page.evaluate('document.documentElement.scrollHeight')
            page.set_viewport_size({'width':1440,'height':height})
            page.wait_for_function('innerHeight === '+str(height))
            page.screenshot(path='screenshots/'+captures[route]+'.png')
    assert not errors,errors
    print('Passed 80 viewport checks and all currency boundaries')
    browser.close()
