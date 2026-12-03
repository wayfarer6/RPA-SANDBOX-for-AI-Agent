const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const isolated = require('../integrations/rpa-mcp/isolated_sandboxes');

const ids = Array.from({ length: 12 }, (_, n) => `40000000-4000-4000-8000-${String(n).padStart(12, '0')}`);

async function fixture(t) {
    const scratch = await fs.mkdtemp(path.join(await fs.realpath(os.tmpdir()), 'rpa-identities-'));
    t.after(() => fs.rm(scratch, { recursive: true, force: true }));
    const root = path.join(scratch, 'private');
    await fs.mkdir(root, { mode: 0o700 });
    const state = path.join(root, 'sandboxes');
    const makeState = () => fs.mkdir(state, { mode: 0o700 });
    async function sandbox(id, identity, mode = 0o600) {
        const directory = path.join(state, id);
        await fs.mkdir(directory, { mode: 0o700 });
        const filename = path.join(directory, 'identity.json');
        if (identity) await fs.writeFile(filename, JSON.stringify(identity), { mode });
        return filename;
    }
    return { scratch, root, state, makeState, sandbox };
}

test('shows sorted names with UUID and refreshes the local view after metadata changes', { skip: process.platform === 'win32' }, async t => {
    const { root, makeState, sandbox } = await fixture(t);
    assert.deepEqual(await isolated.readIsolatedMetadata(''), { state: 'unconfigured', items: [] });
    assert.deepEqual(await isolated.readIsolatedMetadata(root), { state: 'ready', items: [] });
    await makeState();
    const second = await sandbox(ids[1], { sandbox_id: ids[1], agent_name: 'Zulu' });
    await sandbox(ids[0], { sandbox_id: ids[0], agent_name: 'Atlas' });
    await sandbox(ids[2], { sandbox_id: ids[2], agent_name: '세이지' });
    const initial = await isolated.readIsolatedMetadata(root);
    assert.equal(initial.state, 'ready');
    assert.deepEqual(initial.items.filter(item => item.name !== '세이지'), [
        { id: ids[0], name: 'Atlas' }, { id: ids[1], name: 'Zulu' },
    ]);
    assert(initial.items.some(item => item.name === '세이지' && item.id === ids[2]));
    await fs.unlink(second);
    assert.deepEqual((await isolated.readIsolatedMetadata(root)).items.sort((a, b) => a.id.localeCompare(b.id)), [
        { id: ids[0], name: 'Atlas' }, { id: ids[2], name: '세이지' },
    ]);
});

test('rejects mismatched, insecure, noncanonical and non-label files', { skip: process.platform === 'win32' }, async t => {
    const { scratch, root, state, makeState, sandbox } = await fixture(t);
    await makeState();
    const data = (n, name = 'Private Name') => ({ sandbox_id: ids[n], agent_name: name });
    const valid = await sandbox(ids[0], data(0));
    await sandbox(ids[1], data(0));
    await sandbox(ids[2], data(2, 'bad\u2028next line'));
    await sandbox(ids[3], data(3, 'x'.repeat(81)));
    await sandbox(ids[4], data(4, 'x'.repeat(9000)));
    await sandbox(ids[5], { ...data(5), sandbox_token: 'should never appear' });
    const unsafe = await sandbox(ids[6], data(6));
    await fs.chmod(unsafe, 0o644);
    const link = await sandbox(ids[7], null);
    const external = path.join(scratch, 'external.json');
    await fs.writeFile(external, JSON.stringify(data(7)), { mode: 0o600 });
    await fs.symlink(external, link);
    const capability = path.join(path.dirname(valid), 'capability.json');
    await fs.writeFile(capability, JSON.stringify({ sha256: 'not metadata' }), { mode: 0o600 });
    const hardLink = await sandbox(ids[8], null);
    await fs.link(capability, hardLink);
    await fs.symlink(path.dirname(valid), path.join(state, ids[9]));
    await sandbox(ids[10], data(10, 'bad\uE000private use'));
    const malformed = await sandbox(ids[11], null);
    await fs.writeFile(malformed, '{"sandbox_id":', { mode: 0o600 });
    assert.deepEqual(await isolated.readIsolatedMetadata(root), {
        state: 'ready',
        items: [{ id: ids[0], name: 'Private Name' }],
    });
    const aliased = path.join(scratch, 'alias');
    await fs.symlink(root, aliased);
    assert.equal((await isolated.readIsolatedMetadata(aliased)).state, 'unavailable');
    assert.equal((await isolated.readIsolatedMetadata('relative')).state, 'unavailable');
    await fs.chmod(root, 0o755);
    assert.equal((await isolated.readIsolatedMetadata(root)).state, 'unavailable');
});

