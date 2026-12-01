"""Recorder assets for the trusted Electron and VS Code views."""
SECTION = """
<section id="studio" aria-label="Recorder">
  <div id="studio-controls">
    <strong id="studio-status" aria-live="polite">Grid · View only</strong>
    <button id="study-drafts">Review Drafts</button>
    <button id="study-fullscreen" hidden>Full Screen</button>
    <button id="study-takeover" hidden>Take Over</button>
    <button id="study-replay" hidden>Test Replay…</button>
    <button id="study-start" class="primary" hidden>Start Recording</button>
    <button id="study-pause" hidden>Pause Capture</button>
    <button id="study-secret" hidden>Protected Input</button>
    <button id="study-keypad" hidden>Virtual Keypad</button>
    <button id="study-ocr" hidden>Screen Checkpoint</button>
    <button id="study-stop" class="primary" hidden>Stop &amp; Review</button>
  </div>
  <details id="studio-activity" hidden><summary>Activity</summary><ol id="studio-steps"></ol></details>
  <div id="studio-note" role="status"></div>
</section>
<dialog id="studio-dialog" aria-labelledby="studio-dialog-title"><div id="studio-dialog-content"></div></dialog>
"""

CSS = """
#studio{background:#fff;padding:0 14px;border-bottom:1px solid #dbe1e8}
#studio-controls{display:flex;flex-wrap:wrap;align-items:center;gap:7px;padding:8px 0}
#studio-status{font-size:13px;margin-right:auto}
#studio-status[data-recording=true]{color:#a1253d}
#studio-note{font-size:12px;color:#385779}
#studio-note:not(:empty){padding:0 0 8px}
#studio-activity{font-size:12px;margin-bottom:8px}
#studio-steps,.draft-steps{max-height:130px;overflow:auto}
button.primary{background:#175785;color:#fff;border-color:#175785}
button.primary:hover{background:#114363}
dialog{width:min(94%,520px);max-height:86vh;border:1px solid #aac1db;border-radius:12px;padding:19px;color:#213750}
dialog::backdrop{background:#13294388}
dialog h2{font-size:18px;margin:0 0 12px}
dialog p{font-size:13px}
dialog label{display:flex;flex-direction:column;gap:4px;font-size:13px;margin:10px 0}
dialog select,dialog input{font:inherit;padding:6px;border:1px solid #aac1db;border-radius:5px}
.dialog-actions{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:13px}
.studio-select{position:absolute;inset:0;z-index:3;cursor:crosshair;touch-action:none}
.studio-box{position:absolute;border:2px solid #69b2ff;background:#438aff22;pointer-events:none;z-index:4}
.studio-roi{border-color:#48bb9a}
.vscode-studio {color-scheme:dark;color:#dce6f4;background:#1c2430}
.vscode-studio header.top,.vscode-studio #studio,.vscode-studio .tile {background:#222d3b;color:#dce6f4;border-color:#405069}
.vscode-studio .top h1 span,.vscode-studio .top p,.vscode-studio #studio-note {color:#b0c5de}
.vscode-studio button,.vscode-studio .toolbar {background:#29394d;color:#e3eefb;border-color:#506684}
.vscode-studio button.primary {background:#225f9d;color:white}
.vscode-studio button:not(.preview):hover {background:#355473}
.vscode-studio #studio-status[data-recording=true] {color:#ffacb7}
.vscode-studio .studio-owned {color:#f9d893;border-color:#ae884b}
.studio-immersive #grid {padding:0}
.studio-immersive .top,.studio-immersive footer,.studio-immersive #studio-activity {display:none}
.studio-immersive #studio-controls {padding:5px 0}
.studio-immersive .tile.focused {border:0;border-radius:0}
.studio-immersive .tile.focused>header {min-height:30px}
dialog textarea {font:inherit;min-height:44px;padding:6px;border:1px solid #aac1db;border-radius:5px}
.vscode-studio dialog {background:#243144;color:#e5eefb;overflow:auto}
.vscode-studio dialog .dialog-actions {position:sticky;bottom:-19px;background:#243144;padding:9px 0;z-index:1}
.studio-ocr-fields {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:10px}
.studio-ocr-fields label {margin:5px 0}

"""

