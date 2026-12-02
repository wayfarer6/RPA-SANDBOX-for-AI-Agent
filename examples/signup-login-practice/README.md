# Record a practice signup and login in noVNC

[Korean guide](README.ko.md) · [Official practice test cases](https://automationexercise.com/test_cases)

![Real noVNC recording with the RPA Sandbox sidebar and recorded input count](novnc-recording.jpg)

The screenshot shows the live Recorder capturing inputs, not a successful signup. A later macOS Podman session recorded signup, logout, login and deletion of the disposable account directly in noVNC. A full replay reached the signup form but did not complete because focus shifted between fields. No replay script is bundled yet.

1. Start a disposable RPA Sandbox. Open **Recorder** and set the desktop to **1920 × 1080**. In the sandbox browser, open [Automation Exercise / Login](https://automationexercise.com/login) while signed out. Keep the browser maximized and its zoom fixed.
2. Start recording and wait for noVNC to show the desktop. Under **New User Signup!**, use a fictional name and a unique address under `example.com`. On the second page, enter a one-off test password and fictitious required address and phone fields. Leave marketing options unchecked. If you plan to share the workflow, do not record literal credentials: use protected inputs or enter them manually while recording is paused.
3. Select **Create Account**. Verify **Account Created!**, continue, then select **Logout**. Use the same test identity under **Login to your account** and verify **Logged in as …**. If a site dialog or ad overlay changes the layout, dismiss it manually and check the page before continuing.
4. Select **Delete Account** only for the account you just created. Verify **Account Deleted!**. Use **Stop Rec** in the sidebar and confirm that a workflow appears in the list.
5. When validating replay, return to the signed-out starting page at the same resolution. Use a new test email for each signup replay. Check the actual page at each milestone; a finished playback or a rising event count does not establish that an account action succeeded.

Never use these steps with a real account or share a recording containing passwords or authentication material.
