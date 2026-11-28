*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Read balances
Metadata    Target App    AltoroJ
Metadata    Description    Read both account IDs and verify their available balances with OCR.

*** Test Cases ***
Read balances
    Run banking stage    balance
