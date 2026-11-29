*** Settings ***
Documentation    Execute 2026-11-30-00-37-37.py via the RPA Sandbox recorder.
...              Resolution: 1920x1080 | Credentials: 1 | Virtual keyboards: 1 | OCR checks: 1
Metadata         Title    Gildong\ Bank\ |\ Certificate\ sign-in
Metadata         Description    Open\ the\ English\ Gildong\ Bank\ and\ authenticate\ seeded\ demo\ customer\ with\ screen-read\ shuffled\ keypad.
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
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-30-00-37-37.py
${RECORDER_FILE}    %{RPA_RECORDER_FILE=${CURDIR}${/}..${/}..${/}..${/}..${/}..${/}sample-rpa${/}gui_recorder-v7.py}
${DEMO_PIN}      ${EMPTY}

*** Test Cases ***
Replay 2026-11-30-00-37-37
    [Documentation]    Execute 2026-11-30-00-37-37.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-30-00-37-37.py using gui_recorder-v7.py --exec-replay.
    ${cmd}=    Create List    ${PYTHON}
    File Should Exist    ${RECORDER_FILE}
    Append To List    ${cmd}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    ${val_DEMO_PIN}=    Set Variable    ${DEMO_PIN}
    IF    $val_DEMO_PIN == ''
        ${val_DEMO_PIN}=    Get Environment Variable    DEMO_PIN    default=${EMPTY}
    END
    IF    $val_DEMO_PIN == ''
        ${val_DEMO_PIN}=    Get Environment Variable    RPA_VAR_DEMO_PIN    default=${EMPTY}
    END
    IF    $val_DEMO_PIN == ''
        Fail    Missing required credential variable: DEMO_PIN (pass -v DEMO_PIN:... or env RPA_VAR_DEMO_PIN)
    END
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}    env:DEMO_PIN=${val_DEMO_PIN}    env:RPA_VAR_DEMO_PIN=${val_DEMO_PIN}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}

*** Comments ***
Requires bank server8766 available. Opens English bank, pauses for fresh shuffled demo PIN input, then verifies Account overview.
