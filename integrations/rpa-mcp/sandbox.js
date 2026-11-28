const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const vscode = require('vscode');
const { chooseWorkspace, pythonCommand } = require('./setup');
const execute = promisify(execFile);

function registerSandbox(context) {
    const output = vscode.window.createOutputChannel('RPA Sandbox Containers');
    context.subscriptions.push(output);
    const busy = new Set();
    for (const action of ['start', 'stop', 'status']) {
        context.subscriptions.push(vscode.commands.registerCommand(
            `rpaSandbox.sandbox${action[0].toUpperCase()}${action.slice(1)}`, async () => {
                const folder = await chooseWorkspace();
                if (!folder) return;
                const workspace = folder.uri.fsPath;
                if (busy.has(workspace)) return vscode.window.showInformationMessage('A container operation is already running for this workspace.');
                let engine = 'docker';
                if (action === 'start') {
                    engine = await vscode.window.showQuickPick(['docker', 'podman'], { placeHolder: 'Choose the running container engine (CPU desktop)' });
                    if (!engine) return;
                }
                busy.add(workspace);
                try {
                    output.appendLine(`${action}: ${workspace}. Build logs: ${workspace}/sandbox/${engine}-cpu.log`);
                    output.show(true);
                    await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification,
                        title: `RPA Sandbox: ${action} workspace container`, cancellable: false }, async () => {
                        const { stdout } = await execute(pythonCommand(folder.uri), [context.asAbsolutePath('server/sandbox_runtime.py'),
                            workspace, action, '--engine', engine], { timeout: 3700000, maxBuffer: 1024 * 1024, windowsHide: true });
                        const state = JSON.parse(stdout);
                        output.appendLine(JSON.stringify(state, null, 2));
                        if (action === 'start') {
                            const config = vscode.workspace.getConfiguration('rpaSandbox', folder.uri);
                            await config.update('vncHost', state.host, vscode.ConfigurationTarget.WorkspaceFolder);
                            await config.update('vncPort', state.port, vscode.ConfigurationTarget.WorkspaceFolder);
                            vscode.window.showInformationMessage(`Ubuntu desktop ready at ${state.host}:${state.port}. Open Web Console / Replay to view it.`);
                        }
                    });
                } catch (error) {
                    output.appendLine(error.stderr || error.message);
                    vscode.window.showErrorMessage('Container operation failed. See RPA Sandbox Containers output and the workspace sandbox log.');
                } finally { busy.delete(workspace); }
            }));
    }
}
module.exports = { registerSandbox };
