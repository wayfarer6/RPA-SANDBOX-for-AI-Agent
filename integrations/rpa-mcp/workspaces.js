const fs = require('node:fs/promises');
const path = require('node:path');
const { createHash } = require('node:crypto');
const vscode = require('vscode');
const { pythonCommand, workspaceVncConfig, selectWorkspace } = require('./setup');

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

module.exports = { workspaceCatalog, registerWorkspaces };