SCRIPT = r"""
let live = {phase:'idle'}, studioBusy = false, recordingAt = null, revision = 0;
const vscodeStudio = document.body.classList.contains('vscode-studio');
let workspaceInput = null, ownershipBusy = false, ownershipVersion = 0;
let selection = null, latestBox = null, operator = null, studioDialog = $('studio-dialog');
const note = message => { $('studio-note').textContent = message || ''; };
const h = (tag, text) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    return el;
};
const controlButton = (text, fn, primary = false) => {
    const b = h('button', text); b.type = 'button';
    if (primary) b.className = 'primary';
    b.addEventListener('click', e => { e.preventDefault(); runStudio(fn); });
    return b;
};
function inputField(name, variants, value = '') {
    const label = h('label', name), control = h(variants ? 'select' : 'input');
    if (variants) for (const [key, text] of variants) {
        const option = h('option', text); option.value = key; control.append(option);
    }
    else control.maxLength = 220;
    control.value = value;
    label.append(control);
    return [label, control];
}
function showDialog(title, nodes) {
    const heading = h('h2', title); heading.id = 'studio-dialog-title';
    $('studio-dialog-content').replaceChildren(heading, ...nodes);
    if (!studioDialog.open) studioDialog.showModal();
}
function dialogActions(...buttons) {
    const d = h('div'); d.className = 'dialog-actions'; d.append(...buttons); return d;
}
function reviewClose() { studioDialog.close(); }
async function apiStudio(action, data = {}) {
    const response = await fetch('/api/studio', {method:'POST', headers:{'X-RPA-Viewer':'1','Content-Type':'application/json'},
        body:JSON.stringify({action,...data})});
    const result = await response.json();
    if (!response.ok) throw Error(result.error || 'Recorder operation failed.');
    return result;
}
function runStudio(fn) {
    return Promise.resolve().then(fn).catch(error => {
        note(error.message);
        if (studioDialog.open) {
            let output = $('studio-dialog-error');
            if (!output) {
                output = h('p'); output.id = 'studio-dialog-error'; output.setAttribute('role','alert');
                $('studio-dialog-content').append(output);
            }
            output.textContent = error.message;
        }
    });
}
function focusView() { return viewers.get(focused); }
function active() { return live.phase !== 'idle'; }
function connected(view) { return Boolean(view?.status.classList.contains('connected')); }
function operatorOwned(view) { return Boolean(operator?.id===view?.desktop.id && operator?.human_control); }
canSendInput = view => focused === view.desktop.id && (view.desktop.operator ? operatorOwned(view) : (!vscodeStudio || workspaceInput === view.desktop.id));
function immersive(next) {
    document.body.classList.toggle('studio-immersive', next);
    $('study-fullscreen').textContent = next ? 'Exit Full Screen' : 'Full Screen';
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
}
$('study-fullscreen').addEventListener('click', () => runStudio(async()=>{
    if (!focusView()) return;
    const entering = !document.fullscreenElement && !document.body.classList.contains('studio-immersive');
    immersive(entering);
    if (entering && document.fullscreenEnabled) {
        try { await document.documentElement.requestFullscreen(); } catch { /* Keep editor-area fullscreen if native fullscreen is unavailable. */ }
    } else if (!entering && document.fullscreenElement) await document.exitFullscreen();
}));
document.addEventListener('fullscreenchange', () => immersive(Boolean(document.fullscreenElement)));
function syncStudio() {
    const view = focusView();
    const busy = active();
    const phase = live.phase === 'paused' ? 'Capture paused' : live.phase === 'protected' ? 'Protected keyboard input' : 'Recording';
    const seconds = recordingAt === null ? 0 : Math.max(0, Math.floor((Date.now() - recordingAt) / 1000));
    const elapsed = [Math.floor(seconds/60), seconds%60].map(n=>String(n).padStart(2,'0')).join(':');
    $('studio-status').textContent = busy ? phase + ' · ' + elapsed + ' · ' + (view?.desktop.name || 'Desktop')
        : view ? 'Focus · ' + view.desktop.name + (connected(view) ? ' · Ready' : ' · Connect first') : 'Grid · View only';
    $('studio-status').dataset.recording = String(busy);
    $('study-start').hidden = busy || !connected(view) || !canSendInput(view);
    const owns = view && (view.desktop.operator ? operatorOwned(view) : workspaceInput === view.desktop.id);
    $('study-fullscreen').hidden = !vscodeStudio || !view;
    $('study-takeover').hidden = !view || (!view.desktop.operator && !vscodeStudio) || (!vscodeStudio && busy) || (!owns && !connected(view));
    $('study-takeover').disabled = busy || ownershipBusy;
    $('study-takeover').title = busy ? 'Stop and review the recording before returning control.' : '';
    $('study-takeover').classList.toggle('studio-owned', Boolean(owns));
    $('study-takeover').textContent = owns ? 'Return Control' : vscodeStudio ? 'Take Over' : 'Take Control';
    $('study-replay').hidden = !vscodeStudio || busy || !connected(view) || !canSendInput(view);
    if(view && (view.desktop.operator || vscodeStudio)) $('studio-status').textContent += owns ? ' · You control' : ' · View only';
    if(vscodeStudio) $('hint').textContent = view ? 'Focus changes the view only. Take Over to send input.' : 'Select a sandbox to focus it. Grid previews are view-only.';
    for(const tile of viewers.values()) if(tile.rfb) tile.rfb.viewOnly = !canSendInput(tile);
    $('study-drafts').hidden = busy;
    $('study-pause').hidden = !busy || live.phase === 'protected';
    $('study-pause').textContent = live.phase === 'paused' ? 'Resume Capture' : 'Pause Capture';
    $('study-keypad').hidden = !vscodeStudio || live.phase !== 'recording' || !connected(view) || !live.resolution;
    $('study-ocr').hidden = live.phase !== 'recording' || !connected(view) || !live.resolution;
    $('study-secret').hidden = !busy || live.phase === 'paused';
    $('study-secret').textContent = live.phase === 'protected' ? 'End Protected Input' : 'Protected Input';
    $('study-stop').hidden = !busy;
    $('back').disabled = busy;
    $('refresh').disabled = busy;
    for (const id of ['study-start','study-stop','study-pause','study-secret','study-ocr','study-keypad']) $(id).disabled = studioBusy;
    $('studio-activity').hidden = !busy;
    $('studio-steps').replaceChildren(...(live.steps || []).map(item=>h('li', item.time.toFixed(1) + ' s · ' + item.label)));
    if (latestBox) drawSavedBox();
}
studioFocusAllowed = id => !ownershipBusy && (!active() || id === live.target);
async function refreshOperator() {
    const id=focused, version=ownershipVersion;
    if (!focusView()?.desktop.operator) { operator=null; return; }
    const status=await apiStudio('control_state',{id});
    if(focused===id && !ownershipBusy && version===ownershipVersion) operator={id,...status};
}
studioFocusChanged = () => {
    if (!focused && document.body.classList.contains('studio-immersive')) {
        immersive(false);
        if (document.fullscreenElement) void document.exitFullscreen().catch(()=>{});
    }
    cancelSelect(); latestBox?.boxNode.remove(); latestBox = null;
    if (operator?.id!==focused) operator=null;
    syncStudio(); runStudio(async()=>{await refreshOperator();syncStudio();});
};
studioConnectionChanged = () => syncStudio();
async function refreshStudio() {
    if (studioBusy) return;
    const serial = revision;
    const next = await apiStudio('state');
    if (!ownershipBusy && focusView()?.desktop.operator) await refreshOperator();
    if (studioBusy || serial !== revision) return;
    const wasActive = active();
    live = next;
    syncStudio();
    if (wasActive && !active() && next.interrupted) {
        cancelSelect();
        studioDialog.close();
        note('Connection lost. Capture stopped. Review the draft or reconnect to start again.');
        if (next.recent) await listDrafts(next.recent);
    }
}
async function change(action, data = {}) {
    if (studioBusy) return;
    studioBusy = true;
    revision += 1;
    syncStudio();
    try { live = await apiStudio(action, data); }
    finally { studioBusy = false; syncStudio(); }
    return live;
}
$('study-takeover').addEventListener('click', () => runStudio(async()=>{
    const view=focusView();
    if(!view || active() || ownershipBusy) return;
    const reclaim=view.desktop.operator ? operatorOwned(view) : workspaceInput === view.desktop.id;
    if(!reclaim && !connected(view)) return;
    if(!view.desktop.operator && vscodeStudio) {
        if (reclaim) await apiStudio('close_replay',{id:view.desktop.id});
        workspaceInput=reclaim?null:view.desktop.id;
        syncStudio();
        note(reclaim?'Input returned to view-only.':'Input enabled for this workspace. External agents are not managed by this viewer.');
        return;
    }
    ownershipBusy=true;
    ownershipVersion+=1;
    syncStudio();
    if(reclaim && view.rfb) view.rfb.viewOnly=true;
    try {
        operator={id:view.desktop.id,...await apiStudio(reclaim?'release':'takeover',{id:view.desktop.id})};
        note(reclaim?'Control returned. An interrupted agent workflow does not resume automatically.'
            :'You control this sandbox. Agent MCP input is blocked; an active replay stops at its next input boundary.');
    } finally { ownershipBusy=false; syncStudio(); }
}));
$('study-start').addEventListener('click', () => runStudio(async () => {
    const view = focusView();
    if (!connected(view) || !canSendInput(view) || active() || studioBusy) return;
    if (view.tile.querySelector('.activity').textContent === 'Replaying' && !view.tile.querySelector('.activity').hidden) {
        throw Error('Stop the existing replay before starting a recording.');
    }
    const password = view.sessionPassword;
    const result = await change('start', {id:view.desktop.id});
    if (!result) return;
    recordingAt = Date.now();
    latestBox?.boxNode.remove(); latestBox = null;
    note('Recording this desktop only. Connecting to the recording stream…');
    await connect(view,password);
}));
$('study-stop').addEventListener('click', () => runStudio(async () => {
    cancelSelect();
    studioDialog.close();
    const view = focusView(), result = await change('stop');
    if (!result) return;
    recordingAt = null;
    latestBox?.boxNode.remove(); latestBox = null;
    if (view) await connect(view,view.sessionPassword);
    if (result.recent) { note('Recording stopped. Nothing has been added to the workflow library yet.'); await listDrafts(result.recent); }
    else note('No actions were captured. No workflow was saved.');
}));
$('study-pause').addEventListener('click', () => runStudio(async () => {
    const resume = live.phase === 'paused';
    const result = await change(resume ? 'resume' : 'pause');
    if (result) note(resume ? 'Capture resumed.' : 'Capture paused. You can still use the desktop, but input is not recorded.');
}));
$('study-secret').addEventListener('click', () => runStudio(async () => {
    if (live.phase === 'protected') { await change('unprotect'); note('Protected input ended. Only the variable binding was recorded.'); return; }
    const [label, variable] = inputField('Variable name', null, 'LOGIN_PASSWORD');
    const [typeLabel, type] = inputField('Credential type',[['id','Username'],['pw','Password'],['token','API token'],['otp','One-time code'],['pin','PIN'],['email','Email'],['secret','Other secret']],'pw');
    const [stepLabel, step] = inputField('Step note (optional)');
    showDialog('Protected keyboard input', [
        h('p','After enabling, type directly into the desktop. Keystrokes and pointer events are excluded. Do not use this for on-screen keypads.'),
        label, ...(vscodeStudio ? [typeLabel,stepLabel] : []), dialogActions(controlButton('Cancel',reviewClose),controlButton('Enable Protected Input',async()=>{
            await change('protect',{var:variable.value.trim(),cred_type:type.value,label:step.value}); reviewClose();
            note('Protected input is on. Enter the value in the desktop, then select End Protected Input.');
        },true))]);
}));
function cancelSelect() { if (!selection) return; selection.overlay.remove(); selection.boxNode.remove(); selection = null; }
// CSS px → framebuffer px. Intersect the drag with the live canvas, never the
// surrounding letterbox. Floor leading edges and ceil trailing edges.
function framebufferBox(rect, frame, a, b) {
    if (!(rect.width > 0 && rect.height > 0) || !(frame[0] > 0 && frame[1] > 0)) return null;
    const toPx = (left, right, origin, width, pixels) => {
        const lo = Math.max(0, Math.min(pixels, Math.floor((Math.min(left,right)-origin)*pixels/width)));
        const hi = Math.max(0, Math.min(pixels, Math.ceil((Math.max(left,right)-origin)*pixels/width)));
        return [lo, hi-lo];
    };
    const [x,w] = toPx(a.x,b.x,rect.left,rect.width,frame[0]);
    const [y,h] = toPx(a.y,b.y,rect.top,rect.height,frame[1]);
    return w >= 3 && h >= 3 ? [x,y,w,h] : null;
}
function paintBox(canvas, viewport, boxNode, box) {
    const c = canvas.getBoundingClientRect(), o = viewport.getBoundingClientRect();
    const [x,y,w,h] = box;
    Object.assign(boxNode.style,{left:(c.left-o.left+x*c.width/canvas.width)+'px',
        top:(c.top-o.top+y*c.height/canvas.height)+'px',width:w*c.width/canvas.width+'px',height:h*c.height/canvas.height+'px'});
}
function drawSavedBox() {
    const k = latestBox;
    if (!k?.canvas.isConnected || k.canvas.width !== k.frame[0] || k.canvas.height !== k.frame[1]) {
        k?.boxNode.remove(); latestBox = null; return;
    }
    paintBox(k.canvas,k.viewport,k.boxNode,k.box);
}
window.addEventListener('resize', () => { if(selection) { cancelSelect(); note('Window resized. Select the region again.'); } drawSavedBox(); });
window.addEventListener('keydown',e=>{if(e.key==='Escape' && selection) {cancelSelect();note('Selection canceled.');}});
function selectRegion(kind) {
    cancelSelect();
    const view = focusView(), canvas = view?.viewport.querySelector('canvas');
    if (!connected(view) || !canvas || !live.resolution) throw Error('Wait for the recorded desktop to connect.');
    const frame = [canvas.width,canvas.height];
    if (frame.some((value,index)=>value!==live.resolution[index])) throw Error('The screen size is changing. Try again.');
    const overlay = h('div'), boxNode = h('div');
    overlay.className = 'studio-select'; boxNode.className = 'studio-box'; boxNode.hidden=true;
    view.viewport.append(overlay,boxNode);
    selection={overlay,boxNode};
    note(kind==='keypad'?'Drag around the guest keypad. Escape cancels.':'Drag around the expected text. Escape cancels.');
    let start = null;
    overlay.addEventListener('pointerdown',event=>{
        const r = canvas.getBoundingClientRect();
        if (event.button!==0 || event.clientX<r.left || event.clientX>=r.right || event.clientY<r.top || event.clientY>=r.bottom) return;
        overlay.setPointerCapture(event.pointerId);
        start={x:event.clientX,y:event.clientY};
    });
    const point = event => framebufferBox(canvas.getBoundingClientRect(),frame,start,{x:event.clientX,y:event.clientY});
    overlay.addEventListener('pointermove',event=>{
        if (!start) return;
        const box=point(event); boxNode.hidden=!box;
        if(box) paintBox(canvas,view.viewport,boxNode,box);
    });
    overlay.addEventListener('pointercancel',cancelSelect);
    overlay.addEventListener('pointerup',event=>runStudio(async()=>{
        if(!start) return;
        const box=point(event);
        cancelSelect();
        if (!box || canvas.width!==frame[0] || canvas.height!==frame[1]) throw Error('Drag a region inside the image.');
        if(kind==='keypad') await keypadDialog(view,canvas,frame,box);
        else await ocrDialog(view,canvas,frame,box);
    }));
}
$('study-ocr').addEventListener('click',()=>runStudio(()=>selectRegion('ocr')));
$('study-keypad').addEventListener('click',()=>runStudio(()=>selectRegion('keypad')));
async function keypadDialog(view,canvas,frame,box) {
    const [label,name]=inputField('Region name',null,'security_keypad');
    showDialog('Virtual Keypad Region',[h('p','This adds a manual-input step and pauses capture immediately. Use the keypad in the desktop, then select Resume Capture. The clicks will not be recorded.'),
        h('p','Framebuffer pixels: '+box.join(', ')),label,dialogActions(controlButton('Redraw',()=>{reviewClose();selectRegion('keypad');}),
        controlButton('Add Step and Pause Capture',async()=>{
            if (!connected(view) || focusView()!==view || canvas.width!==frame[0] || canvas.height!==frame[1]) throw Error('The desktop changed. Select the region again.');
            const result=await change('keypad',{name:name.value,frame,box});
            if (!result) return;
            latestBox?.boxNode.remove();
            const boxNode=h('div'); boxNode.className='studio-box studio-roi';view.viewport.append(boxNode);
            latestBox={canvas,box,boxNode,frame,viewport:view.viewport};drawSavedBox();
            note('Capture is paused. Enter the code in the desktop, then select Resume Capture.');
            reviewClose();
        },true))]);
}
async function ocrDialog(view,canvas,frame,box) {
    const [x,y,w,height]=box;
    if (w*height > 4000000) throw Error('Choose a smaller region.');
    const [expectedLabel, expected] = inputField('Expected text');
    const [languageLabel, language] = inputField('Language',[['en','English'],['ko','Korean']],'en');
    const [nameLabel,name]=inputField('Region name',null,'Screen check '+(live.events+1));
    const [confLabel,conf]=inputField('Minimum confidence',null,'0.45');
    const [retryLabel,retries]=inputField('Retries',null,'3');
    const [modeLabel,mode]=inputField('Expected value',[['plain','Plain text'],['masked','Masked runtime variable']],'plain');
    const [varLabel,variable]=inputField('Variable name',null,'OCR_CHECK_EXPECT');
    varLabel.hidden=true;
    const settings = h('div'); settings.className='studio-ocr-fields';
    settings.append(nameLabel,modeLabel,varLabel,confLabel,retryLabel);
    conf.type='number';conf.min='0.10';conf.max='1.00';conf.step='0.01';
    retries.type='number';retries.min='0';retries.max='50';retries.step='1';
    const crop=h('canvas'); crop.width=w; crop.height=height;
    crop.getContext('2d').drawImage(canvas,x,y,w,height,0,0,w,height);
    crop.style.maxWidth='100%'; crop.style.maxHeight='92px';
    mode.addEventListener('change',()=>{expected.value='';expectedLabel.hidden=mode.value==='masked';varLabel.hidden=!expectedLabel.hidden;crop.hidden=expectedLabel.hidden;});
    const outcome = h('p', 'Test the selection first. Saved checks are strict.');
    const test = async add => {
        if (!connected(view) || focusView()!==view || canvas.width!==frame[0] || canvas.height!==frame[1]) throw Error('The desktop changed. Select the region again.');
        const masked=mode.value==='masked';
        if(masked && !add) throw Error('Masked values are supplied and checked only during replay.');
        const png = masked ? undefined : crop.toDataURL('image/png').split(',')[1];
        const result = await apiStudio('ocr',{frame,box,expected:masked?'':expected.value,language:language.value,png,add,
            ...(vscodeStudio ? {name:name.value,confidence:Number(conf.value),retries:Number(retries.value),masked,var:variable.value} : {})});
        outcome.textContent = (result.verdict==='matched'?'Matched':result.verdict==='unavailable'?'OCR unavailable. No checkpoint added.':'Text did not match. No checkpoint added.') + ' · ' + box.join(', ');
        outcome.dataset.verdict = result.verdict;
        $('studio-dialog-error')?.remove();
        if(!masked && vscodeStudio && result.recognized) outcome.append(h('small',' · Read: '+result.recognized));
        if(add && ['matched','masked'].includes(result.verdict)){
            latestBox?.boxNode.remove();
            const boxNode=h('div'); boxNode.className='studio-box studio-roi'; view.viewport.append(boxNode);
            latestBox={canvas,box,boxNode,frame,viewport:view.viewport}; drawSavedBox();
            note('Screen checkpoint added. Replay will verify this region.'); reviewClose();
        }
    };
    showDialog('Screen Checkpoint', [h('p','Framebuffer pixels: '+box.join(', ')),expectedLabel,languageLabel,
        ...(vscodeStudio ? [crop,settings] : []),outcome,dialogActions(controlButton('Cancel',reviewClose),controlButton('Test Region',()=>test(false)),controlButton('Add Checkpoint',()=>test(true),true))]);
    expected.focus();
}
async function listDrafts(selected = '') {
    const data=await apiStudio('drafts');
    const item=data.drafts.find(draft=>draft.id===selected);
    if (item) {
        const [nameLabel,name]=inputField('Workflow name',null,'Desktop recording');
        const [targetLabel,target]=inputField('Target app (optional)');
        const [collLabel,coll]=inputField('Collection',[['','No collection'],...data.collections.map(item=>[item.id,item.title])],'');
        const [descLabel,desc]=inputField('Description');
        const [preLabel,pre]=inputField('Prerequisites');
        const [tagsLabel,tags]=inputField('Tags');
        const steps=h('ol'); steps.className='draft-steps';
        for(const step of item.steps) steps.append(h('li',step.time.toFixed(1)+' s · '+step.label));
        const discard=()=>showDialog('Discard this draft?',[
            h('p','This permanently removes only this unsaved draft.'),
            dialogActions(controlButton('Keep Draft',()=>listDrafts(selected)),controlButton('Discard Draft',async()=>{
                await apiStudio('discard',{draft:selected}); reviewClose(); note('Draft discarded.');
            },true))]);
        showDialog(item.status==='interrupted'?'Review Recovered Draft':'Review Recording',[
            h('p',item.events+' events · Not replay verified'),steps,nameLabel,targetLabel,collLabel,...(vscodeStudio?[descLabel,preLabel,tagsLabel,h('p','Export: Python (.py) + Robot (.robot)')]:[]),
            dialogActions(controlButton('Keep Draft',reviewClose),controlButton('Discard…',discard),
                controlButton('Save Workflow',async()=>{
                    await apiStudio('save',{draft:item.id,title:name.value,targetApp:target.value,collection:coll.value,description:desc.value,preconditions:pre.value,tags:tags.value});
                    reviewClose(); note('Workflow saved in the library. Replay has not been verified.');
                },true))
        ]);
        return;
    }
    const content = data.drafts.map(item=>controlButton((item.status==='interrupted'?'Recovered · ':'Draft · ')+item.time,
        ()=>listDrafts(item.id)));
    showDialog('Recording Drafts', [...(content.length?content:[h('p','No recording drafts.')]),dialogActions(
        ...(vscodeStudio?[controlButton('Export Index',async()=>{await apiStudio('export_index');reviewClose();note('Workflow index exported.');})]:[]),
        controlButton('Close',reviewClose))]);
}
$('study-replay').addEventListener('click',()=>runStudio(async()=>{
    const view=focusView();
    if(!vscodeStudio || active() || !connected(view) || !canSendInput(view)) return;
    showDialog('Test Replay',[h('p','Open the replay console for this sandbox. Pick a saved workflow and start replay explicitly.'),
        dialogActions(controlButton('Cancel',reviewClose),controlButton('Open Replay Console',async()=>{
            const result=await apiStudio('replay_console',{id:view.desktop.id});
            const uri=new URL(result.url);
            if(uri.protocol!=='http:'||uri.hostname!=='127.0.0.1'||!uri.port||uri.username||uri.password) throw Error('Invalid replay console address.');
            const link=h('a','Open Replay Console'); link.href=uri.href;link.target='_blank';link.rel='noopener noreferrer';link.className='toolbar';
            showDialog('Replay Console',[h('p','Select and run a saved workflow in the console. Close the console session before taking another recording.'),
                link,dialogActions(controlButton('Close Console Session',async()=>{await apiStudio('close_replay',{id:view.desktop.id});reviewClose();note('Replay console closed.');}),controlButton('Back',reviewClose))]);
        },true))]);
}));
$('study-drafts').addEventListener('click',()=>runStudio(()=>listDrafts()));
syncStudio();
setInterval(()=>{ if (!studioBusy) refreshStudio().catch(error=>note(error.message)); },650);
"""
