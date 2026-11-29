const fs = require('node:fs/promises');
const path = require('node:path');
const { createHash } = require('node:crypto');
const vscode = require('vscode');
const { spawn } = require('node:child_process');
const readline = require('node:readline');
const { pythonCommand, workspaceVncConfig, selectWorkspace, vncPassword } = require('./setup');

async function workspaceCatalog() {
    return Promise.all((vscode.workspace.workspaceFolders ?? []).map(async folder => {
        const config = vscode.workspace.getConfiguration('rpaSandbox', folder.uri);
        const target = await workspaceVncConfig(folder.uri);
        const root = path.resolve(folder.uri.fsPath);
        const canonicalRoot = await fs.realpath(root).catch(() => root);
        return {
            id: createHash('sha256').update(canonicalRoot).digest('hex').slice(0, 16),
            name: folder.name || path.basename(root),
            path: root,
            recordings: config.get('recordingsDirectory') || path.join(root, 'sample-rpa'),
            python: pythonCommand(folder.uri),
            env: {
                RPA_VNC_HOST: target.get('vncHost'),
                RPA_VNC_PORT: String(target.get('vncPort')),
            },
        };
    }));
}

function escape(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

function commandLink(command, args = []) {
    return `command:${command}?${encodeURIComponent(JSON.stringify(args))}`;
}

function registerWorkspaces(context) {
    let panel;
    async function render() {
        if (!panel) return;
        const currentPanel = panel;
        const catalog = await workspaceCatalog();
        const cards = await Promise.all(catalog.map(async (item, index) => {
            let state = 'External VNC target';
            try {
                const saved = JSON.parse(await fs.readFile(path.join(item.path, 'config', 'sandbox.json'), 'utf8'));
                state = `${saved.engine || 'Container'} · ${saved.status || 'unknown'} (last known)`;
            } catch { /* No workspace container has been configured. */ }
            return `<article><header><h2>#${index + 1} ${escape(item.name)}</h2><span>${escape(state)}</span></header>
                <dl><dt>Workspace</dt><dd>${escape(item.path)}</dd><dt>Python interpreter</dt><dd>${escape(item.python)}</dd>
                <dt>Recordings</dt><dd>${escape(item.recordings)}</dd><dt>VNC target</dt><dd>${escape(item.env.RPA_VNC_HOST)}:${escape(item.env.RPA_VNC_PORT)}</dd></dl>
                <nav><a href="${commandLink('rpaSandbox.openMultiView', [item.path])}">Open Web UI</a>
                <a href="${commandLink('rpaSandbox.workspaceAction', [item.path, 'select'])}">Select workspace</a>
                <a href="${commandLink('rpaSandbox.workspaceAction', [item.path, 'setup'])}">Set up environment</a>
                <a href="${commandLink('rpaSandbox.workspaceAction', [item.path, 'start'])}">Start container</a></nav></article>`;
        }));
        if (panel !== currentPanel) return;
        panel.webview.html = `<!doctype html><html><head><meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';"><style>
            body{font-family:var(--vscode-font-family);color:var(--vscode-foreground);background:var(--vscode-editor-background);padding:28px;max-width:1050px;margin:auto}
            h1{font-size:28px;margin-bottom:8px}p{line-height:1.6;color:var(--vscode-descriptionForeground)}
            .summary{border-left:3px solid var(--vscode-focusBorder);padding:12px 18px;background:var(--vscode-textBlockQuote-background);margin:24px 0}
            .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:18px}article{border:1px solid var(--vscode-panel-border);border-radius:8px;padding:20px}
            header{display:flex;justify-content:space-between;align-items:center;gap:14px}h2{font-size:19px;margin:0}span{font-size:12px;color:var(--vscode-descriptionForeground)}
            dt{margin-top:15px;font-size:12px;color:var(--vscode-descriptionForeground)}dd{margin:5px 0;overflow-wrap:anywhere;font-family:var(--vscode-editor-font-family);font-size:13px}
            code{font-family:var(--vscode-editor-font-family)}
            nav{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px}a{color:var(--vscode-textLink-foreground)}
            .button{display:inline-block;padding:8px 12px;border-radius:4px;background:var(--vscode-button-background);color:var(--vscode-button-foreground);text-decoration:none}
        </style></head><body><h1>Workspace Connections</h1><p>One MCP connection for all open workspace folders.</p><a class="button" href="${commandLink('rpaSandbox.addWorkspace')}">Add workspace folder</a> <a class="button" href="${commandLink('rpaSandbox.openMultiView')}">Open 2x2 Multi-View</a>
            <div class="summary"><strong>${catalog.length} workspace${catalog.length === 1 ? '' : 's'} · 1 MCP connection · shared OCR service</strong>
            <p>Agents use <code>rpa_workspace_list</code> to find workspace IDs, then attach their session or include <code>workspace_id</code> in each tool call. Each workspace has an independent worker and container; OCR models are shared.</p></div>
            <section class="grid">${cards.join('') || '<p>Open a workspace folder to register its Python environment and VNC target.</p>'}</section>
            <p>Select workspace sets the target for this window's Setup and container controls; agent sessions remain independent. Use Setup to prepare each workspace environment. Restart the MCP connection after adding folders or changing connection settings. Reopen Workspace Connections to refresh this view.</p></body></html>`;
    }
    context.subscriptions.push(vscode.commands.registerCommand('rpaSandbox.workspaceConnections', async () => {
        if (!panel) {
            panel = vscode.window.createWebviewPanel('rpaSandbox.workspaces', 'RPA Sandbox · Workspaces', vscode.ViewColumn.One, { enableScripts: false, enableCommandUris: ['rpaSandbox.addWorkspace', 'rpaSandbox.workspaceAction', 'rpaSandbox.workspaceConnections', 'rpaSandbox.openMultiView'] });
            panel.onDidDispose(() => { panel = undefined; }, null, context.subscriptions);
        } else panel.reveal();
        await render();
    }));
    context.subscriptions.push(vscode.commands.registerCommand('rpaSandbox.addWorkspace', async () => {
        const picked = await vscode.window.showOpenDialog({ title: 'Add a sandbox workspace folder', canSelectFiles: false,
            canSelectFolders: true, canSelectMany: false, openLabel: 'Add Workspace' });
        if (!picked?.length) return;
        const existing = vscode.workspace.workspaceFolders ?? [];
        if (!existing.some(folder => path.resolve(folder.uri.fsPath) === path.resolve(picked[0].fsPath))) {
            if (!vscode.workspace.updateWorkspaceFolders(existing.length, 0, { uri: picked[0] })) {
                vscode.window.showErrorMessage('Could not add the workspace folder. Add it with File → Add Folder to Workspace.');
                return;
            }
        }
        await vscode.commands.executeCommand('rpaSandbox.workspaceConnections');
    }));
    context.subscriptions.push(vscode.commands.registerCommand('rpaSandbox.workspaceAction', async (root, action) => {
        if (typeof root !== 'string' || !['select', 'setup', 'start'].includes(action)) return;
        const folder = selectWorkspace(vscode.Uri.file(root));
        if (action === 'setup') await vscode.commands.executeCommand('rpaSandbox.createEnvironment');
        else if (action === 'start') await vscode.commands.executeCommand('rpaSandbox.sandboxStart');
        else vscode.window.showInformationMessage(`Setup and container controls now use ${folder.name || folder.uri.fsPath}.`);
        await render();
    }));
    context.subscriptions.push({ dispose: () => panel?.dispose() });
}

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

module.exports = { workspaceCatalog, registerWorkspaces, registerMultiView };
