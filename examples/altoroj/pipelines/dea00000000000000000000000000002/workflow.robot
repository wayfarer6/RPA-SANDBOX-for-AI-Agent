*** Settings ***
Library    Process

*** Variables ***
${RPA_PYTHON}    %{RPA_PYTHON=python3}
${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}/../../../../integrations/rpa-mcp/pipelines.py}
${START_STAGE}    %{RPA_START_STAGE=1}

*** Test Cases ***
Run RPA pipeline
    # Stage 01 [2026-11-28-18-55-04] Submit and reconcile
    # Require the review token, submit once, OCR the receipt and reconcile both ledger entries.
    IF    int($START_STAGE) <= 1
        Run recorded stage    1
    END

*** Keywords ***
Run recorded stage
    [Arguments]    ${number}
    ${result}=    Run Process    ${RPA_PYTHON}    ${RPA_STAGE_RUNNER}
    ...    --stage    ${CURDIR}${/}pipeline.json    ${number}    output_encoding=UTF-8
    Log To Console    ${result.stdout}
    Should Be Equal As Integers    ${result.rc}    0    RPA stage ${number} failed
