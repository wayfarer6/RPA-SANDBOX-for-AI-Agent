const { execFile, spawn } = require("node:child_process");
const { createHash } = require("node:crypto");
const net = require("node:net");
const fs = require("node:fs/promises");
const path = require("node:path");
const { promisify } = require("node:util");
const vscode = require("vscode");
const { cpu, detectOcrBackend, installOcrBackend } = require("./ocr");

const execute = promisify(execFile);
const passwordKey = "vncPassword";
let preferredWorkspacePath;
const commands = {
    workspaceConnections: ["Workspace Connections", "folder-library"],
    openMultiView: ["Open 2x2 Multi-View", "layout"],
    addWorkspace: ["Add Workspace Folder", "new-folder"],
    sandboxStart: ["Start Workspace Container", "vm"],
    sandboxStop: ["Stop Workspace Container", "debug-stop"],
    sandboxStatus: ["Workspace Container Status", "pulse"],
    howToUse: ["How to Use", "book"],
    recordingLogs: ["Show Recording & Replay Log", "terminal"],
    replaySettings: ["Replay Speed, Scale & OCR Retries", "settings-gear"],
    openRecordings: ["Open Recordings Folder", "folder"],
    setupLogs: ["Show Setup Log", "output"],
    createEnvironment: ["Create Python Environment", "symbol-enum"],
    selectPython: [process.platform === "win32" ? "Set Up Workspace Python 3.13 (64-bit)" : "Select Python Interpreter", "file-code"],
    installPythonPackages: ["Install Required Python Packages", "package"],
    installOcr: ["Install OCR Packages", "package"],
    selectRecordings: ["Choose Recordings Folder", "folder-opened"],
    configureVnc: ["Configure VNC Target", "vm"],
    setWorkflowInput: ["Set Workflow Input", "key"],
    setPassword: ["Set or Clear VNC Password", "lock"],
    checkSetup: ["Check Environment and VNC", "pulse"],
};
const recorderCommands = {
    openRecorderStudio: ["Open Recorder Studio", "record"],
    createRecording: ["Create Recording", "circle-filled"],
    openRecorderGui: ["Open Recorder GUI", "window"],
    openConsole: ["Open Web Console / Replay", "browser"],
    closeConsole: ["Close Web Session", "debug-stop"],
};

function settings(resource) {
    const selected = (vscode.workspace.workspaceFolders ?? []).find(folder => folder.uri.fsPath === preferredWorkspacePath);
    return vscode.workspace.getConfiguration("rpaSandbox", resource || selected?.uri);
}

function selectWorkspace(resource) {
    const folder = (vscode.workspace.workspaceFolders ?? []).find(item => path.resolve(item.uri.fsPath) === path.resolve(resource.fsPath));
    if (!folder) throw new Error("Select a folder that is open in this VS Code workspace.");
    preferredWorkspacePath = folder.uri.fsPath;
    return folder;
}

function activeWorkspace(resource) {
    const selected = (vscode.workspace.workspaceFolders ?? []).find(folder => folder.uri.fsPath === preferredWorkspacePath);
    resource ||= selected?.uri || vscode.window.activeTextEditor?.document.uri;
    return (resource && vscode.workspace.getWorkspaceFolder(resource))
        || (vscode.workspace.workspaceFolders ?? []).find(folder => resource?.fsPath &&
            settings(folder.uri).get("recordingsDirectory") === resource.fsPath)
        || (vscode.workspace.workspaceFolders?.length === 1 ? vscode.workspace.workspaceFolders[0] : undefined);
}

async function workspaceVncConfig(resource) {
    const config = settings(resource);
    const folder = activeWorkspace(resource);
    if (!folder) return config;
    try {
        const data = await vscode.workspace.fs.readFile(vscode.Uri.joinPath(folder.uri, "config", "sandbox.json"));
        const target = JSON.parse(Buffer.from(data).toString("utf8"));
        if (target.status === "running") return {
            get: key => key === "vncHost" ? target.host : key === "vncPort" ? target.port : config.get(key)
        };
    } catch { /* Workspaces without a managed container use the configured external target. */ }
    return config;
}

async function chooseWorkspace(resource) {
    const folder = activeWorkspace(resource) || await vscode.window.showWorkspaceFolderPick({
        placeHolder: "Select the workspace folder for .venv",
    });
    if (!folder && !vscode.workspace.workspaceFolders?.length) {
        throw new Error("Open a workspace folder to create or select its .venv.");
    }
    return folder;
}

