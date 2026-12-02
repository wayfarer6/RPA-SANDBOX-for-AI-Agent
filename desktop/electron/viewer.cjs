/** Spawn only the bundled Tk-free recorder and constrain its Electron viewer to its own loopback origin. */
const { spawn } = require('node:child_process');
const readline = require('node:readline');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { viewerAddress } = require('./workspace.cjs');

function manager(BrowserWindow, interpreter, engine, resources) {
    let session = null;
    function stop() {
        if (!session) return;
        session.child.stdin.end();
        const current = session;
        setTimeout(() => { if (session === current) current.child.kill(); }, 13000).unref();
    }
    async function open(parent, directory, target, mode, password, settled) {
        if (session) {
            if (session.viewer && !session.viewer.isDestroyed()) {
                session.viewer.show();
                session.viewer.focus();
                return;
            }
            throw Error('A recorder session is already starting or closing.');
        }
        const safe = Object.fromEntries(Object.entries(process.env).filter(([key]) =>
            /^(HOME|TMPDIR|TMP|TEMP|SystemRoot|WINDIR|USERPROFILE|LOCALAPPDATA|LANG|LC_ALL|PATH)$/i.test(key)));
        const child = spawn(interpreter, ['-I', '-B', '-c',
            'import runpy,sys; from pathlib import Path; p=Path(sys.argv.pop(1)); sys.path.insert(0,str(p.parent)); runpy.run_path(str(p),run_name="__main__")',
            path.join(engine, 'record.py')], {
            env: { ...safe, PYTHONDONTWRITEBYTECODE: '1', VNC_PASSWORD: password, RPA_VISION_CACHE: path.join(resources, 'vision-cache') },
            cwd: directory, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true,
        });
        const current = { child, viewer: null, outcome: null };
        session = current;
        child.stderr.resume(); // Backend diagnostics are not inserted into the UI.
        const lines = readline.createInterface({ input: child.stdout });
        const address = await new Promise((resolve, reject) => {
            let ready = false;
            const timer = setTimeout(() => fail('The recorder did not start. Check the bundled viewer and VNC connection.'), 30000);
            function fail(message) {
                clearTimeout(timer);
                reject(Error(message));
                if (!ready) child.kill();
            }
            child.on('error', () => fail('Could not launch the bundled recorder.'));
            child.stdin.on('error', () => { if (!ready) fail('Could not send the desktop settings to the recorder.'); });
            child.on('close', code => {
                clearTimeout(timer);
                lines.close();
                if (session === current) session = null;
                if (current.viewer && !current.viewer.isDestroyed()) current.viewer.close();
                if (ready) settled(current.outcome || { status: code === 0 ? 'closed' : 'error' });
                if (!ready) reject(Error('The recorder stopped before opening. Check the bundled viewer and VNC connection.'));
            });
            lines.on('line', line => {
                if (line.length > 12000 || !line.startsWith('{')) return;
                let data;
                try { data = JSON.parse(line); } catch { return; }
                if (data.event === 'started' && !ready) {
                    try {
                        const url = viewerAddress(data.url);
                        ready = true;
                        clearTimeout(timer);
                        resolve(url);
                    } catch { fail('The recorder did not return a valid local viewer address.'); }
                } else if (data.event === 'saved' && typeof data.workflow === 'string' && /^\d{4}(?:-\d{2}){5}$/.test(data.workflow)) {
                    current.outcome = { status: 'saved', workflow: data.workflow };
                } else if (data.event === 'error' && !ready) fail('The recorder could not start. Check the bundled viewer and VNC connection.');
            });
            child.stdin.write(JSON.stringify({ directory, host: target.host, port: target.port,
                mode, browser: true, ocr_optional: true, metadata: { title: 'Desktop recording' } }) + '\n');
        });
        if (session !== current) throw Error('The recorder finished before its viewer was opened.');
        const browser = new BrowserWindow({
            width: 1120, height: 760, parent, title: 'RPA Sandbox · Desktop Viewer',
            webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false,
                webSecurity: true, partition: 'rpa-viewer-' + randomUUID() },
        });
        current.viewer = browser;
        browser.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
        browser.webContents.session.setPermissionRequestHandler((_w, _p, callback) => callback(false));
        function restrict(event, url) {
            try {
                if (new URL(url).origin === address.origin) return;
            } catch { /* Block malformed navigation. */ }
            event.preventDefault();
        }
        browser.webContents.on('will-navigate', restrict);
        browser.webContents.on('will-redirect', restrict);
        browser.on('closed', () => { if (session === current) stop(); });
        try { await browser.loadURL(address.href); }
        catch { browser.destroy(); stop(); throw Error('The local viewer did not load.'); }
    }
    return { open, stop, active: () => Boolean(session) };
}
module.exports = { manager };
