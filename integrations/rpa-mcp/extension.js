const { createHash } = require("node:crypto");
const vscode = require("vscode");
const { passwordKey, pythonCommand, registerSetup, workflowInputs, workflowInputPrefix } = require("./setup");
const { registerRecording } = require("./recording");

let stopRecording;

async function recordingDirectories() {
    const configured = vscode.workspace.getConfiguration("rpaSandbox").get("recordingsDirectory");
    const candidates = configured
        ? [vscode.Uri.file(configured)]
        : (vscode.workspace.workspaceFolders ?? []).map(
            folder => vscode.Uri.joinPath(folder.uri, "sample-rpa")
        );
    const directories = await Promise.all(candidates.map(async directory => {
        try {
            const stat = await vscode.workspace.fs.stat(directory);
            return stat.type & vscode.FileType.Directory ? directory : undefined;
        } catch {
            return undefined;
        }
    }));
    return directories.filter(Boolean);
}

function activate(context) {
    const changes = new vscode.EventEmitter();
    const ensureOcr = registerSetup(context, recordingDirectories);
    stopRecording = registerRecording(context, recordingDirectories, ensureOcr);

    const provider = {
        onDidChangeMcpServerDefinitions: changes.event,
        async provideMcpServerDefinitions() {
            const config = vscode.workspace.getConfiguration("rpaSandbox");
            const directories = await recordingDirectories();
            return directories.map(directory => new vscode.McpStdioServerDefinition(
                directories.length === 1
                    ? "rpa-sandbox"
                    : `rpa-sandbox-${createHash("sha256").update(directory.fsPath).digest("hex").slice(0, 12)}`,
                pythonCommand(directory),
                [context.asAbsolutePath("server/server.py")],
                {
                    RPA_RECORDINGS_DIR: directory.fsPath,
                    RPA_VNC_HOST: config.get("vncHost"),
                    RPA_VNC_PORT: String(config.get("vncPort")),
                },
                context.extension.packageJSON.version
            ));
        },
        async resolveMcpServerDefinition(definition) {
            const directory = vscode.Uri.file(definition.env.RPA_RECORDINGS_DIR);
            definition.command = await ensureOcr(definition.command, directory);
            Object.assign(definition.env, await workflowInputs(context, directory));
            const password = await context.secrets.get(passwordKey);
            if (password !== undefined) {
                definition.env.RPA_VNC_PASSWORD_FALLBACK = password;
            }
            return definition;
        },
    };
    context.subscriptions.push(
        changes,
        context.secrets.onDidChange(event => {
            if (event.key === passwordKey || event.key.startsWith(workflowInputPrefix)) changes.fire();
        }),
        vscode.commands.registerCommand("rpaSandbox.howToUse", () =>
            vscode.commands.executeCommand("workbench.action.openWalkthrough",
                `${context.extension.id}#gettingStarted`, false)),
        vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration("rpaSandbox")) {
                changes.fire();
            }
        }),
        vscode.workspace.onDidChangeWorkspaceFolders(() => changes.fire()),
        vscode.lm.registerMcpServerDefinitionProvider("rpa-sandbox", provider)
    );
}

function deactivate() {
    return stopRecording?.();
}

module.exports = { activate, deactivate };
