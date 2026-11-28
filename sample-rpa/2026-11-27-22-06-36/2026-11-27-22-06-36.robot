*** Settings ***
Documentation    Robot Framework wrapper executing 2026-11-27-22-06-36.py.
...              Resolution: 1920x1080 | Credentials: 3 | Virtual keyboards: 0 | OCR checks: 1
Library          Process
Library          OperatingSystem
Library          Collections

*** Variables ***
${PYTHON}           /home/ssh1032007/Workspace/RPA-Sandbox/.venv/bin/python
${VNC_HOST}         127.0.0.1
${VNC_PORT}         5900
${VNC_PASSWORD}     ${EMPTY}
${SPEED}            1.0
${SCALE}            1.0
${OCR_RETRIES}      3
${REPLAY_SCRIPT}    ${CURDIR}${/}2026-11-27-22-06-36.py
${RECORDER_FILE}    /home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa/gui_recorder-v7.py
${USER_ID}       ${EMPTY}
${USER_PW}       ${EMPTY}
${RPA_OCR_EXPECT} ${EMPTY}

*** Test Cases ***
Replay 2026-11-27-22-06-36
    [Documentation]    Execute 2026-11-27-22-06-36.py against the target VNC server via Robot Framework.
    Run Recorded Python Script

*** Keywords ***
Run Recorded Python Script
    [Documentation]    Invoke 2026-11-27-22-06-36.py using gui_recorder-v7.py --exec-replay (with direct fallback).
    ${has_recorder}=    Run Keyword And Return Status    File Should Exist    ${RECORDER_FILE}
    @{cmd}=    Create List    ${PYTHON}
    IF    ${has_recorder}
        Append To List    ${cmd}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}
    ELSE
        Append To List    ${cmd}    ${REPLAY_SCRIPT}
    END
    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}
    ${val_USER_ID}=    Set Variable    ${USER_ID}
    IF    $val_USER_ID == ''
        ${val_USER_ID}=    Get Environment Variable    USER_ID    default=${EMPTY}
    END
    IF    $val_USER_ID == ''
        ${val_USER_ID}=    Get Environment Variable    RPA_VAR_USER_ID    default=${EMPTY}
    END
    IF    $val_USER_ID == ''
        Fail    Missing required credential variable: USER_ID (pass -v USER_ID:... or env RPA_VAR_USER_ID)
    END
    ${val_USER_PW}=    Set Variable    ${USER_PW}
    IF    $val_USER_PW == ''
        ${val_USER_PW}=    Get Environment Variable    USER_PW    default=${EMPTY}
    END
    IF    $val_USER_PW == ''
        ${val_USER_PW}=    Get Environment Variable    RPA_VAR_USER_PW    default=${EMPTY}
    END
    IF    $val_USER_PW == ''
        Fail    Missing required credential variable: USER_PW (pass -v USER_PW:... or env RPA_VAR_USER_PW)
    END
    ${val_RPA_OCR_EXPECT}=    Set Variable    ${RPA_OCR_EXPECT}
    IF    $val_RPA_OCR_EXPECT == ''
        ${val_RPA_OCR_EXPECT}=    Get Environment Variable    RPA_OCR_EXPECT    default=${EMPTY}
    END
    IF    $val_RPA_OCR_EXPECT == ''
        ${val_RPA_OCR_EXPECT}=    Get Environment Variable    RPA_VAR_RPA_OCR_EXPECT    default=${EMPTY}
    END
    IF    $val_RPA_OCR_EXPECT == ''
        Fail    Missing required credential variable: RPA_OCR_EXPECT (pass -v RPA_OCR_EXPECT:... or env RPA_VAR_RPA_OCR_EXPECT)
    END
    IF    $VNC_PASSWORD != ''
        ${final_pw}=    Set Variable    ${VNC_PASSWORD}
    ELSE
        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}
    END
    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    env:VNC_PASSWORD=${final_pw}    env:USER_ID=${val_USER_ID}    env:RPA_VAR_USER_ID=${val_USER_ID}    env:USER_PW=${val_USER_PW}    env:RPA_VAR_USER_PW=${val_USER_PW}    env:RPA_OCR_EXPECT=${val_RPA_OCR_EXPECT}    env:RPA_VAR_RPA_OCR_EXPECT=${val_RPA_OCR_EXPECT}
    Log    ${result.stdout}
    IF    $result.stderr != ''
        Log    ${result.stderr}    level=WARN
    END
    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}
