const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { BrowserWindow } = require('electron');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(check, message, seconds = 30) {
    const end = Date.now() + seconds * 1000;
    while (Date.now() < end) {
        const ready = await check();
        if (ready) return ready;
        await delay(250);
    }
    throw Error(message);
}
async function run(window) {
    const engine = process.env.RPA_ELECTRON_MANAGED_SMOKE;
    assert.ok(['docker', 'podman'].includes(engine));
    const call = source => window.webContents.executeJavaScript(source);
    const button = label => `[...document.querySelectorAll('#shell-page button')].find(el=>el.textContent===${JSON.stringify(label)})`;
    const click = async label => {
        await until(() => call(`Boolean(${button(label)})`), 'Missing action: ' + label);
        await call(`${button(label)}.click()`);
    };
    const state = text => call(`(() => {
        const status = document.querySelector('#error').textContent;
        if (status && !status.startsWith('Working on') && !status.startsWith('Desktop viewer closed')) throw Error(status);
        const action = ${button('Start Sandbox…')};
        return Boolean(action?.closest('article')?.textContent.includes(${JSON.stringify(text)}));
    })()`);
    await until(() => call("Boolean(document.querySelector('[data-page=sandboxes]'))"), 'Missing Sandboxes navigation');
    await call("document.querySelector('[data-page=sandboxes]').click()");
    await click('Check Status');
    await until(() => state('Not created'), 'Initial sandbox status was incorrect');
    await click('Start Sandbox…');
    await until(() => call("document.querySelector('#prompt').open && !!document.querySelector('#prompt select')"), 'Missing engine picker');
    await call(`document.querySelector('#prompt select').value=${JSON.stringify(engine)};document.querySelector('#prompt-save').click()`);
    await until(() => state('Running'), engine + ' did not start', 1200);
    process.stderr.write(engine + ': desktop started\n');
    await click('Open Managed Desktop');
    const viewer = await until(() => BrowserWindow.getAllWindows().find(candidate => candidate.id !== window.id &&
        candidate.webContents.getURL().startsWith('http://127.0.0.1:')), 'The viewer did not open');
    try {
        await until(async () => {
            const frame = viewer.webContents.mainFrame.frames.find(child => child.url.includes('/vnc.html'));
            if (!frame) return false;
            try {
                return await frame.executeJavaScript("document.documentElement.classList.contains('noVNC_connected') && document.querySelector('canvas')?.width >= 1000");
            } catch { return false; }
        }, 'noVNC did not authenticate and render the desktop');
        if (process.env.RPA_ELECTRON_SMOKE_SCREENSHOT) {
            await delay(850); // Wait for noVNC’s connection overlay to fade.
            await fs.writeFile(process.env.RPA_ELECTRON_SMOKE_SCREENSHOT, (await viewer.webContents.capturePage()).toPNG());
        }
    } finally { viewer.close(); }
    await until(() => call("document.getElementById('error').textContent.includes('Desktop viewer closed')"), 'The viewer did not close');
    await click('Stop Sandbox');
    await until(() => state('Stopped'), 'The sandbox did not stop');
    return { engine, started: true, authenticatedDesktop: true, stopped: true };
}
module.exports = {run};
