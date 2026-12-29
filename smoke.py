from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
 t=b.new_page(viewport={"width":1280,"height":900})
 t.on('pageerror',lambda e:print(e))
 t.goto('http://127.0.0.1:8000')
 t.wait_for_selector('h1',timeout=5000)
 for name in ['Case study','Sales','Customers','Inventory','Forecast']:
  t.get_by_role('button',name=name).click()
  print(t.locator('h1').inner_text())
  if name in ['Case study','Forecast']:
   t.screenshot(path='docs/'+name.split()[0].lower()+'.png',full_page=True)
 t.select_option('#sku','2')
 t.select_option('#lead','3')
 t.get_by_text('12 holdout windows',exact=False).wait_for(timeout=5000)
 t.locator('#service').fill('95')
 t.get_by_text('Target coverage · 95%',exact=False).wait_for(timeout=5000)
 t.set_viewport_size({"width":390,"height":840})
 for btn in t.locator('button').all():
  btn.click()
  assert t.evaluate('document.body.scrollWidth <= innerWidth')
 b.close()
