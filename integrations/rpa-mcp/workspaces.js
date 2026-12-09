const fs = require('node:fs/promises');
const path = require('node:path');
const { createHash } = require('node:crypto');
const vscode = require('vscode');
const { spawn, execFile } = require('node:child_process');
const { promisify } = require('node:util');
const execute = promisify(execFile);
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
            viewerEnabled: config.get('showWorkspaceVnc') !== false,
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
                <nav>${item.viewerEnabled ? `<a href="${commandLink('rpaSandbox.openMultiView', [item.path])}">Open Web UI</a>` : ''}
                <a href="${commandLink('rpaSandbox.workspaceAction', [item.path, 'edit-vnc'])}">Edit VNC target</a>
                <a href="${commandLink('rpaSandbox.workspaceAction', [item.path, 'toggle-vnc'])}">${item.viewerEnabled ? 'Remove VNC from viewer' : 'Show VNC in viewer'}</a>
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
        if (typeof root !== 'string' || !['select', 'setup', 'start', 'edit-vnc', 'toggle-vnc'].includes(action)) return;
        const folder = selectWorkspace(vscode.Uri.file(root));
        if (action === 'setup') await vscode.commands.executeCommand('rpaSandbox.createEnvironment');
        else if (action === 'edit-vnc') await vscode.commands.executeCommand('rpaSandbox.configureVnc');
        else if (action === 'toggle-vnc') {
            const config = vscode.workspace.getConfiguration('rpaSandbox', folder.uri);
            await config.update('showWorkspaceVnc', !config.get('showWorkspaceVnc', true), vscode.ConfigurationTarget.WorkspaceFolder);
            vscode.window.showInformationMessage('Close Recorder Studio and reopen it to apply the updated VNC list.');
        }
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
    const services = new Map();
    let studioPending = false;
    let studioWindow;

    async function openStudio(requestedId) {
        if (studioPending) return;
        studioPending = true;
        try {
            if (vscode.env.remoteName || !vscode.workspace.isTrusted) {
                throw new Error('Recorder Studio requires a trusted local VS Code window.');
            }
            const command = 'workbench.action.browser.open';
            if (!(await vscode.commands.getCommands(true)).includes(command)) {
                throw new Error('This VS Code window has no Integrated Browser. Use Create Recording or Open Recorder GUI instead.');
            }
            const folders = vscode.workspace.workspaceFolders || [];
            let catalog = await catalogWithCredentials();
            const { localDesktopCatalog } = require('./isolated_sandboxes');
            catalog.push(...(await localDesktopCatalog(vscode, context)).map(item =>
                ({ ...item, operator: true, operator_workspace: item.path, recordings: path.join(item.path, 'recordings') })));
            if (!catalog.length) throw new Error('Open a workspace or start a local agent sandbox first.');
            if (disposed) return;
            const initial = requestedId && catalog.find(item => item.id === requestedId);
            if (requestedId && !initial) throw new Error('The selected local sandbox is no longer running.');
            let destination = initial;
            if (!destination && catalog.length > 1) {
                destination = (await vscode.window.showQuickPick(catalog.map(item => ({
                    label: item.name, description: item.recordings, item,
                })), { title: 'Recorder Studio: choose the workflow library' }))?.item;
                if (!destination) return;
            }
            destination ||= catalog[0];
            // Run one Studio per window. Do not silently restart an active recorder
            // (the Python worker has durable drafts, but a live capture should finish explicitly).
            const key = destination.id;
            let state = studioWindow;
            if (state?.service?.url && state.key !== key) {
                throw new Error('Close Recorder Studio before switching the workflow library.');
            }
            if (!state?.service?.url) {
                const library = path.resolve(destination.recordings);
                if (!folders.length && !destination.operator) throw new Error('Open a local workflow library first.');
                await fs.mkdir(library, { recursive: true });
                const draftRoot = vscode.Uri.joinPath(context.globalStorageUri, 'recorder-drafts', key).fsPath;
                await fs.mkdir(draftRoot, { recursive: true, mode: 0o700 });
                const python = destination.python;
                try {
                    await execute(python, ['-E', '-c', 'import novnc, websockify'], { timeout: 15000, windowsHide: true });
                } catch {
                    throw new Error('Install the noVNC dependencies via Setup & Diagnostics, then reopen Recorder Studio.');
                }
                if (disposed) return;
                state = { key };
                studioWindow = state;
                await start(catalog, state, { library, drafts: draftRoot, vscode: true });
            }
            const url = new URL(state.service.url);
            // An already-open studio is tied to a single recorder stream.
            // Opening a second editor on its URL could connect a second VNC client.
            const openTab = state.tabOpened && vscode.window.tabGroups?.all?.flatMap(group => group.tabs).some(tab =>
                (tab.label === 'RPA Sandbox · Recorder Studio' || tab.label.includes(`RPA Sandbox · Recorder Studio (${url.host})`)));
            if (openTab) {
                await vscode.window.showInformationMessage('Recorder Studio is already open. Switch to its editor tab.');
                return;
            }
            if (initial) url.hash = 'workspace=' + encodeURIComponent(initial.id);
            await vscode.commands.executeCommand(command, url.toString());
            state.tabOpened = true;
        } finally { studioPending = false; }
    }

    async function closeStudio() {
        const state = studioWindow;
        if (!state?.service) return;
        const answer = await vscode.window.showWarningMessage(
            'Close Recorder Studio? Captured actions will remain available as a draft.', 'Close Studio');
        if (answer !== 'Close Studio' || studioWindow !== state) return;
        studioWindow = undefined;
        state.service.child.stdin.end();
    }
    let disposed = false;
    async function catalogWithCredentials() {
        const catalog = (await workspaceCatalog()).filter(item => item.viewerEnabled);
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
        for (const state of services.values()) {
            state.service?.child.stdin.end();
            state.service?.child.kill();
        }
        services.clear();
        studioWindow?.service?.child.stdin.end();
    }
    async function start(catalog, state, studioOptions) {
        const python = studioOptions ? catalog.find(item => item.id === state.key).python : catalog[0].python;
        const child = spawn(python, [...(studioOptions || catalog[0].host ? ['-E'] : []), context.asAbsolutePath('server/multiview.py'), studioOptions ? '--studio-stdin' : '--catalog-stdin'], {
            stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true,
            env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        });
        const instance = { child, url: undefined };
        state.service = instance;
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
                if (state.service === instance) state.service = undefined;
                reject(error);
            }
            child.once('error', () => fail(new Error('Could not start multi-view. Check the selected workspace Python interpreter.')));
            child.once('exit', () => {
                if (state.service === instance) state.service = undefined;
                if (!ready) fail(new Error('Multi-view exited before opening. Install the required Python packages for the workspace.'));
            });
            child.stdin.on('error', () => {
                if (!ready) fail(new Error('Could not send the workspace list to multi-view.'));
                else {
                    if (state.service === instance) state.service = undefined;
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
            child.stdin.write(JSON.stringify(studioOptions ? { entries: catalog, ...studioOptions } : catalog) + '\n');
        });
        if (disposed) { child.kill(); throw new Error('The extension was closed.'); }
        instance.url = url;
        return instance;
    }
    async function open(workspacePath, pick = false) {
        let catalog = await catalogWithCredentials();
        const privateId = workspacePath?.desktopId;
        if (privateId && (vscode.env.remoteName || !vscode.workspace.isTrusted)) {
            throw new Error('Open a trusted local workspace to view a local agent sandbox.');
        }
        if (pick || privateId) {
            const { localDesktopCatalog } = require('./isolated_sandboxes');
            catalog.push(...(await localDesktopCatalog(vscode, context)).map(item =>
                ({ ...item, editor_recorder: true })));
        }
        if (!catalog.length) {
            await vscode.window.showInformationMessage('Add a workspace or start a local agent sandbox before opening Multi-View.');
            return;
        }
        let focus;
        let scoped = false;
        if (pick && catalog.length > 1) {
            const chosen = await vscode.window.showQuickPick(catalog.map(item => ({
                label: item.name, description: item.host ? 'Agent sandbox' : 'Workspace', picked: true, id: item.id,
            })), { title: 'Open 2×2 Multi-View', placeHolder: 'Select the desktops to include (4 per page)', canPickMany: true });
            if (!chosen?.length) return;
            const ids = new Set(chosen.map(item => item.id));
            catalog = catalog.filter(item => ids.has(item.id));
            scoped = true;
        } else if (workspacePath) {
            const selected = catalog.find(item => privateId ? item.id === privateId : item.path === workspacePath);
            if (!selected) throw new Error('The selected desktop is no longer available.');
            focus = selected.id;
            if (privateId) {
                catalog = [selected];
                scoped = true;
            }
        }
        // Do not give an already-open viewer access to a newly selected desktop.
        const key = scoped || catalog.some(item => item.host) ? catalog.map(item => item.id).sort().join(',') : 'workspaces';
        if (!services.has(key)) {
            // Also prune failed and exited workers; don't evict a live viewer behind the user's back.
            for (const [id, state] of services) if (!state.service && !state.starting) services.delete(id);
            if (services.size >= 12) throw new Error('Too many viewer groups. Reload the VS Code window to close active viewers.');
            services.set(key, {});
        }
        const state = services.get(key);
        if (!state.service?.url) {
            state.starting ||= start(catalog, state).finally(() => { state.starting = undefined; });
            await state.starting;
        } else {
            state.service.child.stdin.write(JSON.stringify(catalog) + '\n');
        }
        if (!state.service?.url) throw new Error('The multi-view service is no longer running. Open it again to retry.');
        const url = new URL(state.service.url);
        if (focus) url.hash = 'workspace=' + encodeURIComponent(focus);
        const address = await vscode.env.asExternalUri(vscode.Uri.parse(url.toString()));
        // The Integrated Browser uses a top-level navigation, so the viewer's frame-ancestors
        // and loopback/CSRF protections stay intact. Older VS Code versions use the external browser.
        const browserCommand = 'workbench.action.browser.open';
        if (!vscode.env.remoteName && (await vscode.commands.getCommands?.(true))?.includes(browserCommand)) {
            try {
                await vscode.commands.executeCommand(browserCommand, address.toString());
                return;
            } catch { /* The integrated browser can be disabled by policy. */ }
        }
        if (!await vscode.env.openExternal(address)) throw new Error('Could not open the multi-view browser.');
    }
    context.subscriptions.push(
        vscode.commands.registerCommand('rpaSandbox.openMultiView', async workspacePath => {
            try { await open(workspacePath); }
            catch (error) { await vscode.window.showErrorMessage(`RPA Sandbox: ${error.message}`); }
        }),
        vscode.commands.registerCommand('rpaSandbox.selectMultiView', async () => {
            try { await open(undefined, true); }
            catch (error) { await vscode.window.showErrorMessage(`RPA Sandbox: ${error.message}`); }
        }),
        vscode.commands.registerCommand('rpaSandbox.openRecorderStudio', async item => {
            try { await openStudio(item?.id); }
            catch (error) { await vscode.window.showErrorMessage(`RPA Sandbox: ${error.message}`); }
        }),
        vscode.commands.registerCommand('rpaSandbox.closeRecorderStudio', closeStudio),
        vscode.commands.registerCommand('rpaSandbox.toggleRecorderStudioFullScreen', async () => {
            if (!studioWindow?.service?.url) {
                await vscode.window.showInformationMessage('Open Recorder Studio before toggling its VS Code window.');
                return;
            }
            // The browser button expands the preview. This fixed native command
            // controls the entire VS Code window and never changes mouse ownership.
            await vscode.commands.executeCommand('workbench.action.toggleFullScreen');
        }),
        { dispose: stop },
    );
}

module.exports = { workspaceCatalog, registerWorkspaces, registerMultiView };
