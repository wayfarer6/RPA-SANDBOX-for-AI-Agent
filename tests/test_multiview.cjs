{
const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { EventEmitter } = require('node:events');
const { PassThrough } = require('node:stream');
const { createHash } = require('node:crypto');
const workspacePath = name => path.resolve('/workspace', name);
const interpreterPath = name => path.join(workspacePath(name), '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const workspaceId = name => createHash('sha256').update(workspacePath(name)).digest('hex').slice(0, 16);

function harness(responses = [], { privateDesktops = [], choose, integrated = false, trusted = true, hiddenWorkspace } = {}) {
    const registered = new Map();
    const children = [];
    const opened = [];
    const errors = [];
    const integratedCalls = [];
    const vscode = {
        workspace: {
            isTrusted: trusted,
            workspaceFolders: ['one', 'two'].map(name => ({ name, uri: { fsPath: workspacePath(name) } })),
            getConfiguration: (_, uri) => ({ get: key => key === 'showWorkspaceVnc'
                && hiddenWorkspace && uri.fsPath === workspacePath(hiddenWorkspace) ? false : undefined }),
        },
        commands: { getCommands: async () => integrated ? ["workbench.action.browser.open"] : [],
            executeCommand: async (...args) => integratedCalls.push(args),
            registerCommand(name, fn) { registered.set(name, fn); return { dispose() {} }; } },
        Uri: { joinPath: (uri,...segments) => ({fsPath:path.join(uri.fsPath,...segments)}), file: fsPath => ({ fsPath }), parse: value => value },
        env: { asExternalUri: async value => value, openExternal: async value => { opened.push(value); return true; } },
        window: { showQuickPick: async (items, opts) => choose?.(items, opts), showInformationMessage: async () => {}, showErrorMessage: async message => errors.push(message) },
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
        'node:child_process': { spawn, execFile: (_name,_args,_opts,cb) => cb(null,'','') },
        'node:fs/promises': { realpath: async value => value, mkdir: async () => {} },
        './isolated_sandboxes': { localDesktopCatalog: async () => privateDesktops },
        './setup': {
            pythonCommand: uri => path.join(uri.fsPath, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python'),
            workspaceVncConfig: async uri => ({ fsPath: uri.fsPath, get: key => key === 'vncHost' ? '127.0.0.1' : 5900 }),
            vncPassword: async (_context, _python, config) => `secret:${config.fsPath}`,
        },
    };
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../integrations/rpa-mcp/workspaces.js'), 'utf8'), {
        module, require: name => stubs[name] || require(name), URL, process, setTimeout, clearTimeout,
    });
    const context = { globalStorageUri:{fsPath:workspacePath("storage")}, subscriptions: [], asAbsolutePath: name => path.resolve('/extension', name) };
    module.exports.registerMultiView(context);
    return { ...module.exports, registered, children, opened, errors, context, integratedCalls };
}

test('multi-view passes scoped credentials only over stdin and reuses its service', async () => {
    const h = harness();
    await h.registered.get('rpaSandbox.openMultiView')();
    assert.equal(h.children.length, 1);
    const launched = h.children[0];
    assert.equal(launched.command, interpreterPath('one'));
    assert.deepEqual(Array.from(launched.args), [path.resolve('/extension/server/multiview.py'), '--catalog-stdin']);
    assert.equal(launched.child.writes[0][0].env.RPA_SESSION_VNC_PASSWORD, 'secret:' + workspacePath('one'));
    assert.equal(launched.child.writes[0][1].env.RPA_SESSION_VNC_PASSWORD, 'secret:' + workspacePath('two'));
    assert.equal(Object.values(launched.options.env).includes('secret:' + workspacePath('one')), false);
    assert.equal(Object.values(launched.options.env).includes('secret:' + workspacePath('two')), false);
    await h.registered.get('rpaSandbox.openMultiView')(workspacePath('two'));
    assert.equal(h.children.length, 1);
    assert.equal(h.children[0].child.writes.length, 2);
    assert.equal(h.opened[1], 'http://127.0.0.1:12345/session/local-token#workspace=' + workspaceId('two'));
    assert.deepEqual(h.errors, []);
    for (const item of h.context.subscriptions) item.dispose();
    assert.equal(launched.child.killed, true);
});

test('hiding a workspace VNC target keeps it out of the viewer catalog', async () => {
    const h = harness([], { hiddenWorkspace: 'one' });
    await h.registered.get('rpaSandbox.openMultiView')();
    assert.deepEqual(Array.from(h.children[0].child.writes[0], item => item.name), ['two']);
    assert.equal((await h.workspaceCatalog()).length, 2);
    for (const item of h.context.subscriptions) item.dispose();
});

test('startup URLs cannot send users or credentials to another host', async () => {
    for (const url of ['https://example.com/', 'file:///tmp/view', 'http://user:pw@127.0.0.1:1234/', 'http://localhost:1234/', 'http://127.0.0.1/']) {
        const h = harness([{ url }]);
        await h.registered.get('rpaSandbox.openMultiView')();
        assert.equal(h.opened.length, 0);
        assert.equal(h.errors.length, 1);
        for (const item of h.context.subscriptions) item.dispose();
    }
});

test('sidebar and command palette declare multi-view with packaged assets', () => {
    const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, '../integrations/rpa-mcp/package.json')));
    assert.equal(manifest.contributes.commands.filter(item => item.command === 'rpaSandbox.openMultiView').length, 1);
    assert.ok(manifest.contributes.menus['view/title'].some(item => item.command === 'rpaSandbox.selectMultiView'
        && item.when === 'view == rpaSandbox.isolatedSandboxes'));
    assert.ok(manifest.files.includes('workspaces.js'));
    assert.ok(manifest.files.includes('server/*.py'));
    assert.equal(manifest.files.includes('multiview.js'), false);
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
    await open(workspacePath('one'));
    assert.equal(h.children.length, 3);
    assert.ok(h.opened.at(-1).endsWith('#workspace=' + workspaceId('one')));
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

