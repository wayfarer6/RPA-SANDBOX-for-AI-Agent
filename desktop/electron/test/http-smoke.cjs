const assert = require('node:assert/strict');
const net = require('node:net');
const { clipboard } = require('electron');

async function freePort() {
    const server = net.createServer();
    await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });
    const { port } = server.address();
    await new Promise(resolve => server.close(resolve));
    return port;
}

async function run(window) {
    const call = code => window.webContents.executeJavaScript(code);
    const started = await call(`window.rpaLibrary.http('start', {port:${await freePort()},origin:'',replay:false})`);
    const url = new URL(started.url);
    assert.equal(url.protocol, 'http:');
    assert.equal(url.hostname, '127.0.0.1');
    assert.equal(url.pathname, '/mcp/default');
    const headers = {'Content-Type': 'application/json', Accept:'application/json, text/event-stream'};
    const params = {protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'Desktop packaging check',version:'1'}};
    const rpc = (method, params={}, id=1) => JSON.stringify({jsonrpc:'2.0',id,method,params});
    const send = (message, options={}) => fetch(url,{
        method:'POST',...options,body:message,headers:{...headers,...options.headers},signal:AbortSignal.timeout(10000)
    });
    async function stop() {
        await call("window.rpaLibrary.http('stop')");
        for(let i=0;i<120;i++){
            if (!(await call("window.rpaLibrary.http('status')"))) break;
            await new Promise(resolve=>setTimeout(resolve,75));
        }
        assert.equal(await call("window.rpaLibrary.http('status')"),null);
        await assert.rejects(() => fetch(url,{signal:AbortSignal.timeout(2000)}));
    }
    try {
        assert.equal((await send(rpc('initialize',params))).status,401);
        await call("window.rpaLibrary.http('copy-token')");
        headers.Authorization = await clipboard.readText();
        await clipboard.clear();
        assert.match(headers.Authorization,/^Bearer [A-Za-z0-9_-]{43}$/);
        assert.equal((await send(rpc('initialize',params),{headers:{Origin:'https://not-authorized.invalid'}})).status,403);
        const init = await send(rpc('initialize',params));
        assert.equal(init.status,200);
        headers['Mcp-Session-Id'] = init.headers.get('mcp-session-id');
        assert.match(headers['Mcp-Session-Id'],/^[A-Za-z0-9_-]{43}$/);
        const result = (await init.json()).result;
        headers['Mcp-Protocol-Version'] = result.protocolVersion;
        assert.equal((await send(JSON.stringify({jsonrpc:'2.0',method:'notifications/initialized'}))).status,202);
        const response = await send(rpc('tools/list',{},2));
        assert.equal(response.status,200);
        const names = (await response.json()).result.tools.map(tool=>tool.name);
        assert.ok(names.includes('rpa_list_collections'));
        assert.ok(!names.includes('rpa_replay_workflow') && !names.includes('rpa_read_screen'));
        assert.equal(names.includes('rpa_sandbox_start'),process.platform !== 'win32');
        if (process.platform === 'win32') {
            const list = await send(rpc('tools/call',{name:'rpa_list_collections',arguments:{}},3));
            assert.equal(list.status,200);
            assert.equal((await list.json()).result.isError,false);
        }
    } finally {
        await stop();
    }
    return { loopback:true, bearerRequired:true, foreignOriginDenied:true, authenticatedDiscovery:true, stopped:true };
}
module.exports = { run };