function useWorkspacePython(folder, interpreter) {
    return settings(folder.uri).update("python", interpreter, vscode.ConfigurationTarget.WorkspaceFolder);
}

function update(key, value) {
    return settings().update(key, value, vscode.ConfigurationTarget.Global);
}

function pythonCommand(resource) {
    if (process.platform === "win32") {
        const folder = activeWorkspace(resource);
        return folder ? venvPython(path.join(folder.uri.fsPath, ".venv")) : "";
    }
    return settings(activeWorkspace(resource)?.uri).get("python") || (process.platform === "win32" ? "python" : "python3");
}

function profileArgs(context, action, config) {
    return [context.asAbsolutePath("server/vnc_profile.py"), action,
        config.get("vncHost"), String(config.get("vncPort"))];
}

function workspacePasswordKey(config, resource) {
    const folder = activeWorkspace(resource);
    const target = `${folder?.uri.fsPath || ""}|${config.get("vncHost")}:${config.get("vncPort")}`;
    return passwordKey + "." + createHash("sha256").update(target).digest("hex");
}

async function vncPassword(context, python, config, resource) {
    if (process.platform !== "win32") {
        const { stdout } = await execute(python, profileArgs(context, "read", config), {
            env: { ...process.env, RPA_WORKSPACE: activeWorkspace(resource)?.uri.fsPath || "" },
            timeout: 5000, windowsHide: true,
        });
        const shared = JSON.parse(stdout);
        if (shared !== null) return shared;
    }
    if (process.platform === "win32" && activeWorkspace(resource)) {
        try {
            const { stdout } = await execute(python, [context.asAbsolutePath("server/sandbox_runtime.py"),
                activeWorkspace(resource).uri.fsPath, "connection"], { timeout: 45000, windowsHide: true });
            const target = JSON.parse(stdout);
            if (target.host === config.get("vncHost") && target.port === config.get("vncPort")) return target.password;
        } catch { /* An external VNC target uses the saved host credential. */ }
    }
    const saved = await context.secrets.get(workspacePasswordKey(config, resource));
    if (saved !== undefined) return saved;
    // Legacy unscoped secrets are only safe when a single workspace is open.
    return (vscode.workspace.workspaceFolders?.length || 0) <= 1
        ? context.secrets.get(passwordKey) : undefined;
}

async function saveVncPassword(context, config, password, resource) {
    if (process.platform !== "win32") {
        await new Promise((resolve, reject) => {
            const child = spawn(pythonCommand(resource), profileArgs(context, "save", config), {
                env: { ...process.env, RPA_WORKSPACE: activeWorkspace(resource)?.uri.fsPath || "" },
                stdio: ["pipe", "ignore", "ignore"], windowsHide: true,
            });
            child.once("error", reject);
            child.once("close", code => code === 0 ? resolve() : reject(new Error("Could not save the shared VNC profile.")));
            child.stdin.on("error", reject);
            child.stdin.end(JSON.stringify(password));
        });
    }
    await context.secrets.store(workspacePasswordKey(config, resource), password);
}

const workflowInputPrefix = "workflowInputs.";
function workflowInputKey(directory) {
    return workflowInputPrefix + createHash("sha256").update(directory.fsPath).digest("hex");
}

async function workflowInputs(context, directory) {
    const saved = await context.secrets.get(workflowInputKey(directory));
    return saved ? JSON.parse(saved) : {};
}

function venvPython(directory) {
    return process.platform === "win32"
        ? path.join(directory, "Scripts", "python.exe")
        : path.join(directory, "bin", "python");
}

async function verifyPython(command, prefix = []) {
    const { stdout } = await execute(command, [
        ...prefix, "-c", process.platform === "win32"
            ? "import sys, struct, sysconfig; (sys.implementation.name == 'cpython' and sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8 and not sysconfig.get_config_var('Py_GIL_DISABLED')) or sys.exit('Windows: select a 64-bit Python 3.13 interpreter in RPA Sandbox Setup. Install from https://www.python.org/downloads/release/python-31316/'); print(sys.executable)"
            : "import sys; sys.version_info >= (3, 10) or sys.exit('Python 3.10+ is required'); print(sys.executable)",
    ], { timeout: 15000, windowsHide: true });
    return stdout.trim();
}

