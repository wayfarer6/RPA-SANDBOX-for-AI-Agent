*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Prepare transfer
Metadata    Target App    AltoroJ
Metadata    Description    Fill the form and produce a review token. Stop before submitting.

*** Test Cases ***
Prepare transfer
    Run banking stage    prepare
