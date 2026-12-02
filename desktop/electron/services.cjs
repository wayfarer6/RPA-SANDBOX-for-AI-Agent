const { WebContentsView } = require('electron');
const { spawn, execFile } = require('node:child_process');
const readline = require('node:readline');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { viewerAddress } = require('./workspace.cjs');

function cleanEnvironment() {
    const env = Object.fromEntries(Object.entries(process.env).filter(([key]) =>
        /^(HOME|TMPDIR|TMP|TEMP|SystemRoot|WINDIR|USERPROFILE|LOCALAPPDATA|LANG|LC_ALL|PATH|DOCKER_HOST|CONTAINER_HOST|XDG_RUNTIME_DIR)$/i.test(key)));
    return { ...env, PYTHONDONTWRITEBYTECODE: '1' };
}
// Finder does not load the shell profile. Include standard macOS locations for
// Compose providers and their credentials helpers, without launching a login shell.
function managedEnvironment() {
    const env = cleanEnvironment();
    if (process.platform === 'darwin') {
        env.PATH = [...new Set([...(env.PATH || '/usr/bin:/bin:/usr/sbin:/sbin').split(':').filter(Boolean),
            '/usr/local/bin', '/opt/homebrew/bin', '/Applications/Docker.app/Contents/Resources/bin', '/opt/podman/bin'])].join(':');
    }
    return env;
}
const bootstrap = 'import runpy,sys; from pathlib import Path; p=Path(sys.argv.pop(1)); sys.path.insert(0,str(p.parent)); runpy.run_path(str(p),run_name="__main__")';
function managedCall(python, engine, cwd, action, containerEngine) {
    if (!['status','start','stop','connection'].includes(action) || !['docker','podman'].includes(containerEngine)) {
        return Promise.reject(Error('Choose Docker or Podman.'));
    }
    return new Promise((resolve,reject) => {
        execFile(python, ['-I','-B','-c', bootstrap, path.join(engine,'sandbox_runtime.py'), cwd,
            action,'--engine',containerEngine,'--mode','cpu'],
        {env:managedEnvironment(),timeout:action === 'start' ? 20*60*1000 : 45000,maxBuffer:1024*1024,windowsHide:true},
        (error,stdout) => {
            if (error) return reject(Error('The container backend did not complete this action. Check that Docker or Podman is running and supports Compose.'));
            try { resolve(JSON.parse(stdout)); }
            catch { reject(Error('The container backend did not return a status.')); }
        });
    });
}
function childService(BrowserWindow, python, resources, engine, packagedDir) {
    let multi = null, http = null, studio = null;
    function stop(slot) {
        if (!slot) return;
        slot.child.stdin.end();
        setTimeout(() => { if (slot.child.exitCode === null) slot.child.kill(); }, 14000).unref();
    }
    function launch(entry, argv, data, onClose) {
        const reportSmoke = path.basename(entry) === 'http_bridge.py' &&
            process.argv.includes('--collection-smoke') && process.env.RPA_ELECTRON_HTTP_SMOKE === '1' &&
            process.env.RPA_ELECTRON_PACKAGED_SMOKE === '1' && Boolean(process.env.RPA_ELECTRON_TEST_PROFILE);
        const child = spawn(python,['-I','-B','-c',bootstrap,entry,...argv],
            {env:{...cleanEnvironment(),RPA_ELECTRON_ENGINE:engine,RPA_VISION_CACHE:path.join(resources,'vision-cache'),
                  ...(reportSmoke ? {RPA_ELECTRON_HTTP_TEST_DIAGNOSTICS:'1'} : {})},
             stdio:['pipe','pipe','pipe'],windowsHide:true});
        const slot = {child, browser:null};
        if (reportSmoke) child.stderr.pipe(process.stderr, {end:false});
        else child.stderr.resume();
        const lines = readline.createInterface({input:child.stdout});
        slot.ready = new Promise((resolve,reject) => {
            let started = false;
            const timer = setTimeout(() => fail('The local service did not start.'), 30000);
            function fail(message) {
                if (started) return;
                clearTimeout(timer);
                child.kill();
                reject(Error(message));
            }
            child.stdin.on('error',() => fail('Could not send options to the local service.'));
            child.on('error',() => fail('Could not launch the bundled local service.'));
            child.on('close', () => {
                clearTimeout(timer);
                lines.close();
                if (!started) reject(Error('The bundled local service stopped before responding.'));
                onClose(slot);
            });
            lines.on('line', line => {
                if (started || line.length > 16000 || !line.startsWith('{')) return;
                try {
                    const value = JSON.parse(line);
                    if (value.error) return fail('The local service could not start. Check its settings or try a different port.');
                    started = true;
                    clearTimeout(timer);
                    resolve(value);
                } catch { /* Ignore backend diagnostics before the JSON response. */ }
            });
            child.stdin.write(JSON.stringify(data) + '\n');
        });
        return slot;
    }
    async function openMulti(parent, entries) {
        if (multi) throw Error('Close the current Multi-View window first.');
        const slot = launch(path.join(engine,'multiview.py'), ['--catalog-stdin'], entries, closed => {
            if (multi === closed) multi = null;
            if (closed.browser && !closed.browser.isDestroyed()) closed.browser.close();
        });
        multi = slot;
        try {
            const {url} = await slot.ready;
            const address = viewerAddress(url);
            const viewer = new BrowserWindow({parent,width:1200,height:790,title:'RPA Sandbox · Multi-View',
                webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false,webSecurity:true,
                    partition:'rpa-multiview-' + randomUUID()}});
            slot.browser = viewer;
            viewer.webContents.setWindowOpenHandler(() => ({action:'deny'}));
            viewer.webContents.session.setPermissionRequestHandler((_web,_permission,cb) => cb(false));
            for (const event of ['will-navigate','will-redirect']) viewer.webContents.on(event,(e,url) => {
                try { if (new URL(url).origin === address.origin) return; } catch {}
                e.preventDefault();
            });
            viewer.on('closed', () => stop(slot));
            await viewer.loadURL(address.href);
        } catch (err) {
            stop(slot);
            throw err;
        }
    }
    function leaveStudio() {
        if (!studio) return;
        const slot = studio;
        if (slot.surface) {
            slot.parent.contentView.removeChildView(slot.surface);
            if (!slot.surface.webContents.isDestroyed()) slot.surface.webContents.close();
            slot.surface = null;
        }
        stop(slot);
    }
    function placeStudio(bounds) {
        if (!studio?.surface) return;
        if (!bounds.width || !bounds.height) studio.surface.setVisible(false);
        else { studio.surface.setBounds(bounds); studio.surface.setVisible(true); }
    }
    async function openStudio(parent, bounds, options, initial, onUnexpectedClose) {
        if (studio) throw Error('Close the current Recorder workspace first.');
        const slot = launch(path.join(engine,'multiview.py'), ['--studio-stdin'], options, closed => {
            if (studio !== closed) return;
            if (closed.surface) {
                if (!parent.isDestroyed()) parent.contentView.removeChildView(closed.surface);
                if (!closed.surface.webContents.isDestroyed()) closed.surface.webContents.close();
                if (!parent.isDestroyed()) onUnexpectedClose();
            }
            studio = null;
            closed.resolveClosed();
        });
        slot.parent = parent;
        slot.closed = new Promise(resolve => { slot.resolveClosed = resolve; });
        studio = slot;
        try {
            const {url} = await slot.ready;
            const address = viewerAddress(url);
            if (initial) address.hash = 'workspace=' + encodeURIComponent(initial);
            const surface = new WebContentsView({ webPreferences:{
                sandbox:true, contextIsolation:true, nodeIntegration:false, webSecurity:true,
                partition:'rpa-recorder-studio-' + randomUUID()
            } });
            slot.surface = surface;
            const contents = surface.webContents;
            contents.setWindowOpenHandler(() => ({action:'deny'}));
            contents.session.setPermissionRequestHandler((_web,_permission,cb)=>cb(false));
            contents.session.webRequest.onBeforeRequest((details, callback) => {
                try {
                    const u = new URL(details.url);
                    const valid = u.origin === address.origin || (u.protocol === 'ws:' && u.host === address.host);
                    callback({cancel:!valid});
                } catch { callback({cancel:true}); }
            });
            const restrict = event => {
                try { if (new URL(event.url).origin === address.origin) return; } catch {}
                event.preventDefault();
            };
            contents.on('will-frame-navigate',restrict);
            contents.on('will-redirect',restrict);
            contents.on('render-process-gone',() => {
                if(studio===slot && slot.surface && !parent.isDestroyed()){
                    leaveStudio(); onUnexpectedClose();
                }
            });
            parent.contentView.addChildView(surface);
            placeStudio(bounds);
            await contents.loadURL(address.href);
        } catch (error) { leaveStudio(); throw error; }
    }
    function closeStudio() {
        if (!studio) return;
        const pending=studio.closed;
        leaveStudio();
        return pending;
    }
    async function startHttp(options) {
        if (http) throw Error('Stop the current HTTP listener first.');
        const slot = launch(path.join(packagedDir,'http_bridge.py'), [], options, closed => {
            if (http === closed) http = null;
        });
        http = slot;
        try {
            const result = await slot.ready;
            const url = new URL(result.url);
            if (url.hostname !== '127.0.0.1' && !(url.protocol === 'https:' && url.hostname.endsWith('.ts.net'))) {
                throw Error('The listener returned an invalid address.');
            }
            if (url.pathname !== '/mcp/default' || !/^[A-Za-z0-9_-]{43}$/.test(result.token)) throw Error('Invalid listener information.');
            slot.public = {url:url.href, port: result.port};
            slot.token = result.token;
            return slot.public;
        } catch (error) { stop(slot); throw error; }
    }
    function stopHttp() { stop(http); }
    return {openMulti,openStudio,placeStudio,closeStudio,startHttp,stopHttp,active:()=>Boolean(multi || studio),httpStatus:()=>http?.public||null,
        httpToken:()=>http?.token, close:()=>{stop(multi);stop(http);leaveStudio();}};
}
module.exports = { managedCall, childService };
