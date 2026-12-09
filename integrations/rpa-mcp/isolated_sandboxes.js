const fs = require('node:fs/promises');
const { constants, watch } = require('node:fs');
const path = require('node:path');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const executeFile = promisify(execFile);

const viewId = 'rpaSandbox.isolatedSandboxes';
const setting = 'isolatedSandboxRoot';
const startCommand = 'rpaSandbox.startIsolatedDesktop';
const openDesktopCommand = "rpaSandbox.openIsolatedDesktop";
const refreshCommand = 'rpaSandbox.refreshIsolatedSandboxes';
const configureCommand = 'rpaSandbox.configureIsolatedSandboxes';
const createCommand = 'rpaSandbox.createIsolatedSandbox';
const addVncCommand = 'rpaSandbox.addAssignedVncDesktop';
const editVncCommand = 'rpaSandbox.editAssignedVncDesktop';
const removeVncCommand = 'rpaSandbox.removeAssignedVncDesktop';
const copyUuidCommand = 'rpaSandbox.copyIsolatedSandboxUuid';
const copyTokenCommand = 'rpaSandbox.copyIsolatedSandboxToken';
const revealTokenCommand = 'rpaSandbox.revealIsolatedSandboxToken';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const TOKEN = /^[A-Za-z0-9_-]{43}$/;
const MAX_METADATA = 4096;
const MAX_RUN = 128 * 1024;
const RUN_ID = /^[0-9a-f]{32}$/;
const WORKFLOW = /^\d{4}(?:-\d{2}){5}$/;
const TIMESTAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)$/;
const RUN_STATUS = new Map([
    ['passed', ['Passed', 'pass']],
    ['failed', ['Failed', 'error']],
    ['unverified', ['Unverified', 'warning']],
    ['skipped', ['Skipped', 'debug-step-over']],
]);
const labelValid = name => typeof name === 'string' && name.trim().length > 0
    && [...name].length <= 80 && !/[\p{C}\p{Zl}\p{Zp}]/u.test(name);

async function privateDirectory(directory, uid) {
    const info = await fs.lstat(directory);
    return info.isDirectory() && info.uid === uid && (info.mode & 0o077) === 0
        && await fs.realpath(directory) === directory;
}

