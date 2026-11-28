const { execFile, spawn } = require("node:child_process");
const { once } = require("node:events");
const readline = require("node:readline");
const { promisify } = require("node:util");
const vscode = require("vscode");
const { chooseWorkspace, pythonCommand, vncPassword } = require("./setup");

const execute = promisify(execFile);

const fields = ["title", "description", "target_app", "tags", "preconditions"];
const escapeHtml = text => String(text).replace(/[&<>"']/g, char => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]
));

function recordingPage(webview, media, directory, target, collections) {
    const options = collections.map(collection =>
        `<option value="${escapeHtml(collection.id)}">${escapeHtml(collection.title)}</option>`
    ).join("");
    const script = webview.asWebviewUri(vscode.Uri.joinPath(media, "recording.js"));
    const styles = webview.asWebviewUri(vscode.Uri.joinPath(media, "recording.css"));
    return `<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src ${webview.cspSource}; script-src ${webview.cspSource};">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="stylesheet" href="${styles}">
    <title>Create Recording</title>
</head>
<body>
<main>
    <h1>Create Recording</h1>
    <dl>
        <dt>VNC target</dt><dd>${escapeHtml(target)}</dd>
        <dt>Save to</dt><dd>${escapeHtml(directory)}</dd>
    </dl>
    <form id="metadata">
        <fieldset>
            <legend>Workflow metadata</legend>
            <label for="collection_id">Collection</label>
            <select id="collection_id" name="collection_id">
                <option value="">No collection</option>
                ${options}
            </select>
            <label for="title">Title</label>
            <input id="title" name="title" maxlength="160" placeholder="Optional · defaults to the recording timestamp">
            <label for="description">Description</label>
            <textarea id="description" name="description" rows="3" maxlength="4000"></textarea>
            <label for="target_app">Target application</label>
            <input id="target_app" name="target_app" maxlength="160">
            <label for="tags">Tags</label>
            <input id="tags" name="tags" maxlength="1000" aria-describedby="tags-help">
            <p id="tags-help">Separate tags with commas.</p>
            <label for="preconditions">Preconditions</label>
            <textarea id="preconditions" name="preconditions" rows="3" maxlength="4000" aria-describedby="preconditions-help"></textarea>
            <p id="preconditions-help">Enter one precondition per line.</p>
        </fieldset>
        <div class="actions">
            <button id="start" type="submit">Start Recording</button>
            <button id="stop" type="button" hidden>Stop and Save</button>
        </div>
    </form>
    <section id="connection" hidden aria-labelledby="connection-title">
        <h2 id="connection-title">Live recording</h2>
        <p>Use the noVNC browser toolbar to interact with the target, mask credential input, or add OCR and virtual-keyboard regions.</p>
        <button id="browser" class="secondary">Open noVNC in Browser</button>
    </section>
    <p id="status" role="status" aria-live="polite"></p>
    <button id="open" class="secondary" hidden>Open Replay Script</button>
</main>
<script src="${script}"></script>
</body>
</html>`;
}

async function ensureViewer(python, output) {
    const options = { timeout: 20000, windowsHide: true };
    try {
        await execute(python, ["-c", "import novnc, websockify"], options);
        return;
    } catch {
        try {
            await execute(python, ["-c", "import sys; sys.exit(sys.prefix == sys.base_prefix)"], options);
        } catch {
            throw new Error("Use Create Python Environment to select a workspace .venv for the web viewer.");
        }
    }
    await vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: "RPA Sandbox: Installing the noVNC viewer",
    }, async () => {
        const { stdout, stderr } = await execute(python,
            ["-m", "pip", "install", "--disable-pip-version-check", "novnc==1.3.0"],
            { timeout: 240000, maxBuffer: 4 * 1024 * 1024, windowsHide: true });
        output.appendLine(stdout + stderr);
        await execute(python, ["-c", "import novnc, websockify"], options);
    });
}

