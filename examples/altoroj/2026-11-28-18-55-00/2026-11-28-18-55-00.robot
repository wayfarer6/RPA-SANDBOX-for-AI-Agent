*** Settings ***
Resource    ../bank.resource
Metadata    Title    AltoroJ | Create demo customer
Metadata    Target App    AltoroJ
Metadata    Description    Create a sandbox user and missing Checking and Savings accounts through Edit Users.

*** Test Cases ***
Create demo customer
    Run banking stage    provision
