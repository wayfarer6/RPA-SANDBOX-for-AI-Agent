# Synthetic desktop verification harness

GitHub Actions → **Record synthetic desktop demos** runs the browser, office,
and Evolution suites on disposable desktops. **Verify LibreOffice CLI
workflows** checks the three UNO examples separately. Both workflows are manual
to keep incomplete GUI checks from being treated as release gates.

The harness does not use personal accounts. Successful execution and a native
workflow plus a decodable video are required for evidence to go under
`verified`. A failed step is diagnostic only. No recordings are included here.