test('operator actions preserve full UUID and require explicit confirmation before retrieving tokens',
    { skip: process.platform === 'win32' }, async t => {
    const { root, makeState, sandbox } = await fixture(t);
    await makeState();
    await sandbox(ids[0], { sandbox_id: ids[0], agent_name: 'Atlas' });
    const commands = new Map();
    const calls = [];
    const clipboard = [];
    const messages = [];
    const dummyToken = 'z'.repeat(43);
    const noOpDisposable = { dispose() {} };
    const view = { visible: false, dispose() {}, onDidChangeVisibility: () => noOpDisposable };
    let allow = false;
    let input;
    const vscode = {
        env: { clipboard: { writeText: async text => clipboard.push(text) } },
        workspace: {
            getConfiguration: () => ({
                get: () => root, inspect: () => ({ globalValue: '/usr/bin/python3', workspaceValue: 'do-not-use' }),
            }),
            onDidChangeConfiguration: () => noOpDisposable,
        },
        commands: {
            registerCommand(name, action) {
                commands.set(name, action);
                return noOpDisposable;
            },
        },
        EventEmitter: class { fire() {} dispose() {} },
        ThemeIcon: class { constructor(id) { this.id = id; } },
        window: {
            createTreeView: () => view,
            showInformationMessage: async message => messages.push(message),
            showErrorMessage: async message => messages.push(message),
            showWarningMessage: async (message, options, label) => {
                assert.equal(options.modal, true);
                messages.push(message, options.detail);
                return allow ? label : undefined;
            },
            showInputBox: async ({ validateInput, title }) => {
                if (title === 'Sandbox Name (Optional)') {
                    assert.equal(validateInput(''), undefined);
                    return '  문서 자동화  ';
                }
                assert.equal(validateInput('  '), 'Enter a display name of 1–80 visible characters.');
                return '  -세이지  ';
            },
            showQuickPick: async choices => choices.find(item => item.value === 'podman' || item.value === 'create'),
            createInputBox() {
                input = {
                    onDidTriggerButton(cb) { this.trigger = cb; return noOpDisposable; },
                    onDidAccept(cb) { this.accept = cb; return noOpDisposable; },
                    onDidHide(cb) { this.close = cb; return noOpDisposable; },
                    show() { this.visible = true; },
                    hide() { this.visible = false; this.close(); },
                    dispose() { this.disposed = true; },
                };
                return input;
            },
        },
    };
    const context = { subscriptions: [], asAbsolutePath: script => path.join(root, script) };
    t.after(() => context.subscriptions.forEach(item => item.dispose()));
    isolated.registerIsolatedSandboxes(context, {
        vscode,
        request: async args => {
            calls.push(args);
            return args.operation === 'show' ? { token: dummyToken } : { id: ids[2], name: args.argument };
        },
    });
    const run = (command, args) => commands.get(`rpaSandbox.${command}`)(args);
    await run('createIsolatedSandbox');
    assert.deepEqual(calls[0], { python: '/usr/bin/python3', script: path.join(root, 'server/isolated.py'),
        root, operation: 'create', argument: '-세이지', engine: 'podman', sandboxName: '문서 자동화' });
    await run('copyIsolatedSandboxUuid', { id: ids[0] });
    assert.deepEqual(clipboard, [ids[0]]);
    await run('copyIsolatedSandboxToken', { id: ids[0] });
    await run('revealIsolatedSandboxToken', { id: ids[0] });
    assert.equal(calls.length, 1);
    assert.equal(input, undefined);
    assert.deepEqual(clipboard, [ids[0]]);
    allow = true;
    await run('copyIsolatedSandboxToken', { id: ids[0] });
    assert.equal(calls.at(-1).argument, ids[0]);
    assert.equal(clipboard.at(-1), dummyToken);
    await run('revealIsolatedSandboxToken', { id: ids[0] });
    assert(input.visible);
    assert.equal(input.password, true);
    assert.equal(input.value, dummyToken);
    input.trigger(input.buttons[0]);
    assert.equal(input.password, false);
    input.trigger(input.buttons[0]);
    assert.equal(input.password, true);
    input.accept();
    assert.equal(input.value, '');
    assert(input.disposed);
    vscode.env.remoteName = 'ssh-remote';
    const before = calls.length;
    await run('copyIsolatedSandboxToken', { id: ids[0] });
    await run('createIsolatedSandbox');
    assert.equal(calls.length, before);
    assert(!messages.join(' ').includes(dummyToken));
});

