*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Submit and reconcile
Metadata    Target App    AltoroJ
Metadata    Description    Require the review token, submit once, OCR the receipt and reconcile both ledger entries.

*** Test Cases ***
Submit and reconcile
    Run banking stage    commit
