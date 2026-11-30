const fs = require('node:fs/promises');
const { constants } = require('node:fs');
const path = require('node:path');

const viewId = 'rpaSandbox.isolatedSandboxes';
const setting = 'isolatedSandboxRoot';
const refreshCommand = 'rpaSandbox.refreshIsolatedSandboxes';
const configureCommand = 'rpaSandbox.configureIsolatedSandboxes';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const MAX_METADATA = 4096;

async function privateDirectory(directory, uid) {
    const info = await fs.lstat(directory);
    return info.isDirectory() && info.uid === uid && (info.mode & 0o077) === 0
        && await fs.realpath(directory) === directory;
}

async function readIdentity(directory, id, uid) {
    const filename = path.join(directory, 'identity.json');
    try {
        if (!await privateDirectory(directory, uid)) return;
        // Don't open devices, directories or FIFOs, even on a changing filesystem.
        const before = await fs.lstat(filename);
        if (!before.isFile() || before.uid !== uid || before.nlink !== 1 || (before.mode & 0o077) !== 0 || before.size > MAX_METADATA) return;
        const handle = await fs.open(filename, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
        try {
            const info = await handle.stat();
            if (!info.isFile() || info.dev !== before.dev || info.ino !== before.ino || info.uid !== uid || info.nlink !== 1
                || (info.mode & 0o077) !== 0 || info.size > MAX_METADATA) return;
            const buffer = Buffer.alloc(MAX_METADATA + 1);
            const { bytesRead } = await handle.read(buffer, 0, buffer.length, 0);
            if (bytesRead > MAX_METADATA || !await privateDirectory(directory, uid)) return;
            const data = JSON.parse(buffer.toString('utf8', 0, bytesRead));
            if (!data || typeof data !== 'object' || Object.keys(data).length !== 2 || data.sandbox_id !== id
                || typeof data.agent_name !== 'string' || !data.agent_name.trim()
                || data.agent_name !== data.agent_name.normalize('NFC')
                || [...data.agent_name].length > 80 || /[\p{C}\p{Zl}\p{Zp}]/u.test(data.agent_name)) return;
            return { id, name: data.agent_name };
        } finally {
            await handle.close();
        }
    } catch { /* Ignore missing, invalid or concurrently removed identity metadata. */ }
}

async function readIsolatedMetadata(root, uid = process.getuid?.()) {
    if (typeof uid !== 'number') return { state: 'unsupported', items: [] };
    if (!root) return { state: 'unconfigured', items: [] };
    if (typeof root !== 'string' || !path.isAbsolute(root) || root !== path.resolve(root)) return { state: 'unavailable', items: [] };
    const directory = path.join(root, 'sandboxes');
    try {
        if (!await privateDirectory(root, uid)) return { state: 'unavailable', items: [] };
        const ready = await privateDirectory(directory, uid).catch(error => {
            if (error.code !== 'ENOENT') throw error;
            return undefined;
        });
        if (ready === undefined) return { state: 'ready', items: [] };
        if (!ready) return { state: 'unavailable', items: [] };
        const entries = await fs.readdir(directory, { withFileTypes: true });
        const items = (await Promise.all(entries.filter(entry => entry.isDirectory() && UUID.test(entry.name))
            .map(entry => readIdentity(path.join(directory, entry.name), entry.name, uid))))
            .filter(Boolean)
            .sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }) || a.id.localeCompare(b.id));
        return { state: 'ready', items };
    } catch {
        return { state: 'unavailable', items: [] };
    }
}

function registerIsolatedSandboxes(context) {
    const vscode = require('vscode');
    const change = new vscode.EventEmitter();
    const config = () => vscode.workspace.getConfiguration('rpaSandbox');
    let snapshot = { state: 'loading', items: [] };
    let timer;
    let revision = 0;
    let disposed = false;
    const rows = {
        loading: 'Reading sandbox names…',
        unconfigured: 'Choose a local isolated sandbox directory',
        unsupported: 'Available in local macOS and Linux VS Code windows only',
        unavailable: 'Cannot read the local private sandbox directory',
        ready: 'No named sandboxes in this directory yet',
    };

    const provider = {
        onDidChangeTreeData: change.event,
        getChildren: () => snapshot.items.length ? snapshot.items : [{ status: snapshot.state }],
        getTreeItem(data) {
            if (data.status) {
                const item = new vscode.TreeItem(rows[data.status]);
                item.iconPath = new vscode.ThemeIcon('info');
                if (['unconfigured', 'unavailable'].includes(data.status)) {
                    item.command = { command: configureCommand, title: 'Choose a local directory' };
                }
                return item;
            }
            const item = new vscode.TreeItem(data.name);
            item.id = data.id;
            item.description = data.id.slice(0, 8);
            item.tooltip = `Sandbox ID: ${data.id}\nDisplay name only. Access still requires the sandbox token.`;
            item.iconPath = new vscode.ThemeIcon('vm');
            return item;
        },
    };

    const refresh = async (reset = false) => {
        if (disposed) return;
        const current = ++revision;
        if (reset) {
            snapshot = { state: 'loading', items: [] };
            change.fire();
        }
        const next = vscode.env.remoteName
            ? { state: 'unsupported', items: [] }
            : await readIsolatedMetadata(config().get(setting, ''));
        if (disposed || current !== revision || JSON.stringify(next) === JSON.stringify(snapshot)) return;
        snapshot = next;
        change.fire();
    };

    const view = vscode.window.createTreeView(viewId, { treeDataProvider: provider });
    view.message = 'Local labels only. Names do not grant access.';
    function refreshWhileVisible() {
        clearInterval(timer);
        if (!view.visible) return;
        void refresh();
        timer = setInterval(() => void refresh(), 3000);
    }
    context.subscriptions.push(
        change, view,
        view.onDidChangeVisibility(refreshWhileVisible),
        vscode.commands.registerCommand(refreshCommand, () => refresh()),
        vscode.commands.registerCommand(configureCommand, async () => {
            if (vscode.env.remoteName || typeof process.getuid !== 'function') {
                return vscode.window.showInformationMessage('Open a local macOS or Linux VS Code window to view isolated sandbox names.');
            }
            const selected = await vscode.window.showOpenDialog({
                title: 'Choose the local RPA_ISOLATED_ROOT directory',
                canSelectFiles: false, canSelectFolders: true, canSelectMany: false, openLabel: 'Use Directory',
            });
            if (!selected?.length) return;
            try {
                const chosen = await fs.realpath(selected[0].fsPath);
                if (!await privateDirectory(chosen, process.getuid())) throw new Error();
                await config().update(setting, chosen, vscode.ConfigurationTarget.Global);
            } catch {
                await vscode.window.showErrorMessage('Select a private directory owned by the current VS Code user.');
            }
        }),
        vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration(`rpaSandbox.${setting}`)) void refresh(true);
        }),
        { dispose() { disposed = true; clearInterval(timer); } },
    );
    refreshWhileVisible();
}

module.exports = { readIsolatedMetadata, registerIsolatedSandboxes };