test('operator CLI arguments stay separate and bad responses do not leak secrets',
    { skip: process.platform === 'win32' }, async t => {
    const { root } = await fixture(t);
    const script = path.join(root, 'isolated.py');
    const python = path.join(root, 'test-python');
    const fakeToken = 'y'.repeat(43);
    await fs.writeFile(script, '');
    await fs.writeFile(python, `#!${process.execPath}
const assert = require('node:assert/strict');
const id = ${JSON.stringify(ids[0])};
const token = '${fakeToken}';
const identity = { sandbox_id: id, agent_name: 'Atlas', sandbox_name: 'Documents',
    created_at: '2026-11-30T10:12:34Z', last_used_at: null };
const arg = process.argv.slice(2);
assert.deepEqual(arg.slice(0, 4), ['-E', ${JSON.stringify(script)}, '--root', ${JSON.stringify(root)}]);
if (arg[4] === 'show') {
    assert.equal(arg[6], '--include-token');
    if (arg[5] !== id) { process.stderr.write(token); process.exit(1); }
    console.log(JSON.stringify({ ...identity, sandbox_token: token }));
} else {
    assert.deepEqual(arg.slice(4), ['--engine', 'podman', 'create', '--sandbox-name=-User documents', '--', '-Atlas; test']);
    console.log(JSON.stringify({ ...identity, agent_name: '-Atlas; test', sandbox_name: '-User documents', status: 'not_created' }));
}
`, { mode: 0o700 });
    const config = { python, script, root };
    const create = await isolated.isolatedOperatorRequest({
        ...config, operation: 'create', argument: '-Atlas; test', engine: 'podman', sandboxName: '-User documents',
    });
    assert.deepEqual(create, { id: ids[0], name: '-Atlas; test', sandboxName: '-User documents',
        createdAt: '2026-11-30T10:12:34.000Z', lastUsedAt: null });
    const show = await isolated.isolatedOperatorRequest({ ...config, operation: 'show', argument: ids[0] });
    assert.deepEqual(show, { token: fakeToken });
    await assert.rejects(isolated.isolatedOperatorRequest({ ...config, operation: 'show', argument: ids[1] }), error => {
        assert.equal(error.message, 'The local sandbox operation failed');
        assert(!error.stack.includes(fakeToken));
        return true;
    });
    await assert.rejects(isolated.isolatedOperatorRequest({ ...config, python: './fake', operation: 'show', argument: ids[0] }));
});

