*** Settings ***
Documentation    Execute 2026-11-28-12-57-14.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 1 | Virtual keyboards: 0 | OCR checks: 3
Metadata         Title    Juice\ Shop\ |\ Open\ login
Metadata         Description    Launch\ Firefox\ in\ the\ VNC\ guest,\ navigate\ to\ Juice\ Shop,\ and\ check\ the\ email,\ password\ and\ Log\ in\ controls.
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
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-28-12-57-14.py
${RECORDER_FILE}    ${CURDIR}${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py
${JUICE_SHOP_URL}    ${EMPTY}

*** Test Cases ***
Replay 2026-11-28-12-57-14
    [Documentation]    Execute 2026-11-28-12-57-14.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    File Should Exist    ${RECORDER_FILE}
    @{cmd}=    Create List    ${PYTHON}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    ${val_JUICE_SHOP_URL}=    Set Variable    ${JUICE_SHOP_URL}
    IF    $val_JUICE_SHOP_URL == ''
        ${val_JUICE_SHOP_URL}=    Get Environment Variable    JUICE_SHOP_URL    default=${EMPTY}
    END
    IF    $val_JUICE_SHOP_URL == ''
        ${val_JUICE_SHOP_URL}=    Get Environment Variable    RPA_VAR_JUICE_SHOP_URL    default=${EMPTY}
    END
    IF    $val_JUICE_SHOP_URL == ''
        Fail    Missing Juice Shop base URL. Set RPA_VAR_JUICE_SHOP_URL or pass -v JUICE_SHOP_URL:<url>.
    END
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}    env:JUICE_SHOP_URL=${val_JUICE_SHOP_URL}    env:RPA_VAR_JUICE_SHOP_URL=${val_JUICE_SHOP_URL}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}
