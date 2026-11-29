const { spawn } = require('node:child_process');
const readline = require('node:readline');
const vscode = require('vscode');
const { workspaceCatalog } = require('./workspaces');
const { workspaceVncConfig, vncPassword } = require('./setup');

function validateViewerUrl(value) {
    const url = new URL(value);
    if (url.protocol !== 'http:' || url.hostname !== '127.0.0.1' || !url.port || url.username || url.password) {
        throw new Error('The multi-view service returned an invalid local address.');
    }
    return url.toString();
}

function registerMultiView(context) {
    let service;
    let starting;
    let disposed = false;
    async function catalogWithCredentials() {
        const catalog = await workspaceCatalog();
        for (const item of catalog) {
            const folder = vscode.Uri.file(item.path);
            const config = await workspaceVncConfig(folder);
            const password = await vncPassword(context, item.python, config, folder);
            if (password !== undefined) item.env.RPA_SESSION_VNC_PASSWORD = password;
        }
        return catalog;
    }
    function stop() {
        disposed = true;
        if (service) {
            service.child.stdin.end();
            service.child.kill();
            service = undefined;
        }
    }
    async function start(catalog) {
        const child = spawn(catalog[0].python, [context.asAbsolutePath('server/multiview.py'), '--catalog-stdin'], {
            stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true,
            env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        });
        const instance = { child, url: undefined };
        service = instance;
        // Diagnostics can contain credentials supplied by external libraries; do not log them.
        child.stderr.resume();
        const url = await new Promise((resolve, reject) => {
            const lines = readline.createInterface({ input: child.stdout });
            let ready = false;
            const timer = setTimeout(() => fail(new Error('Multi-view startup timed out. Check the workspace Python environment and noVNC installation.')), 60000);
            function fail(error) {
                clearTimeout(timer);
                lines.close();
                child.kill();
                if (service === instance) service = undefined;
                reject(error);
            }
            child.once('error', () => fail(new Error('Could not start multi-view. Check the selected workspace Python interpreter.')));
            child.once('exit', () => {
                if (service === instance) service = undefined;
                if (!ready) fail(new Error('Multi-view exited before opening. Install the required Python packages for the workspace.'));
            });
            child.stdin.on('error', () => {
                if (!ready) fail(new Error('Could not send the workspace list to multi-view.'));
                else {
                    if (service === instance) service = undefined;
                    child.kill();
                }
            });
            lines.on('line', line => {
                if (ready) return;
                try {
                    const result = JSON.parse(line);
                    const address = validateViewerUrl(result.url);
                    ready = true;
                    clearTimeout(timer);
                    resolve(address);
                } catch { fail(new Error('Multi-view returned an invalid startup response.')); }
            });
            child.stdin.write(JSON.stringify(catalog) + '\n');
        });
        if (disposed) { child.kill(); throw new Error('The extension was closed.'); }
        instance.url = url;
        return instance;
    }
    async function open(workspacePath) {
        const catalog = await catalogWithCredentials();
        if (!catalog.length) {
            await vscode.window.showInformationMessage('Add a workspace folder before opening multi-view.');
            return;
        }
        if (!service?.url) {
            starting ||= start(catalog).finally(() => { starting = undefined; });
            await starting;
        } else {
            service.child.stdin.write(JSON.stringify(catalog) + '\n');
        }
        if (!service?.url) throw new Error('The multi-view service is no longer running. Open it again to retry.');
        const url = new URL(service.url);
        if (workspacePath) {
            const selected = catalog.find(item => item.path === workspacePath);
            if (!selected) throw new Error('The selected workspace is no longer open.');
            url.hash = 'workspace=' + encodeURIComponent(selected.id);
        }
        const address = await vscode.env.asExternalUri(vscode.Uri.parse(url.toString()));
        if (!await vscode.env.openExternal(address)) throw new Error('Could not open the multi-view browser.');
    }
    context.subscriptions.push(
        vscode.commands.registerCommand('rpaSandbox.openMultiView', async workspacePath => {
            try { await open(workspacePath); }
            catch (error) { await vscode.window.showErrorMessage(`RPA Sandbox: ${error.message}`); }
        }),
        { dispose: stop },
    );
}

module.exports = { registerMultiView, validateViewerUrl };
