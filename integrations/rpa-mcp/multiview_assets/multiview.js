import RFB from '/core/rfb.js';

const $ = id => document.getElementById(id);
const PAGE_SIZE = 4;
let desktops = [], page = 0, focused = null, generation = 0;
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
    rfb.scaleViewport = true;
    rfb.resizeSession = false;
    rfb.viewOnly = focused !== view.desktop.id;
    rfb.showDotCursor = true;
    rfb.addEventListener('connect', () => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, focused === view.desktop.id ? 'Control enabled' : 'Connected', 'connected');
        view.notice.hidden = true;
    });
    rfb.addEventListener('disconnect', event => {
        if (view.rfb !== rfb || view.disposed) return;
        state(view, 'Disconnected', 'error');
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
    focused = id;
    for (const [key, view] of viewers) {
        view.tile.hidden = Boolean(id && key !== id);
        view.tile.classList.toggle('focused', key === id);
        view.focusButton.hidden = key === id;
        if (view.rfb) view.rfb.viewOnly = key !== id;
        updateActivity(view);
        if (view.status.classList.contains('connected')) state(view, key === id ? 'Control enabled' : 'Connected', 'connected');
    }
    document.querySelectorAll('.placeholder').forEach(node => { node.hidden = Boolean(id); });
    $('back').hidden = !id;
    $('hint').textContent = id ? 'Only the focused desktop receives your mouse and keyboard input.' : 'Select a desktop to focus and control it. Grid previews are view-only.';
    navigation();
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
