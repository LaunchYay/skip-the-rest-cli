# Skip The Rest for LibreOffice Calc: what a software tool costs for a team.
# What leaves the sheet: the tool and the number of people. Nothing else.
import unohelper
from com.sun.star.lang import XServiceInfo
from com.skiptherest.calc import XSoftwareCost
import skiptherest_api as api

NAME = "com.skiptherest.calc.SoftwareCost"


class SoftwareCost(unohelper.Base, XServiceInfo, XSoftwareCost):
    def __init__(self, ctx):
        self.ctx = ctx

    # the two functions of the sheet
    def softwareCost(self, tool, people):
        return api.cost(tool, people, self.ctx)

    def softwareCostInfo(self, tool, people, what):
        return api.info(tool, people, what, self.ctx)

    # XServiceInfo
    def getImplementationName(self):
        return NAME

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return ("com.sun.star.sheet.AddIn", NAME)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(
    SoftwareCost, NAME, ("com.sun.star.sheet.AddIn", NAME))
