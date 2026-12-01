const { historyActor } = require('./isolated_sandboxes');

const command = 'rpaSandbox.openRunHistory';
const statuses = new Set(['passed', 'failed', 'unverified', 'skipped']);
const runId = /^[0-9a-f]{32}$/;
const sandboxId = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const escape = value => String(value ?? '').replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
const text = (value, fallback = '') => typeof value === 'string'
    ? [...value.replace(/[\p{C}\p{Zl}\p{Zp}]/gu, ' ').trim()].slice(0, 160).join('') || fallback : fallback;
const statusLabel = s => s[0].toUpperCase() + s.slice(1);

function normalizeRun(run, target) {
    if (!run || !runId.test(typeof run.id === 'string' ? run.id : '') || !statuses.has(run.status)
        || typeof run.timestamp !== 'string' || !Number.isFinite(Date.parse(run.timestamp))) return;
    const actor = historyActor(run.actor);
    return {
        id: run.id, title: text(run.title, 'Workflow run'), status: run.status,
        timestamp: new Date(run.timestamp).toISOString(), actor,
        sandbox: text(target.name, 'Workspace'), sandboxId: target.sandboxId,
        // Scope named actors by the sandbox credential, not by a potentially duplicate display name.
        actorKey: actor.kind === 'agent' && actor.name && target.sandboxId ? target.sandboxId : '',
        stages: (Array.isArray(run.stages) ? run.stages : []).slice(0, 40).flatMap(stage =>
            stage && Number.isSafeInteger(stage.number) && stage.number > 0 && statuses.has(stage.status)
                ? [{ number: stage.number, name: text(stage.title ?? stage.name, 'Workflow stage'), status: stage.status }] : []),
    };
}

function agentChoices(runs) {
    const agents = new Map();
    for (const { actor, actorKey, sandbox } of runs) {
        if (actor.kind === 'agent' && !agents.has(actorKey)) {
            agents.set(actorKey, { key: actorKey, label: actorKey ? actor.name : 'Name not recorded',
                description: actorKey ? sandbox : '' });
        }
    }
    return [...agents.values()].sort((a, b) => a.label.localeCompare(b.label) || a.key.localeCompare(b.key));
}

function matchFilter(run, filter) {
    if (filter.sandboxId && run.sandboxId !== filter.sandboxId) return false;
    if (filter.kind === 'all') return true;
    if (run.actor.kind !== filter.kind) return false;
    return filter.kind !== 'agent' || filter.key === undefined || filter.key === run.actorKey;
}

function actorLabel(run) {
    return run.actor.kind === 'manual' ? 'Manual'
        : run.actor.kind === 'agent' ? `Agent · ${run.actor.name || 'Name not recorded'}` : 'Unknown';
}

