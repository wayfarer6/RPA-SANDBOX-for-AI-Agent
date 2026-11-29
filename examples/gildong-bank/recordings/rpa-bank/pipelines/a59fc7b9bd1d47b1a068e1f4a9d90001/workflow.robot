*** Settings ***
Library    Process

*** Variables ***
${RPA_PYTHON}    %{RPA_PYTHON=python3}
${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}${/}pipelines.py}
${START_STAGE}    %{RPA_START_STAGE=1}

*** Test Cases ***
Run RPA pipeline
    # Stage 01 [2026-11-30-00-46-41] Open certificate login
    # Full-screen browser on 1920x1080 desktop at 100 zoom. Demo HTTP server reachable at recorded guest URL. Success: Choose a certificate OCR.
    IF    int($START_STAGE) <= 1
        Run recorded stage    1
    END
    # Stage 02 [2026-11-30-00-36-59] Authenticate demo certificate
    # Open certificate-selection dialog with seeded OpenTech Ltd selected. Fresh synthetic PIN must be entered at the virtual-keyboard pause. Success: Account overview OCR. This pipeline does not move money.
    IF    int($START_STAGE) <= 2
        Run recorded stage    2
    END

*** Keywords ***
Run recorded stage
    [Arguments]    ${number}
    ${result}=    Run Process    ${RPA_PYTHON}    ${RPA_STAGE_RUNNER}
    ...    --stage    ${CURDIR}${/}pipeline.json    ${number}    output_encoding=UTF-8
    Log To Console    ${result.stdout}
    Should Be Equal As Integers    ${result.rc}    0    RPA stage ${number} failed
