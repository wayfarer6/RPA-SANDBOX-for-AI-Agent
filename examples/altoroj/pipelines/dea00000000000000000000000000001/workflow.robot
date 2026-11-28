*** Settings ***
Library    Process

*** Variables ***
${RPA_PYTHON}    %{RPA_PYTHON=python3}
${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}/../../../../integrations/rpa-mcp/pipelines.py}
${START_STAGE}    %{RPA_START_STAGE=1}

*** Test Cases ***
Run RPA pipeline
    # Stage 01 [2026-11-28-18-55-01] Sign in
    # Start a dedicated browser session and sign in as the demo customer.
    IF    int($START_STAGE) <= 1
        Run recorded stage    1
    END
    # Stage 02 [2026-11-28-18-55-02] Read balances
    # Read both account IDs and verify their available balances with OCR.
    IF    int($START_STAGE) <= 2
        Run recorded stage    2
    END
    # Stage 03 [2026-11-28-18-55-03] Prepare transfer
    # Fill the form and produce a review token. Stop before submitting.
    IF    int($START_STAGE) <= 3
        Run recorded stage    3
    END

*** Keywords ***
Run recorded stage
    [Arguments]    ${number}
    ${result}=    Run Process    ${RPA_PYTHON}    ${RPA_STAGE_RUNNER}
    ...    --stage    ${CURDIR}${/}pipeline.json    ${number}    output_encoding=UTF-8
    Log To Console    ${result.stdout}
    Should Be Equal As Integers    ${result.rc}    0    RPA stage ${number} failed
