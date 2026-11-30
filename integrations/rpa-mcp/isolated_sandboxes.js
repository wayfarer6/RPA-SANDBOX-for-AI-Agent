const fs = require('node:fs/promises');
const { constants } = require('node:fs');
const path = require('node:path');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const executeFile = promisify(execFile);

const viewId = 'rpaSandbox.isolatedSandboxes';
const setting = 'isolatedSandboxRoot';
const refreshCommand = 'rpaSandbox.refreshIsolatedSandboxes';
const configureCommand = 'rpaSandbox.configureIsolatedSandboxes';
const createCommand = 'rpaSandbox.createIsolatedSandbox';
const copyUuidCommand = 'rpaSandbox.copyIsolatedSandboxUuid';
const copyTokenCommand = 'rpaSandbox.copyIsolatedSandboxToken';
const revealTokenCommand = 'rpaSandbox.revealIsolatedSandboxToken';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const TOKEN = /^[A-Za-z0-9_-]{43}$/;
const MAX_METADATA = 4096;
const labelValid = name => typeof name === 'string' && name.trim().length > 0
    && [...name].length <= 80 && !/[\p{C}\p{Zl}\p{Zp}]/u.test(name);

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
                || !labelValid(data.agent_name) || data.agent_name !== data.agent_name.normalize('NFC')) return;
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

async function isolatedOperatorRequest({ python, script, root, operation, argument, engine }) {
    // Only an operator's user-level absolute executable setting (or python3 from PATH)
    // is accepted; never take a Python launcher from repository/workspace settings.
    if (python !== 'python3' && (typeof python !== 'string' || !path.isAbsolute(python) || python !== path.resolve(python))) {
        throw new Error('Invalid operator Python executable');
    }
    if (!path.isAbsolute(root) || root !== path.resolve(root) || !await privateDirectory(root, process.getuid())) {
        throw new Error('Invalid operator root');
    }
    const args = ['-E', script, '--root', root];
    if (operation === 'create' && labelValid(argument) && ['docker', 'podman'].includes(engine)) {
        args.push('--engine', engine, 'create', '--', argument);
    } else if (operation === 'show' && typeof argument === 'string' && UUID.test(argument)) {
        args.push('show', argument, '--include-token');
    } else {
        throw new Error('Invalid operator operation');
    }
    const env = Object.fromEntries(['PATH', 'HOME', 'TMPDIR', 'LANG', 'LC_ALL']
        .filter(key => process.env[key] !== undefined).map(key => [key, process.env[key]]));
    try {
        // The token is retrieved through the OS-owner CLI, never from a raw vault file.
        // Do not forward stdout/stderr or exceptions into VS Code logs or notifications.
        const { stdout } = await executeFile(python, args, {
            cwd: path.dirname(script), env, encoding: 'utf8', maxBuffer: 8192, timeout: 15000,
        });
        const data = JSON.parse(stdout);
        if (!data || typeof data.sandbox_id !== 'string' || !UUID.test(data.sandbox_id)
            || !labelValid(data.agent_name)) throw new Error();
        if (operation === 'create') {
            if (Object.hasOwn(data, 'sandbox_token') || data.agent_name !== argument || data.status !== 'not_created') throw new Error();
            return { id: data.sandbox_id, name: data.agent_name };
        }
        if (data.sandbox_id !== argument || typeof data.sandbox_token !== 'string' || !TOKEN.test(data.sandbox_token)) throw new Error();
        return { token: data.sandbox_token };
    } catch {
        throw new Error('The local sandbox operation failed');
    }
}

