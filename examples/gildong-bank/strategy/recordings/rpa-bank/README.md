# Destination evidence: RPA Bank

These recordings capture the actual VNC/OCR authoring session on `127.0.0.1:5901`.
The desktop is 1920×1080 with Edge in F11 fullscreen at 100% zoom and scaling.
The signed-in customer is Gildong Hong; the destination checking account is
`210-100-000121`. The OpenTech corporate account is not used.

Use `../../rpa_agent.py` for the OCR-guided destination recipe within this
calibrated layout. A live positive decision bound to the same owner, account,
amount, rate and calendar maturity is required before preparing a deposit.
A submission marker prevents an automatic repeat after an uncertain result;
reconcile the live contract before any manual retry.

The timestamped sessions are execution evidence, including navigation and
inspection waits. They are not a promise of unattended end-to-end replay.
Exported virtual-keyboard stages pause for fresh input; use the adaptive recipe
for randomized demo keypads. Never enter real banking credentials. Do not replay
financial submissions against the completed demo state.

Robot wrappers accept `RPA_PYTHON`, `RPA_RECORDER_FILE`, `RPA_VNC_HOST` and
`RPA_VNC_PORT`; the default destination port is 5901. Launch recorded Python
through `sample-rpa/gui_recorder-v7.py --exec-replay`, not directly.
