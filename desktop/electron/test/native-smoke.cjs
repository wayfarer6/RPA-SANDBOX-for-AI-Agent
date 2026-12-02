const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const net = require('node:net');
const { BrowserWindow } = require('electron');

async function run(window) {
    const fixtures = path.join(process.env.RPA_ELECTRON_TEST_PROFILE, 'prototype-library', 'rpa-runs');
    await fs.mkdir(fixtures, { recursive: true });
    for (const [digit, kind, name] of [['a','manual'],['b','agent','Sage']]) {
        const id = digit.repeat(32);
        await fs.writeFile(path.join(fixtures, id + '.json'), JSON.stringify({
            id, title: 'Open demo browser', status: 'passed', timestamp: '2026-12-01T09:00:00Z',
            actor: { kind, ...(name ? { name } : {}) }, stages: [{number:1,name:'Open browser',status:'passed'}],
        }));
    }
    const answer = await window.webContents.executeJavaScript(`(async () => {
        const waitFor = async (pred) => {
            for (let n = 0; n < 120; n++) {
                if (pred()) return;
                if (document.getElementById('error').textContent) throw Error(document.getElementById('error').textContent);
                await new Promise(r => setTimeout(r, 75));
            }
            throw Error('The library did not render the expected state.');
        };
        const $ = id => document.getElementById(id);
        const collection = label => [...document.querySelectorAll('#collections strong')].some(el => el.textContent === label);
        const page = name => document.querySelector('[data-page="' + name + '"]');
        const title = () => document.querySelector('#shell-page h1')?.textContent;
        await waitFor(() => title() === 'Home');
        const pages = ['Home'];
        for (const [name, label] of [['sandboxes','Sandboxes'], ['history','Run History'],
            ['agents','MCP Connection'], ['settings','Settings & Diagnostics']]) {
            page(name).click();
            await waitFor(() => title() === label);
            if (name === 'history') {
                const history = document.querySelector('#shell-page');
                if (!history.textContent.includes('Agent: Sage') || !history.textContent.includes('Manual')) {
                    throw Error('Run history did not show its recorded executors.');
                }
                const filter = history.querySelector('select');
                filter.value = 'manual';
                filter.dispatchEvent(new Event('change'));
                const rows = [...history.querySelectorAll('tbody tr')];
                if (rows.length !== 1 || !rows[0].textContent.includes('Manual')) throw Error('Manual run filter was incorrect.');
                filter.value = 'all';
                filter.dispatchEvent(new Event('change'));
            }
            pages.push(label);
        }
        page('workflows').click();
        await waitFor(() => !$('workflows-page').hidden && collection('Juice Shop') && collection('Banking Demos') &&
            document.querySelector('#collections .icon')?.getBoundingClientRect().width > 0);
        const iconCount = document.querySelectorAll('#collections .icon').length;
        const iconSize = document.querySelector('#collections .icon').getBoundingClientRect().width;
        const folders = document.querySelectorAll('#folders .card').length;
        const unavailable = typeof window.require === 'undefined' && typeof window.process === 'undefined';
        $('search').value = 'bank';
        $('search').dispatchEvent(new Event('input'));
        await waitFor(() => collection('Banking Demos') && !collection('Juice Shop'));
        $('search').value = '';
        $('search').dispatchEvent(new Event('input'));
        await waitFor(() => collection('Juice Shop'));
        $('new-folder').click();
        await waitFor(() => $('prompt').open);
        $('prompt-fields').querySelector('input').value = 'Smoke Folder';
        $('prompt-save').click();
        await waitFor(() => document.getElementById('folders').textContent.includes('Smoke Folder'));
        [...document.querySelectorAll('#folders button')].find(el => el.textContent.includes('Smoke Folder')).click();
        await waitFor(() => $('trail').textContent.includes('Smoke Folder'));
        $('new-collection').click();
        await waitFor(() => $('prompt').open);
        $('prompt-fields').querySelector('input').value = 'Smoke Collection';
        $('prompt-save').click();
        await waitFor(() => collection('Smoke Collection'));
        const inFolder = (await window.rpaLibrary.request('catalog')).collections.find(i => i.title === 'Smoke Collection').folder_id;
        $('delete-folder').click();
        await waitFor(() => $('prompt').open);
        $('prompt-save').click();
        await waitFor(() => !$('trail').textContent.includes('Smoke Folder') && collection('Smoke Collection'));
        const open = (await window.rpaLibrary.request('catalog')).collections.find(i => i.title === 'Smoke Collection');
        await window.rpaLibrary.request('delete-collection',{id:open.id});
        $('root-folder').click();
        return { iconCount, iconSize, folders, pages, unavailable, movedIntoFolder: !!inFolder, FolderDeletePreservedCollection: open.folder_id === null };
    })()`);
    assert.equal(answer.iconCount, 3);
    assert.equal(answer.iconSize, 56);
    assert.equal(answer.folders, 2);
    assert.deepEqual(answer.pages, ['Home','Sandboxes','Run History','MCP Connection','Settings & Diagnostics']);
    assert.equal(answer.unavailable, true);
    assert.equal(answer.movedIntoFolder, true);
    assert.equal(answer.FolderDeletePreservedCollection, true);
    const fixture = net.createServer(client => {
        client.on('error', () => {});
        client.end('RFB 003.008\n');
    });
    await new Promise((resolve,reject) => { fixture.once('error',reject); fixture.listen(0,'127.0.0.1',resolve); });
    try {
        const ready = await window.webContents.executeJavaScript(`(async () => {
            const page = name => document.querySelector('[data-page="' + name + '"]');
            const waits = async (fn) => {
                for(let i=0;i<150;i++) {
                    if(fn()) return;
                    if(document.getElementById('error').textContent && !document.getElementById('error').textContent.endsWith('…')) {
                        throw Error(document.getElementById('error').textContent);
                    }
                    await new Promise(r=>setTimeout(r,80));
                }
                throw Error('Expected UI state did not appear.');
            };
            const button = name => Array.from(document.querySelectorAll('#shell-page button')).find(el=>el.textContent===name);
            page('sandboxes').click();
            await waits(()=>button('Add Desktop…'));
            button('Add Desktop…').click();
            await waits(()=>document.getElementById('prompt').open);
            const fields = [...document.querySelectorAll('#prompt-fields input')];
            fields[0].value = 'Test Desktop';
            fields[1].value = '127.0.0.1';
            fields[2].value = '${fixture.address().port}';
            document.getElementById('prompt-save').click();
            await waits(()=>button('Check Connection'));
            button('Check Connection').click();
            await waits(()=>document.querySelector('#shell-page').textContent.includes('Reachable'));
            button('Open Desktop…').click();
            await waits(()=>document.getElementById('prompt').open);
            document.getElementById('prompt-save').click();
            return true;
        })()`);
        assert.equal(ready, true);
        let viewer;
        for (let i = 0; i < 250; i++) {
            viewer = BrowserWindow.getAllWindows().find(candidate => candidate.id !== window.id &&
                /^http:\/\/127\.0\.0\.1:\d+\//.test(candidate.webContents.getURL()) && !candidate.webContents.isLoading());
            if (viewer) break;
            await new Promise(resolve => setTimeout(resolve, 80));
        }
        assert.ok(viewer, 'The real bundled recorder viewer did not load');
        assert.equal(await viewer.webContents.executeJavaScript("typeof window.require === 'undefined'"), true);
        viewer.close();
        answer.localViewer = true;
    } finally {
        await new Promise(resolve => fixture.close(resolve));
    }

    if (process.env.RPA_ELECTRON_FULL_SMOKE === '1') {
        await window.webContents.executeJavaScript(`(async()=>{
            for(let i=0;i<150;i++){
                if(document.getElementById('error').textContent.includes('Desktop viewer closed')) return;
                await new Promise(resolve=>setTimeout(resolve,80));
            }
            throw Error('The first test viewer did not close.');
        })()`);
        answer.recordReplay = await require('./rfb-journey.cjs').run(window);
    }
    if (process.env.RPA_ELECTRON_PARITY_SMOKE === '1') answer.parity = await require('./service-parity.cjs').run(window);
    if (process.env.RPA_ELECTRON_HTTP_SMOKE === '1') answer.http = await require('./http-smoke.cjs').run(window);
    const output = process.env.RPA_ELECTRON_SMOKE_SCREENSHOT;
    if (output) {
        const allowed = path.resolve(process.env.RPA_ELECTRON_TEST_PROFILE);
        const location = path.resolve(output);
        assert.equal(path.dirname(location), allowed);
        const finished = new Promise(resolve => window.webContents.once('did-finish-load', resolve));
        window.reload();
        await finished;
        // Wait for the real screenshot content, not for an arbitrary frame.
        await window.webContents.executeJavaScript(`(async () => {
            for (let i = 0; i < 100; i++) {
                const card = [...document.querySelectorAll('.card strong')].find(el => el.textContent === 'Juice Shop');
                if (card) { document.querySelector('[data-page=workflows]').click(); card.closest('button').click(); return; }
                await new Promise(r => setTimeout(r, 50));
            }
            throw Error('Screenshot cards did not load');
        })()`);
        await fs.writeFile(location, (await window.webContents.capturePage()).toPNG());
        for (const [route, label] of [['home','Home'],['sandboxes','Sandboxes'],['history','Run History'],['settings','Settings & Diagnostics']]) {
            await window.webContents.executeJavaScript(`(async () => {
                document.querySelector('[data-page=${route}]').click();
                for (let i=0;i<100;i++) {
                    if (document.querySelector('#shell-page h1')?.textContent === '${label}') return;
                    await new Promise(r=>setTimeout(r,50));
                }
                throw Error('Screenshot route did not load');
            })()`);
            await fs.writeFile(path.join(allowed, route + '.png'), (await window.webContents.capturePage()).toPNG());
        }
    }
    return answer;
}
module.exports = { run };