function registerIsolatedSandboxes(context, {
    vscode = require('vscode'), request = isolatedOperatorRequest,
} = {}) {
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
            item.contextValue = 'rpaIsolatedSandbox';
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
    view.message = 'Manage local sandboxes you own. Names do not grant access.';
    function refreshWhileVisible() {
        clearInterval(timer);
        if (!view.visible) return;
        void refresh();
        timer = setInterval(() => void refresh(), 3000);
    }
    const supported = () => !vscode.env.remoteName && typeof process.getuid === 'function';

    async function selectedRoot() {
        if (!supported()) {
            await vscode.window.showInformationMessage('Use a local macOS or Linux VS Code window.');
            return;
        }
        const root = config().get(setting, '');
        const data = await readIsolatedMetadata(root);
        if (data.state !== 'ready') {
            await vscode.window.showInformationMessage('Choose the private local RPA_ISOLATED_ROOT directory first.');
            return;
        }
        return { root, items: data.items };
    }

    function localRequest(root, operation, argument, engine) {
        const python = config().inspect('python')?.globalValue || 'python3';
        return request({ python, script: context.asAbsolutePath('server/isolated.py'),
            root, operation, argument, engine });
    }

    async function createSandbox() {
        const selected = await selectedRoot();
        if (!selected) return;
        const name = await vscode.window.showInputBox({
            title: 'Create a Local Agent Sandbox',
            prompt: 'This display name is not a credential. Creates a workspace, not a running desktop.',
            placeHolder: 'Agent display name',
            ignoreFocusOut: true,
            validateInput: value => labelValid(value.normalize('NFC').trim())
                ? undefined : 'Enter a display name of 1–80 visible characters.',
        });
        if (name === undefined) return;
        const engine = await vscode.window.showQuickPick([
            { label: 'Docker', value: 'docker' }, { label: 'Podman', value: 'podman' },
        ], { title: 'Choose the local container engine' });
        if (!engine || config().get(setting, '') !== selected.root) return;
        try {
            const result = await localRequest(selected.root, 'create', name.normalize('NFC').trim(), engine.value);
            await refresh();
            await vscode.window.showInformationMessage(`Created ${result.name} (${result.id}). Use the sandbox menu to copy its UUID or token.`);
        } catch {
            await vscode.window.showErrorMessage('Could not create a local sandbox. Check the private folder, its sandbox limit, and your Python setting.');
        }
    }

    async function selectedSandbox(data) {
        if (typeof data?.id !== 'string' || !UUID.test(data.id)) return;
        const selected = await selectedRoot();
        if (!selected) return;
        const item = selected.items.find(row => row.id === data.id);
        if (!item) {
            await refresh();
            await vscode.window.showInformationMessage('This sandbox no longer exists in the configured local directory.');
            return;
        }
        return { ...item, root: selected.root };
    }

    async function tokenAction(data, reveal) {
        const item = await selectedSandbox(data);
        if (!item) return;
        const label = reveal ? 'Reveal Token' : 'Copy Token';
        const detail = reveal
            ? 'Anyone who can see this screen can read the token. It gives access to this sandbox until revoked.'
            : 'This token grants access to the sandbox. Clipboard history or another app may read it. Paste it only into the intended agent’s protected credential store.';
        const approved = await vscode.window.showWarningMessage(
            `${label} for ${item.name}?`, { modal: true, detail }, label,
        );
        if (approved !== label || config().get(setting, '') !== item.root) return;
        try {
            const { token } = await localRequest(item.root, 'show', item.id);
            if (config().get(setting, '') !== item.root) return;
            if (!reveal) {
                await vscode.env.clipboard.writeText(token);
                await vscode.window.showInformationMessage('Sandbox token copied. Keep it out of chat, files and logs.');
                return;
            }
            const prompt = vscode.window.createInputBox();
            prompt.title = 'Sandbox token (owner only)';
            prompt.prompt = 'The token starts hidden. Use the visibility button only if the screen is private.';
            prompt.password = true;
            prompt.value = token;
            prompt.ignoreFocusOut = false;
            const toggle = { iconPath: new vscode.ThemeIcon('eye'), tooltip: 'Show token' };
            const hide = { iconPath: new vscode.ThemeIcon('eye-closed'), tooltip: 'Hide token' };
            prompt.buttons = [toggle];
            const toggleListener = prompt.onDidTriggerButton(button => {
                prompt.password = button === hide;
                prompt.buttons = [prompt.password ? toggle : hide];
            });
            const acceptListener = prompt.onDidAccept(() => prompt.hide());
            const closeListener = prompt.onDidHide(() => {
                prompt.value = '';
                acceptListener.dispose();
                toggleListener.dispose();
                closeListener.dispose();
                prompt.dispose();
            });
            prompt.show();
        } catch {
            await vscode.window.showErrorMessage('Could not retrieve the local sandbox token. Check ownership, the private folder, and your Python setting.');
        }
    }

    context.subscriptions.push(
        change, view,
        view.onDidChangeVisibility(refreshWhileVisible),
        vscode.commands.registerCommand(refreshCommand, () => refresh()),
        vscode.commands.registerCommand(createCommand, createSandbox),
        vscode.commands.registerCommand(copyUuidCommand, async data => {
            const item = await selectedSandbox(data);
            if (!item) return;
            await vscode.env.clipboard.writeText(item.id);
            await vscode.window.showInformationMessage('Full sandbox UUID copied.');
        }),
        vscode.commands.registerCommand(copyTokenCommand, data => tokenAction(data, false)),
        vscode.commands.registerCommand(revealTokenCommand, data => tokenAction(data, true)),
        vscode.commands.registerCommand(configureCommand, async () => {
            if (!supported()) {
                return vscode.window.showInformationMessage('Open a local macOS or Linux VS Code window to manage local sandboxes.');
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

module.exports = { readIsolatedMetadata, isolatedOperatorRequest, registerIsolatedSandboxes };
