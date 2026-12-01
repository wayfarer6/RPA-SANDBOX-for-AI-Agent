const assert = require('node:assert/strict');
const net = require('node:net');
const { BrowserWindow } = require('electron');
const wait = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function until(check, fail) {
    for(let i=0;i<170;i++){const result=await check();if(result)return result;await wait(80);}
    throw Error(fail);
}
const create = async () => {
    const sockets = new Set();
    const server=net.createServer(conn=>{sockets.add(conn);conn.on('close',()=>sockets.delete(conn));conn.on('error',()=>{});conn.end('RFB 003.008\n');});
    await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);});
    return {port:server.address().port,close:async()=>{sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));}};
};
async function run(window) {
    const call = source => window.webContents.executeJavaScript(source);
    // Wait for the prior recorder's child process to finish before changing its saved target.
    await until(()=>call("document.getElementById('error').textContent.includes('Desktop viewer closed')"),'The earlier recorder did not close');
    const a=await create(), b=await create();
    try {
        const sample=await call("window.rpaLibrary.importExample()");
        assert.equal(sample,'Juice Shop');
        const found=await call("window.rpaLibrary.request('catalog').then(x=>x.collections.find(c=>c.id==='juice-shop'))");
        assert.ok(found.workflows.length > 0,'The collection must contain shipped workflow recordings');
        const state=await call("window.rpaLibrary.managed('status')");
        assert.equal(state.status,'not_created');
        await call(`(async()=>{
            await window.rpaLibrary.saveDesktop({label:'Synthetic A',host:'127.0.0.1',port:${a.port}});
            await window.rpaLibrary.saveDesktop({label:'Synthetic B',host:'127.0.0.1',port:${b.port}});
            await window.rpaLibrary.multiview(['127.0.0.1|${a.port}','127.0.0.1|${b.port}']);
        })()`);
        const multi=await until(()=>BrowserWindow.getAllWindows().find(candidate=>candidate.id!==window.id &&
            candidate.webContents.getURL().startsWith('http://127.0.0.1:')&&!candidate.webContents.isLoading()),
            'Multi-View did not open');
        const entries=await multi.webContents.executeJavaScript("fetch('/api/desktops').then(r=>r.json())");
        assert.deepEqual(entries.desktops.map(d=>d.name),['Synthetic A','Synthetic B']);
        multi.close();

        const socket=await create();
        const port=socket.port;
        await socket.close();
        const result=await call(`window.rpaLibrary.http('start',{port:${port},origin:'',replay:false})`);
        assert.equal(new URL(result.url).hostname,'127.0.0.1');
        assert.equal(Number(result.port),port);
        const denied=await fetch(result.url,{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list',params:{}})});
        assert.ok([401,403].includes(denied.status),'The listener accepted a request without its token');
        await call("window.rpaLibrary.http('stop')");
        await until(async()=>!(await call("window.rpaLibrary.http('status')")),'The local MCP listener did not stop');
        return {bundledExample:true,multiViewTiles:entries.desktops.length,localHttpTokenGate:true,managedState:state.status};
    } finally {
        await Promise.all([a.close(),b.close()]);
    }
}
module.exports={run};
