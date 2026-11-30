"""Reviewed Python/UNO translation of the bundled, synthetic Excel VBA macro."""
def run_monthly_total(*_args):
    doc = XSCRIPTCONTEXT.getDocument()
    if not doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
        raise RuntimeError("Open the Calc demo document first")
    sheet = doc.getSheets().getByIndex(0)
    if sheet.getCellRangeByName("A1").String != "RPA Monthly Demo":
        raise RuntimeError("Refusing to modify a non-demo spreadsheet")
    values = sheet.getCellRangeByName("B2:B4").getDataArray()
    if any(type(row[0]) not in (int, float) for row in values):
        raise ValueError("Expected three numeric inputs")
    target = sheet.getCellRangeByName("B5")
    target.Value = sum(row[0] for row in values)
    formats = doc.getNumberFormats()
    locale = target.CharLocale
    fmt = formats.queryKey("#,##0", locale, True)
    target.NumberFormat = fmt if fmt >= 0 else formats.addNew("#,##0", locale)
    target.CharWeight = 150.0

g_exportedScripts = (run_monthly_total,)
