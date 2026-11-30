*** Settings ***
Library    Process
Metadata    Title    Google | Open the public homepage
Metadata    Target App    Firefox or Chromium over VNC
Metadata    Description    Open Google using VNC keyboard input and confirm the address and search controls with OCR.

*** Test Cases ***
Open and verify the Google homepage
    ${python}=    Evaluate    sys.executable    modules=sys
    ${result}=    Run Process    ${python}    ${CURDIR}/2026-11-30-16-30-00.py    timeout=120s    on_timeout=kill
    Should Be Equal As Integers    ${result.rc}    0    ${result.stderr}
