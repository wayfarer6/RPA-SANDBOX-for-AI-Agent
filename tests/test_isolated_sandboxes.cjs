const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const isolated = require('../integrations/rpa-mcp/isolated_sandboxes');

const ids = Array.from({ length: 12 }, (_, n) => `40000000-4000-4000-8000-${String(n).padStart(12, '0')}`);

async function fixture(t) {
    const scratch = await fs.mkdtemp(path.join(await fs.realpath(os.tmpdir()), 'rpa-identities-'));
    t.after(() => fs.rm(scratch, { recursive: true, force: true }));
    const root = path.join(scratch, 'private');
    await fs.mkdir(root, { mode: 0o700 });
    const state = path.join(root, 'sandboxes');
    const makeState = () => fs.mkdir(state, { mode: 0o700 });
    async function sandbox(id, identity, mode = 0o600) {
        const directory = path.join(state, id);
        await fs.mkdir(directory, { mode: 0o700 });
        const filename = path.join(directory, 'identity.json');
        if (identity) await fs.writeFile(filename, JSON.stringify(identity), { mode });
        return filename;
    }
    return { scratch, root, state, makeState, sandbox };
}

test('shows sorted names with UUID and refreshes the local view after metadata changes', { skip: process.platform === 'win32' }, async t => {
    const { root, makeState, sandbox } = await fixture(t);
    assert.deepEqual(await isolated.readIsolatedMetadata(''), { state: 'unconfigured', items: [] });
    assert.deepEqual(await isolated.readIsolatedMetadata(root), { state: 'ready', items: [] });
    await makeState();
    const second = await sandbox(ids[1], { sandbox_id: ids[1], agent_name: 'Zulu' });
    await sandbox(ids[0], { sandbox_id: ids[0], agent_name: 'Atlas' });
    await sandbox(ids[2], { sandbox_id: ids[2], agent_name: '세이지' });
    const initial = await isolated.readIsolatedMetadata(root);
    assert.equal(initial.state, 'ready');
    assert.deepEqual(initial.items.filter(item => item.name !== '세이지'), [
        { id: ids[0], name: 'Atlas' }, { id: ids[1], name: 'Zulu' },
    ]);
    assert(initial.items.some(item => item.name === '세이지' && item.id === ids[2]));
    await fs.unlink(second);
    assert.deepEqual((await isolated.readIsolatedMetadata(root)).items.sort((a, b) => a.id.localeCompare(b.id)), [
        { id: ids[0], name: 'Atlas' }, { id: ids[2], name: '세이지' },
    ]);
});

test('rejects mismatched, insecure, noncanonical and non-label files', { skip: process.platform === 'win32' }, async t => {
    const { scratch, root, state, makeState, sandbox } = await fixture(t);
    await makeState();
    const data = (n, name = 'Private Name') => ({ sandbox_id: ids[n], agent_name: name });
    const valid = await sandbox(ids[0], data(0));
    await sandbox(ids[1], data(0));
    await sandbox(ids[2], data(2, 'bad\u2028next line'));
    await sandbox(ids[3], data(3, 'x'.repeat(81)));
    await sandbox(ids[4], data(4, 'x'.repeat(9000)));
    await sandbox(ids[5], { ...data(5), sandbox_token: 'should never appear' });
    const unsafe = await sandbox(ids[6], data(6));
    await fs.chmod(unsafe, 0o644);
    const link = await sandbox(ids[7], null);
    const external = path.join(scratch, 'external.json');
    await fs.writeFile(external, JSON.stringify(data(7)), { mode: 0o600 });
    await fs.symlink(external, link);
    const capability = path.join(path.dirname(valid), 'capability.json');
    await fs.writeFile(capability, JSON.stringify({ sha256: 'not metadata' }), { mode: 0o600 });
    const hardLink = await sandbox(ids[8], null);
    await fs.link(capability, hardLink);
    await fs.symlink(path.dirname(valid), path.join(state, ids[9]));
    await sandbox(ids[10], data(10, 'bad\uE000private use'));
    const malformed = await sandbox(ids[11], null);
    await fs.writeFile(malformed, '{"sandbox_id":', { mode: 0o600 });
    assert.deepEqual(await isolated.readIsolatedMetadata(root), {
        state: 'ready',
        items: [{ id: ids[0], name: 'Private Name' }],
    });
    const aliased = path.join(scratch, 'alias');
    await fs.symlink(root, aliased);
    assert.equal((await isolated.readIsolatedMetadata(aliased)).state, 'unavailable');
    assert.equal((await isolated.readIsolatedMetadata('relative')).state, 'unavailable');
    await fs.chmod(root, 0o755);
    assert.equal((await isolated.readIsolatedMetadata(root)).state, 'unavailable');
});
