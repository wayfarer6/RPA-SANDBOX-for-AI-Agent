*** Settings ***
Documentation    Execute 2026-11-30-01-29-04.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 1 | Virtual keyboards: 1 | OCR checks: 1
Metadata         Title    Deposit\ strategy\ |\ Transfer\ redeemed\ principal\ to\ same\ owner
Metadata         Description    Transfer\ exactly\ KRW1,000,000\ to\ Gildong\ Hong\ personal\ RPA\ account210-100-000121\ after\ verified\ redemption\ and\ recipient\ review.
Metadata         Target App    Gildong\ Bank
Library          Process
Library          OperatingSystem
Library          Collections

*** Variables ***
${PYTHON}    %{RPA_PYTHON=python3}
${VNC_HOST}    %{RPA_VNC_HOST=127.0.0.1}
${VNC_PORT}    %{RPA_VNC_PORT=5900}
${VNC_PASSWORD}     ${EMPTY}
${SPEED}            0.8
${SCALE}            1.0
${OCR_RETRIES}      3
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-30-01-29-04.py
${RECORDER_FILE}    %{RPA_RECORDER_FILE=${CURDIR}${/}..${/}..${/}..${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py}
${DEMO_OTP}      ${EMPTY}

*** Test Cases ***
# Preconditions: reviewed recorded fixture; English UI; 1920x1080 maximized Edge.
# Financial stages are one-shot evidence. Reconcile before any replay.
# Protected keypad steps require RPA_CONTROL_URL and fresh visible input.
Replay 2026-11-30-01-29-04
    [Documentation]    Execute 2026-11-30-01-29-04.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-30-01-29-04.py using gui_recorder-v7.py --exec-replay (required supported entry point).
    File Should Exist    ${RECORDER_FILE}
    @{cmd}=    Create List    ${PYTHON}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    %{RPA_VNC_HOST=127.0.0.1}
    ${val_DEMO_OTP}=    Set Variable    ${DEMO_OTP}
    IF    $val_DEMO_OTP == ''
        ${val_DEMO_OTP}=    Get Environment Variable    DEMO_OTP    default=${EMPTY}
    END
    IF    $val_DEMO_OTP == ''
        ${val_DEMO_OTP}=    Get Environment Variable    RPA_VAR_DEMO_OTP    default=${EMPTY}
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
