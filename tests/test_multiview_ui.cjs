/* Run the production viewer module with a small DOM/RFB harness, without a GUI. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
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
    const source = fs.readFileSync(path.join(__dirname, '../integrations/rpa-mcp/multiview_assets/multiview.js'), 'utf8').replace(/^import RFB[^\n]+\n/, '');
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
