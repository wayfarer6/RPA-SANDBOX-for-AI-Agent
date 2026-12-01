const { app, BrowserWindow, dialog, ipcMain, nativeImage, clipboard } = require('electron');
const { execFile } = require('node:child_process');
const fs = require('node:fs/promises');
const { existsSync } = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { target, probeVnc, profile } = require('./workspace.cjs');
const { manager } = require('./viewer.cjs');

const smokeMode = process.env.RPA_ELECTRON_TEST_PROFILE && process.argv.includes('--collection-smoke') &&
    (!app.isPackaged || process.env.RPA_ELECTRON_PACKAGED_SMOKE === '1');
const renderer = path.resolve(__dirname, 'renderer/index.html');
const trustedUrl = pathToFileURL(renderer).href;
const pythonLocation = process.platform === 'win32' ? 'python/python.exe' : 'python/bin/python3';
const inBundle = existsSync(path.join(process.resourcesPath, pythonLocation));
const resources = inBundle || app.isPackaged ? process.resourcesPath :
    (process.env.RPA_ELECTRON_RESOURCES || path.join(__dirname, 'prototype-resources'));
const interpreter = path.join(resources, pythonLocation);
const engine = path.join(resources, 'rpa');
const libraryOps = new Set(['catalog', 'recordings', 'new-folder', 'rename-folder', 'delete-folder', 'move-collection',
    'new-collection', 'edit-collection', 'delete-collection', 'icon', 'add-members', 'remove-members', 'history']);
let win;
let root;
let state = { directory: '', desktop: null }, lastCheck = null, store;
let writes = Promise.resolve();
const viewer = manager(BrowserWindow, interpreter, engine, resources);
function persist(change) {
    const pending = writes.then(async () => { state = await store.save({ ...state, ...change }); });
    writes = pending.catch(() => {});
    return pending;
}

function senderIsApp(event) {
    if (!win || event.sender !== win.webContents || !event.senderFrame ||
        event.senderFrame !== win.webContents.mainFrame || event.senderFrame.url !== trustedUrl) {
        throw new Error('This action is only available inside RPA Sandbox.');
    }
}

function backend(op, args = {}) {
    if (!root) throw new Error('Choose a recording folder first.');
    const payload = JSON.stringify({ op, args });
    if (Buffer.byteLength(payload) > 256 * 1024) throw new Error('This request is too large.');
    const inherited = Object.fromEntries(Object.entries(process.env).filter(([key]) =>
        /^(HOME|TMPDIR|TMP|TEMP|SystemRoot|WINDIR|LOCALAPPDATA|USERPROFILE|PATH|LANG|LC_ALL)$/i.test(key)));
    if (smokeMode) inherited.PATH = '';
    const bridge = app.isPackaged && __dirname.includes('.asar') ? path.join(engine, 'library_bridge.py')
        : path.join(__dirname, 'library_bridge.py');
    return new Promise((resolve, reject) => {
        const child = execFile(interpreter, ['-I', bridge, root],
            { env: { ...inherited, RPA_ELECTRON_ENGINE: engine }, timeout: 16000, maxBuffer: 6 * 1024 * 1024, windowsHide: true },
            (error, stdout) => {
                if (error) return reject(new Error('The bundled library service could not run. Check the app resources.'));
                try {
                    const answer = JSON.parse(stdout);
                    if (answer.error) return reject(new Error(answer.error));
                    resolve(answer.result);
                } catch {
                    reject(new Error('The library service returned an invalid response.'));
                }
            });
        child.stdin.on('error', () => {});
        child.stdin.end(payload);
    });
}