test('chooses only the requested desktops and opens the Integrated Browser editor tab', async t => {
    const privateDesktop = { id: 'atlas', name: 'Atlas', python: '/usr/bin/python3',
        path: '/private/sandbox', host: '127.0.0.1', port: 5901 };
    const h = harness([{ url: 'http://127.0.0.1:12345/session/first' }, { url: 'http://127.0.0.1:12346/session/second' }], {
        privateDesktops: [privateDesktop], choose: items => items.filter(item => item.id === 'atlas'), integrated: true,
    });
    t.after(() => h.context.subscriptions.forEach(item => item.dispose()));
    await h.registered.get('rpaSandbox.openMultiView')();
    await h.registered.get('rpaSandbox.selectMultiView')();
    assert.equal(h.children.length, 2);
    assert.deepEqual(h.children[0].child.writes[0].map(item => item.name), ['one', 'two']);
    assert.deepEqual(h.children[1].child.writes[0], [{ ...privateDesktop, editor_recorder: true }]);
    assert.equal(h.opened.length, 0);
    assert.deepEqual(h.integratedCalls, [
        ['workbench.action.browser.open', 'http://127.0.0.1:12345/session/first'],
        ['workbench.action.browser.open', 'http://127.0.0.1:12346/session/second'],
    ]);
    await h.registered.get('rpaSandbox.openMultiView')({ desktopId: 'atlas' });
    assert.match(h.integratedCalls[2][1], /#workspace=atlas$/);
    assert.equal(h.children[0].child.writes.length, 1);
});


test('studio opens in Integrated Browser without falling back or replacing legacy multi-view', async () => {
    const h = harness([], { integrated:true, choose: items => items[0] });
    await h.registered.get('rpaSandbox.openRecorderStudio')();
    assert.equal(h.children.length, 1);
    assert.equal(h.children[0].args.at(-1), '--studio-stdin');
    const request=h.children[0].child.writes[0];
    assert.equal(request.vscode, true);
    assert.equal(request.entries.length, 2);
    assert.equal(request.library, path.join(workspacePath('one'), 'sample-rpa'));
    assert.equal(request.entries[0].env.RPA_SESSION_VNC_PASSWORD, 'secret:' + workspacePath('one'));
    assert.deepEqual(h.integratedCalls[0], ['workbench.action.browser.open','http://127.0.0.1:12345/session/local-token']);
    assert.deepEqual(h.opened, []);
    assert.deepEqual(h.errors, []);
    await h.registered.get('rpaSandbox.toggleRecorderStudioFullScreen')();
    assert.deepEqual(h.integratedCalls[1], ['workbench.action.toggleFullScreen']);
    for (const item of h.context.subscriptions) item.dispose();
});

test('studio fails closed in untrusted windows or without Integrated Browser', async () => {
    for (const opts of [{integrated:true,trusted:false},{integrated:false}]) {
        const h=harness([], opts);
        await h.registered.get('rpaSandbox.openRecorderStudio')();
        assert.equal(h.children.length,0);
        assert.equal(h.errors.length,1);
        assert.deepEqual(h.opened, []);
    }
});

}