async function readPrivateJson(directory, filename, uid, limit) {
    try {
        // Don't open devices, directories or FIFOs, even on a changing filesystem.
        const before = await fs.lstat(filename);
        if (!before.isFile() || before.uid !== uid || before.nlink !== 1 || (before.mode & 0o077) !== 0 || before.size > limit) return;
        const handle = await fs.open(filename, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
        try {
            const info = await handle.stat();
            if (!info.isFile() || info.dev !== before.dev || info.ino !== before.ino || info.uid !== uid || info.nlink !== 1
                || (info.mode & 0o077) !== 0 || info.size > limit) return;
            const buffer = Buffer.alloc(limit + 1);
            const { bytesRead } = await handle.read(buffer, 0, buffer.length, 0);
            if (bytesRead > limit || !await privateDirectory(directory, uid)) return;
            return JSON.parse(buffer.toString('utf8', 0, bytesRead));
        } finally {
            await handle.close();
        }
    } catch { /* Ignore missing, invalid or concurrently removed metadata. */ }
}

async function readIdentity(directory, id, uid) {
    if (!await privateDirectory(directory, uid).catch(() => false)) return;
    return identityMetadata(await readPrivateJson(directory, path.join(directory, 'identity.json'), uid, MAX_METADATA), id);
}

function identityMetadata(data, id) {
    if (!data || typeof data !== 'object' || typeof id !== 'string' || !UUID.test(id) || data.sandbox_id !== id
        || !labelValid(data.agent_name) || data.agent_name !== data.agent_name.normalize('NFC')) return;
    const keys = Object.keys(data);
    if (keys.length === 2) return { id, name: data.agent_name };
    if (keys.length !== 5 || keys.some(key => !['sandbox_id', 'agent_name', 'sandbox_name', 'created_at', 'last_used_at'].includes(key))
        || !labelValid(data.sandbox_name) || data.sandbox_name !== data.sandbox_name.normalize('NFC')) return;
    const createdAt = utcTimestamp(data.created_at);
    const lastUsedAt = utcTimestamp(data.last_used_at);
    if ((data.created_at !== null && !createdAt) || (data.last_used_at !== null && !lastUsedAt)) return;
    return { id, name: data.agent_name, sandboxName: data.sandbox_name, createdAt, lastUsedAt };
}

function utcTimestamp(value) {
    return typeof value === 'string' && TIMESTAMP.test(value) && Number.isFinite(Date.parse(value))
        ? new Date(value).toISOString() : null;
}

const formatUtc = (value, fallback) => value ? value.slice(0, 16).replace('T', ' ') + ' UTC' : fallback;

function sandboxDetails(data) {
    return [
        { kind: 'detail', title: 'Sandbox name', value: data.sandboxName || 'Not recorded' },
        { kind: 'detail', title: 'Owner agent', value: data.name },
        { kind: 'detail', title: 'UUID', value: data.id },
        { kind: 'detail', title: 'Created', value: formatUtc(data.createdAt, 'Not recorded') },
        { kind: 'detail', title: 'Last used', value: formatUtc(data.lastUsedAt,
            Object.hasOwn(data, 'lastUsedAt') ? 'Not used yet' : 'Not recorded') },
    ];
}

function historyLabel(value, fallback) {
    if (typeof value !== 'string') return fallback;
    // Plain labels only, with line breaks and control characters removed.
    const clean = value.replace(/[\p{C}\p{Zl}\p{Zp}]/gu, ' ').trim();
    return [...clean].slice(0, 100).join('') || fallback;
}

function historyActor(actor) {
    const name = actor?.kind === 'agent' && labelValid(actor.name) ? actor.name : undefined;
    return actor?.kind === 'manual' ? { kind: 'manual' }
        : actor?.kind === 'agent' ? { kind: 'agent', ...(name ? { name } : {}) } : { kind: 'unknown' };
}

async function readLocalDesktop(root, item, uid = process.getuid?.()) {
    if (typeof uid !== 'number' || !UUID.test(item.id)) return;
    const directory = path.join(root, 'sandboxes', item.id);
    const config = path.join(directory, 'config');
    const recordings = path.join(directory, 'recordings');
    if (!await privateDirectory(directory, uid).catch(() => false)
        || !await privateDirectory(recordings, uid).catch(() => false)) return;
    const external = await readPrivateJson(directory, path.join(directory, 'external-vnc.json'), uid, MAX_METADATA);
    if (external && typeof external.enabled === 'boolean' && Number.isInteger(external.port)
        && external.port >= 1 && external.port <= 65535) {
        if (!external.enabled) return { status: 'stopped', external: true, port: external.port };
        return { status: 'running', external: true, port: external.port, target: {
            id: item.id, name: item.sandboxName || item.name, path: directory, host: '127.0.0.1', port: external.port,
        } };
    }
    if (!await privateDirectory(config, uid).catch(() => false)) return;
    const meta = await readPrivateJson(config, path.join(config, 'sandbox.json'), uid, MAX_METADATA);
    if (!meta || !['running', 'stopped'].includes(meta.status)) return;
    return { status: meta.status, ...((meta.status === 'running'
        && ['localhost', '127.0.0.1', '::1'].includes(meta.host)
        && Number.isInteger(meta.port) && meta.port >= 1 && meta.port <= 65535) ?
        { target: { id: item.id, name: item.sandboxName || item.name, path: directory, host: meta.host, port: meta.port } } : {}) };
}

const pendingViewerSetup = new Map();
async function ownerViewerEnvironment(vscode, context, install = false) {
    if (!context?.globalStorageUri || vscode.env.remoteName || typeof process.getuid !== 'function') return;
    if (install && !vscode.workspace.isTrusted) throw new Error('Open a trusted local VS Code window to install viewer packages.');
    const storage = context.globalStorageUri.fsPath;
    if (install) await fs.mkdir(storage, { recursive: true, mode: 0o700 });
    const canonical = await fs.realpath(storage).catch(() => undefined);
    if (!canonical) return;
    const directory = path.join(canonical, 'owner-viewer-python');
    const uid = process.getuid();
    if (install) {
        try { await fs.mkdir(directory, { mode: 0o700 }); }
        catch (error) { if (error.code !== 'EEXIST') throw error; }
    }
    if (!await privateDirectory(directory, uid).catch(() => false)) {
        if (install) throw new Error('The local sandbox viewer folder is not private.');
        return;
    }
    const python = path.join(directory, 'bin', 'python');
    const options = { cwd: directory, timeout: 20000, windowsHide: true };
    async function usable() {
        const file = await fs.lstat(python).catch(() => undefined);
        return file?.isFile() && file.uid === uid && (file.mode & 0o022) === 0
            && await fs.realpath(python).catch(() => undefined) === python;
    }
    if (!install) return (await usable()) ? python : undefined;
    if (!pendingViewerSetup.has(directory)) {
        const task = (async () => {
            const globalPython = vscode.workspace.getConfiguration('rpaSandbox').inspect('python')?.globalValue || 'python3';
            if (globalPython !== 'python3' && (typeof globalPython !== 'string' || !path.isAbsolute(globalPython)
                || path.resolve(globalPython) !== globalPython)) throw new Error('Choose a valid user-level Python interpreter.');
            try {
                if (!await usable()) {
                    const existing = await fs.readdir(directory);
                    if (existing.length) throw new Error('Incomplete viewer environment');
                    await executeFile(globalPython, ['-I', '-m', 'venv', '--copies', directory], options);
                    if (!await usable()) throw new Error('Unsafe viewer interpreter');
                }
                try { await executeFile(python, ['-I', '-c', 'import novnc, websockify, robot'], options); }
                catch {
                    await executeFile(python, ['-I', '-m', 'pip', '--isolated', 'install', '--disable-pip-version-check',
                        'novnc==1.3.0', 'robotframework==7.5.1'], { ...options, timeout: 240000, maxBuffer: 4 * 1024 * 1024 });
                    await executeFile(python, ['-I', '-c', 'import novnc, websockify, robot'], options);
                }
            } catch {
                throw new Error('Could not prepare Python for local agent sandbox screens. Check the user Python and package connection.');
            }
            return python;
        })().finally(() => pendingViewerSetup.delete(directory));
        pendingViewerSetup.set(directory, task);
    }
    return pendingViewerSetup.get(directory);
}

async function localDesktopCatalog(vscode, context) {
    if (vscode.env.remoteName) return [];
    const config = vscode.workspace.getConfiguration('rpaSandbox');
    const root = config.get(setting, '');
    const { items } = await readIsolatedMetadata(root);
    const python = await ownerViewerEnvironment(vscode, context) || config.inspect('python')?.globalValue || 'python3';
    if (python !== 'python3' && (typeof python !== 'string' || !path.isAbsolute(python) || python !== path.resolve(python))) return [];
    return (await Promise.all(items.map(async item => {
        const desktop = await readLocalDesktop(root, item);
        return desktop?.target && { ...desktop.target, python };
    }))).filter(Boolean);
}

function historyRun(data, id) {
    if (!data || data.id !== id || !['passed', 'failed', 'unverified'].includes(data.status)
        || typeof data.timestamp !== 'string' || !TIMESTAMP.test(data.timestamp)
        || !Number.isFinite(Date.parse(data.timestamp)) || !Array.isArray(data.stages)) return;
    const stages = data.stages.slice(0, 40).flatMap(stage => {
        if (!stage || !Number.isInteger(stage.number) || stage.number < 1
            || typeof stage.workflow !== 'string' || !WORKFLOW.test(stage.workflow)
            || !RUN_STATUS.has(stage.status)) return [];
        return [{ kind: 'stage', number: stage.number, title: historyLabel(stage.name, stage.workflow),
            status: stage.status, workflow: stage.workflow }];
    });
    const timestamp = new Date(data.timestamp).toISOString();
    return { kind: 'run', id, timestamp, title: historyLabel(data.title, 'Workflow run'), status: data.status, stages,
        ...(data.actor ? { actor: historyActor(data.actor) } : {}) };
}

async function readIsolatedRuns(root, id, uid = process.getuid?.()) {
    if (typeof uid !== 'number' || typeof root !== 'string' || !path.isAbsolute(root)
        || root !== path.resolve(root) || typeof id !== 'string' || !UUID.test(id)) return { state: 'unavailable', runs: [] };
    const state = path.join(root, 'sandboxes');
    const directory = path.join(state, id);
    const recordings = path.join(directory, 'recordings');
    const runsDir = path.join(recordings, 'rpa-runs');
    try {
        if (!await privateDirectory(root, uid) || !await privateDirectory(state, uid)
            || !await readIdentity(directory, id, uid) || !await privateDirectory(recordings, uid)) {
            return { state: 'unavailable', runs: [] };
        }
        const ready = await privateDirectory(runsDir, uid).catch(error => {
            if (error.code !== 'ENOENT') throw error;
            return undefined;
        });
        if (ready === undefined) return { state: 'ready', runs: [] };
        if (!ready) return { state: 'unavailable', runs: [] };

        // Match the recorder's latest-first history, without reading older record bodies.
        const entries = await fs.readdir(runsDir, { withFileTypes: true });
        const candidates = [];
        for (const entry of entries) {
            if (!entry.isFile() || !entry.name.endsWith('.json') || !RUN_ID.test(entry.name.slice(0, -5))) continue;
            const filename = path.join(runsDir, entry.name);
            const info = await fs.lstat(filename).catch(() => undefined);
            if (info?.isFile() && info.uid === uid && info.nlink === 1 && (info.mode & 0o077) === 0 && info.size <= MAX_RUN) {
                candidates.push({ filename, id: entry.name.slice(0, -5), mtime: info.mtimeMs });
            }
        }
        candidates.sort((a, b) => b.mtime - a.mtime || a.id.localeCompare(b.id));
        const runs = (await Promise.all(candidates.slice(0, 80).map(async ({ filename, id: runId }) =>
            historyRun(await readPrivateJson(runsDir, filename, uid, MAX_RUN), runId))))
            .filter(Boolean).sort((a, b) => b.timestamp.localeCompare(a.timestamp)).slice(0, 20);
        return { state: 'ready', runs };
    } catch {
        return { state: 'unavailable', runs: [] };
    }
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

async function isolatedOperatorRequest({ python, script, root, operation, argument, engine, sandboxName, vnc }) {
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
        args.push('--engine', engine, 'create');
        if (vnc) args.push('--vnc-stdin');
        if (sandboxName !== undefined) {
            if (!labelValid(sandboxName) || sandboxName !== sandboxName.normalize('NFC').trim()) {
                throw new Error('Invalid sandbox name');
            }
            if (sandboxName.startsWith('-')) args.push(`--sandbox-name=${sandboxName}`);
            else args.push('--sandbox-name', sandboxName);
        }
        args.push('--', argument);
    } else if (operation === 'edit-vnc' && typeof argument === 'string' && UUID.test(argument)
        && Number.isInteger(vnc?.port) && vnc.port >= 1 && vnc.port <= 65535) {
        args.push(operation, argument, String(vnc.port));
    } else if (operation === 'show' && typeof argument === 'string' && UUID.test(argument)) {
        args.push('show', argument, '--include-token');
    } else if (['start', 'stop', 'dispose'].includes(operation) && typeof argument === 'string' && UUID.test(argument)) {
        args.push(operation, argument);
        if (operation === 'dispose') args.push('--confirm');
    } else {
        throw new Error('Invalid operator operation');
    }
    const env = Object.fromEntries(['PATH', 'HOME', 'TMPDIR', 'LANG', 'LC_ALL']
        .filter(key => process.env[key] !== undefined).map(key => [key, process.env[key]]));
    try {
        // The token is retrieved through the OS-owner CLI, never from a raw vault file.
        // Do not forward stdout/stderr or exceptions into VS Code logs or notifications.
        const command = executeFile(python, args, {
            cwd: path.dirname(script), env, encoding: 'utf8', maxBuffer: 8192, timeout: operation === 'start' ? 3700000 : 15000,
        });
        if (operation === 'create' && vnc) {
            command.child.stdin.on('error', () => {});
            command.child.stdin.end(JSON.stringify(vnc));
        }
        const { stdout } = await command;
        const data = JSON.parse(stdout);
        if (!data || typeof data !== 'object') throw new Error();
        if (operation === 'create') {
            const { status, ...identity } = data;
            const row = identityMetadata(identity, identity.sandbox_id);
            if (!row?.createdAt || row.lastUsedAt !== null || row.name !== argument
                || (sandboxName !== undefined && row.sandboxName !== sandboxName)
                || status !== (vnc ? 'running' : 'not_created')) throw new Error();
            return row;
        }
        if (operation === 'edit-vnc') {
            if (data.sandbox_id !== argument || data.port !== vnc.port) throw new Error();
            return { port: data.port };
        }
        if (operation === 'start') {
            if (data.sandbox_id !== argument || data.status !== 'running') throw new Error();
            return { status: data.status };
        }
        if (operation === 'stop') {
            if (!['stopped', 'not_created'].includes(data?.status)) throw new Error();
            return { status: data.status };
        }
        if (operation === 'dispose') {
            if (data?.status !== 'disposed' || data.sandbox_id !== argument) throw new Error();
            return { status: data.status, cleanupPending: data.cleanup_pending === true };
        }
        const { sandbox_token: token, ...identity } = data;
        if (!identityMetadata(identity, argument) || typeof token !== 'string' || !TOKEN.test(token)) throw new Error();
        return { token };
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
    let configurationRevision = 0;
    const rows = {
        loading: 'Reading sandbox names…',
        unconfigured: 'Create your first local sandbox',
        unsupported: 'Connect a sandbox desktop',
        unavailable: 'Cannot read the local private sandbox directory',
        ready: 'No named sandboxes in this directory yet',
    };

    const provider = {
        async getChildren(parent) {
            if (!parent) return snapshot.items.length ? snapshot.items : [{ info: rows[snapshot.state], setup: snapshot.state }];
            if (parent.kind === 'run') return parent.stages.length
                ? parent.stages.map((stage, index) => ({ ...stage, treeId: `${parent.sandboxId}/${parent.id}/stage/${index}` }))
                : [{ info: 'No stage details recorded' }];
            if (parent.kind === 'recent') return parent.runs;
            if (parent.kind === 'details') return sandboxDetails(parent.sandbox).map((detail, index) =>
                ({ ...detail, treeId: `${parent.sandbox.id}/details/${index}` }));
            if (parent.kind || parent.info || !parent.id || vscode.env.remoteName) return [];
            const root = config().get(setting, '');
            const current = configurationRevision;
            const history = await readIsolatedRuns(root, parent.id);
            if (disposed || configurationRevision !== current || config().get(setting, '') !== root) return [];
            const details = { kind: 'details', sandbox: parent };
            const actions = [{ kind: 'desktop', sandbox: parent }, { kind: 'studio', sandbox: parent },
                { kind: 'record', sandbox: parent }, { kind: 'replay', sandbox: parent }, { kind: 'addVnc', sandbox: parent }];
            if (parent.external) actions.push({ kind: 'editVnc', sandbox: parent }, { kind: 'removeVnc', sandbox: parent });
            if (parent.status !== 'running') actions.unshift({ kind: 'start', sandbox: parent });
            if (history.state !== 'ready') return [...actions, details, { info: 'Cannot read this sandbox’s local run history' }];
            const runs = history.runs.slice(0, 5).map(run => ({ ...run, sandboxId: parent.id }));
            return [...actions, details, { kind: 'runHistory', sandbox: parent },
                ...(runs.length ? [{ kind: 'recent', sandbox: parent, runs }] : [])];
        },
        onDidChangeTreeData: change.event,
        getTreeItem(data) {
            if (data.info) {
                const item = new vscode.TreeItem(data.info);
                item.iconPath = new vscode.ThemeIcon('info');
                if (data.setup === 'unsupported') {
                    item.command = { command: 'rpaSandbox.configureVnc', title: 'Configure VNC Target' };
                } else if (data.setup === 'unconfigured') {
                    item.command = { command: createCommand, title: 'Create a local sandbox' };
                } else if (data.setup === 'unavailable') {
                    item.command = { command: configureCommand, title: 'Choose a local directory' };
                }
                return item;
            }
            if (['start', 'desktop', 'studio', 'record', 'replay', 'addVnc', 'editVnc', 'removeVnc'].includes(data.kind)) {
                const [title, icon, command] = {
                    start: ['Start Sandbox', 'play', startCommand],
                    desktop: ['Open Desktop', 'vm', openDesktopCommand],
                    studio: ['Open Recorder Studio', 'record', 'rpaSandbox.openRecorderStudio'],
                    record: ['Start Recording', 'record', 'rpaSandbox.recordIsolatedDesktop'],
                    replay: ['Open Replay Console', 'play', 'rpaSandbox.replayIsolatedDesktop'],
                    addVnc: ['Assign Another VNC Desktop', 'add', addVncCommand],
                    editVnc: [`Edit VNC Port (${data.sandbox.port})`, 'edit', editVncCommand],
                    removeVnc: ['Remove VNC Assignment…', 'trash', removeVncCommand],
                }[data.kind];
                const item = new vscode.TreeItem(title);
                item.iconPath = new vscode.ThemeIcon(icon);
                item.command = { command, title, arguments: [data.sandbox] };
                return item;
            }
            if (data.kind === 'runHistory' || data.kind === 'recent') {
                const recent = data.kind === 'recent';
                const item = new vscode.TreeItem(recent ? 'Recent Runs' : 'View Run History', recent
                    ? vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
                item.id = `${data.sandbox.id}/${data.kind}`;
                item.iconPath = new vscode.ThemeIcon('history');
                if (!recent) item.command = { command: 'rpaSandbox.openRunHistory', title: item.label,
                    arguments: [{ kind: 'all', sandboxId: data.sandbox.id }] };
                return item;
            }
            if (data.kind === 'details') {
                const item = new vscode.TreeItem('Sandbox details', vscode.TreeItemCollapsibleState.Collapsed);
                item.id = `${data.sandbox.id}/details`;
                item.iconPath = new vscode.ThemeIcon('list-selection');
                return item;
            }
            if (data.kind === 'detail') {
                const item = new vscode.TreeItem(data.title);
                item.id = data.treeId;
                item.description = data.value;
                item.tooltip = `${data.title}: ${data.value}`;
                return item;
            }
            if (data.kind === 'run' || data.kind === 'stage') {
                const [status, icon] = RUN_STATUS.get(data.status);
                const run = data.kind === 'run';
                const label = run ? data.title : `${data.number}. ${data.title}`;
                const item = new vscode.TreeItem(label, run ? vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
                item.id = run ? `${data.sandboxId}/${data.id}` : data.treeId;
                item.description = run ? `${status} · ${data.timestamp.slice(0, 16).replace('T', ' ')} UTC`
                    : `${status} · ${data.workflow}`;
                item.tooltip = run ? `${data.title} — ${status}\n${data.timestamp}\nRun ID: ${data.id}`
                    : `${data.title} — ${status}\nWorkflow: ${data.workflow}`;
                item.iconPath = new vscode.ThemeIcon(icon);
                return item;
            }
            const item = new vscode.TreeItem(data.external ? data.sandboxName : data.name,
                vscode.TreeItemCollapsibleState.Collapsed);
            item.id = data.id;
            item.contextValue = 'rpaIsolatedSandbox';
            item.description = [data.status === 'running' ? 'Running (last known)' : data.status === 'stopped' ? 'Stopped' : 'Not started',
                data.external ? data.name : data.sandboxName || data.id.slice(0, 8)].filter(Boolean).join(' · ');
            item.tooltip = sandboxDetails(data).map(detail => `${detail.title}: ${detail.value}`).join('\n')
                + '\nDisplay names do not grant access.';
            item.iconPath = new vscode.ThemeIcon('vm');
            return item;
        },
    };

    const refresh = async (reset = false, force = false) => {
        if (disposed) return;
        const current = ++revision;
        if (reset) {
            configurationRevision++;
            snapshot = { state: 'loading', items: [] };
            change.fire();
        }
        const next = vscode.env.remoteName
            ? { state: 'unsupported', items: [] }
            : await readIsolatedMetadata(config().get(setting, ''));
        if (next.state === 'ready') {
            const root = config().get(setting, '');
            next.items = await Promise.all(next.items.map(async item => {
                const desktop = await readLocalDesktop(root, item);
                return { ...item, status: desktop?.status, external: desktop?.external, port: desktop?.port };
            }));
        }
        if (disposed || current !== revision || (!force && JSON.stringify(next) === JSON.stringify(snapshot))) return;
        snapshot = next;
        change.fire();
    };

    const view = vscode.window.createTreeView(viewId, { treeDataProvider: provider });
    view.message = 'Expand an agent to see its workflow runs.';
    function refreshWhileVisible() {
        clearInterval(timer);
        if (!view.visible) return;
        void refresh();
        timer = setInterval(() => void refresh(), 3000);
    }
    const supported = () => !vscode.env.remoteName && typeof process.getuid === 'function';

    async function offerVncTarget() {
        const action = 'Configure VNC Target';
        const selected = await vscode.window.showInformationMessage('To use an existing sandbox desktop, connect its VNC target.', action);
        if (selected === action) await vscode.commands.executeCommand('rpaSandbox.configureVnc');
    }

    async function selectedRoot() {
        if (!supported()) {
            await offerVncTarget();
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

    function localRequest(root, operation, argument, engine, sandboxName, vnc) {
        const python = config().inspect('python')?.globalValue || 'python3';
        return request({ python, script: context.asAbsolutePath('server/isolated.py'),
            root, operation, argument, engine, ...(sandboxName === undefined ? {} : { sandboxName }),
            ...(vnc ? { vnc } : {}) });
    }

    async function createSandbox() {
        if (!supported()) return offerVncTarget();
        const configured = config().get(setting, '');
        const name = await vscode.window.showInputBox({
            title: 'Create a Local Agent Sandbox',
            prompt: 'This name identifies the agent in the sidebar. It does not grant access.',
            placeHolder: 'Agent display name',
            ignoreFocusOut: true,
            validateInput: value => labelValid(value.normalize('NFC').trim())
                ? undefined : 'Enter a display name of 1–80 visible characters.',
        });
        if (name === undefined) return;
        const sandbox = await vscode.window.showInputBox({
            title: 'Sandbox Name (Optional)',
            prompt: 'Leave blank to name it after the owner agent.',
            placeHolder: 'e.g. Document automation',
            ignoreFocusOut: true,
            validateInput: value => !value.trim() || labelValid(value.normalize('NFC').trim())
                ? undefined : 'Enter a sandbox name of 1–80 visible characters.',
        });
        if (sandbox === undefined) return;
        const sandboxName = sandbox.normalize('NFC').trim() || undefined;
        const engine = await vscode.window.showQuickPick([
            { label: 'Docker', value: 'docker' }, { label: 'Podman', value: 'podman' },
        ], { title: 'Choose the local container engine' });
        if (!engine) return;
        const choice = await vscode.window.showQuickPick([
            { label: 'Create & Start', value: 'start' },
            { label: 'Create Only', value: 'create' },
        ], { title: 'Finish Sandbox Setup' });
        if (!choice || config().get(setting, '') !== configured) return;
        let root = configured;
        try {
            if (!root) {
                const storage = context.globalStorageUri.fsPath;
                await fs.mkdir(storage, { recursive: true, mode: 0o700 });
                const canonicalStorage = await fs.realpath(storage);
                root = path.join(canonicalStorage, 'isolated-sandboxes');
                try {
                    await fs.mkdir(root, { mode: 0o700 });
                } catch (error) {
                    if (error.code !== 'EEXIST') throw error;
                }
                if (!await privateDirectory(root, process.getuid()) || config().get(setting, '') !== configured) {
                    throw new Error('Private storage unavailable');
                }
                await config().update(setting, root, vscode.ConfigurationTarget.Global);
            }
            const result = await localRequest(root, 'create', name.normalize('NFC').trim(), engine.value, sandboxName);
            await refresh(false, true);
            if (choice.value === 'start') {
                await startSandbox({ ...result, root }, true);
            } else {
                await vscode.window.showInformationMessage('Sandbox created. Select Start Sandbox in the sidebar when ready.');
            }
        } catch {
            await vscode.window.showErrorMessage('Could not create a local sandbox. Check the private folder, its sandbox limit, and your Python setting.');
        }
    }

    const starting = new Set();
    async function startSandbox(item, open) {
        if (starting.has(item.id) || config().get(setting, '') !== item.root) return;
        starting.add(item.id);
        try {
            await vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification,
                title: 'Starting sandbox (the first launch can take several minutes)',
            }, () => localRequest(item.root, 'start', item.id));
        } catch {
            await vscode.window.showErrorMessage('Sandbox saved, but start did not complete. Check that Docker or Podman is running, then use Start Sandbox.');
            return;
        } finally {
            starting.delete(item.id);
            await refresh(false, true);
        }
        if (open && config().get(setting, '') === item.root) {
            await vscode.commands.executeCommand(openDesktopCommand, item);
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

    function askVncPort(current) {
        return vscode.window.showInputBox({ title: 'Local VNC Port on 127.0.0.1',
            prompt: 'For another host, enter the local port of its VNC tunnel.', value: String(current), ignoreFocusOut: true,
            validateInput: value => /^\d+$/.test(value) && Number(value) >= 1 && Number(value) <= 65535
                ? undefined : 'Enter a port between 1 and 65535.' });
    }

    async function assignVnc(data) {
        if (!vscode.workspace.isTrusted) return;
        const item = await selectedSandbox(data);
        if (!item) {
            await vscode.window.showInformationMessage('Expand the agent’s entry and choose Assign Another VNC Desktop.');
            return;
        }
        const name = await vscode.window.showInputBox({ title: 'VNC Desktop Name', ignoreFocusOut: true,
            validateInput: value => labelValid(value.normalize('NFC').trim()) ? undefined : 'Enter a desktop name.' });
        if (name === undefined) return;
        const port = await askVncPort(5900);
        if (port === undefined) return;
        if (config().get(setting, '') !== item.root) return;
        try {
            const assigned = await localRequest(item.root, 'create', item.name, 'docker',
                name.normalize('NFC').trim(), { port: Number(port), password: 'password' });
            await refresh(false, true);
            await vscode.window.showInformationMessage(
                `Assigned ${assigned.sandboxName} to ${item.name}. Use the new entry’s UUID and token in that agent’s protected settings.`);
        } catch {
            await vscode.window.showErrorMessage('Could not assign the VNC desktop. Check the local port, existing assignments and sandbox limit.');
        }
    }

    async function editVnc(data) {
        if (!vscode.workspace.isTrusted) return;
        const item = await selectedSandbox(data);
        if (!item) return;
        const desktop = await readLocalDesktop(item.root, item);
        if (!desktop?.external) return;
        const port = await askVncPort(desktop.port);
        if (port === undefined || Number(port) === desktop.port || config().get(setting, '') !== item.root) return;
        try {
            await localRequest(item.root, 'edit-vnc', item.id, undefined, undefined, { port: Number(port) });
            await refresh(false, true);
            await vscode.window.showInformationMessage('VNC port updated. Close and reopen Recorder Studio if it is using this desktop.');
        } catch {
            await vscode.window.showErrorMessage('Could not update the VNC port. Check that it is free to assign and the desktop is reachable.');
        }
    }

    async function lifecycleAction(data, remove) {
        const item = await selectedSandbox(data);
        if (!item) return;
        const name = item.sandboxName || item.name;
        if (remove && await vscode.window.showWarningMessage(
            `Permanently remove ${name}?`,
            { modal: true, detail: 'This deletes the sandbox, its private recordings and run history, and revokes its token. This cannot be undone.' },
            'Remove Sandbox',
        ) !== 'Remove Sandbox') return;
        if (config().get(setting, '') !== item.root) return;
        try {
            const result = await localRequest(item.root, remove ? 'dispose' : 'stop', item.id);
            await refresh(false, true);
            const notice = remove ? (result.cleanupPending ? 'Sandbox removed; local cleanup remains pending.' : 'Sandbox removed.')
                : 'Sandbox stopped. Recordings and credentials are preserved.';
            await vscode.window.showInformationMessage(notice);
        } catch {
            await vscode.window.showErrorMessage('Could not change this local sandbox. Close any active recording and check the container engine.');
        }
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
        vscode.commands.registerCommand(refreshCommand, () => refresh(false, true)),
        vscode.commands.registerCommand(createCommand, createSandbox),
        vscode.commands.registerCommand(addVncCommand, assignVnc),
        vscode.commands.registerCommand(editVncCommand, editVnc),
        vscode.commands.registerCommand(removeVncCommand, async data => {
            if (!vscode.workspace.isTrusted) return;
            const item = await selectedSandbox(data);
            if (item && (await readLocalDesktop(item.root, item))?.external) await lifecycleAction(data, true);
        }),
        vscode.commands.registerCommand(startCommand, async data => {
            const item = await selectedSandbox(data);
            if (item) await startSandbox(item, true);
        }),
        vscode.commands.registerCommand('rpaSandbox.stopIsolatedDesktop', data => lifecycleAction(data, false)),
        vscode.commands.registerCommand('rpaSandbox.removeIsolatedDesktop', data => lifecycleAction(data, true)),
        vscode.commands.registerCommand(openDesktopCommand, async data => {
            const item = await selectedSandbox(data);
            if (!item) return;
            const desktop = await readLocalDesktop(item.root, item);
            if (!desktop?.target) {
                await vscode.window.showInformationMessage('Use Start Sandbox in the sidebar before opening its desktop.');
                return;
            }
            await vscode.commands.executeCommand('rpaSandbox.replayIsolatedDesktop', item);
        }),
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
                return offerVncTarget();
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
    let requestWatcher;
    let requestWatchVersion = 0;
    async function watchRecorderRequests() {
        const version = ++requestWatchVersion;
        requestWatcher?.close();
        requestWatcher = undefined;
        if (disposed || !supported() || !vscode.workspace.isTrusted) return;
        const root = config().get(setting, '');
        if (typeof root !== 'string' || !path.isAbsolute(root) || path.resolve(root) !== root) return;
        const directory = path.join(root, 'locks');
        const uid = process.getuid();
        if (!await privateDirectory(root, uid).catch(() => false)
            || !await privateDirectory(directory, uid).catch(() => false)
            || disposed || version !== requestWatchVersion) return;
        const handle = async name => {
            if (!/^editor-view-[a-f0-9]{32}\.json$/.test(name || '')
                || config().get(setting, '') !== root) return;
            const filename = path.join(directory, name);
            const request = await readPrivateJson(directory, filename, uid, MAX_METADATA);
            if (!request || !Number.isFinite(request.expires) || request.expires < Date.now()
                || request.expires > Date.now() + 60000) return;
            const data = await readIsolatedMetadata(root);
            const item = data.items.find(row => row.id === request.sandbox_id);
            if (!item || disposed || config().get(setting, '') !== root) return;
            try { await fs.unlink(filename); } catch { return; }
            await vscode.commands.executeCommand(`${viewId}.focus`);
            await vscode.commands.executeCommand(openDesktopCommand, item);
        };
        try {
            const watcher = watch(directory, (_event, name) => void handle(name).catch(() => {}));
            requestWatcher = watcher;
            watcher.on('error', () => watcher.close());
            for (const name of await fs.readdir(directory)) void handle(name).catch(() => {});
        } catch { requestWatcher?.close(); }
    }
    context.subscriptions.push(
        vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration(`rpaSandbox.${setting}`)) void watchRecorderRequests();
        }),
        { dispose() { requestWatchVersion++; requestWatcher?.close(); } },
    );
    void watchRecorderRequests();
    refreshWhileVisible();
}

module.exports = { readIsolatedMetadata, readIsolatedRuns, readLocalDesktop, localDesktopCatalog, ownerViewerEnvironment, historyActor, isolatedOperatorRequest, registerIsolatedSandboxes };
