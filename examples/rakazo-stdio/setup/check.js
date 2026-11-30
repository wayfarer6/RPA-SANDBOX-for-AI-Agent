"use strict";
const { spawn } = require("node:child_process");
const { createInterface } = require("node:readline");
const child = spawn("/rpa-bridge/rpa-mcp-relay", [], {stdio:["pipe","pipe","inherit"]});
const waiting = new Map();
const timeout = setTimeout(() => { console.error("MCP check timed out"); child.kill(); process.exitCode=1; }, 15000);
child.on("error", e => { console.error(e.message); clearTimeout(timeout); process.exitCode=1; });
child.on("exit", () => { if (waiting.size) process.exitCode=1; waiting.clear(); clearTimeout(timeout); });
createInterface({input:child.stdout}).on("line", line => {
  let res;
  try { res = JSON.parse(line); } catch { return; }
  const cb = waiting.get(res.id);
  if (cb) {waiting.delete(res.id); res.error ? cb.reject(res.error) : cb.resolve(res.result);}
});
let id = 0;
function call(method, params={}) {
  const current = ++id;
  return new Promise((resolve,reject) => {waiting.set(current,{resolve,reject}); child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:current,method,params})+"\n");});
}
(async () => {
  const init=await call("initialize",{protocolVersion:"2025-03-26",capabilities:{},clientInfo:{name:"rakazo-stdio-check",version:"1"}});
  console.log("initialize: OK ("+init.serverInfo.name+")");
  child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n');
  const listed=await call("tools/list");
  if (!listed.tools.some(t=>t.name==="rpa_list_workflows")) throw Error("workflow listing tool is missing");
  console.log("tools/list: OK ("+listed.tools.length+" tools discovered)");
  const result=await call("tools/call",{name:"rpa_list_workflows",arguments:{}});
  if (result.isError) throw Error("workflow list failed");
  console.log("rpa_list_workflows: OK (no workflow executed)");
})().catch(e=>{ console.error(e.message);process.exitCode=1; }).finally(()=>{clearTimeout(timeout);child.kill();});
