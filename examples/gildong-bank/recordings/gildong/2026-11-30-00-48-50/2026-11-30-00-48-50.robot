*** Settings ***
Documentation    Execute 2026-11-30-00-48-50.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 0 | Virtual keyboards: 0 | OCR checks: 2
Metadata         Title    Gildong\ Bank\ |\ Compare\ deposit\ and\ loan\ rates
Metadata         Description    Compare\ illustrative\ deposit\ and\ loan\ rates\ in\ English.\ Read-only;\ no\ application\ or\ ledger\ changes.
Metadata         Target App    Financial\ rate\ comparison
Library          Process
Library          OperatingSystem
Library          Collections

*** Variables ***
${PYTHON}           %{RPA_PYTHON=python3}
${VNC_HOST}         %{RPA_VNC_HOST=127.0.0.1}
${VNC_PORT}         %{RPA_VNC_PORT=5900}
${VNC_PASSWORD}     ${EMPTY}
${SPEED}            1.0
${SCALE}            1.0
${OCR_RETRIES}      3
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-30-00-48-50.py
${RECORDER_FILE}    %{RPA_RECORDER_FILE=${CURDIR}${/}..${/}..${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py}

*** Test Cases ***
Replay 2026-11-30-00-48-50
    [Documentation]    Execute 2026-11-30-00-48-50.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-30-00-48-50.py using gui_recorder-v7.py --exec-replay.
    ${cmd}=    Create List    ${PYTHON}
    File Should Exist    ${RECORDER_FILE}
    Append To List    ${cmd}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}

*** Comments ***
Requires maximized Edge at 1920x1080 and 100% zoom. Opens English comparison page, verifies heading and loan table. Read-only.