{
/* Run the production viewer module with a small DOM/RFB harness, without a GUI. */
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');

class Element {
    constructor(className = '') { this.className = className; this.hidden = false; this.children = []; this.listeners = {}; this.textContent = ''; this.disabled = false; }
    append(child) { this.children.push(child); }
    replaceChildren(...children) { this.children = children; }
    addEventListener(name, callback) { this.listeners[name] = callback; }
    setAttribute() {}
    click() { return this.listeners.click?.({}); }
    get classList() {
        const self = this;
        return {
            contains(value) { return self.className.split(' ').includes(value); },
            toggle(value, enabled) { const all = new Set(self.className.split(' ').filter(Boolean)); enabled ? all.add(value) : all.delete(value); self.className = [...all].join(' '); },
        };
    }
}
function tile() {
    const root = new Element('tile');
    const selectors = ['h2', '.viewport', '.status', '.notice', '.focus', '.toolbar', '.preview', '.connect', 'input', '.activity', '.pause', '.resume', '.abort'];
    root.nodes = Object.fromEntries(selectors.map(selector => [selector, new Element(selector.replace('.', ''))]));
    root.querySelector = selector => root.nodes[selector];
    const noticeNodes = {p: new Element(), label: new Element(), '.connect': root.nodes['.connect']};
    root.nodes['.notice'].querySelector = selector => noticeNodes[selector];
    return root;
}
function harness(count = 5) {
    const elements = Object.fromEntries(['grid', 'message', 'refresh', 'back', 'hint', 'previous', 'next', 'page', 'count'].map(id => [id, new Element()]));
    elements.tile = {content: {firstElementChild: {cloneNode: tile}}};
    const instances = [];
    class RFB {
        constructor(viewport, url) { this.url = url; this.listeners = {}; this.disconnects = 0; instances.push(this); }
        addEventListener(name, callback) { this.listeners[name] = callback; if (name === 'connect') callback(); }
        disconnect() { this.disconnects += 1; this.listeners.disconnect?.({detail: {clean: true}}); }
    }
    const desktops = Array.from({length: count}, (_, index) => ({id: `desktop-${index + 1}`, name: `Desktop ${index + 1}`, host: '127.0.0.1', port: 5901 + index}));
    const context = vm.createContext({
        RFB, console, URL, URLSearchParams, Event: class {},
        location: {hash: '', protocol: 'http:', host: '127.0.0.1:12345'},
        document: {getElementById: id => elements[id], createElement: () => new Element(), querySelectorAll: selector => elements.grid.children.filter(node => selector === '.placeholder' && node.className === 'placeholder')},
        window: {addEventListener() {}, dispatchEvent() {}}, requestAnimationFrame: callback => callback(), setInterval() {},
        fetch: async url => ({ok: true, json: async () => url === '/api/desktops' ? {desktops} : url.startsWith('/api/credentials') ? {password: ''} : {available: false}}),
    });
    const source = execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-c', 'import sys; sys.path.insert(0, sys.argv[1]); from multiview_ui import JS; print(JS)', path.join(__dirname, '../integrations/rpa-mcp')], {encoding: 'utf8'}).replace(/^import RFB[^\n]+\n/, '');
    vm.runInContext(source, context);
    return {elements, instances, context};
}
const settled = () => new Promise(resolve => setImmediate(resolve));

test('five desktops use pages of four and one; off-page VNC connections disconnect', async () => {
    const app = harness();
    await settled();
    assert.equal(app.instances.length, 4);
    assert.equal(app.elements.page.textContent, 'Page 1 of 2');
    assert.equal(app.elements.previous.disabled, true);
    assert.equal(app.elements.next.disabled, false);
    app.elements.next.click();
    await settled();
    assert.equal(app.instances.length, 5);
    assert.ok(app.instances.slice(0, 4).every(rfb => rfb.disconnects === 1));
    assert.ok(app.instances[4].url.endsWith('id=desktop-5'));
    assert.equal(app.elements.grid.children.filter(node => node.className === 'placeholder').length, 3);
    assert.equal(app.elements.page.textContent, 'Page 2 of 2');
    assert.equal(app.elements.next.disabled, true);
    app.elements.previous.click();
    await settled();
    assert.equal(app.instances[4].disconnects, 1);
    assert.equal(app.instances.length, 9);
    assert.equal(app.elements.page.textContent, 'Page 1 of 2');
});

test('focus enables input only for selected desktop and Back restores view-only grid', async () => {
    const app = harness();
    await settled();
    assert.ok(app.instances.every(rfb => rfb.viewOnly));
    const second = app.elements.grid.children[1];
    second.querySelector('.preview').click();
    assert.deepEqual(app.instances.map(rfb => rfb.viewOnly), [true, false, true, true]);
    assert.deepEqual(app.elements.grid.children.map(node => node.hidden), [true, false, true, true]);
    assert.equal(app.elements.back.hidden, false);
    assert.equal(app.elements.next.disabled, true);
    assert.equal(app.instances.length, 4, 'focus must reuse existing VNC streams');
    app.elements.back.click();
    assert.ok(app.instances.every(rfb => rfb.viewOnly));
    assert.ok(app.elements.grid.children.every(node => !node.hidden));
    assert.equal(app.elements.back.hidden, true);
    assert.equal(app.elements.next.disabled, false);
});

test('zero desktops and exactly four desktops do not enable phantom pages', async () => {
    for (const count of [0, 4]) {
        const app = harness(count);
        await settled();
        assert.equal(app.elements.page.textContent, 'Page 1 of 1');
        assert.equal(app.elements.next.disabled, true);
        assert.equal(app.elements.previous.disabled, true);
        assert.equal(app.instances.length, count);
    }
});
}
