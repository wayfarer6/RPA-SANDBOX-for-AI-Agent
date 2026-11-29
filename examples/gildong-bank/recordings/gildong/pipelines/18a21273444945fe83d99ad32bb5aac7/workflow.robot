*** Settings ***
Library    Process

*** Variables ***
${RPA_PYTHON}    %{RPA_PYTHON=python3}
${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}${/}pipelines.py}
${START_STAGE}    %{RPA_START_STAGE=1}

*** Test Cases ***
Run RPA pipeline
    # Stage 01 [2026-11-30-00-48-50] Compare rates
    # Requires maximized Edge at 1920x1080 and 100 zoom. Opens English comparison page, verifies heading and loan table. Read-only.
    IF    int($START_STAGE) <= 1
        Run recorded stage    1
    END
    # Stage 02 [2026-11-30-00-37-37] Sign in to Gildong Bank
    # Requires bank server8766 available. Opens English bank, pauses for fresh shuffled demo PIN input, then verifies Account overview.
    IF    int($START_STAGE) <= 2
        Run recorded stage    2
    END
    # Stage 03 [2026-11-30-00-45-06] Reconcile incoming invoice
    # Requires signed-in Gildong customer and the recorded RPA invoice payment. Verifies transaction75623de0-6cd4b048. Read-only historical evidence, not a generic new-payment assertion.
    IF    int($START_STAGE) <= 3
        Run recorded stage    3
    END
    # Stage 04 [2026-11-30-00-45-32] Disburse KRW100000 demo loan
    # Requires signed-in seed Gildong customer, zero outstanding principal and latest shared state. Submits one100000KRW simulated loan, pauses for fresh OTP, verifies100000KRW remaining principal. Do not rerun after success.
    IF    int($START_STAGE) <= 4
        Run recorded stage    4
    END
    # Stage 05 [2026-11-30-00-47-51] Reconcile final balance
    # Requires completed incoming25000KRW invoice and100000KRW loan. Reads history and verifies5125000KRW checking balance. Read-only, expected fixture balance.
    IF    int($START_STAGE) <= 5
        Run recorded stage    5
    END

*** Keywords ***
Run recorded stage
    [Arguments]    ${number}
    ${result}=    Run Process    ${RPA_PYTHON}    ${RPA_STAGE_RUNNER}
    ...    --stage    ${CURDIR}${/}pipeline.json    ${number}    output_encoding=UTF-8
    Log To Console    ${result.stdout}
    Should Be Equal As Integers    ${result.rc}    0    RPA stage ${number} failed
