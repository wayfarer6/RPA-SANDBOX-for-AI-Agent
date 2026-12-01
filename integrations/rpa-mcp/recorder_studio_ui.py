"""Additional assets for the trusted Electron workspace, not the web-only viewer."""
SECTION = """
<section id="studio" aria-label="Recorder">
  <div id="studio-controls">
    <strong id="studio-status" aria-live="polite">Grid · View only</strong>
    <button id="study-drafts">Review Drafts</button>
    <button id="study-takeover" hidden>Take Control</button>
    <button id="study-start" class="primary" hidden>Start Recording</button>
    <button id="study-pause" hidden>Pause Capture</button>
    <button id="study-secret" hidden>Protected Input</button>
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
"""

SCRIPT = r"""
let live = {phase:'idle'}, studioBusy = false, recordingAt = null, revision = 0;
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
canSendInput = view => focused === view.desktop.id && (!view.desktop.operator || operatorOwned(view));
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
    $('study-takeover').hidden = busy || !view?.desktop.operator || !connected(view);
    $('study-takeover').textContent = operatorOwned(view) ? 'Return Control' : 'Take Control';
    if(view?.desktop.operator && !busy) $('studio-status').textContent += operatorOwned(view) ? ' · You control' : ' · View only';
    for(const tile of viewers.values()) if(tile.rfb) tile.rfb.viewOnly = !canSendInput(tile);
    $('study-drafts').hidden = busy;
    $('study-pause').hidden = !busy || live.phase === 'protected';
    $('study-pause').textContent = live.phase === 'paused' ? 'Resume Capture' : 'Pause Capture';
    $('study-ocr').hidden = live.phase !== 'recording' || !connected(view);
    $('study-secret').hidden = !busy || live.phase === 'paused';
    $('study-secret').textContent = live.phase === 'protected' ? 'End Protected Input' : 'Protected Input';
    $('study-stop').hidden = !busy;
    $('back').disabled = busy;
    $('refresh').disabled = busy;
    for (const id of ['study-start','study-stop','study-pause','study-secret','study-ocr']) $(id).disabled = studioBusy;
    $('studio-activity').hidden = !busy;
    $('studio-steps').replaceChildren(...(live.steps || []).map(item=>h('li', item.time.toFixed(1) + ' s · ' + item.label)));
    if (latestBox) drawSavedBox();
}
studioFocusAllowed = id => !active() || id === live.target;
async function refreshOperator() {
    const id=focused;
    if (!focusView()?.desktop.operator) { operator=null; return; }
    const status=await apiStudio('control_state',{id});
    if(focused===id) operator={id,...status};
}
studioFocusChanged = () => {
    cancelSelect(); latestBox?.boxNode.remove(); latestBox = null;
    if (operator?.id!==focused) operator=null;
    syncStudio(); runStudio(async()=>{await refreshOperator();syncStudio();});
};
studioConnectionChanged = () => syncStudio();
async function refreshStudio() {
    if (studioBusy) return;
    const serial = revision;
    const next = await apiStudio('state');
    if (!active() && focusView()?.desktop.operator) await refreshOperator();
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
    if(!view?.desktop.operator || !connected(view) || active()) return;
    const reclaim=operatorOwned(view);
    if(reclaim && view.rfb) view.rfb.viewOnly=true;
    try {
        operator={id:view.desktop.id,...await apiStudio(reclaim?'release':'takeover',{id:view.desktop.id})};
        note(reclaim?'Control returned. An interrupted agent workflow does not resume automatically.'
            :'You control this sandbox. Agent MCP input is blocked; an active replay stops at its next input boundary.');
    } finally { syncStudio(); }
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
    showDialog('Protected keyboard input', [
        h('p','After enabling, type directly into the desktop. Keystrokes and pointer events are excluded. Do not use this for on-screen keypads.'),
        label, dialogActions(controlButton('Cancel',reviewClose),controlButton('Enable Protected Input',async()=>{
            await change('protect',{var:variable.value.trim()}); reviewClose();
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
$('study-ocr').addEventListener('click',()=>runStudio(() => {
    cancelSelect();
    const view = focusView(), canvas = view?.viewport.querySelector('canvas');
    if (!connected(view) || !canvas || !live.resolution) throw Error('Wait for the recorded desktop to connect.');
    const frame = [canvas.width,canvas.height];
    if (frame.some((value,index)=>value!==live.resolution[index])) throw Error('The screen size is changing. Try again.');
    const overlay = h('div'), boxNode = h('div');
    overlay.className = 'studio-select'; boxNode.className = 'studio-box'; boxNode.hidden=true;
    view.viewport.append(overlay,boxNode);
    selection={overlay,boxNode};
    note('Drag around the expected text. Escape cancels.');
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
        await ocrDialog(view,canvas,frame,box);
    }));
}));
async function ocrDialog(view,canvas,frame,box) {
    const [x,y,w,height]=box;
    if (w*height > 4000000) throw Error('Choose a smaller region.');
    const [expectedLabel, expected] = inputField('Expected text');
    const [languageLabel, language] = inputField('Language',[['en','English'],['ko','Korean']],'en');
    const outcome = h('p', 'Test the selection first. Saved checks are strict.');
    const test = async add => {
        if (!connected(view) || focusView()!==view || canvas.width!==frame[0] || canvas.height!==frame[1]) throw Error('The desktop changed. Select the region again.');
        const crop = h('canvas'); crop.width=w; crop.height=height;
        crop.getContext('2d').drawImage(canvas,x,y,w,height,0,0,w,height);
        const png = crop.toDataURL('image/png').split(',')[1];
        const result = await apiStudio('ocr',{frame,box,expected:expected.value,language:language.value,png,add});
        outcome.textContent = (result.verdict==='matched'?'Matched':result.verdict==='unavailable'?'OCR unavailable. No checkpoint added.':'Text did not match. No checkpoint added.') + ' · ' + box.join(', ');
        outcome.dataset.verdict = result.verdict;
        if(add && result.verdict==='matched'){
            latestBox?.boxNode.remove();
            const boxNode=h('div'); boxNode.className='studio-box studio-roi'; view.viewport.append(boxNode);
            latestBox={canvas,box,boxNode,frame,viewport:view.viewport}; drawSavedBox();
            note('Screen checkpoint added. Replay will verify this region.'); reviewClose();
        }
    };
    showDialog('Screen Checkpoint', [h('p','Framebuffer pixels: '+box.join(', ')),expectedLabel,languageLabel,
        outcome,dialogActions(controlButton('Cancel',reviewClose),controlButton('Test Region',()=>test(false)),controlButton('Add Checkpoint',()=>test(true),true))]);
    expected.focus();
}
async function listDrafts(selected = '') {
    const data=await apiStudio('drafts');
    const item=data.drafts.find(draft=>draft.id===selected);
    if (item) {
        const [nameLabel,name]=inputField('Workflow name',null,'Desktop recording');
        const [targetLabel,target]=inputField('Target app (optional)');
        const [collLabel,coll]=inputField('Collection',[['','No collection'],...data.collections.map(item=>[item.id,item.title])],'');
        const steps=h('ol'); steps.className='draft-steps';
        for(const step of item.steps) steps.append(h('li',step.time.toFixed(1)+' s · '+step.label));
        const discard=()=>showDialog('Discard this draft?',[
            h('p','This permanently removes only this unsaved draft.'),
            dialogActions(controlButton('Keep Draft',()=>listDrafts(selected)),controlButton('Discard Draft',async()=>{
                await apiStudio('discard',{draft:selected}); reviewClose(); note('Draft discarded.');
            },true))]);
        showDialog(item.status==='interrupted'?'Review Recovered Draft':'Review Recording',[
            h('p',item.events+' events · Not replay verified'),steps,nameLabel,targetLabel,collLabel,
            dialogActions(controlButton('Keep Draft',reviewClose),controlButton('Discard…',discard),
                controlButton('Save Workflow',async()=>{
                    await apiStudio('save',{draft:item.id,title:name.value,targetApp:target.value,collection:coll.value});
                    reviewClose(); note('Workflow saved in the library. Replay has not been verified.');
                },true))
        ]);
        return;
    }
    const content = data.drafts.map(item=>controlButton((item.status==='interrupted'?'Recovered · ':'Draft · ')+item.time,
        ()=>listDrafts(item.id)));
    showDialog('Recording Drafts', [...(content.length?content:[h('p','No recording drafts.')]),dialogActions(controlButton('Close',reviewClose))]);
}
$('study-drafts').addEventListener('click',()=>runStudio(()=>listDrafts()));
syncStudio();
setInterval(()=>{ if (!studioBusy) refreshStudio().catch(error=>note(error.message)); },650);
"""
