Attribute VB_Name = "MonthlyDemo"
Option Explicit
Sub MonthlyTotal()
    Dim sheet As Worksheet
    Set sheet = ThisWorkbook.Worksheets(1)
    sheet.Range("B5").Value = Application.WorksheetFunction.Sum(sheet.Range("B2:B4"))
    sheet.Range("B5").NumberFormat = "#,##0"
    sheet.Range("B5").Font.Bold = True
End Sub
