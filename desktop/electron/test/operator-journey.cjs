/** Exercise the operator-only control buttons and a real isolated STDIO MCP in one test profile. */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const fs = require('node:fs/promises');
const path = require('node:path');
const readline = require('node:readline');
const delay = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function until(check, message) {
    const cutoff=Date.now()+45000;
    while(Date.now()<cutoff) {const found=await check();if(found)return found;await delay(180);}
    throw Error(message);
}
function startMcp(root) {
    const exe=path.join(process.resourcesPath,'python/bin/python3');
    const server=path.join(process.resourcesPath,'rpa/server.py');
    const env={...process.env,RPA_ISOLATED_ROOT:root,RPA_ISOLATED_ENGINE:'podman',PYTHONDONTWRITEBYTECODE:'1'};
    const child=spawn(exe,['-B',server],{env,stdio:['pipe','pipe','pipe']});
    let id=0;
    const pending=new Map();
    child.stderr.resume();
    child.stdin.on('error',()=>{});
    child.on('close',()=>{for(const resolve of pending.values())resolve(null);});
    readline.createInterface({input:child.stdout}).on('line',raw=>{
        try {const message=JSON.parse(raw);pending.get(message.id)?.(message.result);pending.delete(message.id);}catch{}
    });
    const call=async(name, args)=>{
        const callId=++id;
        const reply=await new Promise(resolve=>{
            pending.set(callId,resolve);
            child.stdin.write(JSON.stringify({jsonrpc:'2.0',id:callId,method:'tools/call',
                params:{name,arguments:args}})+'\n');
            const timer=setTimeout(()=>{pending.delete(callId);resolve(null);},150000);timer.unref();
        });
        assert.ok(reply?.content?.[0]?.text,'No isolated MCP result for ' + name);
        return {failed:reply.isError,data:JSON.parse(reply.content[0].text)};
    };
    return {call,close:()=>child.stdin.end()};
}
async function run(window) {
    const profile=await fs.realpath(process.env.RPA_ELECTRON_TEST_PROFILE);
    const root=path.join(profile,'private-agent-sandboxes');
    await fs.mkdir(root,{mode:0o700});
    const mcp=startMcp(root);
    let credential;
    const button = label=>`[...document.querySelectorAll('button')].find(b=>!b.hidden&&b.textContent.trim()===${JSON.stringify(label)})`;
    try {
        const guide=await mcp.call('rpa_workflow_guide',{});
        assert.equal(guide.failed,false,'Bundled MCP guide could not be opened');
        assert.match(guide.data.guide,/Human control handoff/);
        const allocated=await mcp.call('rpa_sandbox_start',{action:'allocate',agent_name:'QA operator fixture'});
        assert.equal(allocated.failed,false,'Allocation failed');
        const {sandbox_id,sandbox_token}=allocated.data; credential={sandbox_id,sandbox_token};
        const started=await mcp.call('rpa_sandbox_start',credential);
        assert.equal(started.data.status,'running',JSON.stringify({failed:started.failed,error:started.data.error}));
        const app=source=>window.webContents.executeJavaScript(source);
        await app("document.querySelector('[data-page=sandboxes]').click()");
        await until(()=>app(`Boolean(${button('View Local Agent Sandboxes')})`),'Missing agent sandbox button');
        await app(`${button('View Local Agent Sandboxes')}.click()`);
        const surface=await until(()=>window.contentView.children.find(child=>child.webContents?.getURL().startsWith('http://127.0.0.1:')),'No integrated view');
        const js=source=>surface.webContents.executeJavaScript(source);
        await until(()=>js("Boolean(document.querySelector('.tile .status.connected'))"),'Agent sandbox did not render');
        await js("document.querySelector('.tile .focus').click()");
        await until(()=>js(`Boolean(${button('Take Control')})`),'No Take Control action');
        assert.equal(await js("document.getElementById('study-start').hidden"),true);
        await js(`${button('Take Control')}.click()`);
        await until(()=>js(`Boolean(${button('Return Control')})`),'Take Control did not succeed');
        const dir=process.env.RPA_ELECTRON_SMOKE_SCREENSHOT_DIR;
        if(dir) await fs.writeFile(path.join(dir,'05-Human-Takeover.png'),(await surface.webContents.capturePage()).toPNG());
        const status=await mcp.call('rpa_sandbox_status',credential);
        assert.equal(status.data.control_owner,'human');
        for(const tool of ['rpa_record_start','rpa_record_input','rpa_read_screen','rpa_replay_workflow']) {
            const denied=await mcp.call(tool,credential);
            assert.equal(denied.failed,true);
            assert.equal(denied.data.status,'human_control');
        }
        await js(`${button('Return Control')}.click()`);
        await until(()=>js(`Boolean(${button('Take Control')})`),'Return Control did not succeed');
        assert.equal((await mcp.call('rpa_sandbox_status',credential)).data.control_owner,'agent');
        await app("window.rpaLibrary.closeStudio()");
        return {realPodman:true,agentViewerReadOnly:true,operatorTakeover:true,
            mcpGated:true,returnedControl:true};
    } finally {
        if(credential) {try {await mcp.call('rpa_sandbox_remove',{...credential,confirm:true});} catch {}}
        mcp.close();
    }
}
module.exports={run};
