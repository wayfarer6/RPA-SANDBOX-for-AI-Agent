# Using the noVNC RPA Toolbar

[한국어](toolbar.ko.md) · [Recorder Studio in VS Code](guide.en.md#recorder-studio) · [Legacy Tkinter Recorder GUI](recorder-gui.en.md)

Work in the guest desktop on the left and use the **RPA Toolbar** on the right to define inputs and checkpoints. Connect the VNC target using the [setup guide](guide.en.md). For coordinate recordings, use a 1920×1080 guest at 100% display scaling and recorder Scale 1.0.

![Recorder toolbar with AltoroJ sign-in selected, showing the screen controls, script picker, runtime input, replay button and metadata.](media/recorder/rpa-toolbar.png)

## Record and replay a login

1. In VS Code, open **RPA Sandbox → Create Recording**, enter a title, target app and starting conditions, then start recording. From Tkinter, use **Start Recording**. If the browser opens with an empty desktop pane, click **Connect Screen** or **Screen**.
2. Open the login page in the guest and click the username field. Under **Sensitive Credential**, choose the type and a variable name such as `LOGIN_ID`. Click **Start Credential Input**, enter the value in the guest field, then click **End Credential Input**. Repeat with a separate variable for the password. This mode records the variable binding in place of the keystrokes.
3. Click the guest's login button. When a signed-in message appears, select **OCR Region Check → Drag OCR Region** and draw a box around it. Click **Read**, enter the expected words under **Plain Text**, check the live result with **Test Now**, and click **Save** after editing. Choose **Masked Variable** for an expected value supplied at runtime.
4. Click **Stop Rec** to save. In the replay console, choose **Saved workflow**, restore the starting screen, supply the test account variables under **Workflow inputs**, then click **Run Workflow**. Check that replay fills both fields, submits and passes the signed-in checkpoint.

**Replay speed.** The default is `0.8`×, which stretches a recorded one-second interval to about 1.25 seconds. Use Speed `1.0` after manual recording to replay the intervals between pointer moves, button presses and releases received over VNC. The bundled noVNC viewer uses a 10 ms mouse-move throttle. The browser and input device may deliver positions less frequently. Newly generated replay scripts preserve these intervals.

## Files in RPA Exchange

In VS Code, open **Start Recording** or **Open Replay Console** from a running managed sandbox in **Sandboxes**. The authenticated noVNC sidebar can then show **Files → RPA Exchange** when the extension host is macOS/Linux and the live VNC target matches that workspace. It does not appear in Recorder Studio or for external VNC endpoints.

- To send a file, choose it or drop it into **Files**, then click **Upload**. It appears under **Home → RPA Exchange** in the guest. Files with an existing name are not overwritten.
- To retrieve a guest file, place it in **Home → RPA Exchange**, click **Refresh**, then select its download button.
- The separate self-hosted isolated viewer disables files by default. Its operator can opt in with `RPA_VIEWER_FILES=1`; keep access restricted to the intended users. This server setting is not a VSIX preference.

## Controls during replay

| Task | Controls |
| --- | --- |
| Group related recordings | Open **Collections → Create**, choose a recording and click **Add selected script**. Use a separate pipeline to give a lightweight agent an ordered sequence. |
| Handle a manual keypad | During recording, mark the keypad with **Virtual Keyboard Region → Drag to Select Region**. When replay pauses for input, complete the interaction on screen, then click **Done / Resume Replay** or **Abort**. |
| Inspect a slow or unexpected screen | Set **OCR Retries** before replay. On failure, compare the checkpoint region and expected text with the live screen. Use **Pause / Resume** to suspend or continue a running replay. |
| Help another model find the recording | Under **Script Info & Index**, enter the title, description, target app and preconditions. Click **Save Metadata**. **Export Index** writes a searchable script inventory. |

The banking example includes a launcher that opens this toolbar with the login script selected. [Replay AltoroJ coordinate login](../examples/altoroj/README.md)
