const vscode = require("vscode");
const path = require("node:path");
const { passwordKey, registerSetup, workflowInputs, workflowInputPrefix, vncPassword, workspaceVncConfig } = require("./setup");
const { registerRecording } = require("./recording");

const { registerSandbox } = require("./sandbox");
const { workspaceCatalog, registerWorkspaces, registerMultiView } = require("./workspaces");
const { readIsolatedMetadata, registerIsolatedSandboxes } = require("./isolated_sandboxes");
let stopRecording;

async function recordingDirectories() {
    const folders = vscode.workspace.workspaceFolders ?? [];
    const candidates = folders.map(folder => {
        const configured = vscode.workspace.getConfiguration("rpaSandbox", folder.uri).get("recordingsDirectory");
        return configured ? vscode.Uri.file(configured) : vscode.Uri.joinPath(folder.uri, "sample-rpa");
    });
    if (!folders.length) {
        const configured = vscode.workspace.getConfiguration("rpaSandbox").get("recordingsDirectory");
        if (configured) candidates.push(vscode.Uri.file(configured));
    }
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
    registerSandbox(context);
    registerWorkspaces(context);
    registerMultiView(context);
    registerIsolatedSandboxes(context);
    const ensureOcr = registerSetup(context, recordingDirectories);
    stopRecording = registerRecording(context, recordingDirectories, ensureOcr);

    const provider = {
        onDidChangeMcpServerDefinitions: changes.event,
        async provideMcpServerDefinitions() {
            const catalog = await workspaceCatalog();
            const first = catalog[0];
            const definitions = first ? [new vscode.McpStdioServerDefinition(
                "rpa-sandbox", first.python, [context.asAbsolutePath("server/server.py")],
                {
                    RPA_RECORDINGS_DIR: first.recordings,
                    RPA_WORKSPACE: first.path,
                    RPA_WORKSPACES: JSON.stringify(catalog),
                    RPA_SHARED_OCR: "1",
                }, context.extension.packageJSON.version
            )] : [];
            if (!vscode.env.remoteName && vscode.workspace.isTrusted) {
                const config = vscode.workspace.getConfiguration("rpaSandbox");
                const root = config.get("isolatedSandboxRoot", "");
                const python = config.inspect("python")?.globalValue || "python3";
                if ((python === "python3" || (path.isAbsolute(python) && path.resolve(python) === python))
                    && (await readIsolatedMetadata(root)).state === "ready") {
                    definitions.push(new vscode.McpStdioServerDefinition(
                        "rpa-sandbox-isolated", python, [context.asAbsolutePath("server/server.py")],
                        { RPA_ISOLATED_ROOT: root, RPA_EDITOR_RECORDER: "1" }, context.extension.packageJSON.version
                    ));
                }
            }
            return definitions;
        },
        async resolveMcpServerDefinition(definition) {
            if (definition.env.RPA_ISOLATED_ROOT) return definition;
            const catalog = JSON.parse(definition.env.RPA_WORKSPACES);
            for (const item of catalog) {
                const folder = vscode.Uri.file(item.path);
                const directory = vscode.Uri.file(item.recordings);
                item.python = await ensureOcr(item.python, folder);
                const config = await workspaceVncConfig(folder);
                item.env = {
                    ...item.env,
                    RPA_VNC_HOST: config.get("vncHost"),
                    RPA_VNC_PORT: String(config.get("vncPort")),
                    ...await workflowInputs(context, directory),
                };
                const password = await vncPassword(context, item.python, config, folder);
                if (password !== undefined) item.env.RPA_VNC_PASSWORD_FALLBACK = password;
            }
            definition.command = catalog[0].python;
            definition.env.RPA_OCR_PYTHON = catalog[0].python;
            definition.env.RPA_WORKSPACES = JSON.stringify(catalog);
            return definition;
        },
    };
    context.subscriptions.push(
        changes,
        context.secrets.onDidChange(event => {
            if (event.key === passwordKey || event.key.startsWith(passwordKey + ".") || event.key.startsWith(workflowInputPrefix)) changes.fire();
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
