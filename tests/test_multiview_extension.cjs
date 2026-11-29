const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { EventEmitter } = require('node:events');
const { PassThrough } = require('node:stream');

function harness(responses = []) {
    const registered = new Map();
    const children = [];
    const opened = [];
    const errors = [];
    const catalog = [{ id: 'workspace-one', path: '/workspace/one', python: '/workspace/one/.venv/bin/python', env: {} },
        { id: 'workspace-two', path: '/workspace/two', python: '/workspace/two/.venv/bin/python', env: {} }];
    const vscode = {
        commands: { registerCommand(name, fn) { registered.set(name, fn); return { dispose() {} }; } },
        Uri: { file: fsPath => ({ fsPath }), parse: value => value },
        env: { asExternalUri: async value => value, openExternal: async value => { opened.push(value); return true; } },
        window: { showInformationMessage: async () => {}, showErrorMessage: async message => errors.push(message) },
    };
    function spawn(command, args, options) {
        const child = new EventEmitter();
        child.stdin = new PassThrough(); child.stdout = new PassThrough(); child.stderr = new PassThrough();
        child.killed = false; child.kill = () => { child.killed = true; };
        child.writes = [];
        child.stdin.on('data', chunk => {
            child.writes.push(JSON.parse(chunk.toString()));
            if (child.writes.length === 1) process.nextTick(() => child.stdout.write(JSON.stringify(responses.shift() || { url: 'http://127.0.0.1:12345/session/local-token', port: 12345 }) + '\n'));
        });
        children.push({ child, command, args, options });
        return child;
    }
    const module = { exports: {} };
    const stubs = {
        vscode,
        'node:child_process': { spawn },
        './workspaces': { workspaceCatalog: async () => structuredClone(catalog) },
        './setup': { workspaceVncConfig: async uri => uri, vncPassword: async (_context, _python, config) => `secret:${config.fsPath}` },
    };
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../integrations/rpa-mcp/multiview.js'), 'utf8'), {
        module, require: name => stubs[name] || require(name), URL, process, setTimeout, clearTimeout,
    });
    const context = { subscriptions: [], asAbsolutePath: name => '/extension/' + name };
    module.exports.registerMultiView(context);
    return { ...module.exports, registered, children, opened, errors, context };
}

test('multi-view passes scoped credentials only over stdin and reuses its service', async () => {
    const h = harness();
    await h.registered.get('rpaSandbox.openMultiView')();
    assert.equal(h.children.length, 1);
    const launched = h.children[0];
    assert.equal(launched.command, '/workspace/one/.venv/bin/python');
    assert.deepEqual(Array.from(launched.args), ['/extension/server/multiview.py', '--catalog-stdin']);
    assert.equal(launched.child.writes[0][0].env.RPA_SESSION_VNC_PASSWORD, 'secret:/workspace/one');
    assert.equal(launched.child.writes[0][1].env.RPA_SESSION_VNC_PASSWORD, 'secret:/workspace/two');
    assert.equal(JSON.stringify(launched.options.env).includes('secret:/workspace'), false);
    await h.registered.get('rpaSandbox.openMultiView')('/workspace/two');
    assert.equal(h.children.length, 1);
    assert.equal(h.children[0].child.writes.length, 2);
    assert.equal(h.opened[1], 'http://127.0.0.1:12345/session/local-token#workspace=workspace-two');
    assert.deepEqual(h.errors, []);
    for (const item of h.context.subscriptions) item.dispose();
    assert.equal(launched.child.killed, true);
});

test('startup URLs cannot send users or credentials to another host', () => {
    const h = harness();
    for (const url of ['https://example.com/', 'file:///tmp/view', 'http://user:pw@127.0.0.1:1234/', 'http://localhost:1234/', 'http://127.0.0.1/']) {
        assert.throws(() => h.validateViewerUrl(url));
    }
    assert.equal(h.validateViewerUrl('http://127.0.0.1:12345/session/token'), 'http://127.0.0.1:12345/session/token');
});

test('sidebar and command palette declare multi-view with packaged assets', () => {
    const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../integrations/rpa-mcp/package.json')));
    assert.equal(manifest.contributes.commands.filter(item => item.command === 'rpaSandbox.openMultiView').length, 1);
    assert.ok(manifest.contributes.menus['view/title'].some(item => item.command === 'rpaSandbox.openMultiView'));
    assert.ok(manifest.files.includes('multiview.js'));
    assert.ok(manifest.files.includes('server/multiview_assets/**'));
});


test('a stopped backend and a broken stdin channel can be reopened', async () => {
    const h = harness();
    const open = h.registered.get('rpaSandbox.openMultiView');
    await open();
    h.children[0].child.emit('exit', 0);
    await open();
    assert.equal(h.children.length, 2);
    h.children[1].child.stdin.emit('error', new Error('EPIPE'));
    assert.equal(h.children[1].child.killed, true);
    await open('/workspace/one');
    assert.equal(h.children.length, 3);
    assert.match(h.opened.at(-1), /#workspace=workspace-one$/);
    assert.deepEqual(h.errors, []);
    for (const item of h.context.subscriptions) item.dispose();
});

test('a failed startup is cleaned up and retry does not reuse a stale URL', async () => {
    const h = harness([{ url: 'https://example.com/session/sensitive-token' }]);
    const open = h.registered.get('rpaSandbox.openMultiView');
    await open();
    assert.equal(h.children[0].child.killed, true);
    assert.equal(h.opened.length, 0);
    assert.equal(h.errors.length, 1);
    assert.equal(h.errors[0].includes('sensitive-token'), false);
    await open();
    assert.equal(h.children.length, 2);
    assert.equal(h.opened.length, 1);
    for (const item of h.context.subscriptions) item.dispose();
});
