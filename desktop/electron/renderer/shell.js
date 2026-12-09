'use strict';
(() => {
    const panels = {
        home: ['Home', 'WORKSPACE', 'Open a desktop, organize recordings, or pick up where you left off.'],
        sandboxes: ['Sandboxes', 'DESKTOPS', 'Connect to a desktop you already manage. No virtual machine is started automatically.'],
        history: ['Run History', 'ACTIVITY', 'Review saved workflow runs. The executor and the desktop are listed separately.'],
        agents: ['MCP Connection', 'OPTIONAL SETUP', 'Recording and replay do not require an AI account. Connect an agent only if you want one to run workflows.'],
        settings: ['Settings & Diagnostics', 'SETUP', 'Review the selected recording library and the components included in this build.'],
    };
    const nav = [...document.querySelectorAll('nav [data-page]')];
    let current = 'home', revision = 0, executorFilter = 'all';
    let selectedRun = null, managedStatus='Not checked';

    function status(label, css) { return node('span', label, 'status-tag' + (css ? ' ' + css : '')); }
    function feature(icon, title, description, controls = [], signal) {
        const container = node('article', undefined, 'feature');
        const heading = node('div', undefined, 'feature-head');
        const words = node('div');
        words.append(node('h3', title));
        if (signal) words.append(signal);
        heading.append(badge({ icon }), words);
        container.append(heading, node('p', description));
        if (controls.length) {
            const buttons = node('div', undefined, 'actions');
            buttons.append(...controls);
            container.append(buttons);
        }
        return container;
    }
    function show(title, kicker, description, content) {
        const heading = node('header', undefined, 'page-head');
        const words = node('div');
        words.append(node('p', kicker, 'kicker'), node('h1', title));
        heading.append(words);
        $('shell-page').replaceChildren(heading, node('p', description, 'shell-lead'), content);
    }
    function layout(primary, secondary) {
        const shell = node('div', undefined, 'shell-layout');
        const list = node('div', undefined, 'feature-list');
        const side = node('aside', undefined, 'shell-details');
        list.append(...primary); side.append(...secondary);
        shell.append(list, side);
        return shell;
    }
    function targetStatus(ws) {
        if (!ws.desktop) return status('Not configured');
        if (!ws.lastCheck) return status('Not checked');
        return ws.lastCheck.reachable ? status('Reachable', 'ok') : status('No VNC response', 'warn');
    }
    async function editDesktop(existing) {
        const [name, label] = field('Desktop name', existing?.label || 'My desktop');
        const [hostLabel, host] = field('VNC host', existing?.host || '127.0.0.1');
        const [portLabel, port] = field('VNC port', String(existing?.port || 5900));
        label.required = true; label.maxLength = 64; host.required = true;
        port.required = true; port.inputMode = 'numeric'; port.pattern = '[0-9]{1,5}';
        const saved = await popup('Desktop Connection', [name, hostLabel, portLabel,
            node('p', 'Use an existing VNC server you control. The password is asked for only when opening it.')],
            'Save Desktop', () => ({ label: label.value, host: host.value, port: port.value }));
        if (saved) { await api.saveDesktop(saved, existing ? existing.host + '|' + existing.port : ''); await renderPage(); }
    }
    async function openDesktop(mode) {
        const [label, secret] = field('VNC password (optional)', '');
        secret.type = 'password'; secret.autocomplete = 'off'; secret.maxLength = 512;
        const password = await popup(mode === 'record' ? 'Record Desktop' : 'Open Desktop', [label,
            node('p', 'The password is used for this viewer session and is not saved.')],
            mode === 'record' ? 'Start Recording' : 'Open Viewer', () => secret.value);
        if (password !== null) {
            $('error').textContent = 'Opening the local desktop viewer…';
            await api.openDesktop(mode, password);
            $('error').textContent = '';
        }
    }
    async function checkDesktop() {
        $('error').textContent = 'Checking the VNC address…';
        try { await api.probeDesktop(); }
        finally { $('error').textContent = ''; }
        await renderPage();
    }
    function home(ws, rows) {
        return layout([
            feature('browser','Open a desktop', 'Connect to an existing VNC desktop. Use the same place to check the connection or record an action.',
                [action(ws.desktop ? 'Open Sandboxes' : 'Set Up a Desktop', () => go('sandboxes'), 'primary')], targetStatus(ws)),
            feature('folder','Browse the workflow library', 'Find collections by their icon or name, then see the workflows inside.',
                [action('Open Workflows', () => go('workflows'))]),
            feature('automation','Use an AI agent', 'Optional. Get the local connection settings after your desktop is ready.',
                [action('MCP Connection', () => go('agents'))]),
        ], [
            feature('document','Recording Library', ws.directoryLabel, [action('Library Settings', () => go('settings'))]),
            feature('calendar','Recent Runs', rows.length ?
                rows.slice(0, 2).map(run => run.title + ' · ' + run.state).join('  /  ') : 'No runs have been saved in this library yet.',
                [action('View Run History', () => go('history'))]),
        ]);
    }
    function desktopKey(item) { return item.host + '|' + item.port; }
    let studioPanel = null, studioObserver = null;
    function studioBounds() {
        const {x,y,width,height}=studioPanel.getBoundingClientRect();
        return {x,y,width,height};
    }
    async function leaveStudio() {
        if (!studioPanel) return;
        studioObserver.disconnect();
        studioPanel=null;
        await api.closeStudio();
    }
    async function openStudio(options) {
        if (studioPanel) throw Error('Close the current workspace first.');
        const page = $('shell-page');
        const viewport=node('div',undefined,'studio-frame');
        viewport.setAttribute('aria-label','Integrated desktop workspace');
        const back=action('Close Workspace', async()=>{
            await leaveStudio(); await renderPage();
        });
        const header=node('header',undefined,'page-head');
        const title=node('h1',options.focus?'Recorder':'Desktop Workspace');
        header.append(title,back); page.replaceChildren(header,viewport);
        studioPanel=viewport;
        studioObserver=new ResizeObserver(()=>{ if(studioPanel===viewport) api.placeStudio(studioBounds()).catch(()=>{}); });
        try {
            await api.studio(options,studioBounds());
            if(studioPanel===viewport) {
                studioObserver.observe(viewport);
                await api.placeStudio(studioBounds());
            }
        } catch(error) { await leaveStudio(); await renderPage(); throw error; }
    }
    async function openMulti(ws) {
        const labels = (ws.desktops || []).map(item => {
            const label=node('label',item.label,'check'), input=node('input');
            input.type='checkbox'; input.checked=true; input.value=desktopKey(item);
            label.append(input); return label;
        });
        const keys=await popup('Choose Multi-View Desktops',labels,'Open Multi-View',()=>labels
            .map(label=>label.querySelector('input')).filter(input=>input.checked).map(input=>input.value));
        if (keys?.length) await openStudio({keys,focus:false});
    }
    async function engineAction(op, ws) {
        let selected;
        if (op==='start') {
            const [label, picker]=field('Container engine','','select');
            for (const [value,name] of [['docker','Docker'],['podman','Podman']]) {
                const option=node('option',name); option.value=value; picker.append(option);
            }
            picker.value=ws.containerEngine;
            selected=await popup('Start Managed Sandbox',[label,node('p','The first start may download an Ubuntu container image.')],
                'Start Sandbox',()=>picker.value);
            if (!selected) return;
        }
        $('error').textContent='Working on the managed desktop…';
        try {
            const result=await api.managed(op,selected);
            managedStatus=result.status==='not_created' ? 'Not created' :
                result.status.charAt(0).toUpperCase()+result.status.slice(1);
        } finally { $('error').textContent=''; }
        await renderPage();
    }
    function sandboxes(ws) {
        const actions = [action(ws.desktop ? 'Edit Connection…' : 'Add Desktop…', () => editDesktop(ws.desktop), ws.desktop ? '' : 'primary')];
        if (ws.desktop) actions.push(action('Check Connection', checkDesktop));
        if (ws.desktop && ws.python && ws.recorder) actions.push(action('Open Desktop…', () => openDesktop('console'), 'primary'),
            action('Record Desktop…', () => openStudio({keys:[desktopKey(ws.desktop)],focus:true})));
        if (ws.desktop) actions.push(action('Add Another Desktop…',()=>editDesktop(null)));
        if (ws.desktops?.length) actions.push(action('Open Multi-View…',()=>openMulti(ws)));
        const alternatives=(ws.desktops||[]).filter(item=>!ws.desktop || desktopKey(item)!==desktopKey(ws.desktop));
        const saved = alternatives.map(item=>feature('browser',item.label,item.host+':'+item.port,[
            action('Select',async()=>{ await api.chooseDesktop(desktopKey(item)); await renderPage(); }),
            action('Remove Connection…',async()=>{
                if(await popup('Remove Saved Connection?',[node('p','This removes only the saved address, not the desktop.')],'Remove',()=>true)){
                    await api.chooseDesktop(desktopKey(item),true); await renderPage();
                }
            }),
        ]));
        return layout([
            feature('browser', ws.desktop?.label || 'Existing VNC desktop',
                ws.desktop ? ((ws.desktop.host.includes(':') ? '[' + ws.desktop.host + ']' : ws.desktop.host) + ':' + ws.desktop.port)
                    : 'Add the host and port of a desktop you already control.', actions, targetStatus(ws)),
            feature('automation','Managed Ubuntu Sandbox', 'Start a local CPU sandbox through Docker or Podman. Stopping preserves the sandbox.',
                [action('Check Status',()=>engineAction('status',ws)), action('Start Sandbox…',()=>engineAction('start',ws)),
                 action('Stop Sandbox',()=>engineAction('stop',ws)), action('Open Managed Desktop',()=>engineAction('open',ws)),
                 action('Record Managed Desktop',()=>openStudio({keys:[],managed:true,focus:true}))], status(managedStatus)),
            feature('document','Recording Drafts','Recover or review unsaved captures without opening a desktop.',
                [action('Open Draft Workspace',()=>openStudio({keys:[],focus:false})),
                 ...(ws.localMcp ? [action('View Local Agent Sandboxes',()=>openStudio({keys:[],agents:true,focus:false}))] : [])]),
            ...saved,
        ], [
            feature('document','What the check means', 'Reachable means the address returned a VNC banner. It does not verify the password or open the viewer.',
                [], ws.lastCheck ? status('Last checked: ' + new Date(ws.lastCheck.checkedAt).toLocaleTimeString('en-US')) : null),
            feature('folder','Where recordings go', ws.directoryLabel, [action('Recording Settings', () => go('settings'))]),
        ]);
    }
    function runs(rows) {
        const wrap = node('div');
        const [label, selection] = field('Executor', executorFilter, 'select');
        const people = [...new Set(rows.filter(row => row.kind === 'agent').map(row => row.actor))];
        for (const [key, name] of [['all','All Runs'],['manual','Manual'],['agent','All Agents'],['unknown','Unknown'],
                ...people.map(person => [person,person])]) {
            const option = node('option', name); option.value = key; selection.append(option);
        }
        selection.value = executorFilter;
        selection.addEventListener('change', () => { executorFilter = selection.value; selectedRun = null; redraw(); });
        const filter = node('div', undefined, 'actions');
        filter.append(label, action('Refresh', renderPage));
        const list = node('div', undefined, 'table-wrap');
        const detail = node('div');
        wrap.append(filter, layout([list], [detail]));
        function redraw() {
            const filtered = rows.filter(item => executorFilter === 'all' || item.kind === executorFilter || item.actor === executorFilter);
            const table = node('table', undefined, 'history-table');
            const heading = node('tr');
            for (const text of ['Workflow','Executor','Sandbox','Result','Time']) heading.append(node('th',text));
            const thead = node('thead'); thead.append(heading); table.append(thead);
            const body = node('tbody');
            for (const row of filtered) {
                const tr = node('tr'), name = node('td');
                name.append(action(row.title, () => { selectedRun = row; redraw(); }));
                tr.append(name, node('td',row.actor), node('td',row.target), node('td',row.state),
                    node('td',new Date(row.time).toLocaleString('en-US')));
                body.append(tr);
            }
            table.append(body);
            list.replaceChildren(filtered.length ? table : node('p','No matching runs in this recording library.','muted-note'));
            const run = filtered.find(item => item === selectedRun);
            detail.replaceChildren(feature('calendar',run?.title || 'Run details',
                run ? run.actor + ' · ' + run.target + ' · ' + run.state : 'Select a workflow to review its recorded stages.'));
            if (run) {
                const stages = node('ul',undefined,'workflow-rows');
                for (const [name, state] of run.stages) stages.append(node('li', name + ' · ' + state));
                detail.append(stages.childElementCount ? stages : node('p','No stage details recorded.','muted-note'));
            }
        }
        if (!selection.value) { selection.value = 'all'; executorFilter = 'all'; }
        redraw(); return wrap;
    }
    async function openHttp(ws) {
        const [portLabel,port]=field('Local HTTP port','8787');
        port.inputMode='numeric'; port.pattern='[0-9]{4,5}'; port.required=true;
        const [urlLabel,url]=field('Private Tailscale HTTPS address (optional)','');
        url.type='url';
        const flag=node('input');flag.type='checkbox';
        const label=node('label','Allow approved replay and screen access','check');label.append(flag);
        const fields = [portLabel,urlLabel,label];
        let target, password;
        if (ws.fixedHttpWorkspace) {
            fields.unshift(node('p','This listener shares the selected recordings folder. Screen and input control are off unless enabled below.'));
            const targetLabel = node('label','Desktop for screen and replay');
            target = node('select');
            if (ws.desktop) {
                const saved = node('option', ws.desktop.label); saved.value='saved'; target.append(saved);
            }
            const managed = node('option','Running managed sandbox'); managed.value='managed'; target.append(managed);
            targetLabel.append(target);
            const [passwordLabel,pass] = field('Saved desktop VNC password (if needed)','');
            password=pass; password.type='password'; password.autocomplete='off'; password.maxLength=512;
            const update = () => {
                target.disabled = !flag.checked;
                password.disabled = !flag.checked || target.value !== 'saved';
            };
            flag.addEventListener('change',update);
            target.addEventListener('change',update);
            update();
            fields.push(targetLabel,passwordLabel);
        }
        const options=await popup('Start Local MCP Listener',fields,'Start Listener',()=>({
            port:Number(port.value), origin:url.value, replay:flag.checked,
            ...(ws.fixedHttpWorkspace ? {target:target.value,password:password.disabled ? '' : password.value} : {}),
        }));
        if(options){await api.http('start',options);await renderPage();}
    }
    function agents(ws, httpState) {
        const controls = ws.localMcp ? [action('Copy Local MCP Setup', async () => {
            await api.copyLocalMcp();
            $('error').textContent = 'Local MCP setup copied. Paste it into a trusted client, then check its tool list there.';
        },'primary')] : [];
        if (ws.localMcp) controls.push(action('Assign VNC Desktop…', async () => {
            const [agentLabel, agent] = field('Agent name', '');
            const [nameLabel, name] = field('Desktop name', '');
            const [portLabel, port] = field('Local VNC port on 127.0.0.1', '5900');
            const [passwordLabel, password] = field('VNC password (optional)', '');
            agent.required = name.required = port.required = true;
            port.type = 'number';
            port.min = '1';
            port.max = '65535';
            password.type = 'password';
            password.autocomplete = 'off';
            const input = await popup('Assign a VNC Desktop', [agentLabel, nameLabel, portLabel, passwordLabel],
                'Assign and Copy Credentials', () => ({
                    agent: agent.value.trim(), name: name.value.trim(), port: Number(port.value), password: password.value,
                }));
            if (input) {
                await api.assignAgentVnc(input);
                $('error').textContent = 'VNC assigned. Paste the UUID and token into the agent’s protected settings. The clipboard clears after 30 seconds.';
            }
        }));
        return layout([
            ...(ws.localMcp ? [feature('automation','On this computer',
                ws.localMcp ? 'Copy a private, local stdio setup for an MCP client. The client still needs to be configured; sandbox startup requires Docker.'
                    : 'Private local setup is not available in this build.', controls,
                status(ws.localMcp ? 'Setup available' : 'Unavailable', ws.localMcp ? 'ok' : 'warn'))] : []),
            feature('browser','Connect by URL', httpState?.url ||
                (ws.localHttp ? 'Connect on this computer with HTTP. Tailscale Serve for remote HTTPS is optional. Screen and replay access are off by default.'
                    : 'The local listener is unavailable in this build.'),
                !ws.localHttp ? [] : httpState ? [
                    action('Copy HTTP Token',async()=>{await api.http('copy-token');$('error').textContent='HTTP token copied.';}),
                    action('Stop Listener',async()=>{await api.http('stop');setTimeout(()=>fire(renderPage),350);}),
                ] : [action('Start Listener…',()=>openHttp(ws))], status(httpState ? 'Local listener running' : 'Off',httpState ? 'ok' : '')),
        ], [
            feature('document','Verify in your AI app','A copied configuration does not establish a connection. Open the client and verify that it lists the RPA Sandbox tools.'),
        ]);
    }
    function settings(ws) {
        return layout([
            feature('folder','Recording Library', ws.directoryLabel, [action('Open Recordings Folder…', async () => {
                if (await api.chooseFolder()) { folderId = ''; activeId = ''; await refresh(); await renderPage(); }
            },'primary')]),
            feature('automation','Bundled Python', ws.python ? (ws.packagedPython ? 'The Python executable is inside this application bundle.'
                : 'This development build uses a separately staged app runtime.') : 'This build cannot find the staged Python executable.',
                [], status(ws.python ? 'Available' : 'Missing',ws.python?'ok':'warn')),
            feature('browser','Desktop Viewer', ws.recorder ? 'The recorder entry point is present. OCR is checked only when a workflow uses it.'
                : 'This build does not include the recorder entry point.', [], status(ws.recorder ? 'Entry point present' : 'Unavailable')),
        ], [
            feature('calendar','Connection Diagnostics', 'Check the saved VNC address without opening a viewer or changing settings.',
                ws.desktop ? [action('Run Check',checkDesktop)] : [action('Set Up a Desktop', () => go('sandboxes'))], targetStatus(ws)),
        ]);
    }
    async function renderPage() {
        const page = current;
        const version = ++revision;
        if (page === 'workflows' || studioPanel) return;
        const ws = await api.workspace();
        const rows = page === 'home' || page === 'history' ? await api.request('history').catch(() => []) : [];
        const httpState = page === 'agents' && ws.localHttp ? await api.http('status').catch(()=>null) : null;
        if (version !== revision || page !== current) return;
        if (page === 'home') show(...panels[page], home(ws,rows));
        else if (page === 'sandboxes') show(...panels[page], sandboxes(ws));
        else if (page === 'history') show(...panels[page], runs(rows));
        else if (page === 'agents') show(...panels[page], agents(ws,httpState));
        else if (page === 'settings') show(...panels[page], settings(ws));
    }
    async function go(page) {
        await leaveStudio();
        current = page;
        nav.forEach(button => {
            if (button.dataset.page === page) button.setAttribute('aria-current','page');
            else button.removeAttribute('aria-current');
            button.classList.toggle('nav-current',button.dataset.page === page);
        });
        $('workflows-page').hidden = page !== 'workflows';
        $('shell-page').hidden = page === 'workflows';
        document.title = 'RPA Sandbox · ' + (page === 'workflows' ? 'Workflows' : panels[page][0]);
        if (page !== 'workflows') await renderPage();
    }
    nav.forEach(button => button.addEventListener('click', () => fire(() => go(button.dataset.page))));
    document.addEventListener('library-changed', () => fire(renderPage));
    api.onStudioClosed(()=>fire(async()=>{await leaveStudio(); await renderPage(); $('error').textContent='Desktop workspace closed. Unsaved recordings remain in Recording Drafts.';}));
    api.onViewerFinished(result => {
        $('error').textContent = result.status === 'saved' ? 'Recording saved. Add it to a collection in Workflows.'
            : result.status === 'error' ? 'The viewer closed unexpectedly.' : 'Desktop viewer closed.';
        if (current === 'history' || current === 'home') renderPage().catch(() => {});
    });
    fire(() => go('home'));
})();
