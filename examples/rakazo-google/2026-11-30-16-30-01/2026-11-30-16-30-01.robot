*** Settings ***
Library    Process
Metadata    Title    Google | Send navigation keys (unverified)
Metadata    Target App    Firefox or Chromium over VNC
Metadata    Description    Open Google using VNC keyboard input and do not verify the resulting screen.

*** Test Cases ***
Send navigation input (screen unverified)
    ${python}=    Evaluate    sys.executable    modules=sys
    ${result}=    Run Process    ${python}    ${CURDIR}/2026-11-30-16-30-01.py    timeout=120s    on_timeout=kill
    Should Be Equal As Integers    ${result.rc}    0    ${result.stderr}
