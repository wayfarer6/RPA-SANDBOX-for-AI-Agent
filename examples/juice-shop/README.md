# Juice Shop RPA collection

Select this directory as the recordings folder in VS Code or set it as `RPA_RECORDINGS_DIR` for the MCP server. The collection is named **Juice Shop** and its ID is `juice-shop`.

**Required display setup:** Set the VNC guest to **1920 × 1080 (Full HD)** and **100% display scaling**. Set the recorder’s **Display Scale** to **1.0** for recording and replay.

Navigation requires `JUICE_SHOP_URL`, the base URL as seen from the VNC guest, including `http://` or `https://`. If it is missing, the agent should ask you for it before running a workflow. For MCP, supply it as `runtime_values.JUICE_SHOP_URL`. For Robot or CLI use `RPA_VAR_JUICE_SHOP_URL`. In the Replay UI enter it in the workflow input field. Include a port or deployment path if needed. The recording appends its own route.

The login pipeline starts Firefox from GNOME. The other workflows expect Firefox to be open and focused in the VNC guest. Dismiss the welcome dialog first if it is visible. The recorded dismiss click uses the 1920 × 1080 guest layout and the original Firefox window position. The other recordings navigate through Firefox's address bar and verify content with OCR.

| Step | Workflow ID | Outcome |
|---|---|---|
| Dismiss welcome | `2026-11-28-12-57-13` | Close the first-run dialog when it is visible. |
| Open login | `2026-11-28-12-57-14` | Start Firefox and verify the email, password, and Log in controls. |
| Submit login form | `2026-11-28-13-59-06` | Fill credentials supplied at runtime and press Enter once from the password field. |
| Verify signed-in account | `2026-11-28-13-59-07` | Open Account and look for Logout. |
| Open registration | `2026-11-28-12-57-20` | Open and verify the registration form. |
| Register a user | `2026-11-28-13-06-43` | Fill the registration form from user-provided values, submit once, and verify the success message with OCR. |
| Search Apple | `2026-11-28-12-57-25` | Search for Apple and verify the results. |
| Search Orange | `2026-11-28-12-57-30` | Search for Orange and verify the results. |

### Log in with an existing account

Use **Juice Shop | Login** in Robot Pipelines or call `rpa_run_pipeline` with pipeline ID
`f8c878f29866414ab2f18241094566a8`. Supply `RPA_VAR_JUICE_LOGIN_EMAIL` and
`RPA_VAR_JUICE_LOGIN_PASSWORD` to the replay environment. Use the English Firefox and Juice
Shop layout captured in the examples. Dismiss overlays or startup banners if they change the
form position. After a failed submit or verification, inspect the open browser before retrying.

### Register a user

In **Open Web Console / Replay**, select **Juice Shop | Register a user** and fill in the base URL and account fields. When using MCP instead, supply them as workflow inputs.

| Input | Environment variable |
|---|---|
| Juice Shop base URL | `RPA_VAR_JUICE_SHOP_URL` |
| A new account email address | `RPA_VAR_JUICE_SIGNUP_EMAIL` |
| The account password, used again for confirmation | `RPA_VAR_JUICE_SIGNUP_PASSWORD` |
| Answer to “Your eldest siblings middle name?” | `RPA_VAR_JUICE_SIGNUP_ANSWER` |

Use the original Firefox window layout and the English Juice Shop interface. The script selects the first security question and verifies it with OCR before typing the answer. It submits the form once, then checks the registration confirmation. If confirmation fails, check the current state before retrying because the account may already exist.

The **Open login** and **Open registration** scripts remain available for inspecting forms without submitting them. No input values are stored in the recording.

For a price comparison, replay **Search Apple**, call `rpa_read_screen` with `{"languages":["en"],"include_image":false}`, then repeat with **Search Orange**. Pair each price with the intended product using the OCR bounding boxes. The observed prices were 1.99 for Apple Juice (1000 ml) and 2.99 for Orange Juice (1000 ml). Read current values at replay time.

`collections.sqlite3` stores membership. Removing a script from the collection preserves its recording files.


## Run an example with Robot Framework

From the repository root, use the Python environment that has Robot Framework and OCR installed.

```sh
RPA_VAR_JUICE_SHOP_URL="https://juice-shop.example" \
  RPA_PYTHON="$PWD/.venv/bin/python" .venv/bin/python -m robot \
  examples/juice-shop/2026-11-28-12-57-25/2026-11-28-12-57-25.robot
```

Replace the example URL with the address reachable from your VNC guest. The Robot suite locates the recorder relative to the checkout. Override `RECORDER_FILE` with
`--variable RECORDER_FILE:/path/to/gui_recorder-v7.py` if the examples were copied elsewhere.
The VSIX reads these examples from the selected recordings folder. Point it at this checkout's
`examples/juice-shop` directory to see the updated files.
