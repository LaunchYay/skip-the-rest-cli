"""The Firefox package in Firefox itself: the popup opened by the toolbar button beside a tool's site, then as a page with questions."""
import json, os, shutil, subprocess, sys, time
from selenium import webdriver
from selenium.webdriver.common.by import By
os.makedirs('shots/firefox', exist_ok=True); shutil.copy('team-cost-firefox.zip', 'team-cost.xpi')
ID, UUID = 'team-cost@skiptherest.com', '11111111-2222-4333-8444-555555555555'
o = webdriver.FirefoxOptions()
o.set_preference('extensions.webextensions.uuids', json.dumps({ID: UUID}))
d = webdriver.Firefox(options=o, service=webdriver.FirefoxService(service_args=['--allow-system-access'])); d.set_window_size(1100, 760); bad = 0
shot = lambda n: subprocess.run(['import', '-window', 'root', f'shots/firefox/{n}.png'], timeout=30)
print('version', d.capabilities['browserVersion'], '| installed', d.install_addon(os.path.abspath('team-cost.xpi'), temporary=True))
try:
    d.get('https://calendly.com/pricing'); time.sleep(4)
    with d.context(d.CONTEXT_CHROME):
        print('button', d.execute_script("""
          const {Management} = ChromeUtils.importESModule('resource://gre/modules/Extension.sys.mjs');
          const ext = WebExtensionPolicy.getByID(arguments[0]).extension;
          Management.global.browserActionFor(ext).triggerAction(Services.wm.getMostRecentWindow('navigator:browser')); return 'pressed';""", ID))
    time.sleep(4); shot('button')
except Exception as e: bad += 1; print('BUTTON', str(e)[:400])
for site, people, must in [('calendly.com', 8, 'Calendly'), ('app.calendly.com', 5, 'Calendly'), ('https://www.toggl.com/pricing', 3, 'Toggl'), ('zoho.com', 5, 'Which one'), ('example.com', 5, 'no prices'), ('docusign.com', 400, 'No price found')]:
    d.switch_to.new_window('tab'); d.get(f'moz-extension://{UUID}/popup.html'); time.sleep(1.5)
    t = d.find_element(By.ID, 'tool'); t.clear(); t.send_keys(site); n = d.find_element(By.ID, 'people'); n.clear(); n.send_keys(str(people))
    d.find_element(By.CSS_SELECTOR, 'button[type=submit]').click(); a = ''
    for _ in range(60):
        time.sleep(.25); a = d.find_element(By.ID, 'answer').text
        if a and 'One moment' not in a: break
    ok = must in a; bad += not ok; print('OK ' if ok else 'BAD', site, people, '|', a.replace('\n', ' | ')[:300])
    d.save_screenshot(f"shots/firefox/{must.split()[0].lower()}-{people}.png")
d.quit(); sys.exit(bad)
