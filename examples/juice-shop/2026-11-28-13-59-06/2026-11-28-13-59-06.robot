*** Settings ***
Documentation    Execute 2026-11-28-13-59-06.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 2 | Virtual keyboards: 0 | OCR checks: 3
Metadata         Title    Juice\ Shop\ |\ Submit\ login\ form
Metadata         Description    Check\ the\ login\ controls,\ fill\ email\ and\ password\ from\ runtime\ variables,\ and\ press\ Enter\ once\ from\ the\ password\ field.
Metadata         Target App    OWASP\ Juice\ Shop
Library          Process
Library          OperatingSystem
Library          Collections

*** Variables ***
${PYTHON}           %{RPA_PYTHON=python3}
${VNC_HOST}         127.0.0.1
${VNC_PORT}         5900
${VNC_PASSWORD}     ${EMPTY}
${SPEED}            1.0
${SCALE}            1.0
${OCR_RETRIES}      3
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-28-13-59-06.py
${RECORDER_FILE}    ${CURDIR}${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py
${JUICE_LOGIN_EMAIL}    ${EMPTY}
${JUICE_LOGIN_PASSWORD}    ${EMPTY}

*** Test Cases ***
Replay 2026-11-28-13-59-06
    [Documentation]    Execute 2026-11-28-13-59-06.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    File Should Exist    ${RECORDER_FILE}
    @{cmd}=    Create List    ${PYTHON}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    ${val_JUICE_LOGIN_EMAIL}=    Set Variable    ${JUICE_LOGIN_EMAIL}
    IF    $val_JUICE_LOGIN_EMAIL == ''
        ${val_JUICE_LOGIN_EMAIL}=    Get Environment Variable    JUICE_LOGIN_EMAIL    default=${EMPTY}
    END
    IF    $val_JUICE_LOGIN_EMAIL == ''
        ${val_JUICE_LOGIN_EMAIL}=    Get Environment Variable    RPA_VAR_JUICE_LOGIN_EMAIL    default=${EMPTY}
    END
    IF    $val_JUICE_LOGIN_EMAIL == ''
        Fail    Missing required credential variable: JUICE_LOGIN_EMAIL (pass -v JUICE_LOGIN_EMAIL:... or env RPA_VAR_JUICE_LOGIN_EMAIL)
    END
    ${val_JUICE_LOGIN_PASSWORD}=    Set Variable    ${JUICE_LOGIN_PASSWORD}
    IF    $val_JUICE_LOGIN_PASSWORD == ''
        ${val_JUICE_LOGIN_PASSWORD}=    Get Environment Variable    JUICE_LOGIN_PASSWORD    default=${EMPTY}
    END
    IF    $val_JUICE_LOGIN_PASSWORD == ''
        ${val_JUICE_LOGIN_PASSWORD}=    Get Environment Variable    RPA_VAR_JUICE_LOGIN_PASSWORD    default=${EMPTY}
    END
    IF    $val_JUICE_LOGIN_PASSWORD == ''
        Fail    Missing required credential variable: JUICE_LOGIN_PASSWORD (pass -v JUICE_LOGIN_PASSWORD:... or env RPA_VAR_JUICE_LOGIN_PASSWORD)
    END
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}    env:JUICE_LOGIN_EMAIL=${val_JUICE_LOGIN_EMAIL}    env:RPA_VAR_JUICE_LOGIN_EMAIL=${val_JUICE_LOGIN_EMAIL}    env:JUICE_LOGIN_PASSWORD=${val_JUICE_LOGIN_PASSWORD}    env:RPA_VAR_JUICE_LOGIN_PASSWORD=${val_JUICE_LOGIN_PASSWORD}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}
