const { test } = require('node:test');
const assert = require('node:assert/strict');
const { normalizeRun, agentChoices, matchFilter, viewHtml } = require('../integrations/rpa-mcp/run_history');

const id = 'a'.repeat(32), sandboxId = 'c7bdb196-bf40-4747-9905-cc018096f969';
const target = { name: 'Sage Sandbox', sandboxId };
const run = (actor, location = target) => normalizeRun({
    id, actor, title: 'Browser <demo>', status: 'passed', timestamp: '2026-12-01T12:00:00Z',
    stages: [{ number: 1, status: 'passed', name: '<img src=bad>' }],
}, location);
test('manual, named agent, unnamed agent, and legacy unknown stay separate on the same sandbox', () => {
    const manual = run({ kind: 'manual', name: 'Sage' });
    const agent = run({ kind: 'agent', name: 'Sage' });
    const unnamed = run({ kind: 'agent' });
    const unknown = run(undefined);
    const rows = [manual, agent, unnamed, unknown];
    assert.deepEqual(rows.filter(item => matchFilter(item, { kind: 'agent', key: sandboxId })), [agent]);
    assert.deepEqual(rows.filter(item => matchFilter(item, { kind: 'manual' })), [manual]);
    assert.deepEqual(rows.filter(item => matchFilter(item, { kind: 'unknown' })), [unknown]);
    const html = viewHtml(rows, { kind: 'all' });
    for (const sample of ['Manual', 'Agent · Sage', 'Name not recorded', 'Unknown', 'Sage Sandbox', 'Browser &lt;demo&gt;']) {
        assert.ok(html.includes(sample), sample);
    }
    assert.doesNotMatch(html, /<img/);
    assert.match(html, /&lt;img src=bad&gt;/);
});
test('duplicate display names do not merge separate agent credentials', () => {
    const owner = { kind: 'agent', name: 'Sage' };
    const second = run(owner, { name: 'Another sandbox', sandboxId: 'other' });
    assert.equal(agentChoices([run(owner), second]).length, 2);
    assert.equal(matchFilter(second, { kind: 'agent', key: sandboxId }), false);
});
