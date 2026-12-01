/** Exercise the packaged Electron buttons and noVNC against a disposable loopback VNC peer. */
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const net = require('node:net');
const { BrowserWindow } = require('electron');

const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(check, message, attempts = 166) {
    for (let i=0;i<attempts;i++) { const value = await check(); if (value) return value; await wait(90); }
    throw Error(message);
}
function peer(socket, keys, pixels) {
    const width=pixels?.width || 320, height=pixels?.height || 180;
    const name=Buffer.from('RPA Electron Mac fixture');
    const init=Buffer.alloc(24+name.length);
    init.writeUInt16BE(width,0); init.writeUInt16BE(height,2);
    init.set([32,24,0,1],4);
    for (let i=0;i<3;i++) init.writeUInt16BE(255,8+i*2);
    init.set([16,8,0],14); init.writeUInt32BE(name.length,20);name.copy(init,24);
    const frame=Buffer.alloc(16+width*height*4, 0);
    frame.writeUInt16BE(1,2);
    frame.writeUInt16BE(width,8);frame.writeUInt16BE(height,10);
    for (let i=16;i<frame.length;i+=4) frame.set([240,246,252,0],i);
    if (pixels) pixels.data.copy(frame, 16);
    let state=0, pending=Buffer.alloc(0), framebufferScheduled = false;
    socket.on('error',()=>{});
    socket.write('RFB 003.008\n');
    socket.on('data', chunk => {
        if (pending.length+chunk.length > 256*1024) return socket.destroy();
        pending=Buffer.concat([pending,chunk]);
        function take(n) {const first=pending.subarray(0,n);pending=pending.subarray(n);return first;}
        while (pending.length) {
            if (state<3) {
                const sizes=[12,1,1];
                if (pending.length<sizes[state]) return;
                take(sizes[state]);
                socket.write([Buffer.from([1,1]),Buffer.alloc(4),init][state++]);
                continue;
            }
            const type=pending[0];
            let size;
            if (type===0) size=20;
            else if (type===2) {if(pending.length<4)return;size=4+pending.readUInt16BE(2)*4;}
            else if (type===3) size=10;
            else if (type===4) size=8;
            else if (type===5) size=6;
            else if (type===6) {if(pending.length<8)return;size=8+pending.readUInt32BE(4);}
            else if (type===150) size=10;
            else if (type===248) {if(pending.length<9)return;size=9+pending[8];}
            else if (type===250) size=4;
            else if (type===255) size=12;
            else return socket.destroy();
            if (pending.length<size) return;
            const msg=take(size);
            if (type===3 && !framebufferScheduled) {
                framebufferScheduled=true;
                setTimeout(()=>{framebufferScheduled=false;if(!socket.destroyed)socket.write(frame);},60);
            } else if(type===4) keys.push({pressed:msg[1], code:msg.readUInt32BE(4)});
        }
    });
}
async function run(window) {
    const keys=[], sockets=new Set();
    const service=net.createServer(conn=>{sockets.add(conn);conn.on('close',()=>sockets.delete(conn));peer(conn,keys);});
    await new Promise((res,rej)=>{service.once('error',rej);service.listen(0,'127.0.0.1',res);});
    const profile = process.env.RPA_ELECTRON_TEST_PROFILE;
    const recordings = path.join(profile,'prototype-library');
    const prior = new Set(await fs.readdir(recordings));
    try {
        await window.webContents.executeJavaScript(`(async()=>{
            await window.rpaLibrary.saveDesktop({label:'Mac fixture desktop',host:'127.0.0.1',port:${service.address().port}});
            document.querySelector('[data-page=sandboxes]').click();
        })()`);
        async function action(label) {
            await until(()=>window.webContents.executeJavaScript(`Array.from(document.querySelectorAll('#shell-page button')).some(el=>el.textContent===${JSON.stringify(label)})`), 'Desktop action is missing');
            await window.webContents.executeJavaScript(`Array.from(document.querySelectorAll('#shell-page button')).find(el=>el.textContent===${JSON.stringify(label)}).click()`);
            await until(()=>window.webContents.executeJavaScript('document.getElementById("prompt").open'),'Desktop dialog did not open');
            await window.webContents.executeJavaScript('document.getElementById("prompt-save").click()');
            return until(()=>BrowserWindow.getAllWindows().find(candidate=>candidate.id!==window.id &&
                !candidate.webContents.isLoading() && candidate.webContents.getURL().startsWith('http://127.0.0.1:')),
                'Bundled desktop viewer did not open');
        }
        await window.webContents.executeJavaScript("window.rpaLibrary.openDesktop('record','')");
        const recording=await until(()=>BrowserWindow.getAllWindows().find(candidate=>candidate.id!==window.id &&
            candidate.webContents.getURL().startsWith('http://127.0.0.1:')), 'Legacy recording viewer did not open');
        const noVnc = await until(async()=>{
            const frame = recording.webContents.mainFrame.frames.find(child=>child.url.includes('/vnc.html'));
            if (!frame) return null;
            try {
                const ready = await frame.executeJavaScript("document.documentElement.classList.contains('noVNC_connected')");
                return ready ? frame : null;
            } catch { return null; }
        },'The real noVNC canvas did not connect to the synthetic guest.');
        // Feed the stock noVNC keyboard API in the actual frame; do not depend on
        // JXA, macOS Accessibility, desktop focus, or the human user's keyboard.
        await noVnc.executeJavaScript(`(async()=>{
            const ui=(await import('/app/ui.js')).default;
            ui.sendKey(97,'KeyA',true); ui.sendKey(97,'KeyA',false);
        })()`);
        await until(()=>keys.filter(event=>[65,97].includes(event.code)).length>=2,'The recording did not forward both test key events.');
        await recording.webContents.executeJavaScript('document.getElementById("btnStopRec").click()');
        const workflow=await until(async()=>{
            const list=await fs.readdir(recordings);
            for (const identifier of list.filter(x=>!prior.has(x) && /^\d{4}(?:-\d{2}){5}$/.test(x))) {
                const folder=path.join(recordings,identifier);
                try {
                    const meta=JSON.parse(await fs.readFile(path.join(folder,'meta.json'),'utf8'));
                    await fs.access(path.join(folder,identifier+'.py'));
                    await fs.access(path.join(folder,identifier+'.robot'));
                    return {identifier,events:meta.events};
                } catch { continue; }
            }
            return null;
        },'Stopping the recording did not create its Python and Robot exports.');
        await until(()=>recording.isDestroyed(),'The completed recorder window did not close.');
        const before=keys.length;
        const replay=await action('Open Desktop…');
        const recordedPath=path.join(recordings,workflow.identifier,workflow.identifier+'.py');
        const start=await replay.webContents.executeJavaScript(`fetch('/api/replay/start',{method:'POST',
            headers:{'Content-Type':'application/json'},body:JSON.stringify({script:${JSON.stringify(recordedPath)}})}).then(r=>r.json())`);
        assert.equal(start.ok,true,start.error);
        const result=await until(async()=>{
            try {
                const data=await replay.webContents.executeJavaScript("fetch('/api/state').then(r=>r.json())");
                return data.replay_result && ['succeeded','failed','completed'].includes(data.replay_result.status)
                    ? data.replay_result : null;
            } catch {return null;}
        },'The replay did not finish.');
        assert.equal(result.exit_code,0,JSON.stringify(result));
        assert.ok(keys.slice(before).filter(event=>[65,97].includes(event.code)).length>=2,
            'The replay result did not produce both test key events.');
        replay.close();
        return {recordedKeyPair:true,pythonExport:true,robotExport:true,replayedKeyPair:true};
    } finally {
        sockets.forEach(socket=>socket.destroy());
        await new Promise(resolve=>service.close(resolve));
    }
}
module.exports={run,peer};