function viewHtml(runs, filter) {
    function filterLink(label, kind, key) {
        const current = filter.kind === kind && filter.key === key;
        return `<a href="command:${command}?${encodeURIComponent(JSON.stringify([{ kind, key, sandboxId: filter.sandboxId }]))}"${current ? ' aria-current="page"' : ''}>${escape(label)}</a>`;
    }
    const scoped = filter.sandboxId ? runs.filter(run => run.sandboxId === filter.sandboxId) : runs;
    const agents = agentChoices(scoped);
    const title = filter.kind === 'manual' ? 'Manual Runs'
        : filter.kind === 'agent' ? agents.find(agent => agent.key === filter.key)?.label || 'Agent Runs'
            : filter.kind === 'unknown' ? 'Unknown Executor' : 'All Runs';
    const layout = scoped.filter(run => matchFilter(run, filter)).map(run => `<tr>
<td><details><summary>${escape(run.title)}</summary>${run.stages.length ?
        `<ol>${run.stages.map(stage => `<li value="${stage.number}">${escape(stage.name)} · ${statusLabel(stage.status)}</li>`).join('')}</ol>`
        : '<p>No stage details recorded.</p>'}</details></td>
<td><span class="badge ${run.actor.kind}">${escape(actorLabel(run))}</span></td>
<td>${escape(run.sandbox)}</td><td>${statusLabel(run.status)}</td><td><time datetime="${run.timestamp}">${run.timestamp.slice(0, 16).replace('T', ' ')} UTC</time></td>
</tr>`).join('');
    return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<style>
body{padding:24px;max-width:1150px;margin:auto;background:var(--vscode-editor-background);color:var(--vscode-editor-foreground);font-family:var(--vscode-font-family)}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}a{color:var(--vscode-textLink-foreground)}
nav a,.badge{padding:3px 8px;border:1px solid var(--vscode-panel-border);border-radius:4px}
a[aria-current],.agent{background:var(--vscode-badge-background);color:var(--vscode-badge-foreground)}
.manual{border-color:var(--vscode-focusBorder)}.unknown{color:var(--vscode-descriptionForeground)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:620px}
th,td{padding:10px;text-align:left;border-bottom:1px solid var(--vscode-panel-border);vertical-align:top;overflow-wrap:anywhere}
th{color:var(--vscode-descriptionForeground)}summary{cursor:pointer}details ol{padding-left:22px}
</style></head><body><h1>Run History</h1><p>Executor and sandbox are shown separately. Older runs without a recorded executor remain Unknown.</p>
${filter.sandboxId ? `<p>Sandbox: ${escape(scoped[0]?.sandbox || filter.sandboxId)}</p>` : ''}<nav aria-label="Filter by executor">${filterLink('All Runs','all')}${filterLink('Manual','manual')}${filterLink('All Agents','agent')}
${agents.map(a => filterLink(a.description ? `${a.label} · ${a.description}` : a.label, 'agent', a.key)).join('')}
${scoped.some(run => run.actor.kind === 'unknown') ? filterLink('Unknown', 'unknown') : ''}</nav>
<h2>${escape(title)}</h2><div class="scroll"><table><thead><tr><th>Script / Workflow</th><th>Executor</th><th>Sandbox</th><th>Result</th><th>Time</th></tr></thead>
<tbody>${layout || '<tr><td colspan="5">No matching recent runs.</td></tr>'}</tbody></table></div></body></html>`;
}

function registerRunHistory(context, vscode, changes, readRuns) {
    let panel, filter = { kind: 'all' }, revision = 0;
    const valid = item => item && ['all', 'manual', 'agent', 'unknown'].includes(item.kind)
        && (item.sandboxId === undefined || (typeof item.sandboxId === 'string' && sandboxId.test(item.sandboxId)))
        && (item.key === undefined || (item.kind === 'agent' && typeof item.key === 'string' && item.key.length <= 36));
    async function refresh() {
        if (!panel) return;
        const current = panel, generation = ++revision;
        const runs = await readRuns();
        if (panel === current && revision === generation) current.webview.html = viewHtml(runs, filter);
    }
    const refreshSafe = () => void refresh().catch(() => {
        if (panel) panel.webview.html = '<p>Could not read the run history.</p>';
    });
    const root = [
        { label: 'All Runs', kind: 'all', icon: 'history' },
        { label: 'Manual Runs', kind: 'manual', icon: 'person' },
        { label: 'Agent Runs', kind: 'agent', icon: 'hubot' },
    ];
    context.subscriptions.push(
        vscode.window.registerTreeDataProvider('rpaSandbox.agent', {
            onDidChangeTreeData: changes.event,
            async getChildren(node) {
                if (!node) return root;
                if (node !== root[2]) return [];
                return agentChoices(await readRuns()).map(agent => ({
                    label: agent.label, description: agent.description, kind: 'agent', key: agent.key, icon: 'hubot',
                }));
            },
            getTreeItem(node) {
                const item = new vscode.TreeItem(node.label, node === root[2] ?
                    vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
                item.id = node.key === undefined ? node.kind : `agent:${node.key}`;
                item.iconPath = new vscode.ThemeIcon(node.icon);
                item.description = node.description;
                item.command = { command, title: 'Open Run History', arguments: [{ kind: node.kind, key: node.key }] };
                return item;
            },
        }),
        vscode.commands.registerCommand(command, selection => {
            filter = valid(selection) ? { kind: selection.kind, key: selection.key, sandboxId: selection.sandboxId } : { kind: 'all' };
            if (panel) panel.reveal();
            else {
                panel = vscode.window.createWebviewPanel('rpaSandbox.runHistory', 'RPA Sandbox · Run History',
                    vscode.ViewColumn.One, { enableScripts: false, enableCommandUris: [command] });
                panel.onDidDispose(() => { panel = undefined; });
            }
            refreshSafe();
        }),
        changes.event(refreshSafe),
        { dispose: () => panel?.dispose() },
    );
}

module.exports = { normalizeRun, agentChoices, matchFilter, viewHtml, registerRunHistory };