async function openDemo() {
    root = path.join(app.getPath('userData'), 'prototype-library');
    await fs.mkdir(root, { recursive: true, mode: 0o700 });
    const marker = path.join(root, '.prototype-created');
    try { await fs.access(marker); } catch {
        const catalog = await backend('catalog');
        if (!catalog.collections.length && !catalog.folders.length) {
            await backend('new-folder', { title: 'Browser Examples' });
            await backend('new-folder', { title: 'Office & Finance' });
            for (const [title, icon, target] of [['Juice Shop','juice','Browser'],
                ['Banking Demos','bank','Demo bank'], ['Browser Basics','browser','Browser']]) {
                const item = await backend('new-collection', { title, target, description: 'Prototype collection. No demo recordings added.' });
                await backend('icon', { id: item.id, icon });
            }
        }
        await fs.writeFile(marker, 'Prototype only.\n', { mode: 0o600 });
    }
}

app.whenReady().then(async () => {
    if (process.env.RPA_ELECTRON_TEST_PROFILE) await fs.mkdir(app.getPath('userData'), { recursive: true });
    let setupError;
    store = profile(app.getPath('userData'));
    state = await store.load();
    try {
        if (state.directory) {
            const canonical = await fs.realpath(state.directory);
            if (!(await fs.stat(canonical)).isDirectory()) throw Error('Invalid recordings folder.');
            root = canonical;
        } else await openDemo();
    } catch (err) {
        setupError = true;
        if (smokeMode) console.error('Bundled library startup:', err.message, { inBundle, packaged: app.isPackaged });
    }
    ipcMain.handle('rpa:boot', event => {
        senderIsApp(event);
        return { ready: !setupError };
    });
    ipcMain.handle('rpa:workspace', event => {
        senderIsApp(event);
        return {
            desktop: state.desktop, lastCheck, directoryLabel: root ? path.basename(root) : 'Not selected',
            python: existsSync(interpreter), recorder: existsSync(path.join(engine, 'record.py')),
            packagedPython: inBundle, localMcp: process.platform !== 'win32' && existsSync(path.join(engine, 'server.py')) && existsSync(interpreter),
        };
    });
    ipcMain.handle('rpa:save-desktop', async (event, input) => {
        senderIsApp(event);
        if (viewer.active()) throw Error('Close the desktop viewer before changing its settings.');
        const desktop = target(input);
        await persist({ desktop });
        lastCheck = null;
        return true;
    });
    ipcMain.handle('rpa:probe-desktop', async event => {
        senderIsApp(event);
        if (!state.desktop) throw Error('Save a VNC desktop first.');
        const snapshot = state.desktop;
        const result = await probeVnc(snapshot);
        if (snapshot !== state.desktop) throw Error('The saved address changed. Check it again.');
        lastCheck = result;
        return result;
    });
    ipcMain.handle('rpa:open-desktop', async (event, mode, password) => {
        senderIsApp(event);
        if (!root || !state.desktop) throw Error('Save a VNC desktop first.');
        if (!['record', 'console'].includes(mode) || typeof password !== 'string' || password.length > 512 || password.includes('\0')) {
            throw Error('Invalid desktop request.');
        }
        await viewer.open(win, root, state.desktop, mode, password, result => {
            if (win && !win.isDestroyed()) win.webContents.send('rpa:viewer-finished', result);
        });
        return true;
    });
    ipcMain.handle('rpa:copy-local-mcp', async event => {
        senderIsApp(event);
        if (process.platform === 'win32' || !existsSync(path.join(engine, 'server.py')) || !existsSync(interpreter)) {
            throw Error('This build does not support private local MCP setup.');
        }
        const isolatedRoot = path.join(app.getPath('userData'), 'private-agent-sandboxes');
        await fs.mkdir(isolatedRoot, { mode: 0o700, recursive: true });
        const info = await fs.lstat(isolatedRoot);
        if (!info.isDirectory() || info.uid !== process.getuid() || (info.mode & 0o077)) {
            throw Error('The private sandbox directory is not owned and protected by this account.');
        }
        clipboard.writeText(JSON.stringify({ mcpServers: { 'rpa-sandbox-private': {
            command: interpreter, args: ['-E', path.join(engine, 'server.py')],
            env: { RPA_ISOLATED_ROOT: isolatedRoot, RPA_ISOLATED_ENGINE: 'docker' },
        } } }, null, 2));
        return true;
    });
    ipcMain.handle('rpa:library', (event, op, args) => {
        senderIsApp(event);
        if (!libraryOps.has(op) || (args !== undefined && (!args || Array.isArray(args) || typeof args !== 'object'))) {
            throw new Error('Invalid library action.');
        }
        return backend(op, args);
    });
    ipcMain.handle('rpa:folder', async event => {
        senderIsApp(event);
        const selection = await dialog.showOpenDialog(win, { properties: ['openDirectory'], title: 'Choose an RPA recordings folder' });
        if (selection.canceled) return false;
        if (viewer.active()) throw Error('Close the desktop viewer before changing recording folders.');
        const directory = await fs.realpath(selection.filePaths[0]);
        if (!(await fs.stat(directory)).isDirectory()) throw Error('Choose an existing recordings folder.');
        await persist({ directory });
        root = directory;
        return true;
    });
    ipcMain.handle('rpa:choose-icon', async (event, id) => {
        senderIsApp(event);
        if (typeof id !== 'string' || !/^[a-z0-9][a-z0-9-]{0,63}$/.test(id)) throw new Error('Select a collection.');
        const selectedRoot = root;
        const selection = await dialog.showOpenDialog(win, { properties: ['openFile'], title: 'Select a collection icon',
            filters: [{ name: 'Images', extensions: ['png','jpg','jpeg'] }] });
        if (selection.canceled || root !== selectedRoot) return false;
        const source = selection.filePaths[0];
        const info = await fs.stat(source);
        if (!info.isFile() || info.size > 8 * 1024 * 1024) throw new Error('Choose a PNG or JPEG smaller than 8 MB.');
        const image = nativeImage.createFromPath(source);
        if (image.isEmpty()) throw new Error('Could not read this image.');
        const { width, height } = image.getSize();
        if (width > 4096 || height > 4096) throw new Error('Choose an image up to 4096 pixels wide or tall.');
        const fit = width >= height ? { width: 56 } : { height: 56 };
        await backend('icon-image', { id, png: image.resize({ ...fit, quality: 'best' }).toPNG().toString('base64') });
        return true;
    });
    ipcMain.handle('rpa:clear-icon', (event, id) => {
        senderIsApp(event);
        if (typeof id !== 'string' || !/^[a-z0-9][a-z0-9-]{0,63}$/.test(id)) throw new Error('Select a collection.');
        return backend('icon-image', { id, png: null });
    });
    win = new BrowserWindow({
        width: 1220, height: 780, minWidth: 620, minHeight: 560,
        title: 'RPA Sandbox · Electron Prototype', backgroundColor: '#f5f8fc',
        webPreferences: { preload: path.join(__dirname, 'preload.cjs'), sandbox: true, contextIsolation: true,
            nodeIntegration: false, webSecurity: true, spellcheck: false },
    });
    win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    win.webContents.on('will-navigate', (e, url) => { if (url !== trustedUrl) e.preventDefault(); });
    win.webContents.session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
    await win.loadFile(renderer);
    if (smokeMode) {
        try {
            const result = await require('./test/native-smoke.cjs').run(win);
            process.stdout.write(JSON.stringify({ ...result, packaged: app.isPackaged, interpreterInApp: interpreter.startsWith(process.resourcesPath + path.sep) }) + '\n');
            app.exit(0);
        } catch (error) {
            process.stderr.write(error.stack + '\n');
            app.exit(1);
        }
    }
});
if (smokeMode) {
    app.setPath('userData', path.resolve(process.env.RPA_ELECTRON_TEST_PROFILE));
}
app.on('before-quit', () => viewer.stop());
app.on('window-all-closed', () => app.quit());
