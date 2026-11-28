*** Settings ***
Library    Process
Metadata    Title    passkeys.eu | Sign in with KeePassXC
Metadata    Target App    Firefox and KeePassXC
Metadata    Description    Approve the stored demo passkey and verify the signed-in screen over VNC.

*** Test Cases ***
Authenticate with the stored passkey
    ${python}=    Evaluate    sys.executable    modules=sys
    ${result}=    Run Process    ${python}    ${CURDIR}/2026-11-28-20-15-00.py
    Should Be Equal As Integers    ${result.rc}    0    ${result.stderr}
