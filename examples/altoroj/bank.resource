*** Settings ***
Library    Process

*** Keywords ***
Run banking stage
    [Arguments]    ${stage}
    ${python}=    Evaluate    sys.executable    modules=sys
    ${result}=    Run Process    ${python}    ${CURDIR}/bank.py    ${stage}
    Log To Console    ${result.stdout}
    Should Be Equal As Integers    ${result.rc}    0    ${result.stderr}