async function findWindowsPython313() {
    const candidates = [["py", ["-3.13"]]];
    if (process.env.LOCALAPPDATA) candidates.push([path.join(process.env.LOCALAPPDATA, "Programs", "Python", "Python313", "python.exe"), []]);
    if (process.env.ProgramFiles) candidates.push([path.join(process.env.ProgramFiles, "Python313", "python.exe"), []]);
    for (const [command, prefix] of candidates) {
        try { return await verifyPython(command, prefix); } catch { /* Try the next installation. */ }
    }
    throw new Error("Install Python 3.13 (64-bit) with pip: https://www.python.org/downloads/release/python-31316/ — then run Create Python Environment again.");
}

function checkVnc(host, port) {
    return new Promise((resolve, reject) => {
        const connection = net.createConnection({ host, port });
        let banner = "";
        connection.setTimeout(5000);
        connection.on("data", chunk => {
            banner += chunk.toString("ascii");
            if (banner.length >= 12) {
                connection.destroy();
                if (/^RFB \d{3}\.\d{3}\n/.test(banner)) {
                    resolve(banner.slice(0, 11));
                } else {
                    reject(new Error("The target did not send a VNC protocol banner."));
                }
            }
        });
        connection.once("error", reject);
        connection.once("close", () => reject(new Error("The target closed the connection.")));
        connection.once("timeout", () => connection.destroy(new Error("VNC connection timed out.")));
    });
}

