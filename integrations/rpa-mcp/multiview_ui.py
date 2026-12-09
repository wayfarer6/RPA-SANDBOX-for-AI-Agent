"""Browser resources served from the authenticated multi-desktop viewer."""

HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>RPA Sandbox · Multi-View</title><link rel="stylesheet" href="/multiview.css"></head>
<body><header class="top"><div><h1>RPA Sandbox <span>Multi-View</span></h1><p id="hint">Select a desktop to focus and control it. Grid previews are view-only.</p></div><nav><span id="count">Loading desktops</span><button id="refresh">Refresh</button><button id="back" hidden>Back to 2×2</button></nav></header>
<main id="grid" aria-label="Desktop previews"></main><p id="message" role="status"></p>
<footer><button id="previous" disabled>Previous</button><span id="page" aria-live="polite">Page 1 of 1</span><button id="next" disabled>Next</button></footer>
<template id="tile"><article class="tile"><header><h2></h2><div class="actions"><span class="status">Connecting</span><span class="activity" hidden></span><button class="pause" hidden>Pause</button><button class="resume" hidden>Resume</button><button class="abort" hidden>Stop replay</button><a class="toolbar" target="_blank" rel="noopener noreferrer" hidden>Open toolbar</a><button class="editor-recorder" hidden>Open recorder sidebar</button><button class="focus">Focus &amp; control</button></div></header><div class="screen"><div class="viewport"></div><button class="preview" aria-label="Focus desktop"></button><div class="notice" hidden><p></p><label hidden>VNC password <input type="password" autocomplete="off"></label><button class="connect">Reconnect</button></div></div></article></template>
<script type="module" src="/multiview.js"></script></body></html>
"""

CSS = r""":root{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#1e293b;background:#f4f6f9;color-scheme:light}*{box-sizing:border-box}body{margin:0;height:100vh;display:flex;flex-direction:column;overflow:hidden}.top{padding:14px 20px;background:#fff;border-bottom:1px solid #dbe1e8;display:flex;justify-content:space-between;gap:16px;align-items:center}.top h1{font-size:19px;margin:0}.top h1 span{font-weight:450;margin-left:8px;color:#526075}.top p{margin:5px 0 0;color:#64748b;font-size:13px}nav,.actions{display:flex;align-items:center;gap:10px}button,.toolbar{border:1px solid #cbd5e1;background:#fff;border-radius:5px;padding:7px 11px;color:#26364c;font:inherit;font-size:12px;cursor:pointer;text-decoration:none}button:hover,.toolbar:hover{border-color:#3b82f6;background:#eff6ff}button:focus-visible,a:focus-visible{outline:3px solid #2563eb;outline-offset:2px}button:disabled{opacity:.4;cursor:default}#count{font-size:13px;color:#435873;background:#eff4ff;padding:7px 10px;border-radius:5px}#grid{flex:1;min-height:0;padding:12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:12px}.tile{min-width:0;min-height:0;display:flex;flex-direction:column;border:1px solid #d5dde8;border-radius:7px;overflow:hidden;background:#fff}.tile>header{padding:8px 10px;display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px}.tile h2{font-size:13px;font-weight:600;margin:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.status{font-size:11px;background:#eef2f6;border-radius:4px;padding:5px 7px;white-space:nowrap}.status.connected{color:#276434;background:#edf7ed}.status.error{color:#8c341b;background:#fff1e7}.screen{position:relative;flex:1;min-height:0;background:#10141c;overflow:hidden}.viewport{position:absolute;inset:0}.preview{position:absolute;inset:0;border:0;border-radius:0;background:transparent!important;padding:0;width:100%;height:100%}.preview:hover{box-shadow:inset 0 0 0 3px #6299ef}.notice{position:absolute;inset:0;display:flex;flex-direction:column;gap:12px;justify-content:center;align-items:center;background:#18212fe8;color:#e2e8f0;padding:20px;text-align:center;font-size:13px}.notice p{max-width:480px;margin:0}.notice label{display:flex;align-items:center;gap:10px}.notice input{font:inherit;padding:7px;border:1px solid #94a3b8;border-radius:4px}.tile.focused .preview{display:none}.tile.focused{grid-column:1/-1;grid-row:1/-1}.placeholder{border:1px dashed #d5dde8;border-radius:7px;display:grid;place-items:center;color:#718096;font-size:13px}footer{padding:0 20px 12px;display:flex;gap:18px;justify-content:center;align-items:center;font-size:13px}#message{margin:0;text-align:center;color:#8c341b;font-size:13px}#message:not(:empty){padding:10px}[hidden]{display:none!important}@media(max-width:850px){.top{padding:10px}.top p{max-width:350px;font-size:11px}.tile>header{flex-wrap:wrap}.actions{gap:5px}.focus,.toolbar{padding:4px 6px}.top h1{font-size:16px}}
.activity{font-size:11px;padding:5px 7px;background:#edf1fa;border-radius:4px;white-space:nowrap}.activity.attention{color:#92400e;background:#fff1d2}.actions{flex-wrap:wrap;justify-content:flex-end}.tile.focused>header{min-height:48px}
"""

JS = r"""import RFB from '/core/rfb.js';

const $ = id => document.getElementById(id);
const PAGE_SIZE = 4;
let desktops = [], page = 0, focused = null, generation = 0;
let studioFocusChanged = () => {}, studioFocusAllowed = () => true, studioConnectionChanged = () => {};
let canSendInput = view => focused === view.desktop.id;
const viewers = new Map();
const initialFocus = new URLSearchParams(location.hash.slice(1)).get('workspace');

function disconnectAll() {
    generation += 1;
    for (const view of viewers.values()) { view.disposed = true; view.rfb?.disconnect(); }
    viewers.clear();
}
function notice(view, message, password = false) {
    view.notice.hidden = false;
    view.notice.querySelector('p').textContent = message;
    view.notice.querySelector('label').hidden = !password;
    view.notice.querySelector('.connect').textContent = password ? 'Connect' : 'Reconnect';
    view.needsPassword = password;
}
function state(view, text, kind = '') {
    view.status.textContent = text;
    view.status.className = `status ${kind}`;
}
async function connect(view, suppliedPassword) {
    const current = generation;
    view.rfb?.disconnect();
    view.notice.hidden = true;
    state(view, 'Connecting');
    let password = suppliedPassword;
    if (password === undefined) {
        try {
            const response = await fetch(`/api/credentials?id=${encodeURIComponent(view.desktop.id)}`, {headers: {'X-RPA-Viewer': '1'}});
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Credentials unavailable.');
            password = result.password;
        } catch (error) {
            if (current !== generation || view.disposed) return;
            state(view, 'Needs credentials', 'error');
            notice(view, error.message, true);
            return;
        }
    }
    if (current !== generation || view.disposed) return;
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    let rfb;
    try {
        rfb = new RFB(view.viewport, `${protocol}//${location.host}/ws?id=${encodeURIComponent(view.desktop.id)}`, {credentials: {password}, shared: true});
    } catch (error) {
        state(view, 'Unavailable', 'error');
        notice(view, error.message);
        return;
    }
    view.rfb = rfb;
    view.sessionPassword = password;
    rfb.scaleViewport = true;
    rfb.resizeSession = false;
    rfb.viewOnly = !canSendInput(view);
    rfb.showDotCursor = true;
    rfb.addEventListener('connect', () => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, canSendInput(view) ? 'Control enabled' : 'Connected', 'connected');
        studioConnectionChanged(view);
        view.notice.hidden = true;
    });
    rfb.addEventListener('disconnect', event => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, 'Disconnected', 'error');
        studioConnectionChanged(view);
        notice(view, event.detail.clean ? 'The desktop connection closed.' : 'The desktop is unavailable. Check that its container or VNC server is running.');
    });
    rfb.addEventListener('credentialsrequired', () => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, 'Password required', 'error');
        notice(view, 'Enter the password for this desktop.', true);
    });
    rfb.addEventListener('securityfailure', () => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, 'Authentication failed', 'error');
        notice(view, 'VNC authentication failed. Check the password for this desktop.', true);
    });
}
function focusDesktop(id) {
    if (!studioFocusAllowed(id)) return;
    focused = id;
    for (const [key, view] of viewers) {
        view.tile.hidden = Boolean(id && key !== id);
        view.tile.classList.toggle('focused', key === id);
        view.focusButton.hidden = key === id;
        const recorder = view.tile.querySelector('.editor-recorder');
        if (recorder) recorder.hidden = key !== id || !view.desktop.editor_recorder;
        if (view.rfb) view.rfb.viewOnly = !canSendInput(view);
        updateActivity(view);
        if (view.status.classList.contains('connected')) state(view, canSendInput(view) ? 'Control enabled' : 'Connected', 'connected');
    }
    document.querySelectorAll('.placeholder').forEach(node => { node.hidden = Boolean(id); });
    $('back').hidden = !id;
    $('hint').textContent = id ? 'Only the focused desktop receives your mouse and keyboard input.' : 'Select a desktop to focus and control it. Grid previews are view-only.';
    navigation();
    studioFocusChanged();
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
}
function navigation() {
    const pages = Math.max(1, Math.ceil(desktops.length / PAGE_SIZE));
    $('page').textContent = `Page ${page + 1} of ${pages}`;
    $('previous').disabled = Boolean(focused) || page === 0;
    $('next').disabled = Boolean(focused) || page + 1 >= pages;
    $('count').textContent = `${desktops.length} desktop${desktops.length === 1 ? '' : 's'}`;
}
async function updateActivity(view) {
    if (view.disposed || view.polling) return;
    view.polling = true;
    try {
        const response = await fetch(`/api/state?id=${encodeURIComponent(view.desktop.id)}`);
        const data = await response.json();
        if (view.disposed) return;
        const activity = view.tile.querySelector('.activity');
        activity.hidden = !data.available;
        activity.textContent = data.handover ? 'OCR needs intervention' : data.paused ? 'Replay paused' : data.replaying ? 'Replaying' : data.recording ? 'Recording' : 'Idle';
        activity.classList.toggle('attention', Boolean(data.handover || data.paused));
        const selected = focused === view.desktop.id;
        view.tile.querySelector('.pause').hidden = !selected || !data.replaying || data.paused;
        view.tile.querySelector('.resume').hidden = !selected || !data.paused;
        view.tile.querySelector('.abort').hidden = !selected || !data.replaying;
    } catch {
        if (!view.disposed) {
            view.tile.querySelector('.activity').hidden = true;
            for (const action of ['pause', 'resume', 'abort']) view.tile.querySelector(`.${action}`).hidden = true;
        }
    }
    finally { view.polling = false; }
}
async function control(view, action) {
    try {
        const response = await fetch('/api/control', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-RPA-Viewer': '1'}, body: JSON.stringify({id: view.desktop.id, action})});
        const data = await response.json();
        if (!response.ok || data.available === false) throw new Error(data.error || 'Open this desktop recorder to control replay.');
        await updateActivity(view);
    } catch (error) { $('message').textContent = error.message; }
}
function render() {
    disconnectAll();
    $('grid').replaceChildren();
    const visible = desktops.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
    for (const [offset, desktop] of visible.entries()) {
        const tile = $('tile').content.firstElementChild.cloneNode(true);
        tile.querySelector('h2').textContent = `#${desktop.number || page * PAGE_SIZE + offset + 1} ${desktop.name} · ${desktop.host}:${desktop.port}`;
        const view = {desktop, tile, viewport: tile.querySelector('.viewport'), status: tile.querySelector('.status'), notice: tile.querySelector('.notice'), focusButton: tile.querySelector('.focus'), rfb: null, disposed: false};
        for (const action of ['pause', 'resume', 'abort']) tile.querySelector(`.${action}`).addEventListener('click', () => control(view, action));
        const recorder = tile.querySelector('.editor-recorder');
        recorder?.addEventListener('click', async () => {
            recorder.disabled = true;
            try {
                const response = await fetch('/api/editor-recorder', {
                    method: 'POST', headers: {'Content-Type': 'application/json', 'X-RPA-Viewer': '1'},
                    body: JSON.stringify({id: desktop.id}),
                });
                if (!response.ok) throw new Error('Could not open the RPA recorder sidebar in VSCodium.');
            } catch (error) {
                $('message').textContent = error.message;
            } finally {
                recorder.disabled = false;
            }
        });
        const toolbar = tile.querySelector('.toolbar');
        if (desktop.web_url) {
            try {
                const url = new URL(desktop.web_url);
                if (url.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
                    toolbar.href = url.href; toolbar.hidden = false;
                }
            } catch { /* Invalid workspace descriptor is not a navigable link. */ }
        }
        tile.querySelector('.preview').addEventListener('click', () => focusDesktop(desktop.id));
        tile.querySelector('.preview').setAttribute('aria-label', `Focus and control ${desktop.name}`);
        view.focusButton.addEventListener('click', () => focusDesktop(desktop.id));
        tile.querySelector('.connect').addEventListener('click', () => {
            const input = tile.querySelector('input');
            const password = view.needsPassword ? input.value : undefined;
            input.value = '';
            connect(view, password);
        });
        tile.querySelector('input').addEventListener('keydown', event => {
            if (event.key === 'Enter') tile.querySelector('.connect').click();
        });
        viewers.set(desktop.id, view);
        $('grid').append(tile);
        connect(view);
        updateActivity(view);
    }
    for (let i = visible.length; i < PAGE_SIZE; i += 1) {
        const empty = document.createElement('div');
        empty.className = 'placeholder'; empty.textContent = 'No desktop in this slot';
        $('grid').append(empty);
    }
    focusDesktop(focused && visible.some(item => item.id === focused) ? focused : null);
}
async function refresh(first = false) {
    if (!studioFocusAllowed(null)) return;
    $('refresh').disabled = true;
    $('message').textContent = '';
    try {
        const response = await fetch('/api/desktops');
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || 'Could not load desktops.');
        desktops = payload.desktops;
        const wanted = first ? initialFocus : focused;
        const index = desktops.findIndex(item => item.id === wanted);
        if (index >= 0) { page = Math.floor(index / PAGE_SIZE); focused = wanted; }
        else { page = Math.min(page, Math.max(0, Math.ceil(desktops.length / PAGE_SIZE) - 1)); focused = null; }
        if (!desktops.length) $('message').textContent = 'Add a workspace and start its desktop, then refresh this view.';
        render();
    } catch (error) { $('message').textContent = error.message; }
    finally { $('refresh').disabled = false; }
}
$('refresh').addEventListener('click', () => refresh());
$('back').addEventListener('click', () => focusDesktop(null));
$('previous').addEventListener('click', () => { if (page > 0 && !focused) { page -= 1; render(); } });
$('next').addEventListener('click', () => { if ((page + 1) * PAGE_SIZE < desktops.length && !focused) { page += 1; render(); } });
window.addEventListener('beforeunload', disconnectAll);
setInterval(() => { for (const view of viewers.values()) updateActivity(view); }, 2000);
refresh(true);
"""
