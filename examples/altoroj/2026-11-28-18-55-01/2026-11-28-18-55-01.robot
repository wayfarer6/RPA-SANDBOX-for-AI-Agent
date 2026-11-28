*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Sign in
Metadata    Target App    AltoroJ
Metadata    Description    Start a dedicated browser session and sign in as the demo customer.

*** Test Cases ***
Sign in
    Run banking stage    login
