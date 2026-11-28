const vscode = acquireVsCodeApi();
const form = document.querySelector("#metadata");
const fieldset = form.querySelector("fieldset");
const start = document.querySelector("#start");
const stop = document.querySelector("#stop");
const connection = document.querySelector("#connection");
const status = document.querySelector("#status");
const open = document.querySelector("#open");

for (const [name, value] of Object.entries(vscode.getState() || {})) {
    const input = form.elements.namedItem(name);
    if (input) {
        input.value = value;
    }
}
const metadata = () => Object.fromEntries(new FormData(form));
form.addEventListener("input", () => vscode.setState(metadata()));
form.addEventListener("submit", event => {
    event.preventDefault();
    const values = metadata();
    fieldset.disabled = true;
    start.disabled = true;
    open.hidden = true;
    status.textContent = "Starting the recording proxy…";
    vscode.postMessage({ action: "start", metadata: values });
});
stop.addEventListener("click", () => {
    stop.disabled = true;
    status.textContent = "Saving recording…";
    vscode.postMessage({ action: "stop" });
});
document.querySelector("#browser").addEventListener("click", () => vscode.postMessage({ action: "browser" }));
open.addEventListener("click", () => vscode.postMessage({ action: "open" }));

window.addEventListener("message", ({ data }) => {
    if (data.event === "started") {
        connection.hidden = false;
        stop.hidden = false;
        stop.disabled = false;
        status.textContent = "Recording is active.";
    } else if (data.event === "saved") {
        status.textContent = `Saved ${data.events} events to ${data.path}`;
        open.hidden = false;
    } else if (data.event === "empty") {
        status.textContent = "No input events were captured.";
    } else if (data.event === "error") {
        status.textContent = data.message;
    } else if (data.event === "ready") {
        connection.hidden = true;
        stop.hidden = true;
        start.disabled = false;
        fieldset.disabled = false;
    }
});
