*** Settings ***
Documentation    Execute 2026-11-30-00-47-51.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 0 | Virtual keyboards: 0 | OCR checks: 1
Metadata         Title    Gildong\ Bank\ |\ Reconcile\ final\ loan\ and\ payment
Metadata         Description    Read\ transaction\ history\ after\ the\ incoming\ invoice\ and\ loan;\ verify\ KRW5,125,000\ balance\ and\ both\ transaction\ IDs.
Metadata         Target App    Gildong\ Bank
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
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-30-00-47-51.py
${RECORDER_FILE}    %{RPA_RECORDER_FILE=${CURDIR}${/}..${/}..${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py}

*** Test Cases ***
Replay 2026-11-30-00-47-51
    [Documentation]    Execute 2026-11-30-00-47-51.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-30-00-47-51.py using gui_recorder-v7.py --exec-replay.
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
Requires completed incoming25000KRW invoice and100000KRW loan. Reads history and verifies5125000KRW checking balance. Read-only, expected fixture balance.
