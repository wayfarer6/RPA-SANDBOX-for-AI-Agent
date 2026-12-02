# Using the Tkinter Recorder GUI

[한국어](recorder-gui.ko.md) · [noVNC RPA Toolbar](toolbar.en.md)

Use the Tkinter window to configure the VNC target, start a recording and replay a saved Python script. **Connect Screen** opens the guest desktop and the RPA Toolbar in your browser.

> For new recordings, use [Recorder Studio in VS Code](guide.en.md#recorder-studio). This page is for the legacy Tkinter recorder.

## Open the recorder

In VS Code choose **RPA Sandbox → Recorder GUI**. To launch from a terminal, use a Python installation with Tkinter and the [project dependencies](guide.en.md). Run the following command from the repository root. It selects the local AltoroJ lab's recordings folder and VNC port. Substitute the folder and port for your own VM.

```sh
.venv/bin/python sample-rpa/gui_recorder-v7.py --gui \
  --base-dir examples/altoroj --host 127.0.0.1 --port 5905
```

1. Under **Target VNC Server**, enter the VNC **Host**, **Port** and **Password**. Use **Scale** `1.0` with a 1920×1080 guest at 100% display scaling. Click **Connect Screen** and confirm you see the intended desktop.
2. To record a new task, fill in **Title**, **Target App**, **Description** and **Preconditions**, then click **Start Recording**. Perform the task in the guest browser pane. Add credential variables and OCR checkpoints with the [RPA Toolbar](toolbar.en.md). Click **Stop Recording**. A recording with captured events is saved and its new script is selected.
3. To replay an existing task, choose it under **Replay Script (.py)** or open it with **Browse .py...**. Fill **Script Variables** for this run and restore the guest to the documented starting state. Enable **Open Screen on Replay** and click **Replay Selected** to watch it run.
4. Check **Logs** for the save location, replay result and any errors. Use **Open Folder** to find the Python script and its matching Robot file. Before handing the workflow to another agent, test it with different inputs and verify the same success checkpoint.

**Speed** controls recorded event timing. **OCR Retries** sets the number of retries after an OCR check fails. **Warmup OCR** prepares the OCR engine. Use **Save Metadata** after editing a title or precondition, and **Export Index** to write a script inventory.
