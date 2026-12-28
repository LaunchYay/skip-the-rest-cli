"""Run by the office's own Python: starts the office without a window, fills cells, reads them, saves and opens again."""
import os, subprocess, sys, tempfile, time
import uno
from com.sun.star.beans import PropertyValue

soffice = sys.argv[1]
office = subprocess.Popen([soffice, "--headless", "--norestore", "--nologo",
                           "--accept=socket,host=127.0.0.1,port=2002;urp;"])
local = uno.getComponentContext()
resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
ctx = None
for _ in range(60):
    try:
        ctx = resolver.resolve("uno:socket,host=127.0.0.1,port=2002;urp;StarOffice.ComponentContext")
        break
    except Exception:
        time.sleep(1)
desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
hidden = PropertyValue("Hidden", 0, True, 0)
doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, (hidden,))
sheet = doc.Sheets.getByIndex(0)
cells = ['=SOFTWARE_COST("Toggl";8)', '=SOFTWARE_COST(C1;C2)', '=SOFTWARE_COST("jotform")',
         '=SOFTWARE_COST("no such tool";2)', '=SOFTWARE_COST("toggl";0)',
         '=SOFTWARE_COST_INFO("Toggl";8;"maker")', '=SOFTWARE_COST_INFO("Toggl";8)', '=A1*12']
sheet.getCellRangeByName("C1").String = "Acuity Scheduling"
sheet.getCellRangeByName("C2").Value = 3
for i, f in enumerate(cells):
    sheet.getCellByPosition(0, i).FormulaLocal = f
def read(s):
    return [(c.String, c.getError()) for c in (s.getCellByPosition(0, i) for i in range(len(cells)))]
one = read(sheet)
for f, r in zip(cells, one):
    print(f, "->", r)
path = os.path.join(tempfile.mkdtemp(), "t.ods")
doc.storeAsURL(uno.systemPathToFileUrl(path), ())
doc.close(True)
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(path), "_blank", 0, (hidden,))
doc.calculateAll()
two = read(doc.Sheets.getByIndex(0))
print("again after saving:", two == one)
doc.close(True)
try:
    desktop.terminate()
except Exception:
    pass
fine = one[0][1] == 0 and float(one[0][0]) > 0 and float(one[1][0]) > 0 and one[2][0] == "0" \
    and one[3][0].startswith("Skip The Rest doesn") and one[5][0].startswith("https://") and one[7][1] == 0 and two == one
sys.exit(0 if fine else 1)
