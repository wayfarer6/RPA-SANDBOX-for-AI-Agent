'use strict';
const api = window.rpaLibrary;
const $ = id => document.getElementById(id);
const labels = {folder:'📁', document:'📄', spreadsheet:'📊', mail:'✉️', calendar:'📅', browser:'🌐',
    automation:'⚙️', juice:'🧃', bank:'🏦'};
let catalog = { folders: [], collections: [], icons: [] };
let folderId = '', activeId = '';
function node(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
}
function action(label, run, cls) {
    const e = node('button', label, cls);
    e.type = 'button';
    e.addEventListener('click', () => fire(run));
    return e;
}
function fire(run) {
    $('error').textContent = '';
    Promise.resolve().then(run).catch(error => { $('error').textContent = error.message.replace(/^Error invoking remote method '[^']+': Error: /, ''); });
}
function badge(item, fallback = 'folder') {
    const kind = item.icon || fallback;
    const icon = node('span', undefined, `icon ${Object.hasOwn(labels, kind) ? kind : 'folder'}`);
    icon.setAttribute('aria-hidden', 'true');
    if (item.icon_data && /^[A-Za-z0-9+/]+={0,2}$/.test(item.icon_data)) {
        const img = node('img');
        img.src = 'data:image/png;base64,' + item.icon_data;
        img.alt = '';
        icon.append(img);
    } else icon.textContent = labels[kind] || labels.folder;
    return icon;
}
function card(item, info, selected, run) {
    const e = action('', run, 'card' + (selected ? ' selected' : ''));
    if (selected) e.setAttribute('aria-current', 'true');
    const text = node('span', undefined, 'text');
    text.append(node('strong', item.title), node('span', info, 'secondary'));
    e.append(badge(item), text, node('span', '›', 'secondary'));
    return e;
}
const quant = (n, singular) => `${n} ${singular}${n === 1 ? '' : 's'}`;
function matches(item, query) {
    return query === '' || item.title.toLocaleLowerCase().includes(query);
}
function render() {
    const term = $('search').value.trim().toLocaleLowerCase();
    const folder = catalog.folders.find(item => item.id === folderId);
    if (!folder) folderId = '';
    $('trail').textContent = folder ? ' / ' + folder.title : ' / All folders';
    $('folder-actions').hidden = !folder;
    $('folders-section').hidden = Boolean(folder);
    const folders = folder ? [] : catalog.folders.filter(item => matches(item, term));
    const filtered = catalog.collections.filter(item => (folder ? item.folder_id === folder.id : (!item.folder_id || Boolean(term)))
        && matches(item, term));
    $('folder-count').textContent = quant(folders.length, 'folder');
    $('collection-count').textContent = quant(filtered.length, 'collection');
    $('folders').replaceChildren(...folders.map(item => card(item, quant(item.count, 'collection'), false, () => {
        folderId = item.id;
        activeId = '';
        render();
    })));
    if (!folders.length) $('folders').append(node('p', term ? 'No matching folders.' : 'No folders yet.', 'count-empty'));
    if (!filtered.some(item => item.id === activeId)) activeId = filtered[0]?.id ?? '';
    $('collections').replaceChildren(...filtered.map(item => card(item, quant(item.workflows.length, 'workflow'),
        activeId === item.id, () => { activeId = item.id; render(); })));
    if (!filtered.length) $('collections').append(node('p', term ? 'No matching collections.' : 'No collections here yet.', 'count-empty'));
    renderDetail(filtered.find(item => item.id === activeId));
}
async function refresh(preferred) {
    catalog = await api.request('catalog');
    if (preferred) activeId = preferred;
    render();
}
function field(label, value, type = 'input') {
    const l = node('label', label);
    const input = node(type);
    input.value = value;
    l.append(input);
    return [l, input];
}
function popup(title, elements, verb, values) {
    const dlg = $('prompt');
    if (dlg.open) return Promise.resolve(null);
    $('prompt-title').textContent = title;
    $('prompt-save').textContent = verb;
    $('prompt-fields').replaceChildren(...elements);
    dlg.returnValue = '';
    dlg.showModal();
    return new Promise(resolve => {
        function submit(event) {
            event.preventDefault();
            dlg.close('save');
        }
        $('prompt-form').addEventListener('submit', submit);
        dlg.addEventListener('close', () => {
            $('prompt-form').removeEventListener('submit', submit);
            resolve(dlg.returnValue === 'save' ? values() : null);
        }, { once: true });
    });
}
async function editCollection(item) {
    const [name, title] = field('Collection name', item?.title || '');
    title.required = true; title.maxLength = 160;
    const [target, app] = field('Target application (optional)', item?.target_app || '');
    app.maxLength = 200;
    const [des, description] = field('Description (optional)', item?.description || '', 'textarea');
    description.rows = 4; description.maxLength = 4000;
    const args = await popup(item ? 'Edit Collection' : 'New Collection', [name, target, des], 'Save', () =>
        ({ title: title.value, target: app.value, description: description.value }));
    if (!args) return;
    if (item) args.id = item.id;
    const result = await api.request(item ? 'edit-collection' : 'new-collection', args);
    if (!item && folderId) await api.request('move-collection', { id: result.id, folder_id: folderId });
    await refresh(item?.id || result.id);
}
async function folderDialog(item) {
    const [label, title] = field('Folder name', item?.title || '');
    title.required = true; title.maxLength = 80;
    const values = await popup(item ? 'Rename Folder' : 'New Folder', [label], 'Save', () => ({ title: title.value }));
    if (values) {
        if (item) values.id = item.id;
        await api.request(item ? 'rename-folder' : 'new-folder', values);
        await refresh();
    }
}
async function removeFolder() {
    const target = catalog.folders.find(item => item.id === folderId);
    if (target && await popup('Remove Folder?', [node('p', `“${target.title}” will be removed. Its collections return to the library. No recordings will be deleted.`)], 'Remove Folder', () => true)) {
        await api.request('delete-folder', { id: folderId });
        folderId = '';
        await refresh();
    }
}
async function move(item) {
    const [label, input] = field('Destination', '', 'select');
    for (const f of [{id:'',title:'Library root'}, ...catalog.folders]) {
        const option = node('option', f.title); option.value = f.id; input.append(option);
    }
    input.value = item.folder_id || '';
    const chosen = await popup('Move Collection', [label], 'Move', () => ({id:item.id,folder_id:input.value}));
    if (chosen) { await api.request('move-collection', chosen); folderId = chosen.folder_id; await refresh(item.id); }
}
async function iconPicker(item) {
    const [label, select] = field('Built-in icon', '', 'select');
    for (const name of catalog.icons) {
        const option = node('option', `${labels[name] || ''}  ${name[0].toUpperCase()}${name.slice(1)}`);
        option.value = name; select.append(option);
    }
    select.value = item.icon || 'folder';
    if (item.icon_data) select.disabled = true;
    if (await popup('Change Collection Icon', [label, ...(item.icon_data ? [node('p','Remove the current image to use a built-in icon.')] : [])], 'Done', () => true)
        && !select.disabled) {
        await api.request('icon', {id:item.id, icon:select.value}); await refresh(item.id);
    }
}
async function addWorkflows(item) {
    const options = (await api.request('recordings')).filter(entry => !item.workflows.includes(entry.workflow));
    if (!options.length) {
        await popup('Add Workflows', [node('p','No other recordings were found in this folder.')], 'Close', () => true);
        return;
    }
    const fields = options.map(entry => {
        const l = node('label', entry.title, 'check');
        const input = node('input'); input.type = 'checkbox'; input.value = entry.workflow; l.append(input); return l;
    });
    const workflows = await popup('Add Workflows', fields, 'Add', () =>
        fields.map(label => label.querySelector('input')).filter(input => input.checked).map(input => input.value));
    if (workflows?.length) { await api.request('add-members', {id:item.id,workflows}); await refresh(item.id); }
}
function renderDetail(item) {
    const aside = $('detail');
    aside.replaceChildren();
    if (!item) { aside.append(node('p', 'Select a collection to see its workflows.', 'desc')); return; }
    const head = node('div', undefined, 'detail-head');
    const heading = node('div');
    heading.append(node('h2', item.title), node('span', quant(item.workflows.length,'workflow'), 'secondary'));
    head.append(badge(item), heading);
    const tools = node('div', undefined, 'actions');
    tools.append(action('Edit Collection…', () => editCollection(item)), action('Move…', () => move(item)),
        action('Change Icon…', () => iconPicker(item)), action('Upload Icon…', async () => {
            if (await api.chooseIcon(item.id)) await refresh(item.id);
        }));
    if (item.icon_data) tools.append(action('Remove Image', async () => { await api.clearIcon(item.id); await refresh(item.id); }));
    const items = node('ul', undefined, 'workflow-rows');
    for (const rec of item.recordings) {
        const li = node('li');
        const text = node('label', rec.title || rec.workflow);
        const c = node('input');
        c.type = 'checkbox'; c.value = rec.workflow;
        text.prepend(c); li.append(text); items.append(li);
    }
    const members = node('div', undefined, 'actions');
    members.append(action('Export ZIP…',async()=>{ await api.archive('export',item.id); }),
        action('Add Workflows…', () => addWorkflows(item), 'primary'),
        action('Remove Selected', async () => {
            const workflows = [...items.querySelectorAll('input:checked')].map(c => c.value);
            if (!workflows.length) return;
            await api.request('remove-members', {id:item.id, workflows}); await refresh(item.id);
        }),
        action('Delete Collection…', async () => {
            if (await popup('Delete Collection?', [node('p','Only the collection and its membership will be removed. The original recordings remain.')], 'Delete Collection', () => true)) {
                await api.request('delete-collection', {id:item.id}); await refresh();
            }
        }));
    aside.append(head, tools, node('p', item.description || '', 'desc'), node('h3', 'Workflows'));
    aside.append(items.childElementCount ? items : node('p','No workflows yet.', 'desc'), members);
}
$('prompt-cancel').addEventListener('click', () => $('prompt').close('cancel'));
$('search').addEventListener('input', render);
$('root-folder').addEventListener('click', () => { folderId = ''; activeId = ''; render(); });
$('import-archive').addEventListener('click',()=>fire(async()=>{const item=await api.archive('import');if(item)await refresh(item.id);}));
$('import-example').addEventListener('click',()=>fire(async()=>{const item=await api.importExample();if(item)await refresh(item.id);}));
$('new-folder').addEventListener('click', () => fire(() => folderDialog()));
$('new-collection').addEventListener('click', () => fire(() => editCollection()));
$('rename-folder').addEventListener('click', () => fire(() => folderDialog(catalog.folders.find(item => item.id === folderId))));
$('delete-folder').addEventListener('click', () => fire(removeFolder));
$('open-directory').addEventListener('click', () => fire(async () => {
    if (await api.chooseFolder()) { folderId = ''; activeId = ''; await refresh(); document.dispatchEvent(new Event('library-changed')); }
}));
fire(async () => {
    if (!(await api.boot()).ready) throw new Error('The bundled Python resources are not ready.');
    await refresh();
});