async function ensureRobotFramework(python, output) {
    const options = { timeout: 15000, windowsHide: true };
    try {
        await execute(python, ["-c", "import robot"], options);
        return;
    } catch {
        await execute(python, ["-c", "import sys; sys.exit(sys.prefix == sys.base_prefix)"], options);
    }
    await vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: "RPA Sandbox: Installing Robot Framework",
    }, async () => {
        const { stdout, stderr } = await execute(python,
            ["-m", "pip", "install", "--disable-pip-version-check", "robotframework==7.5.1"],
            { timeout: 180000, maxBuffer: 4 * 1024 * 1024, windowsHide: true });
        output.appendLine(stdout + stderr);
        await execute(python, ["-c", "import robot"], options);
    });
}

function registerRecording(context, recordingDirectories, ensureOcr) {
    const output = vscode.window.createOutputChannel("RPA Sandbox Recording");
    let panel;
    let child;
    let recorderGui;
    let openingRecorderGui = false;
    let browserUrl;
    let saved;
    let opening = false;
    let starting = false;

    function stopRecording() {
        if (child && !child.stdin.destroyed && !child.stdin.writableEnded) {
            child.stdin.end();
        }
    }

    async function openBrowser() {
        if (browserUrl) {
            const uri = await vscode.env.asExternalUri(vscode.Uri.parse(browserUrl));
            if (!await vscode.env.openExternal(uri)) {
                throw new Error("Could not open the browser. Use Open Web Console / Replay to retry.");
            }
        }
    }

    function showError(error) {
        output.appendLine(error.stderr || error.message);
        void vscode.window.showErrorMessage(`RPA Sandbox: ${error.message.split("\n")[0]}`);
    }

    async function chooseDirectory() {
        let directories = await recordingDirectories();
        if (!directories.length) {
            const action = await vscode.window.showInformationMessage(
                "Choose a folder for RPA recordings first.", "Choose Folder"
            );
            if (action === "Choose Folder") {
                await vscode.commands.executeCommand("rpaSandbox.selectRecordings");
                directories = await recordingDirectories();
            }
        }
        return directories.length <= 1 ? directories[0] : (
            await vscode.window.showQuickPick(directories.map(folder => ({ label: folder.fsPath, folder })),
                { placeHolder: "Choose a recordings folder" })
        )?.folder;
    }

    async function startSession(directory, mode, metadata, send, isCurrent = () => true, collectionId = "") {
        if (child || starting) {
            return;
        }
        starting = true;
        try {
            const python = await ensureOcr(pythonCommand(directory), directory);
            await ensureViewer(python, output);
            const config = vscode.workspace.getConfiguration("rpaSandbox", directory);
            const password = await vncPassword(context, python, config);
            if (!isCurrent()) {
                return;
            }
            const request = {
                directory: directory.fsPath,
                host: config.get("vncHost"),
                port: config.get("vncPort"),
                speed: config.get("replaySpeed"),
                scale: config.get("displayScale"),
                ocrRetries: config.get("ocrRetries"),
                mode, metadata, collection_id: collectionId,
            };
            saved = undefined;
            const session = spawn(python, [context.asAbsolutePath("server/record.py")], {
                stdio: ["pipe", "pipe", "pipe"],
                windowsHide: true,
                env: password === undefined ? process.env : { ...process.env, VNC_PASSWORD: password },
            });
            child = session;
            let finished = false;
            const lines = readline.createInterface({ input: session.stdout });
            lines.on("line", line => {
                let result;
                try {
                    result = JSON.parse(line);
                } catch {
                    output.appendLine(line);
                    return;
                }
                finished = ["saved", "empty", "closed", "error"].includes(result.event) || finished;
                if (result.event === "started") {
                    browserUrl = result.url;
                    if (mode === "console" || config.get("openBrowserOnRecord")) {
                        void openBrowser().catch(showError);
                    }
                } else if (result.event === "saved") {
                    saved = result.path;
                    output.appendLine(`Saved ${result.events} events to ${result.path}`);
                    collectionChanges.fire();
                    if (result.collection_error) {
                        void vscode.window.showWarningMessage(`Recording saved. Could not add it to the collection: ${result.collection_error}`);
                    }
                    if (!isCurrent()) {
                        void vscode.window.showInformationMessage(`RPA Sandbox saved ${result.events} events.`);
                    }
                } else if (result.event === "error") {
                    showError(new Error(result.message));
                }
                const { url, ...editorResult } = result;
                send(editorResult);
            });
            session.stderr.on("data", chunk => output.append(chunk.toString()));
            session.stdin.on("error", error => output.appendLine(error.message));
            session.on("error", error => {
                finished = true;
                send({ event: "error", message: error.message });
                showError(error);
            });
            session.once("close", () => {
                child = undefined;
                browserUrl = undefined;
                if (!finished) {
                    const message = "Session stopped unexpectedly. See the RPA Sandbox Recording output.";
                    send({ event: "error", message });
                    showError(new Error(message));
                }
                send({ event: "ready" });
            });
            session.stdin.write(JSON.stringify(request) + "\n");
        } catch (error) {
            send({ event: "error", message: error.message.split("\n")[0] });
            send({ event: "ready" });
            showError(error);
        } finally {
            starting = false;
        }
    }

    const createRecording = async () => {
        if (panel) {
            panel.reveal();
            return;
        }
        if (opening || starting || child) {
            void vscode.window.showInformationMessage("Close the current RPA web session before starting another recording.");
            return;
        }
        opening = true;
        try {
            const directory = await chooseDirectory();
            if (!directory) {
                return;
            }
            const config = vscode.workspace.getConfiguration("rpaSandbox", directory);
            const target = `${config.get("vncHost")}:${config.get("vncPort")}`;
            const media = vscode.Uri.joinPath(context.extensionUri, "media");
            let collections = [];
            try {
                collections = await collectionCommand(directory, "list");
            } catch (error) {
                output.appendLine(error.stderr || error.message);
            }
            const editor = vscode.window.createWebviewPanel("rpaSandbox.recording", "Create Recording",
                vscode.ViewColumn.Beside, { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [media] });
            panel = editor;
            editor.iconPath = vscode.Uri.joinPath(media, "icon.png");
            const isCurrent = () => panel === editor;
            const send = message => {
                if (isCurrent()) {
                    void editor.webview.postMessage(message);
                }
            };
            editor.webview.onDidReceiveMessage(async message => {
                try {
                    if (message?.action === "start") {
                        const metadata = Object.fromEntries(fields.map(field => [
                            field, typeof message.metadata?.[field] === "string" ? message.metadata[field].trim().slice(0, 4000) : "",
                        ]));
                        const collectionId = typeof message.metadata?.collection_id === "string" ? message.metadata.collection_id : "";
                        await startSession(directory, "record", metadata, send, isCurrent, collectionId);
                    } else if (message?.action === "stop") {
                        stopRecording();
                    } else if (message?.action === "browser") {
                        await openBrowser();
                    } else if (message?.action === "open" && saved) {
                        await vscode.window.showTextDocument(vscode.Uri.file(saved));
                    }
                } catch (error) {
                    showError(error);
                }
            });
            editor.onDidDispose(() => {
                stopRecording();
                panel = undefined;
            });
            editor.webview.html = recordingPage(editor.webview, media, directory.fsPath, target, collections);
        } finally {
            opening = false;
        }
    };

    async function openRecorderGui() {
        if (openingRecorderGui || recorderGui) {
            void vscode.window.showInformationMessage("Recorder GUI is already opening or running.");
            return;
        }
        openingRecorderGui = true;
        try {
            const directory = await chooseDirectory();
            if (!directory) {
                return;
            }
            const python = await ensureOcr(pythonCommand(directory), directory);
            const config = vscode.workspace.getConfiguration("rpaSandbox", directory);
            const password = await vncPassword(context, python, config);
            try {
                await ensureViewer(python, output);
            } catch (error) {
                output.appendLine(error.stderr || error.message);
            }
            const gui = spawn(python, [
                context.asAbsolutePath("server/gui_recorder-v7.py"), "--gui",
                "--base-dir", directory.fsPath,
                "--host", config.get("vncHost"),
                "--port", String(config.get("vncPort")),
                "--speed", String(config.get("replaySpeed")),
                "--scale", String(config.get("displayScale")),
                "--ocr-retries", String(config.get("ocrRetries")),
            ], {
                stdio: ["ignore", "pipe", "pipe"],
                env: password === undefined ? process.env : { ...process.env, VNC_PASSWORD: password },
            });
            recorderGui = gui;
            let loadError = "";
            let spawnFailed = false;
            gui.stdout.on("data", chunk => output.append(chunk.toString()));
            gui.stderr.on("data", chunk => {
                const message = chunk.toString();
                loadError = (loadError + message).slice(-1500);
                output.append(message);
            });
            gui.once("error", error => {
                spawnFailed = true;
                showError(error);
            });
            gui.once("close", code => {
                recorderGui = undefined;
                if (code !== 0 && !spawnFailed) {
                    const message = loadError.trim().split("\n").find(line => line.startsWith("Recorder GUI requires"));
                    showError(new Error(message || "Recorder GUI closed unexpectedly. See the Recording & Replay log."));
                }
            });
        } catch (error) {
            showError(error);
        } finally {
            openingRecorderGui = false;
        }
    }

    const agentActions = {
        openAgentGuide: ["Open AI Agent Guide", "book"],
        browsePipelines: ["Browse Robot Pipelines", "list-tree"],
        browseFailures: ["Browse Replay Failures", "issue-opened"],
    };
    const agentChanges = new vscode.EventEmitter();
    const runIcons = {
        passed: ["testing-passed-icon", "testing.iconPassed"],
        failed: ["testing-failed-icon", "testing.iconFailed"],
        skipped: ["testing-skipped-icon", "testing.iconSkipped"],
    };
    async function readAgentFiles(directory, kind) {
        const { stdout } = await execute(pythonCommand(directory), [
            context.asAbsolutePath("server/pipelines.py"), "--browse", directory.fsPath, kind,
        ], { timeout: 15000, windowsHide: true });
        return JSON.parse(stdout);
    }

    const agentView = {
        onDidChangeTreeData: agentChanges.event,
        async getChildren(node) {
            if (!node) {
                return [{ kind: "runs" }, ...Object.keys(agentActions).map(action => ({ kind: "action", action }))];
            }
            if (node.kind === "run") {
                return node.run.stages.map(stage => ({ kind: "stage", stage, path: node.run.path }));
            }
            if (node.kind !== "runs") {
                return [];
            }
            const directories = await recordingDirectories();
            const batches = await Promise.all(directories.map(async directory => {
                try {
                    return await readAgentFiles(directory, "runs");
                } catch (error) {
                    output.appendLine(error.stderr || error.message);
                    return [];
                }
            }));
            return batches.flat().sort((a, b) => b.timestamp.localeCompare(a.timestamp)).slice(0, 20)
                .map(run => ({ kind: "run", run }));
        },
        getTreeItem(node) {
            if (node.kind === "runs") {
                const item = new vscode.TreeItem("Recent Runs", vscode.TreeItemCollapsibleState.Expanded);
                item.id = "rpa-sandbox-recent-runs";
                item.iconPath = new vscode.ThemeIcon("history");
                return item;
            }
            if (node.kind === "run" || node.kind === "stage") {
                const entry = node.run || node.stage;
                const title = node.run ? entry.title : `Stage ${entry.number} · ${entry.name}`;
                const item = new vscode.TreeItem(title, node.run
                    ? vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
                const [icon, color] = runIcons[entry.status] || runIcons.skipped;
                item.iconPath = new vscode.ThemeIcon(icon, new vscode.ThemeColor(color));
                item.description = entry.status === "skipped" ? "Not run"
                    : (entry.status === "passed" ? "Passed" : `Failed · exit ${entry.exit_code}`);
                item.id = node.run ? entry.id : `${node.path}:${entry.number}`;
                item.command = { command: "vscode.open", title: "Open run details", arguments: [vscode.Uri.file(entry.path || node.path)] };
                return item;
            }
            const [label, icon] = agentActions[node.action];
            const item = new vscode.TreeItem(label);
            item.iconPath = new vscode.ThemeIcon(icon);
            item.command = { command: `rpaSandbox.${node.action}`, title: label };
            return item;
        },
    };

    let watcherGeneration = 0;
    let runWatchers = [];
    async function watchRuns() {
        const generation = ++watcherGeneration;
        for (const watcher of runWatchers) {
            watcher.dispose();
        }
        runWatchers = [];
        const directories = await recordingDirectories();
        if (generation !== watcherGeneration) {
            return;
        }
        runWatchers = directories.map(directory => {
            const watcher = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(directory, "rpa-runs/*.json"));
            watcher.onDidCreate(() => agentChanges.fire());
            watcher.onDidChange(() => agentChanges.fire());
            watcher.onDidDelete(() => agentChanges.fire());
            return watcher;
        });
        agentChanges.fire();
    }

    function refreshRunWatchers() {
        void watchRuns().catch(error => output.appendLine(error.message));
    }

    async function browseAgentFiles(kind) {
        try {
            const directory = await chooseDirectory();
            if (!directory) {
                return;
            }
            const items = await readAgentFiles(directory, kind);
            if (!items.length) {
                vscode.window.showInformationMessage(`No RPA ${kind} in this recordings folder.`);
                return;
            }
            const selected = await vscode.window.showQuickPick(items, { placeHolder: `Choose RPA ${kind}` });
            if (selected) {
                await vscode.window.showTextDocument(vscode.Uri.file(selected.path));
            }
        } catch (error) {
            showError(error);
        }
    }

    const collectionChanges = new vscode.EventEmitter();
    async function collectionCommand(directory, action, ...args) {
        const { stdout } = await execute(pythonCommand(directory), [
            context.asAbsolutePath("server/collection_store.py"), directory.fsPath, action, ...args,
        ], { timeout: 15000, windowsHide: true });
        return JSON.parse(stdout);
    }

    const collectionView = {
        onDidChangeTreeData: collectionChanges.event,
        async getChildren(node) {
            if (node) {
                return (node.collection?.recordings || []).map(recording => ({ recording, directory: node.directory }));
            }
            const directories = await recordingDirectories();
            const batches = await Promise.all(directories.map(async directory => {
                try {
                    const collections = await collectionCommand(directory, "list");
                    return collections.map(collection => ({ collection, directory, multiple: directories.length > 1 }));
                } catch (error) {
                    output.appendLine(error.stderr || error.message);
                    return [];
                }
            }));
            return [{ action: "create" }, { action: "refresh" }, ...batches.flat()];
        },
        getTreeItem(node) {
            if (node.action) {
                const create = node.action === "create";
                const item = new vscode.TreeItem(create ? "Create Collection" : "Refresh Collections");
                item.iconPath = new vscode.ThemeIcon(create ? "add" : "refresh");
                item.command = { command: "rpaSandbox.collectionsAction", title: item.label, arguments: [node] };
                return item;
            }
            if (node.recording) {
                const { title, workflow, description, robot_path: robotPath } = node.recording;
                const item = new vscode.TreeItem(title);
                item.description = workflow;
                item.tooltip = description || title;
                item.resourceUri = vscode.Uri.joinPath(node.directory, robotPath || `${workflow}/${workflow}.py`);
                item.command = { command: "vscode.open", title: "Open Workflow", arguments: [item.resourceUri] };
                return item;
            }
            const { collection, directory, multiple } = node;
            const item = new vscode.TreeItem(collection.title, vscode.TreeItemCollapsibleState.Collapsed);
            item.id = `${directory.toString()}#${collection.id}`;
            item.iconPath = new vscode.ThemeIcon("folder");
            item.description = [collection.target_app, multiple && directory.fsPath].filter(Boolean).join(" · ");
            item.tooltip = collection.description || collection.title;
            item.contextValue = "rpaCollection";
            return item;
        },
    };

    async function manageCollection(node) {
        try {
            if (node.action === "refresh") {
                collectionChanges.fire();
                return;
            }
            if (node.action === "create") {
                const directory = await chooseDirectory();
                if (!directory) return;
                const title = await vscode.window.showInputBox({
                    prompt: "Collection title", validateInput: value =>
                        !value.trim() || value.length > 160 ? "Enter a title between 1 and 160 characters." : undefined,
                });
                if (!title) return;
                const app = await vscode.window.showInputBox({
                    prompt: "Website or application (optional)", validateInput: value =>
                        value.length > 200 ? "Use up to 200 characters." : undefined,
                });
                if (app === undefined) return;
                await collectionCommand(directory, "create", title, app);
            } else {
                const { directory, collection } = node;
                const action = await vscode.window.showQuickPick([
                    { label: "Add Recording", value: "add" },
                    { label: "Remove Recording from Collection", value: "remove" },
                ], { placeHolder: collection.title });
                if (!action) return;
                const [current] = await collectionCommand(directory, "list").then(items =>
                    items.filter(item => item.id === collection.id));
                if (!current) throw new Error("Collection not found.");
                const candidates = action.value === "add"
                    ? (await collectionCommand(directory, "recordings")).filter(recording => !current.workflows.includes(recording.workflow))
                    : current.recordings;
                if (!candidates.length) {
                    void vscode.window.showInformationMessage("No eligible recordings in this folder.");
                    return;
                }
                const workflow = await vscode.window.showQuickPick(candidates.map(recording => ({
                    label: recording.title, description: recording.workflow, detail: recording.description,
                    id: recording.workflow,
                })), { placeHolder: action.label });
                if (!workflow) return;
                await collectionCommand(directory, action.value, collection.id, workflow.id);
            }
            collectionChanges.fire();
        } catch (error) {
            showError(error);
        }
    }

    context.subscriptions.push(
        output, agentChanges, collectionChanges,
        vscode.window.registerTreeDataProvider("rpaSandbox.collections", collectionView),
        vscode.commands.registerCommand("rpaSandbox.collectionsAction", manageCollection),
        { dispose() {
            watcherGeneration++;
            runWatchers.forEach(watcher => watcher.dispose());
        } },
        vscode.workspace.onDidChangeWorkspaceFolders(() => {
            refreshRunWatchers();
            collectionChanges.fire();
        }),
        vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration("rpaSandbox.recordingsDirectory")) {
                refreshRunWatchers();
                collectionChanges.fire();
            }
        }),
        vscode.window.registerTreeDataProvider("rpaSandbox.agent", agentView),
        vscode.commands.registerCommand("rpaSandbox.openAgentGuide", () =>
            vscode.commands.executeCommand("markdown.showPreview", vscode.Uri.joinPath(
                context.extensionUri, "skills", "rpa-sandbox", "SKILL.md"))),
        vscode.commands.registerCommand("rpaSandbox.browsePipelines", () => browseAgentFiles("pipelines")),
        vscode.commands.registerCommand("rpaSandbox.browseFailures", () => browseAgentFiles("failures")),
        vscode.commands.registerCommand("rpaSandbox.installPythonPackages", async () => {
            try {
                const folder = await chooseWorkspace();
                if (folder) {
                    const python = pythonCommand(folder.uri);
                    await ensureViewer(python, output);
                    await ensureRobotFramework(python, output);
                    void vscode.window.showInformationMessage("Required Python packages are ready.");
                }
            } catch (error) {
                showError(error);
            }
        }),
        vscode.commands.registerCommand("rpaSandbox.createRecording", createRecording),
        vscode.commands.registerCommand("rpaSandbox.openRecorderGui", openRecorderGui),
        vscode.commands.registerCommand("rpaSandbox.openConsole", async () => {
            try {
                if (browserUrl) {
                    await openBrowser();
                } else if (!opening && !starting && !child) {
                    opening = true;
                    try {
                        const directory = await chooseDirectory();
                        if (directory) {
                            await startSession(directory, "console", {}, () => {});
                        }
                    } finally {
                        opening = false;
                    }
                }
            } catch (error) {
                showError(error);
            }
        }),
        vscode.commands.registerCommand("rpaSandbox.closeConsole", stopRecording),
        vscode.commands.registerCommand("rpaSandbox.recordingLogs", () => output.show(true))
    );

    refreshRunWatchers();

    return async () => {
        const session = child;
        if (session) {
            stopRecording();
            await once(session, "close");
        }
    };
}

module.exports = { registerRecording };
