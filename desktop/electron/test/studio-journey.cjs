const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const net = require('node:net');
const { peer } = require('./rfb-journey.cjs');
const wait = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function until(check, message, seconds = 16) {
    const end = Date.now()+seconds*1000;
    for(;Date.now()<end;){
        const current=await check();
        if(current) return current;
        await wait(110);
    }
    throw Error(message);
}
const button = label => `[...document.querySelectorAll('button')].find(node=>!node.hidden && node.textContent.trim()===${JSON.stringify(label)})`;
async function openPeer(pixels) {
    const sockets=new Set(), keys=[];
    const server=net.createServer(conn=>{sockets.add(conn);conn.on('close',()=>sockets.delete(conn));peer(conn,keys,pixels);});
    await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);});
    return {port:server.address().port,keys,drop:()=>sockets.forEach(s=>s.destroy()),close:()=>new Promise(resolve=>{
        sockets.forEach(s=>s.destroy()); server.close(resolve);
    })};
}
function pixels() {
    const python=path.join(process.resourcesPath,'python/bin/python3');
    const py=process.env.RPA_ELECTRON_RESOURCES ? path.join(process.env.RPA_ELECTRON_RESOURCES,'python/bin/python3') : python;
    return {width:800,height:480,data:execFileSync(py,['-I','-B','-c',`
from PIL import Image, ImageDraw, ImageFont
import sys
a=Image.new('RGBX',(800,480),'white')
d=ImageDraw.Draw(a)
d.text((220,90),'Weekly report saved',font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',33),fill='black')
d.text((220,245),'안녕하세요 테스트입니다',font=ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc',33),fill='black')
d.text((45,380),'Wrong region',font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',33),fill='black')
sys.stdout.buffer.write(a.tobytes())
`],{maxBuffer:4*1024*1024})};
}
async function run(window) {
    const first=await openPeer(pixels()), second=await openPeer();
    const profile=process.env.RPA_ELECTRON_TEST_PROFILE;
    const root=path.join(profile,'prototype-library');
    const stamp=/^\d{4}(?:-\d{2}){5}$/;
    const before=new Set(await fs.readdir(root));
    const added=async()=> (await fs.readdir(root)).filter(name=>stamp.test(name)&&!before.has(name));
    const call=source=>window.webContents.executeJavaScript(source);
    let surface;
    const js=source=>surface.webContents.executeJavaScript(source);
    const shot=async name=>{
        const dir=process.env.RPA_ELECTRON_SMOKE_SCREENSHOT_DIR;
        if (dir) await fs.writeFile(path.join(dir,name),(await surface.webContents.capturePage()).toPNG());
    };
    const studioStatus=text=>js(`document.querySelector('#studio-status')?.textContent.includes(${JSON.stringify(text)})`);
    const click=async label=>{
        await until(()=>js(`Boolean(${button(label)})`),'Missing button: '+label);
        await js(`${button(label)}.click()`);
    };
    const dialogTitle=label=>js(`document.querySelector('#studio-dialog[open] h2')?.textContent===${JSON.stringify(label)}`);
    const clickKey=async key=>{
        surface.webContents.focus();
        await js("document.querySelector('.tile.focused canvas').focus()");
        surface.webContents.sendInputEvent({type:'keyDown',keyCode:key});
        surface.webContents.sendInputEvent({type:'keyUp',keyCode:key});
    };
    const readState=()=>js("fetch('/api/studio',{method:'POST',headers:{'X-RPA-Viewer':'1','Content-Type':'application/json'},body:'{\"action\":\"state\"}'}).then(r=>r.json())");
    async function checkOcr(wanted, expected, y, add, width=460, match='matched') {
        await click('Screen Checkpoint');
        await until(()=>js("Boolean(document.querySelector('.studio-select'))"),'OCR selection layer missing');
        const rect=await js("document.querySelector('.tile.focused canvas').getBoundingClientRect().toJSON()");
        const winX=n=>Math.round(rect.left+n*rect.width/800);
        const winY=n=>Math.round(rect.top+n*rect.height/480);
        const x0=winX(198), y0=winY(y), x1=winX(198+width), y1=winY(y+74);
        const debuggerApi=surface.webContents.debugger;
        if(!debuggerApi.isAttached()) debuggerApi.attach('1.3');
        await debuggerApi.sendCommand('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',buttons:1,clickCount:1,x:x0,y:y0});
        await debuggerApi.sendCommand('Input.dispatchMouseEvent',{type:'mouseMoved',button:'left',buttons:1,x:x1,y:y1});
        await debuggerApi.sendCommand('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',buttons:0,clickCount:1,x:x1,y:y1});
        await until(()=>dialogTitle('Screen Checkpoint'),'Dragging did not open checkpoint editor').catch(async error=>{
            const debug=await js("({note:document.querySelector('#studio-note').textContent, bounds:document.querySelector('.studio-select')?.getBoundingClientRect().toJSON()})");
            throw Error(error.message + ' ' + JSON.stringify({rect,debug,x0,y0,x1,y1}));
        });
        const mapped=await js("document.querySelector('#studio-dialog p').textContent.match(/\\d+/g).map(Number)");
        assert.ok(Math.abs(mapped[0]-198)<=4 && Math.abs(mapped[1]-y)<=4
            && Math.abs(mapped[2]-width)<=5 && Math.abs(mapped[3]-74)<=5,JSON.stringify({rect,mapped}));
        await js(`document.querySelector('#studio-dialog input').value=${JSON.stringify(expected)};document.querySelector('#studio-dialog select').value=${JSON.stringify(wanted)}`);
        await click('Test Region');
        const verdict=await until(()=>js("document.querySelector('#studio-dialog [data-verdict]')?.dataset.verdict"),'OCR gave no result',30);
        assert.equal(verdict,match,wanted+' OCR returned the wrong verdict for the selected pixels');
        if(add){
            await click('Add Checkpoint');
            await until(()=>js("!document.querySelector('#studio-dialog').open && !!document.querySelector('.studio-roi')"),'Checkpoint did not save',30);
        } else await click('Cancel');
        return mapped;
    }
    try {
        await call(`(async()=>{
            await window.rpaLibrary.saveDesktop({label:'Writer Lab',host:'127.0.0.1',port:${first.port}});
            await window.rpaLibrary.saveDesktop({label:'Other Lab',host:'127.0.0.1',port:${second.port}});
            document.querySelector('[data-page=sandboxes]').click();
        })()`);
        await until(()=>call(`Boolean(${button('Open Multi-View…')})`),'Sandboxes did not load');
        await call(`${button('Open Multi-View…')}.click()`);
        await until(()=>call("document.querySelector('#prompt').open"),'Multi-View picker did not open');
        await call("document.getElementById('prompt-save').click()");
        surface=await until(()=>window.contentView.children.find(child=>child.webContents?.getURL().startsWith('http://127.0.0.1:')),'Embedded desktop was not created',30);
        await until(()=>studioStatus('Grid · View only'),'Initial grid did not load');
        await until(()=>js("document.querySelectorAll('.tile .status.connected').length===2"),'Both previews must connect');
        assert.equal(await js("document.querySelector('#study-start').hidden"),true);
        await shot("01-Multi-View.png");
        await js("document.querySelector('.tile .focus').click()");
        await until(()=>studioStatus('Writer Lab · Ready'),'Focused viewer not ready');
        await click('Start Recording');
        await until(async()=>{ const state=await readState(); return state.phase==='recording' && state.resolution?.[0]===800; },'Capture did not connect');
        assert.equal(await js("document.getElementById('back').disabled"),true);
        await clickKey('A');
        await until(()=>first.keys.length>=2,'Recorder did not send its input to the guest');
        assert.equal(second.keys.length,0,'Input reached the nonfocused guest');
        await click('Pause Capture'); await until(()=>studioStatus('Capture paused'),'Capture did not pause');
        const paused=(await readState()).events;
        await clickKey('B');
        await until(()=>first.keys.length>=4,'A paused capture must not disable interaction');
        assert.equal((await readState()).events,paused,'Paused input leaked into the capture');
        await click('Resume Capture'); await until(()=>studioStatus('Recording'),'Capture did not resume');
        await click('Protected Input');
        await click('Enable Protected Input');
        await until(()=>studioStatus('Protected keyboard input'),'Protected input did not start');
        await clickKey('C');
        await until(()=>first.keys.length>=6,'Protected key did not reach the display');
        await click('End Protected Input');
        await until(()=>studioStatus('Recording'),'Protection did not end');
        const en=await checkOcr('en','Weekly report saved',72,true);
        window.setSize(1060,690);
        await wait(800);
        assert.ok(await js("document.querySelector('.studio-roi')?.getBoundingClientRect().width > 10"));
        const ko=await checkOcr('ko','안녕하세요 테스트입니다',224,true,450);
        await checkOcr('en','Weekly report saved',352,false,450,'not_matched');
        await shot('02-OCR-Checkpoint.png');
        await click('Stop & Review');
        await until(()=>dialogTitle('Review Recording'),'Stopping did not open review');
        await shot('03-Stop-and-Review.png');
        assert.equal((await added()).length,0,'Stop prematurely published a workflow');
        await js("document.querySelector('#studio-dialog input').value='Mac recorder check'");
        await click('Save Workflow');
        await until(()=>js("document.querySelector('#studio-note').textContent.includes('Workflow saved')"),'Saving did not finish');
        const [id,...extra]=await added(); assert.ok(id);assert.equal(extra.length,0);
        const meta=JSON.parse(await fs.readFile(path.join(root,id,'meta.json')));
        assert.equal(meta.title,'Mac recorder check'); assert.equal(meta.verification,'unverified');
        assert.deepEqual(meta.ocr_regions.map(entry=>entry.bbox),[en,ko]);
        const raw=await fs.readFile(path.join(root,id,'events.jsonl'),'utf8');
        const events=raw.trimEnd().split('\n').map(line=>JSON.parse(line));
        assert.deepEqual(events.filter(ev=>ev.type==='key').map(ev=>ev.keysym),[97,97]);
        assert.ok(events.some(ev=>ev.type==='credential' && ev.var_name==='LOGIN_PASSWORD'));
        await fs.access(path.join(root,id,id+'.py'));
        await fs.access(path.join(root,id,id+'.robot'));
        await until(()=>studioStatus('Writer Lab · Ready'),'Viewer not reconnected after stop');
        await click('Start Recording');
        await until(async()=>{const state=await readState();return state.phase==='recording' && state.resolution;},'Second capture did not connect');
        await clickKey('D');
        await until(async()=>(await readState()).events>=2,'No key events in second capture');
        first.drop();
        await until(()=>dialogTitle('Review Recovered Draft'),'Disconnect did not preserve a reviewable draft');
        await shot('04-Recovered-Draft.png');
        await click('Keep Draft');
        await call(`${button('Close Workspace')}.click()`);
        await until(()=>call(`Boolean(${button('Open Draft Workspace')})`),'Workspace did not close');
        await call(`${button('Open Draft Workspace')}.click()`);
        const previous=surface;
        surface=await until(()=>window.contentView.children.find(child=>child!==previous && child.webContents?.getURL().startsWith('http://127.0.0.1:')),'Draft workspace did not reopen');
        await until(()=>js("document.querySelectorAll('.placeholder').length===4"),'Draft workspace script did not load');
        await click('Review Drafts');
        await until(()=>dialogTitle('Recording Drafts'),'Drafts did not open after reopening');
        assert.ok(await js("document.querySelector('#studio-dialog').textContent.includes('Recovered')"));
        await call("window.rpaLibrary.closeStudio()");
        return {embeddedGrid:true,focusIsolation:true,pausedInputExcluded:true,protectedVariableOnly:true,
            englishBox:en,koreanBox:ko,reviewThenPublish:true,disconnectDraftRecovered:true};
    } finally { await Promise.all([first.close(),second.close()]); }
}
module.exports={run};
