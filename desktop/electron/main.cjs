const { app, BrowserWindow, dialog, ipcMain, nativeImage, clipboard } = require('electron');
const { execFile } = require('node:child_process');
const fs = require('node:fs/promises');
const { existsSync } = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');
const { promisify } = require('node:util');
const { target, probeVnc, profile } = require('./workspace.cjs');
const { manager } = require('./viewer.cjs');
const { managedCall, childService } = require('./services.cjs');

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
let state = {directory:'',desktop:null,desktops:[],containerEngine:'docker'}, lastCheck = null, store;
let containerBusy = false;
const keyFor = item => item ? item.host + '|' + item.port : '';
const configuredDesktops = () => state.desktops.length ? state.desktops : (state.desktop ? [state.desktop] : []);
function bundledExample() {
    return [path.join(process.resourcesPath,'examples','juice-shop.zip'),
        path.resolve(__dirname,'../collections/juice-shop.zip')].find(location=>existsSync(location));
}
const managedWorkspace = () => path.join(app.getPath('userData'),'managed-desktop');
async function privateAgentRoot() {
    const local = path.join(app.getPath('userData'), 'private-agent-sandboxes');
    await fs.mkdir(local, {mode:0o700, recursive:true});
    const info = await fs.lstat(local);
    if (!info.isDirectory() || info.uid !== process.getuid() || (info.mode & 0o077)) {
        throw Error('The private sandbox directory is not owned and protected by this account.');
    }
    return local;
}
let writes = Promise.resolve();
const viewer = manager(BrowserWindow, interpreter, engine, resources);
const services = childService(BrowserWindow, interpreter, resources, engine, __dirname);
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
        const child = execFile(interpreter, ['-I', '-B', bridge, root],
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
            const sample = bundledExample();
            if (sample) await backend('archive-import',{file:sample});
            const previews = [['Banking Demos','bank','Demo bank'], ['Browser Basics','browser','Browser']];
            if (!sample) previews.push(['Juice Shop','juice','Browser']);
            for (const [title, icon, target] of previews) {
                const item = await backend('new-collection', { title, target, description: 'Example collection. No demo recordings added.' });
                await backend('icon', { id: item.id, icon });
            }
        }
        await fs.writeFile(marker, 'Example library initialized.\n', { mode: 0o600 });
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
            desktop: state.desktop, desktops: configuredDesktops(), containerEngine: state.containerEngine, lastCheck, directoryLabel: root ? path.basename(root) : 'Not selected',
            python: existsSync(interpreter), recorder: existsSync(path.join(engine, 'record.py')),
            packagedPython: inBundle, localMcp: process.platform !== 'win32' && existsSync(path.join(engine, 'server.py')) && existsSync(interpreter),
            localHttp: existsSync(path.join(engine, 'server.py')) && existsSync(interpreter),
            fixedHttpWorkspace: process.platform === 'win32',
        };
    });
    ipcMain.handle('rpa:save-desktop', async (event, input, previous) => {
        senderIsApp(event);
        if (viewer.active() || services.active()) throw Error('Close the desktop viewer before changing its settings.');
        const desktop = target(input);
        const desktops = configuredDesktops().filter(item => keyFor(item) !== keyFor(desktop) && keyFor(item) !== previous);
        if (desktops.length >= 24) throw Error('This library supports up to 24 saved desktops.');
        desktops.push(desktop);
        await persist({ desktop, desktops });
        lastCheck = null;
        return true;
    });
    ipcMain.handle('rpa:choose-desktop', async (event, key, remove) => {
        senderIsApp(event);
        if (viewer.active() || services.active()) throw Error('Close the current viewer before changing the selected desktop.');
        const item = configuredDesktops().find(entry => keyFor(entry) === key);
        if (!item) throw Error('Choose a saved desktop.');
        const changes = remove === true ? {desktops:configuredDesktops().filter(entry=>keyFor(entry)!==key)} : {desktop:item};
        if (changes.desktops && key === keyFor(state.desktop)) changes.desktop = changes.desktops[0] || null;
        await persist(changes);
        lastCheck = null;
        return true;
    });
    ipcMain.handle('rpa:multiview', async (event, keys) => {
        senderIsApp(event);
        if (!Array.isArray(keys) || keys.length < 1 || keys.length > 24 || new Set(keys).size !== keys.length ||
            keys.some(key => typeof key !== 'string')) throw Error('Select saved desktops to view.');
        const entries = configuredDesktops().filter(item=>keys.includes(keyFor(item)));
        if (entries.length !== keys.length) throw Error('The selected desktop list changed.');
        await services.openMulti(win, entries.map((item,i)=>({id:String(i+1),name:item.label,host:item.host,port:item.port})));
        return true;
    });
    function studioBounds(rect) {
        if (!rect || !['x','y','width','height'].every(key=>Number.isFinite(rect[key]))) throw Error('Invalid viewer placement.');
        const limit = win.getContentBounds();
        const x=Math.min(limit.width,Math.max(0,Math.round(rect.x))), y=Math.min(limit.height,Math.max(0,Math.round(rect.y)));
        return {x,y,width:Math.min(limit.width-x,Math.max(0,Math.round(rect.width))),
            height:Math.min(limit.height-y,Math.max(0,Math.round(rect.height)))};
    }
    ipcMain.handle('rpa:studio', async (event, options, bounds) => {
        senderIsApp(event);
        if (!root || viewer.active() || services.active() || containerBusy) throw Error('Close the other desktop viewer first.');
        if (!options || !Array.isArray(options.keys) || options.keys.length>24 || new Set(options.keys).size!==options.keys.length)
            throw Error('Select saved desktops.');
        const snapshot = root;
        const entries = options.keys.map((key, i) => {
            const item=configuredDesktops().find(target=>keyFor(target)===key);
            if (!item) throw Error('Choose a saved desktop.');
            return {id:String(i+1),name:item.label,host:item.host,port:item.port};
        });
        if (options.managed === true) {
            containerBusy = true;
            try {
                const local=await managedCall(interpreter,engine,managedWorkspace(),'connection',state.containerEngine);
                if (local.host!=='127.0.0.1' || !Number.isInteger(local.port) || typeof local.password!=='string')
                    throw Error('Managed desktop is not connected.');
                entries.push({id:String(entries.length+1),name:'Managed Ubuntu Sandbox',host:local.host,port:local.port,password:local.password});
            } finally { containerBusy=false; }
        }
        if (snapshot!==root) throw Error('The recording library changed.');
        const homes=path.join(app.getPath('userData'),'recording-drafts');
        await fs.mkdir(homes,{mode:0o700,recursive:true});
        const info=await fs.lstat(homes);
        if (!info.isDirectory() || (process.platform!=='win32' && (info.uid!==process.getuid() || (info.mode & 0o077))))
            throw Error('The draft location must be private.');
        const drafts=path.join(homes,createHash('sha256').update(snapshot).digest('hex'));
        const agent_root=options.agents===true && process.platform!=='win32' ? await privateAgentRoot() : undefined;
        await services.openStudio(win,studioBounds(bounds),{entries,library:snapshot,drafts,agent_root},options.focus===true && entries.length===1 ? entries[0].id : '',
            ()=>{ if (win && !win.isDestroyed()) win.webContents.send('rpa:studio-closed'); });
        return true;
    });
    ipcMain.handle('rpa:studio-place', (event, rect) => { senderIsApp(event); services.placeStudio(studioBounds(rect)); });
    ipcMain.handle('rpa:studio-close', event => { senderIsApp(event); return services.closeStudio(); });
    ipcMain.handle('rpa:managed', async (event, operation, requestEngine) => {
        senderIsApp(event);
        if (!['status','start','stop','open','record'].includes(operation)) throw Error('Invalid managed desktop action.');
        if (containerBusy) throw Error('Wait for the current container operation to finish.');
        if (operation !== 'status' && (viewer.active() || services.active())) throw Error('Close the desktop viewer first.');
        const workspace = managedWorkspace();
        let containerEngine = state.containerEngine;
        containerBusy = true;
        try {
            await fs.mkdir(workspace,{recursive:true,mode:0o700});
            if (operation === 'start') {
                if (!['docker','podman'].includes(requestEngine)) throw Error('Choose Docker or Podman.');
                containerEngine = requestEngine;
                const result = await managedCall(interpreter,engine,workspace,operation,containerEngine);
                await persist({containerEngine});
                return {status:result.status || 'unknown'};
            }
            if (operation === 'open' || operation === 'record') {
                const result = await managedCall(interpreter,engine,workspace,'connection',containerEngine);
                if (result.host !== '127.0.0.1' || !Number.isInteger(result.port) || typeof result.password !== 'string') {
                    throw Error('The managed desktop did not return a local connection.');
                }
                await viewer.open(win,root,{host:result.host,port:result.port},operation === 'record' ? 'record' : 'console',
                    result.password,outcome => { if (win && !win.isDestroyed()) win.webContents.send('rpa:viewer-finished',outcome); });
                return {status:'opened'};
            }
            const result = await managedCall(interpreter,engine,workspace,operation,containerEngine);
            return {status:result.status || 'unknown'};
        } finally { containerBusy = false; }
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
        if (services.active()) throw Error('Close the desktop workspace first.');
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
        const isolatedRoot = await privateAgentRoot();
        clipboard.writeText(JSON.stringify({ mcpServers: { 'rpa-sandbox-private': {
            command: interpreter, args: ['-E', '-B', path.join(engine, 'server.py')],
            env: { RPA_ISOLATED_ROOT: isolatedRoot, RPA_ISOLATED_ENGINE: 'docker', PYTHONDONTWRITEBYTECODE: '1' },
        } } }, null, 2));
        return true;
    });
    ipcMain.handle('rpa:assign-agent-vnc', async (event, input) => {
        senderIsApp(event);
        if (process.platform === 'win32' || !input || typeof input.agent !== 'string'
            || typeof input.name !== 'string' || !Number.isInteger(input.port)
            || typeof input.password !== 'string') throw Error('Enter an agent, desktop name and local VNC port.');
        const isolatedRoot = await privateAgentRoot();
        const command = promisify(execFile)(interpreter, ['-E', '-B', path.join(engine, 'isolated.py'),
            '--root', isolatedRoot, 'create', '--sandbox-name=' + input.name, '--vnc-stdin', '--include-token',
            '--', input.agent], { timeout: 10000, maxBuffer: 8192, windowsHide: true });
        command.child.stdin.on('error', () => {});
        command.child.stdin.end(JSON.stringify({ port: input.port, password: input.password }));
        try {
            const { stdout } = await command;
            const { sandbox_id, sandbox_token } = JSON.parse(stdout);
            const credential = JSON.stringify({ sandbox_id, sandbox_token });
            clipboard.writeText(credential);
            setTimeout(() => { if (clipboard.readText() === credential) clipboard.clear(); }, 30000).unref();
            return sandbox_id;
        } catch {
            throw Error('Could not assign the VNC desktop. Check the local port, existing assignments and sandbox limit.');
        }
    });
    ipcMain.handle('rpa:http', async (event, command, input) => {
        senderIsApp(event);
        if (command === 'status') return services.httpStatus();
        if (command === 'stop') { services.stopHttp(); return null; }
        if (command === 'copy-token') {
            const token = services.httpToken();
            if (!token) throw Error('Start the local HTTP listener first.');
            clipboard.writeText(`Bearer ${token}`);
            return true;
        }
        if (command !== 'start' || !root || !input || !Number.isInteger(input.port) || input.port<1024 || input.port>65535
            || typeof input.origin !== 'string' || input.origin.length>260 || typeof input.replay !== 'boolean') {
            throw Error('Enter a local port from 1024 to 65535 and an optional private Tailscale HTTPS address.');
        }
        const workspace = root;
        const options = {port:input.port,origin:input.origin.trim(),replay:input.replay,workspace};
        if (process.platform !== 'win32') {
            options.isolatedRoot = await privateAgentRoot();
        } else if (input.replay) {
            if (typeof input.password !== 'string' || input.password.length>512 || input.password.includes('\0'))
                throw Error('Enter a valid VNC password.');
            if (state.desktop && input.target !== 'managed') {
                options.desktop = {host:state.desktop.host,port:state.desktop.port,password:input.password};
            } else {
                if (containerBusy) throw Error('Wait for the current container operation to finish.');
                containerBusy = true;
                try {
                    const local = await managedCall(interpreter, engine, managedWorkspace(), 'connection', state.containerEngine);
                    if (local.host !== '127.0.0.1' || !Number.isInteger(local.port) ||
                        local.port < 1 || local.port > 65535 || typeof local.password !== 'string')
                        throw Error('Start the managed sandbox or save a VNC connection first.');
                    options.desktop = {host:local.host,port:local.port,password:local.password};
                } finally { containerBusy = false; }
            }
        }
        if (root !== workspace) throw Error('The recording library changed. Start the listener again.');
        return services.startHttp(options);
    });
    ipcMain.handle('rpa:archive', async (event, mode, identifier) => {
        senderIsApp(event);
        if (!root || !['import','export'].includes(mode)) throw Error('Choose a recording library first.');
        const original = root;
        if (mode === 'import') {
            const d = await dialog.showOpenDialog(win,{title:'Import Collection',properties:['openFile'],
                filters:[{name:'Collection ZIP',extensions:['zip']}]});
            if (d.canceled || root !== original) return null;
            return backend('archive-import',{file:d.filePaths[0]});
        }
        if (typeof identifier !== 'string' || !/^[a-z0-9][a-z0-9-]{0,63}$/.test(identifier)) throw Error('Select a collection.');
        const d = await dialog.showSaveDialog(win,{title:'Export Collection',defaultPath:identifier+'.zip',
            filters:[{name:'Collection ZIP',extensions:['zip']}]});
        if (d.canceled || root !== original) return null;
        return backend('archive-export',{id:identifier,file:d.filePath});
    });
    ipcMain.handle('rpa:import-example', event => {
        senderIsApp(event);
        const file = bundledExample();
        if (!file) throw Error('The bundled Juice Shop example is missing.');
        return backend('archive-import',{file});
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
        if (viewer.active() || services.active()) throw Error('Close the desktop viewer before changing recording folders.');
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
        title: 'RPA Sandbox', backgroundColor: '#f5f8fc',
        ...(inBundle && process.platform !== 'darwin' ? { icon: path.join(resources, 'icon.png') } : {}),
        webPreferences: { preload: path.join(__dirname, 'preload.cjs'), sandbox: true, contextIsolation: true,
            nodeIntegration: false, webSecurity: true, spellcheck: false },
    });
    win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    win.webContents.on('will-navigate', (e, url) => { if (url !== trustedUrl) e.preventDefault(); });
    win.webContents.session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
    await win.loadFile(renderer);
    if (smokeMode) {
        try {
            const test = process.env.RPA_ELECTRON_OPERATOR_SMOKE ? './test/operator-journey.cjs' : process.env.RPA_ELECTRON_STUDIO_SMOKE ? './test/studio-journey.cjs' : process.env.RPA_ELECTRON_MANAGED_SMOKE ? './test/managed-desktop-smoke.cjs' : './test/native-smoke.cjs';
            const result = await require(test).run(win);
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
} else if (app.isPackaged && process.platform === 'darwin') {
    const previousProfile = path.join(app.getPath('appData'), 'RPA Sandbox Prototype');
    if (!existsSync(app.getPath('userData')) && existsSync(previousProfile)) app.setPath('userData', previousProfile);
}
app.on('before-quit', () => { viewer.stop(); services.close(); });
app.on('window-all-closed', () => app.quit());
