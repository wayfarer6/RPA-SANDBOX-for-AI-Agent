*** Settings ***
Library    Process

*** Variables ***
${RPA_PYTHON}    %{RPA_PYTHON=python3}
${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}${/}pipelines.py}
${START_STAGE}    %{RPA_START_STAGE=1}

*** Test Cases ***
Run RPA pipeline
    # Stage 01 [2026-11-28-12-57-14] Launch Firefox and open login
    # Open the browser from GNOME, navigate using JUICE_SHOP_URL and OCR-check email, password and submit controls.
    IF    int($START_STAGE) <= 1
        Run recorded stage    1
    END
    # Stage 02 [2026-11-28-13-59-06] Enter credentials and submit
    # Use runtime account variables, check the form and press Enter once from the password field.
    IF    int($START_STAGE) <= 2
        Run recorded stage    2
    END
    # Stage 03 [2026-11-28-13-59-07] Verify signed-in account
    # Open the Account menu and check for Logout. Inspect the live state before retrying a failed submission.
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
