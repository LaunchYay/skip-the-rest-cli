"""Opera itself: started with the extension, asked over its debugging port, and the whole screen photographed."""
import os, subprocess, sys, time
from playwright.sync_api import sync_playwright
EXT = os.path.abspath('browser/team-cost'); os.makedirs('shots/opera', exist_ok=True)
o = subprocess.Popen(['opera', '--no-sandbox', '--no-first-run', '--remote-debugging-port=9222', '--user-data-dir=/tmp/op', '--window-size=1100,760',
                      f'--load-extension={EXT}', f'--disable-extensions-except={EXT}', 'https://calendly.com/pricing'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(20)
shot = lambda n: subprocess.run(['import', '-window', 'root', f'shots/opera/{n}.png'], timeout=30)
shot('screen')
with sync_playwright() as pw:
    b = pw.chromium.connect_over_cdp('http://127.0.0.1:9222', timeout=30000); c = b.contexts[0]
    print('version', b.version); print([p.url for p in c.pages])
    p = c.new_page(); print(p.evaluate('navigator.userAgent'))
    p.goto('chrome://extensions'); p.wait_for_timeout(2500)
    i = p.evaluate("new Promise(r => chrome.developerPrivate.getExtensionsInfo({}, l => r(l.map(e => [e.id, e.name, e.state, e.runtimeErrors.length, e.manifestErrors.length]))))")
    print(i); ID = next(e[0] for e in i if e[1].startswith('What this costs'))
    p.add_init_script("chrome.tabs && (chrome.tabs.query = async () => [{url: 'https://calendly.com/pricing'}]);")
    p.goto(f'chrome-extension://{ID}/popup.html'); p.wait_for_timeout(1500); print('box', p.input_value('#tool')); shot('popup-start')
    p.fill('#people', '8'); p.click('button[type=submit]'); p.wait_for_timeout(5000); t = p.inner_text('#answer'); print(t.replace('\n', ' | ')[:300]); shot('popup-answer')
o.kill(); sys.exit('Calendly' not in t)
