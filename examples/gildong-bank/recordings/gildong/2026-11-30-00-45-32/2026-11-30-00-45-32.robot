*** Settings ***
Documentation    Execute 2026-11-30-00-45-32.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 1 | Virtual keyboards: 1 | OCR checks: 1
Metadata         Title    Gildong\ Bank\ |\ Disburse\ demo\ loan
Metadata         Description    Apply\ for\ KRW100,000\ in\ the\ zero-interest\ loan\ simulation\ and\ verify\ receipt\ and\ outstanding\ principal.\ Changes\ fictional\ balances.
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
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-30-00-45-32.py
${RECORDER_FILE}    %{RPA_RECORDER_FILE=${CURDIR}${/}..${/}..${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py}
${DEMO_OTP}      ${EMPTY}

*** Test Cases ***
Replay 2026-11-30-00-45-32
    [Documentation]    Execute 2026-11-30-00-45-32.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-30-00-45-32.py using gui_recorder-v7.py --exec-replay.
    ${cmd}=    Create List    ${PYTHON}
    File Should Exist    ${RECORDER_FILE}
    Append To List    ${cmd}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    ${val_DEMO_OTP}=    Set Variable    ${DEMO_OTP}
    IF    $val_DEMO_OTP == ''
        ${val_DEMO_OTP}=    Get Environment Variable    DEMO_OTP    default=${EMPTY}
    END
    IF    $val_DEMO_OTP == ''
        ${val_DEMO_OTP}=    Get Environment Variable    RPA_VAR_DEMO_OTP    default=${EMPTY}
    END
    IF    $val_DEMO_OTP == ''
        Fail    Missing required credential variable: DEMO_OTP (pass -v DEMO_OTP:... or env RPA_VAR_DEMO_OTP)
    END
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}    env:DEMO_OTP=${val_DEMO_OTP}    env:RPA_VAR_DEMO_OTP=${val_DEMO_OTP}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}

*** Comments ***
Requires signed-in seed Gildong customer, zero outstanding principal and latest shared state. Submits one100000KRW simulated loan, pauses for fresh OTP, verifies100000KRW remaining principal. Do not rerun after success.
