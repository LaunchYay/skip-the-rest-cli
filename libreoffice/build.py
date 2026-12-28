"""python build.py : packs ext/ and softwarecost.rdb into skip-the-rest-calc.oxt"""
import os, zipfile
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "skip-the-rest-calc.oxt")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(here, "softwarecost.rdb"), "softwarecost.rdb")
    for folder, _, names in sorted(os.walk(os.path.join(here, "ext"))):
        for n in sorted(names):
            if n.endswith(".pyc"):
                continue
            p = os.path.join(folder, n)
            z.write(p, os.path.relpath(p, os.path.join(here, "ext")).replace(os.sep, "/"))
print(out, os.path.getsize(out))
