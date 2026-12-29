"""Loads the extension in a real Chromium, opens its popup beside a tool's site and asks. Pictures in shots/."""
import os, sys
from playwright.sync_api import sync_playwright
EXT = os.path.abspath('browser/team-cost'); OUT = os.environ.get('OUT', 'shots'); os.makedirs(OUT, exist_ok=True)
# A popup can't be opened by a click from a test, so it is opened as a page and told which tab is active.
TAB = "chrome.tabs.query = async () => [{url: %r}];"
bad = 0
def wait(p):
    for _ in range(80):
        p.wait_for_timeout(250); t = p.inner_text('#answer')
        if t and 'One moment' not in t: return
with sync_playwright() as pw:
    for scheme in ('light', 'dark'):
        c = pw.chromium.launch_persistent_context('', headless=False, executable_path=os.environ.get('BROWSER'), color_scheme=scheme, device_scale_factor=2,
            args=[f'--disable-extensions-except={EXT}', f'--load-extension={EXT}'])
        print(c.browser.version if c.browser else ''); x = c.new_page(); print(x.evaluate('navigator.userAgent')); x.goto('chrome://extensions'); x.wait_for_timeout(1500)
        i = x.evaluate("new Promise(r => chrome.developerPrivate.getExtensionsInfo({}, l => r(l.map(e => [e.id, e.name, e.state, e.runtimeErrors.length, e.manifestErrors.length]))))")
        print(scheme, i); ID = next(e[0] for e in i if e[1].startswith('What this costs')); x.close()
        for site, people, must in [('https://calendly.com/pricing', 8, 'Calendly'), ('https://app.calendly.com/x', 5, 'Calendly'), ('https://www.zoho.com/', 5, 'Which one'),
                                   ('https://www.google.com/', 5, 'Do you mean'), ('https://example.com/', 5, 'no prices'), ('chrome://newtab', 3, None), ('https://www.docusign.com/', 400, 'No price found')]:
            p = c.new_page(); asked = []; p.on('request', lambda r: asked.append(r.url) if r.url.startswith('http') else None); p.on('pageerror', lambda e: print('PAGE ERROR', e))
            p.add_init_script(TAB % site); p.set_viewport_size({'width': 330, 'height': 520})
            p.goto(f'chrome-extension://{ID}/popup.html'); p.wait_for_timeout(500)
            before = list(asked); box = p.input_value('#tool')
            for _ in range(3):
                try: p.wait_for_timeout(700); p.screenshot(path=f'{OUT}/{scheme}-start-{people}.png', full_page=True); break
                except Exception as e: print('picture', str(e)[:80])
            if must is None:
                p.fill('#tool', 'https://www.toggl.com/pricing'); must = 'Toggl'
            p.fill('#people', str(people)); p.click('button[type=submit]'); wait(p)
            t = p.inner_text('#answer').replace('\n', ' | '); ok = must in t and not before
            if must == 'Which one':
                p.screenshot(path=f'{OUT}/{scheme}-list.png', full_page=True)
                p.get_by_role('button', name='Zoho Books').click(); p.wait_for_timeout(2500); t2 = p.inner_text('#answer').replace('\n', ' | '); ok = ok and 'Zoho Books, for' in t2; t += ' ==> ' + t2
            bad += not ok; print('OK ' if ok else 'BAD', site, '| box', box, '| before the press', before, '|', len(asked), 'asked |', t[:420])
            p.screenshot(path=f"{OUT}/{scheme}-{must.split()[0].lower()}-{people}.png", full_page=True); p.close()
        c.close()
sys.exit(bad)
