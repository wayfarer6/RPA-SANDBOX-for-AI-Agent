const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const { profile, probeVnc, target, viewerAddress } = require('../workspace.cjs');

test('targets and viewer addresses accept only the intended local protocols', () => {
    assert.deepEqual(target({label:' Example ',host:'127.0.0.1',port:'5900'}), {label:'Example',host:'127.0.0.1',port:5900});
    for (const host of ['https://demo.test','127.0.0.1/path','-illegal','bad..dns','name:5900']) {
        assert.throws(() => target({label:'Example',host,port:5900}));
    }
    const token = 'a'.repeat(32);
    assert.equal(viewerAddress('http://127.0.0.1:6001/session/'+token).port, '6001');
    for (const raw of ['https://127.0.0.1:6001/session/'+token,'http://localhost:6001/session/'+token,
        'http://127.0.0.1:6001/other','http://user@127.0.0.1:6001/session/'+token]) {
        assert.throws(() => viewerAddress(raw));
    }
});
test('desktop profile never persists a VNC password', async t => {
    const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'rpa-shell-profile-'));
    t.after(() => fs.rm(dir,{recursive:true,force:true}));
    const store = profile(dir);
    await store.save({ directory: dir, desktop: { label:'Example',host:'::1',port:5900,password:'never-persist-this' } });
    assert.deepEqual(await store.load(), { directory: dir, desktop: {label:'Example',host:'::1',port:5900}, desktops:[], containerEngine:'docker' });
    assert.doesNotMatch(await fs.readFile(path.join(dir,'shell-settings.json'),'utf8'), /never-persist-this/);
});
test('VNC diagnostics require an actual RFB banner', async t => {
    let greeting = 'RFB 003.008\n';
    const server = net.createServer(client => client.end(greeting));
    await new Promise((resolve, reject) => {
        server.once('error', reject);
        server.listen(0,'127.0.0.1',resolve);
    });
    t.after(() => new Promise(resolve => server.close(resolve)));
    const input = {label:'Fixture',host:'127.0.0.1',port:server.address().port};
    assert.equal((await probeVnc(input)).reachable, true);
    greeting = 'HTTP/1.1 200 OK\r\n\r\n';
    assert.equal((await probeVnc(input)).reachable, false);
});