test('loads only the selected sandbox run history and projects public workflow status and stages',
    { skip: process.platform === 'win32' }, async t => {
    const { scratch, root, state, makeState, sandbox } = await fixture(t);
    await makeState();
    const runDirs = [];
    for (const [index, name] of ['Atlas', '세이지', 'Empty'].entries()) {
        await sandbox(ids[index], { sandbox_id: ids[index], agent_name: name });
        const recordings = path.join(state, ids[index], 'recordings');
        await fs.mkdir(recordings, { mode: 0o700 });
        const runsDir = path.join(recordings, 'rpa-runs');
        if (index !== 2) await fs.mkdir(runsDir, { mode: 0o700 });
        runDirs.push(runsDir);
    }
    const first = 'a'.repeat(32), second = 'b'.repeat(32), third = 'c'.repeat(32);
    const makeRun = (id, title, status, stamp) => ({
        id, timestamp: stamp, title, status, secret: 'should not leave this file',
        stages: [{ number: 1, name: 'Open local demo', workflow: '2026-11-15-10-24-10', status,
            output_tail: 'sensitive terminal trace', token: 'secret' }],
    });
    const write = (dir, id, data) => fs.writeFile(path.join(dir, id + '.json'), JSON.stringify(data), { mode: 0o600 });
    await write(runDirs[0], first, makeRun(first, 'Invoice check\u2028sample', 'passed', '2026-11-30T12:00:32.123456+00:00'));
    await write(runDirs[0], second, makeRun(second, 'Open guide', 'unverified', '2026-11-30T12:01:32Z'));
    await write(runDirs[1], third, makeRun(third, 'Another sandbox only', 'failed', '2026-11-30T12:03:32Z'));
    const source = path.join(scratch, 'unrelated.json');
    await fs.writeFile(source, JSON.stringify(makeRun(third, 'External file', 'passed', '2026-11-30T13:00:32Z')), { mode: 0o600 });
    await fs.symlink(source, path.join(runDirs[0], third + '.json'));
    const history = await isolated.readIsolatedRuns(root, ids[0]);
    assert.equal(history.state, 'ready');
    assert.deepEqual(history.runs.map(run => run.title), ['Open guide', 'Invoice check sample']);
    assert.deepEqual(history.runs.map(run => run.status), ['unverified', 'passed']);
    assert.deepEqual(history.runs[0].stages, [
        { kind: 'stage', number: 1, title: 'Open local demo', workflow: '2026-11-15-10-24-10', status: 'unverified' },
    ]);
    assert(!JSON.stringify(history).includes('secret'));
    assert.equal((await isolated.readIsolatedRuns(root, ids[1])).runs[0].title, 'Another sandbox only');
    assert.deepEqual(await isolated.readIsolatedRuns(root, ids[2]), { state: 'ready', runs: [] });
    assert.equal((await isolated.readIsolatedRuns(root, '../other')).state, 'unavailable');
    await fs.chmod(runDirs[0], 0o755);
    assert.equal((await isolated.readIsolatedRuns(root, ids[0])).state, 'unavailable');
});

test('reads current sandbox dates and names without exposing unexpected metadata',
    { skip: process.platform === 'win32' }, async t => {
    const { root, makeState, sandbox } = await fixture(t);
    await makeState();
    const current = { sandbox_id: ids[0], agent_name: '세이지', sandbox_name: 'Finance sandbox',
        created_at: '2026-11-30T13:14:01.123456+00:00', last_used_at: null };
    await sandbox(ids[0], current);
    await sandbox(ids[1], { ...current, sandbox_id: ids[1], agent_name: 'Legacy', last_used_at: 'not a timestamp' });
    assert.deepEqual(await isolated.readIsolatedMetadata(root), {
        state: 'ready',
        items: [{ id: ids[0], name: '세이지', sandboxName: 'Finance sandbox',
            createdAt: '2026-11-30T13:14:01.123Z', lastUsedAt: null }],
    });
});

test('offers VNC setup instead of an OS restriction when owner management is unavailable', async () => {
    const commands = new Map();
    const executed = [];
    const notices = [];
    const disposable = { dispose() {} };
    let provider;
    const vscode = {
        env: { remoteName: 'test' },
        workspace: { onDidChangeConfiguration: () => disposable },
        commands: {
            registerCommand(name, callback) {
                commands.set(name, callback);
                return disposable;
            },
            async executeCommand(name) { executed.push(name); },
        },
        EventEmitter: class { fire() {} dispose() {} },
        TreeItem: class { constructor(label) { this.label = label; } },
        ThemeIcon: class {},
        window: {
            createTreeView(_id, options) {
                provider = options.treeDataProvider;
                return { visible: false, dispose() {}, onDidChangeVisibility: () => disposable };
            },
            async showInformationMessage(message, action) {
                notices.push(message);
                return action;
            },
        },
    };
    isolated.registerIsolatedSandboxes({ subscriptions: [] }, { vscode });
    await commands.get('rpaSandbox.refreshIsolatedSandboxes')();
    const [row] = await provider.getChildren();
    const item = provider.getTreeItem(row);
    assert.equal(item.label, 'Connect a sandbox desktop');
    assert.equal(item.command.command, 'rpaSandbox.configureVnc');
    await commands.get('rpaSandbox.createIsolatedSandbox')();
    assert.deepEqual(notices, ['To use an existing sandbox desktop, connect its VNC target.']);
    assert.deepEqual(executed, ['rpaSandbox.configureVnc']);
});

