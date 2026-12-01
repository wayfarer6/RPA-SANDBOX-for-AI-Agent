const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');

async function run(window) {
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
        await waitFor(() => collection('Juice Shop') && collection('Banking Demos'));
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
        return { iconCount, iconSize, folders, unavailable, movedIntoFolder: !!inFolder, FolderDeletePreservedCollection: open.folder_id === null };
    })()`);
    assert.equal(answer.iconCount, 3);
    assert.equal(answer.iconSize, 56);
    assert.equal(answer.folders, 2);
    assert.equal(answer.unavailable, true);
    assert.equal(answer.movedIntoFolder, true);
    assert.equal(answer.FolderDeletePreservedCollection, true);
    const output = process.env.RPA_ELECTRON_SMOKE_SCREENSHOT;
    if (output) {
        const allowed = path.resolve(process.env.RPA_ELECTRON_TEST_PROFILE);
        const location = path.resolve(output);
        assert.equal(path.dirname(location), allowed);
        await window.reload();
        // Wait for the real screenshot content, not for an arbitrary frame.
        await window.webContents.executeJavaScript(`(async () => {
            for (let i = 0; i < 100; i++) {
                const card = [...document.querySelectorAll('.card strong')].find(el => el.textContent === 'Juice Shop');
                if (card) { card.closest('button').click(); return; }
                await new Promise(r => setTimeout(r, 50));
            }
            throw Error('Screenshot cards did not load');
        })()`);
        await fs.writeFile(location, (await window.webContents.capturePage()).toPNG());
    }
    return answer;
}
module.exports = { run };
