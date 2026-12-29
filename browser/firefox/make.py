"""Builds the Firefox package from the same files: only the manifest gets what Firefox asks for."""
import json, os, zipfile
SRC = 'browser/team-cost'; OUT = 'team-cost-firefox.zip'
m = json.load(open(f'{SRC}/manifest.json'))
m['browser_specific_settings'] = {
    'gecko': {
        'id': 'team-cost@skiptherest.com',
        'strict_min_version': '140.0',
        # What leaves the browser, and only after the press: the site or name in the box, and the number of people.
        'data_collection_permissions': {'required': ['browsingActivity']},
    },
    # Not for Firefox on Android: it has not been tried there.
}
# It keeps the number of people, and nothing may be kept from a private window.
m['incognito'] = 'not_allowed'
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('manifest.json', json.dumps(m, indent=2) + '\n')
    for name in ('popup.html', 'popup.css', 'popup.js', *sorted('icons/' + i for i in os.listdir(f'{SRC}/icons'))):
        z.write(f'{SRC}/{name}', name)
print(OUT, os.path.getsize(OUT))
