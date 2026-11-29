*** Settings ***
Documentation    Adaptive two-desktop fictional banking demo. Creates accounts, sends a payment, and disburses a simulated loan through RPA Sandbox VNC authoring.
Metadata    Title    Two agents | RPA Bank and Gildong Bank
Metadata    Description    Open an expenses account, pay a fictional invoice, compare rates, and verify a simulated loan. Each run captures fresh stages.
Metadata    Target App    RPA Bank / Gildong Bank
Library    Process

*** Variables ***
${PYTHON}             %{RPA_PYTHON=python}
${RPA_URL}            %{RPA_BANK_URL=http://192.168.122.1:8765/?lang=en}
${GILDONG_URL}        %{GILDONG_BANK_URL=http://192.168.122.1:8766}
${RPA_PORT}           5901
${GILDONG_PORT}       5900
${DEMO_RECORDINGS}    ${OUTPUT_DIR}${/}bank-recordings

*** Test Cases ***
Run adaptive banking demonstration
    # Requires 1920x1080 and 100% scaling/zoom: RPA Edge F11 fullscreen; Gildong Edge maximized with toolbar.
    # This stage creates a zero-balance account and pays KRW 25,000 from the seeded funded source.
    ${rpa}=    Run Process    ${PYTHON}    ${CURDIR}${/}recordings${/}rpa-bank${/}agent_driver.py
    ...    --port    ${RPA_PORT}    --url    ${RPA_URL}    --output    ${DEMO_RECORDINGS}${/}rpa-bank
    ...    stdout=${OUTPUT_DIR}${/}rpa-bank.log    stderr=STDOUT
    Should Be Equal As Integers    ${rpa.rc}    0    RPA Bank failed. Inspect the live receipt and log before retrying any payment.
    # The recipient inspects its incoming payment, compares illustrative rates, and borrows KRW 100,000 in the zero-interest simulation.
    ${gildong}=    Run Process    ${PYTHON}    ${CURDIR}${/}recordings${/}gildong${/}agent_driver.py
    ...    --port    ${GILDONG_PORT}    --base-url    ${GILDONG_URL}    --output    ${DEMO_RECORDINGS}${/}gildong
    ...    stdout=${OUTPUT_DIR}${/}gildong-bank.log    stderr=STDOUT
    Should Be Equal As Integers    ${gildong.rc}    0    Gildong Bank failed. Inspect the loan receipt and principal before retrying.
