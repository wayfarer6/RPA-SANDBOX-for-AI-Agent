*** Settings ***
Documentation     Check the Firefox desktop from the RPA Sandbox container guide.
Library           VncDesktop.py
Suite Setup       Connect To Desktop
Suite Teardown    Disconnect From Desktop

*** Test Cases ***
Firefox accepts input and displays its support page
    Open Firefox Support Page
    Verify Support Heading