function registerSetup(context, recordingDirectories) {
    const output = vscode.window.createOutputChannel("RPA Sandbox");
    const changes = new vscode.EventEmitter();
    let environmentBusy = false;

    async function environmentTask(title, task) {
        if (environmentBusy) {
            vscode.window.showInformationMessage("An RPA Sandbox environment operation is already running.");
            return;
        }
        environmentBusy = true;
        try {
            await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification, title }, task);
        } finally {
            environmentBusy = false;
        }
    }

    const pendingOcr = new Map();
    const ocrInstallations = new Map();
    const checkOcr = async python => {
        const { stdout } = await execute(python, [
            context.asAbsolutePath("server/ocr_runtime.py"),
        ], { timeout: 90000, windowsHide: true,
            env: { ...process.env, RPA_SHARED_OCR: "1", RPA_OCR_PYTHON: python } });
        return stdout.trim();
    };

    async function environmentInterpreter(python, resource) {
        if (process.platform === "win32") {
            const folder = await chooseWorkspace(resource);
            return folder ? createWorkspaceEnvironment(folder) : undefined;
        }
        try {
            await execute(python, ["-c", "import sys; sys.exit(sys.prefix == sys.base_prefix)"],
                { timeout: 15000, windowsHide: true });
            return python;
        } catch {
            const folder = await chooseWorkspace(resource);
            return folder ? createWorkspaceEnvironment(folder) : undefined;
        }
    }

    async function prepareOcr(python, progress, selectBackend = false) {
        const interpreter = await verifyPython(python);
        if (process.platform === "win32") {
            try {
                await execute(interpreter, [context.asAbsolutePath("server/python_environment.py"), "--check-runtime"],
                    { timeout: 15000, windowsHide: true });
            } catch (error) {
                const url = "https://aka.ms/vs/17/release/vc_redist.x64.exe";
                const choice = await vscode.window.showErrorMessage(
                    "Install Microsoft Visual C++ x64 Redistributable, then retry setup.", "Download Installer");
                if (choice) await vscode.env.openExternal(vscode.Uri.parse(url));
                throw new Error(`${error.stderr || error.message} ${url}`);
            }
        }
        if (ocrInstallations.has(interpreter)) {
            return ocrInstallations.get(interpreter);
        }
        const installation = installOcr(interpreter, progress, selectBackend);
        ocrInstallations.set(interpreter, installation);
        try {
            return await installation;
        } finally {
            ocrInstallations.delete(interpreter);
        }
    }

    async function installOcr(interpreter, progress, selectBackend) {
        let backend = await detectOcrBackend(interpreter);
        if (selectBackend && backend.index) {
            const choice = await vscode.window.showInformationMessage(
                `Install PaddleOCR on ${backend.label} or select CPU.`,
                { modal: true }, "Install CUDA", "Use CPU"
            );
            if (choice === undefined) {
                return false;
            }
            if (choice === "Use CPU") {
                backend = cpu;
            }
        }
        const log = text => output.appendLine(text);
        progress.report({ message: backend.label });
        try {
            await installOcrBackend(interpreter, backend, log);
        } catch (error) {
            if (!backend.index) {
                throw error;
            }
            log(`CUDA OCR setup failed. Switching to CPU.\n${error.stderr || error.message}`);
            progress.report({ message: "CUDA unavailable. Installing CPU backend." });
            await installOcrBackend(interpreter, cpu, log);
        }
        return checkOcr(interpreter);
    }

    async function ensureOcr(python, resource) {
        const key = `${python}|${activeWorkspace(resource)?.uri.fsPath || ""}`;
        if (pendingOcr.has(key)) {
            return pendingOcr.get(key);
        }
        const check = async () => {
            try {
                await verifyPython(python);
                await checkOcr(python);
                return python;
            } catch (error) {
                output.appendLine(error.stderr || error.message);
            }
            const choice = await vscode.window.showInformationMessage(
                "RPA Sandbox requires a working OCR environment. Set up OCR now?",
                { modal: true }, "Set Up OCR"
            );
            if (choice !== "Set Up OCR") {
                throw new Error("OCR is required. Run Install OCR Packages to complete setup.");
            }
            return vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification, title: "RPA Sandbox: Preparing required OCR",
            }, async progress => {
                const interpreter = await environmentInterpreter(python, resource);
                const device = interpreter && await prepareOcr(interpreter, progress);
                if (!device) {
                    throw new Error("OCR setup was canceled.");
                }
                void vscode.window.showInformationMessage(`OCR is ready on ${device}.`);
                return interpreter;
            });
        };
        const task = check();
        pendingOcr.set(key, task);
        try {
            return await task;
        } finally {
            pendingOcr.delete(key);
        }
    }

    async function createWorkspaceEnvironment(folder) {
        const directory = path.join(folder.uri.fsPath, ".venv");
        const interpreter = venvPython(directory);
        try {
            await verifyPython(interpreter);
            await execute(interpreter, ["-m", "pip", "--version"], { timeout: 15000, windowsHide: true });
        } catch {
            const selected = pythonCommand(folder.uri);
            const base = process.platform === "win32" ? await findWindowsPython313()
                : await verifyPython(selected === interpreter ? "python3" : selected);
            if (process.platform === "win32") {
                const backup = `${directory}-backup-${require("node:crypto").randomUUID()}`;
                try {
                    await fs.rename(directory, backup);
                    output.appendLine(`Previous environment preserved in ${backup}`);
                } catch (error) { if (error.code !== "ENOENT") throw error; }
            }
            await execute(base, ["-m", "venv", directory], { timeout: 180000, windowsHide: true });
            await verifyPython(interpreter);
        }
        await useWorkspacePython(folder, interpreter);
        return interpreter;
    }

    const actions = {
        async createEnvironment() {
            await environmentTask("RPA Sandbox: Setting up Python and OCR", async progress => {
                const folder = await chooseWorkspace();
                if (!folder) {
                    return;
                }
                const interpreter = await createWorkspaceEnvironment(folder);
                progress.report({ message: "Checking OCR" });
                const device = await checkOcr(interpreter).catch(() => prepareOcr(interpreter, progress));
                void vscode.window.showInformationMessage(`Workspace .venv is ready with OCR on ${device}.`);
            });
        },

        async selectPython() {
            if (process.platform === "win32") return actions.createEnvironment();
            const folder = await chooseWorkspace();
            if (!folder) return;
            const options = await vscode.window.showOpenDialog({
                title: process.platform === "win32" ? "Select Python 3.13 (64-bit): Python313/python.exe" : "Select a Python 3.10+ executable",
                defaultUri: path.isAbsolute(pythonCommand()) ? vscode.Uri.file(pythonCommand()) : undefined,
                canSelectFiles: true,
                canSelectFolders: false,
                openLabel: "Use Python Interpreter",
            });
            if (options?.length) {
                const interpreter = options[0].fsPath;
                await verifyPython(interpreter);
                await useWorkspacePython(folder, interpreter);
            }
        },

        async installOcr() {
            await environmentTask("RPA Sandbox: Preparing required OCR", async progress => {
                const interpreter = await environmentInterpreter(pythonCommand());
                if (interpreter) {
                    const device = await prepareOcr(interpreter, progress, true);
                    if (device) {
                        void vscode.window.showInformationMessage(`OCR is ready on ${device}.`);
                    }
                }
            });
        },

        async selectRecordings() {
            const workspace = await chooseWorkspace();
            if (!workspace) return;
            const folders = await vscode.window.showOpenDialog({
                title: "Choose the directory containing RPA recordings",
                defaultUri: (await recordingDirectories())[0],
                canSelectFiles: false,
                canSelectFolders: true,
                openLabel: "Use Recordings Folder",
            });
            if (folders?.length) {
                await settings(workspace.uri).update("recordingsDirectory", folders[0].fsPath, vscode.ConfigurationTarget.WorkspaceFolder);
            }
        },

        async configureVnc() {
            const folder = await chooseWorkspace();
            if (!folder) return;
            const current = settings(folder.uri);
            const host = await vscode.window.showInputBox({
                title: "VNC Target Host",
                value: current.get("vncHost"),
                validateInput: value => !value.trim() || /\s/.test(value.trim()) ? "Enter a hostname or IP address." : undefined,
            });
            if (host === undefined) {
                return;
            }
            const port = await vscode.window.showInputBox({
                title: "VNC Target Port",
                value: String(current.get("vncPort")),
                validateInput: value => /^\d+$/.test(value) && Number(value) >= 1 && Number(value) <= 65535
                    ? undefined : "Enter a port from 1 to 65535.",
            });
            if (port === undefined) {
                return;
            }
            const hostname = host.trim();
            const target = { get: key => key === "vncHost" ? hostname : Number(port) };
            const password = ["localhost", "127.0.0.1", "::1"].includes(hostname.toLowerCase())
                ? (await vncPassword(context, pythonCommand(folder.uri), target, folder.uri)) ?? "password"
                : await vscode.window.showInputBox({
                    title: "VNC Target Password",
                    prompt: "Enter the remote VNC password, or leave it blank if none is required.",
                    password: true,
                    ignoreFocusOut: true,
                });
            if (password === undefined) return;
            await saveVncPassword(context, target, password, folder.uri);
            await current.update("vncHost", host.trim(), vscode.ConfigurationTarget.WorkspaceFolder);
            await current.update("vncPort", Number(port), vscode.ConfigurationTarget.WorkspaceFolder);
            vscode.window.showInformationMessage("VNC target saved. Restart active MCP or recorder sessions to use the new settings.");

        },

        async replaySettings() {
            const config = settings();
            const choices = [
                { key: "replaySpeed", label: "Replay Speed", prompt: "Enter a positive speed multiplier (e.g. 1 or 2)." },
                { key: "displayScale", label: "Display Scale", prompt: "Enter a positive scale factor (e.g. 1 or 1.25)." },
                { key: "ocrRetries", label: "OCR Retries", prompt: "Enter a whole number of retries. 0 runs only the initial check." },
            ];
            const choice = await vscode.window.showQuickPick(choices.map(item => ({
                ...item, description: String(config.get(item.key)),
            })), { title: "RPA Sandbox Replay Settings", placeHolder: "Choose a setting to edit" });
            if (!choice) {
                return;
            }
            const value = await vscode.window.showInputBox({
                title: choice.label,
                prompt: choice.prompt,
                value: choice.description,
                validateInput(input) {
                    const number = Number(input);
                    if (choice.key === "ocrRetries") {
                        return /^\d+$/.test(input.trim()) && Number.isSafeInteger(number)
                            ? undefined : "Enter a whole number of 0 or greater.";
                    }
                    return Number.isFinite(number) && number > 0 ? undefined : "Enter a number greater than 0.";
                },
            });
            if (value !== undefined) {
                const target = vscode.workspace.workspaceFolders?.length || vscode.workspace.workspaceFile
                    ? vscode.ConfigurationTarget.Workspace : vscode.ConfigurationTarget.Global;
                await config.update(choice.key, Number(value), target);
                vscode.window.showInformationMessage(`${choice.label} saved. New web sessions use this value.`);
            }
        },

        async openRecordings() {
            const folders = await recordingDirectories();
            if (!folders.length) {
                await actions.selectRecordings();
                return;
            }
            const directory = folders.length === 1 ? folders[0]
                : await vscode.window.showQuickPick(folders.map(folder => ({
                    label: folder.fsPath, folder,
                })), { placeHolder: "Choose a recordings folder" }).then(item => item?.folder);
            if (directory) {
                await vscode.commands.executeCommand("revealFileInOS", directory);
            }
        },

        async setupLogs() {
            output.show(true);
        },

        async setWorkflowInput() {
            const directories = await recordingDirectories();
            if (!directories.length) {
                void vscode.window.showInformationMessage("Choose a recordings folder first.");
                return;
            }
            const directory = directories.length === 1 ? directories[0] :
                (await vscode.window.showQuickPick(directories.map(uri => ({ label: uri.fsPath, uri })),
                    { placeHolder: "Choose the recordings folder for this input" }))?.uri;
            if (!directory) return;
            const name = await vscode.window.showInputBox({
                title: "Workflow Input Variable",
                prompt: "Enter the variable shown in the workflow's runtime inputs.",
                validateInput: value => /^RPA_VAR_[A-Za-z_][A-Za-z0-9_]*$/.test(value.trim())
                    ? undefined : "Enter a variable beginning with RPA_VAR_.",
            });
            if (!name) return;
            const value = await vscode.window.showInputBox({
                title: name.trim(), prompt: "Enter the value securely. Leave blank to remove it.",
                password: true, ignoreFocusOut: true,
            });
            if (value === undefined) return;
            const inputs = await workflowInputs(context, directory);
            if (value === "") delete inputs[name.trim()];
            else inputs[name.trim()] = value;
            await context.secrets.store(workflowInputKey(directory), JSON.stringify(inputs));
            void vscode.window.showInformationMessage("Workflow input saved. Restart the RPA Sandbox MCP connection to apply it.");
        },

        async setPassword() {
            const folder = await chooseWorkspace();
            if (!folder) return;
            const config = await workspaceVncConfig(folder.uri);
            const value = await vscode.window.showInputBox({
                title: "VNC Password",
                prompt: "Leave blank to clear the saved password.",
                password: true,
                ignoreFocusOut: true,
            });
            if (value !== undefined) {
                await saveVncPassword(context, config, value, folder.uri);
            }
        },

        async checkSetup() {
            await vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification,
                title: "RPA Sandbox: Checking environment and VNC",
            }, async () => {
                const host = settings().get("vncHost");
                const port = settings().get("vncPort");
                const [python, connection, folders] = await Promise.allSettled([
                    verifyPython(pythonCommand()), checkVnc(host, port), recordingDirectories(),
                ]);
                const lines = [
                    python.status === "fulfilled" ? `Python: ${python.value}` : `Python: ${python.reason.message}`,
                    connection.status === "fulfilled" ? `VNC: ${host}:${port} (${connection.value})` : `VNC: ${connection.reason.message}`,
                    folders.status === "fulfilled" && folders.value.length
                        ? `Recordings: ${folders.value.map(folder => folder.fsPath).join(", ")}`
                        : "Recordings: Choose a recordings folder.",
                ];
                if (python.status === "fulfilled") {
                    try {
                        lines.push(`OCR: Ready on ${await checkOcr(python.value)} (required).`);
                    } catch (error) {
                        lines.push(`OCR probe: ${error.message}`);
                    }
                }
                output.appendLine(lines.join("\n"));
                output.show(true);
            });
        },
    };

    const provider = items => ({
        onDidChangeTreeData: changes.event,
        getChildren: () => Object.keys(items),
        getTreeItem(action) {
            const [label, icon] = items[action];
            const item = new vscode.TreeItem(label);
            item.id = action;
            item.iconPath = new vscode.ThemeIcon(icon);
            item.command = { command: `rpaSandbox.${action}`, title: label };
            if (action === "configureVnc") {
                item.description = `${settings().get("vncHost")}:${settings().get("vncPort")}`;
            } else if (action === "selectPython") {
                item.description = pythonCommand();
            } else if (action === "selectRecordings") {
                item.description = settings().get("recordingsDirectory") || "Workspace sample-rpa";
            }
            return item;
        },
    });
    context.subscriptions.push(
        output, changes,
        vscode.window.registerTreeDataProvider("rpaSandbox.setup", provider(commands)),
        vscode.window.registerTreeDataProvider("rpaSandbox.recorder", provider(recorderCommands)),
        vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration("rpaSandbox")) {
                changes.fire();
            }
        }),
        ...Object.entries(actions).map(([name, action]) =>
            vscode.commands.registerCommand(`rpaSandbox.${name}`, async () => {
                try {
                    await action();
                } catch (error) {
                    output.appendLine(error.stderr || error.message);
                    output.show(true);
                    vscode.window.showErrorMessage("RPA Sandbox setup failed. See the RPA Sandbox output.");
                }
            })
        )
    );
    return ensureOcr;
}

module.exports = { selectWorkspace, workspaceVncConfig, chooseWorkspace, passwordKey, pythonCommand, registerSetup, vncPassword, workflowInputs, workflowInputPrefix };
