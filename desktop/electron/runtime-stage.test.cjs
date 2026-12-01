'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { stageRuntime } = require('./runtime-stage.cjs');

function fixture(t) {
    const parent = fs.mkdtempSync(path.join(os.tmpdir(), 'rpa-runtime-fixture-'));
    t.after(() => fs.rmSync(parent, { recursive: true, force: true }));
    const source = path.join(parent, 'python-source');
    const executable = path.join(source, process.platform === 'win32' ? 'python.exe' : 'bin/python3');
    fs.mkdirSync(path.dirname(executable), { recursive: true });
    fs.writeFileSync(executable, 'not executed in validation tests');
    return { source, dest: path.join(parent, 'resources'), parent };
}

test('reject relative build paths before touching resources', () => {
    assert.throws(() => stageRuntime({pythonRoot: 'python', resources: 'resources'}), /absolute path/);
});

test('reject incomplete dependency configuration and preserve existing app resources', t => {
    const { source, dest } = fixture(t);
    assert.throws(() => stageRuntime({pythonRoot: source, resources: dest, wheelhouse: dest}), /both/);
    assert.equal(fs.existsSync(dest), false);
    fs.mkdirSync(dest);
    fs.writeFileSync(path.join(dest, 'runtime.json'), 'old data');
    assert.throws(() => stageRuntime({pythonRoot: source, resources: dest}), /refuses to overwrite/);
    assert.equal(fs.readFileSync(path.join(dest, 'runtime.json'), 'utf8'), 'old data');
});

test('reject absolute or upward source symlinks', { skip: process.platform === 'win32' }, t => {
    const { source, dest, parent } = fixture(t);
    fs.writeFileSync(path.join(parent, 'outside'), '');
    fs.symlinkSync('../outside', path.join(source, 'outside'));
    assert.throws(() => stageRuntime({pythonRoot: source, resources: dest}), /link leaves/);
    assert.equal(fs.existsSync(dest), false);
});

test('reject requirement URLs and options without executing pip', t => {
    const { source, dest, parent } = fixture(t);
    const lock = path.join(parent, 'wheel.lock');
    fs.writeFileSync(lock, 'name @ https://example.invalid/package.whl\n');
    assert.throws(() => stageRuntime({
        pythonRoot: source, resources: dest, wheelhouse: parent, requirementsFile: lock,
    }), /local wheel lock/);
    assert.deepEqual(fs.readdirSync(dest), []);
});
