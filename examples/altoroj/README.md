# AltoroJ banking collection

[한국어](README.ko.md) · [Watch a transfer through the desktop](../../docs/media/altoroj/altoroj-collection.mp4) · [Robot Framework setup video](../../docs/media/sandbox/robot-vnc-setup.mp4)

An agent can prepare a transfer through the same forms a customer sees, stop for review, and verify where the money went. **AltoroJ | Banking** groups four authored replay scripts. A separate onboarding collection creates a demo customer and their two accounts. Login uses the recorder’s VNC keyboard and pointer. The onboarding, balance and transfer scripts operate Chromium through WebDriver, use RPA Sandbox OCR on rendered balance cells and the receipt, and expose the desktop over VNC. AltoroJ also has a REST API; this demo uses its web UI for customer and banking operations. [Upstream AltoroJ](https://github.com/HCL-TECH-SOFTWARE/AltoroJ)

| Stage | What you can verify |
| --- | --- |
| Sign in | A new browser session opens the customer's account summary. |
| Read balances | OCR reads the displayed amounts for Checking and Savings. |
| Prepare transfer | Both account IDs, balances, direction and amount are available for review. The form stays open. |
| Submit and reconcile | The approved form is submitted once. The receipt, both balance changes and two new transaction IDs are checked. |

![Actual debit and credit pairs on the demo customer's Recent Transactions page](../../docs/media/altoroj/altoroj-history.png)

## Start the isolated lab on macOS

From the repository root, start your local Podman machine and use the same Python environment as the RPA Sandbox MCP. macOS OCR requires Apple Command Line Tools. The lab uses a dedicated Podman pod, a checksum-verified **upstream v3.4 WAR** on Tomcat, and a Chromium desktop. Tomcat is reachable inside the pod. Only the browser-control and VNC ports are published on Mac loopback.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r examples/altoroj/requirements.txt
examples/altoroj/lab/start.sh
export ALTORO_RUN_DIR="$HOME/.local/state/rpa-altoro"
export RPA_VAR_ALTORO_USER=rpa_demo
printf 'Choose a lowercase disposable demo password (up to 20 characters): '
read -rs RPA_VAR_ALTORO_PASSWORD
printf '\n'
export RPA_VAR_ALTORO_PASSWORD
```

Use a new disposable lab password of 1–20 characters, with no uppercase letters or surrounding whitespace. Lowercase letters and digits work well for this demo. **AltoroJ v3.4 lowercases the submitted login password but stores the original case when creating a customer.** A mixed-case password can therefore create an account that cannot log in. The example rejects it before opening a browser or creating a customer, without printing or changing the supplied value. Choose a different lowercase password for a new test customer; do not reuse a real account password.

Use the default upstream lab administrator; if you changed its password, provide `RPA_VAR_ALTORO_ADMIN_PASSWORD`. To watch, connect a VNC viewer to `127.0.0.1:5905` (the Selenium image's default VNC password is `secret`). In the **guest browser**, the bank is at `http://127.0.0.1:8080/altoromutual/`.

## Replay login in the recorder web UI

After provisioning the customer, leave Chromium in the foreground on the guest desktop. With the customer environment variables above set, run the following command.

```sh
python examples/altoroj/login_viewer.py
```

Click **Replay** for the selected **AltoroJ | Sign in** script. The recorder types the login URL into the address bar, locates both form labels with OCR, and clicks the username field, password field and submit button at screen coordinates. It pauses four seconds before each click. Set `ALTORO_CLICK_PAUSE` to adjust the pace. OCR verifies **Hello RPA Demo** and the signed-in screen stays open.

## Onboard and fund the customer once

```sh
robot -d results/altoro-onboard examples/altoroj/2026-11-28-18-55-00/
examples/altoroj/lab/opening-deposit.sh
```

The first command signs into the **Edit Users** page, provisions the customer and any missing accounts, then signs in as the customer to verify both accounts. The upstream application opens them at zero. The second command is an explicit **lab fixture**: it briefly stops this demo's Tomcat, adds a single $100 opening deposit to a new, empty Checking account in the dedicated volume, records it in the ledger and restarts the bank. It refuses to credit an account that has a balance or transaction history.

## Prepare, review and submit

Set the source, destination and amount. For a return transfer, swap the two account types and choose an amount available in Savings.

```sh
export RPA_VAR_ALTORO_FROM=Checking RPA_VAR_ALTORO_TO=Savings RPA_VAR_ALTORO_AMOUNT=12.34
export RPA_RECORDER_FILE="$PWD/sample-rpa/gui_recorder-v7.py"
export RPA_PYTHON="$PWD/.venv/bin/python"
robot -d results/altoro-review examples/altoroj/pipelines/dea00000000000000000000000000001/workflow.robot
cat "$ALTORO_RUN_DIR/review-summary.json"
```

Compare the account IDs and amount in the summary with the visible form or `prepared.png` in the same directory. **Stop here to leave the transfer unsubmitted.** To approve this specific review, enter its token and run the second pipeline.

```sh
printf 'Approved review token: '
read -r RPA_VAR_ALTORO_APPROVAL
export RPA_VAR_ALTORO_APPROVAL
robot -d results/altoro-transfer examples/altoroj/pipelines/dea00000000000000000000000000002/workflow.robot
cat "$ALTORO_RUN_DIR/review-summary.json"
```

The approval is bound to the saved browser session, tab, accounts and amount. The script checks the balances again and records the submission attempt before clicking. If execution is interrupted after clicking, inspect the receipt and history; a retry of that review only checks outcomes. A verified retry returns the saved transaction IDs. Keep one state directory per agent and lab, and treat it as private. It contains the browser session handle as well as the review and outcome screenshots.

## Run through MCP

Set `RPA_RECORDINGS_DIR` to the **absolute path** of `examples/altoroj` and supply the runtime variables above to the MCP server process. Use `rpa_list_collections` to find **AltoroJ | Banking** (four members) and **AltoroJ | Onboarding** (one). Use `rpa_replay_workflow` for individual stages or `rpa_run_pipeline` for the two pipeline IDs above. Give the agent the approval token only after reviewing the prepared transfer.

In the recorded lab run, Checking → Savings **$12.34** produced a debit and a credit. Savings → Checking **$2.00** produced another pair. Ending balances were **$89.66** and **$10.34**. A wrong approval stopped before submission. Replaying the successful approval returned the same IDs, and a separate history read confirmed there were still four transfer entries plus the opening fixture.

Use `podman pod stop altoro-rpa-demo` to pause the lab and `podman pod start altoro-rpa-demo` to resume. After a restart, begin with a fresh browser login. Stop at any unresolved submission and reconcile its ledger before starting another transfer.