test('recorder receives exclusively the selected managed workspace, not an inherited workspace', async () => {
    const vm = require('node:vm');
    const { createRequire } = require('node:module');
    const recording = require.resolve('../integrations/rpa-mcp/recording');
    const requireRecording = createRequire(recording);
    const module = { exports: {} };
    vm.runInNewContext(await fs.readFile(recording, 'utf8'), {
        module,
        require: key => ['vscode', './setup'].includes(key) ? {} : requireRecording(key),
    }, { filename: recording });

    const { recorderEnvironment } = module.exports;
    const inherited = { PATH: '/fixture/bin', RPA_WORKSPACE: '/wrong', rpa_workspace: '/also-wrong',
        VNC_PASSWORD: 'configured' };
    const external = recorderEnvironment(undefined, undefined, inherited);
    assert(!Object.hasOwn(external, 'RPA_WORKSPACE'));
    assert(!Object.hasOwn(external, 'rpa_workspace'));
    assert.equal(external.VNC_PASSWORD, 'configured');
    assert.equal(external.PATH, '/fixture/bin');
    const managed = recorderEnvironment({ path: '/selected' }, 'selected-password', inherited);
    assert.equal(managed.RPA_WORKSPACE, '/selected');
    assert(!Object.hasOwn(managed, 'rpa_workspace'));
    assert.equal(managed.VNC_PASSWORD, 'selected-password');
    assert.equal(inherited.RPA_WORKSPACE, '/wrong');
});

test('first-run wizard creates private storage, then starts the new UUID and opens its desktop',
    { skip: process.platform === 'win32' }, async t => {
    const { scratch } = await fixture(t);
    const storage = path.join(scratch, 'globalStorage');
    const expected = path.join(storage, 'isolated-sandboxes');
    const commands = new Map();
    const operations = [];
    let root = '';
    const disposable = { dispose() {} };
    const vscode = {
        env: {},
        ConfigurationTarget: { Global: 1 },
        ProgressLocation: { Notification: 1 },
        workspace: {
            getConfiguration: () => ({
                get: () => root,
                inspect: () => ({ globalValue: '/usr/bin/python3' }),
                update: async (_key, value, target) => { assert.equal(target, 1); root = value; },
            }),
            onDidChangeConfiguration: () => disposable,
        },
        commands: {
            registerCommand: (name, action) => { commands.set(name, action); return disposable; },
            executeCommand: async (command, item) => operations.push([command, item.id]),
        },
        EventEmitter: class { dispose() {} fire() {} },
        window: {
            createTreeView: () => ({ ...disposable, visible: false, onDidChangeVisibility: () => disposable }),
            showInputBox: async ({ title }) => title === 'Sandbox Name (Optional)' ? 'Demo' : 'Atlas',
            showQuickPick: async choices => choices[0],
            showErrorMessage: async message => operations.push(['error', message]),
            withProgress: async (_opts, task) => task(),
        },
    };
    const context = { subscriptions: [], globalStorageUri: { fsPath: storage }, asAbsolutePath: x => path.join(scratch, x) };
    t.after(() => context.subscriptions.forEach(item => item.dispose()));
    isolated.registerIsolatedSandboxes(context, { vscode, request: async args => {
        assert.equal(args.root, expected);
        assert.equal((await fs.stat(expected)).mode & 0o777, 0o700);
        operations.push([args.operation, args.argument]);
        return args.operation === 'create' ? { id: ids[1], name: 'Atlas' } : { status: 'running' };
    } });
    await commands.get('rpaSandbox.createIsolatedSandbox')();
    assert.equal(root, expected);
    assert.deepEqual(operations, [
        ['create', 'Atlas'], ['start', ids[1]], ['rpaSandbox.openIsolatedDesktop', ids[1]],
    ]);
});
