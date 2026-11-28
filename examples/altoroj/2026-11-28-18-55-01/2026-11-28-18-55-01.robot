*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Sign in
Metadata    Target App    AltoroJ
Metadata    Description    Open the login page with VNC keys, click the fields and Login by coordinates, and verify the customer greeting with OCR.

*** Test Cases ***
Sign in
    Run banking stage    login
