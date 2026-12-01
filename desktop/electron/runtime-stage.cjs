#!/usr/bin/env node
'use strict';

// Build-time staging only. There is deliberately no auto-download or PATH fallback.
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');

const project = path.resolve(__dirname, '../..');
const mcp = path.join(project, 'integrations/rpa-mcp');
const runtimeRelative = process.platform === 'win32' ? 'python.exe' : 'bin/python3';
const backend = ['rpa', 'skills', 'vision-cache', 'python', 'runtime.json'];

function within(root, candidate) {
    const relative = path.relative(root, candidate);
    return relative === '' || (relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative));
}

function trustedPath(value, label) {
    if (!value || !path.isAbsolute(value)) throw new Error(`${label} must be an absolute path.`);
    return path.resolve(value);
}

function verifyRuntimeTree(root, directory = root) {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
        const source = path.join(directory, entry.name);
        if (entry.isSymbolicLink()) {
            if (path.isAbsolute(fs.readlinkSync(source)) || !within(root, fs.realpathSync(source))) {
                throw new Error(`Runtime link leaves the relocatable source: ${path.relative(root, source)}`);
            }
        } else if (entry.isDirectory()) {
            verifyRuntimeTree(root, source);
        } else if (!entry.isFile()) {
            throw new Error(`Unexpected runtime entry: ${path.relative(root, source)}`);
        }
    }
}

function isolatedEnv(temp) {
    const system = Object.fromEntries(['SystemRoot', 'WINDIR', 'COMSPEC'].filter(k => process.env[k]).map(k => [k, process.env[k]]));
    return { ...system, PATH: temp, HOME: temp, USERPROFILE: temp, TMPDIR: temp, TMP: temp, TEMP: temp };
}

function python(exe, args, scratch, extraEnv = {}) {
    const result = spawnSync(exe, args, {
        cwd: scratch, env: { ...isolatedEnv(scratch), ...extraEnv }, encoding: 'utf8', timeout: 90_000, windowsHide: true,
    });
    if (result.error) throw result.error;
    if (result.status !== 0) throw new Error(`Bundled Python exited with status ${result.status}: ${result.stderr.trim()}`);
    return result.stdout;
}

function stripTk(runtime) {
    const libRoot = path.join(runtime, 'lib');
    const unixLibraries = fs.existsSync(libRoot) ? fs.readdirSync(libRoot, { withFileTypes: true }) : [];
    const libraries = [path.join(runtime, 'Lib'), ...unixLibraries
        .filter(entry => entry.isDirectory() && /^python3\.\d+$/.test(entry.name))
        .map(entry => path.join(runtime, 'lib', entry.name))];
    for (const lib of libraries) fs.rmSync(path.join(lib, 'tkinter'), { recursive: true, force: true });
    for (const dir of [...libraries.map(lib => path.join(lib, 'lib-dynload')), path.join(runtime, 'DLLs')]) {
        if (!fs.existsSync(dir)) continue;
        for (const filename of fs.readdirSync(dir)) {
            if (/^_tkinter(?:\.|$)/.test(filename)) fs.rmSync(path.join(dir, filename));
        }
    }
}

function stageEngine(root) {
    const dest = path.join(root, 'rpa');
    fs.mkdirSync(dest);
    for (const filename of fs.readdirSync(mcp)) {
        if (filename.endsWith('.py')) fs.copyFileSync(path.join(mcp, filename), path.join(dest, filename));
    }
    for (const filename of ['gui_recorder-v7.py', 'apple_vision.py', 'apple_vision.swift']) {
        fs.copyFileSync(path.join(project, 'sample-rpa', filename), path.join(dest, filename));
    }
    for (const filename of ['requirements.txt', 'LICENSE', 'THIRD_PARTY_NOTICES.md']) {
        fs.copyFileSync(path.join(project, filename), path.join(dest, filename));
    }
    fs.cpSync(path.join(mcp, 'skills'), path.join(root, 'skills'), { recursive: true });
    fs.cpSync(path.join(project, 'test_environment/Container/ubuntu'), path.join(dest, 'sandbox'), {
        recursive: true,
        filter: source => !/(?:__pycache__|\.pyc)$/.test(source),
    });
}

function probe(staging, scratch) {
    const exe = path.join(staging, 'python', runtimeRelative);
    const result = JSON.parse(python(exe, ['-I', '-B', '-c', [
        'import importlib.util, json, platform, sqlite3, ssl, sys',
        'print(json.dumps({"implementation": platform.python_implementation(), "version": platform.python_version(),',
        '"arch": platform.machine(), "prefix": sys.prefix, "executable": sys.executable,',
        '"tkAvailable": importlib.util.find_spec("tkinter") is not None and importlib.util.find_spec("_tkinter") is not None,',
        '"packages": {p: importlib.util.find_spec(p) is not None for p in ("novnc", "websockify", "robot", "paddleocr", "paddle", "PIL")}}))',
    ].join('\n')], scratch));
    const arch = { x86_64: 'x64', amd64: 'x64', arm64: 'arm64', aarch64: 'arm64' }[result.arch.toLowerCase()];
    if (result.implementation !== 'CPython' || !result.version.startsWith('3.13.') || arch !== process.arch
        || fs.realpathSync(result.prefix) !== fs.realpathSync(path.join(staging, 'python'))
        || !within(fs.realpathSync(path.join(staging, 'python')), fs.realpathSync(result.executable))) {
        throw new Error('Expected a relocatable CPython 3.13 runtime matching this host.');
    }
    return result;
}

function stageVision(staging, arch, scratch) {
    if (process.platform !== 'darwin' || !['arm64', 'x86_64'].includes(arch)) {
        throw new Error('--build-vision needs a matching macOS build host.');
    }
    const source = path.join(staging, 'rpa', 'apple_vision.swift');
    const stamp = createHash('sha256').update(fs.readFileSync(source)).update(arch).digest('hex').slice(0, 16);
    const cache = path.join(staging, 'vision-cache');
    fs.mkdirSync(cache);
    const result = spawnSync('/usr/bin/xcrun', ['swiftc', '-O', '-target', `${arch}-apple-macos13.0`, source,
        '-o', path.join(cache, `vision-${arch}-${stamp}`)], { cwd: scratch, encoding: 'utf8', timeout: 120_000 });
    if (result.error) throw result.error;
    if (result.status !== 0) throw new Error(`Vision helper build failed: ${result.stderr.trim()}`);
    return cache;
}

function checkLock(filename) {
    const packages = fs.readFileSync(filename, 'utf8').split(/\r?\n/).map(line => line.trim())
        .filter(line => line && !line.startsWith('#'));
    if (!packages.length || packages.some(line => !/^[a-z0-9_.-]+==[a-z0-9_.!+-]+(?: --hash=sha256:[a-f0-9]{64})+$/i.test(line))) {
        throw new Error('Use a local wheel lock with one name==version and SHA256 hashes per line.');
    }
}

function smoke(staging, scratch) {
    const exe = path.join(staging, 'python', runtimeRelative);
    const entry = path.join(staging, 'rpa', 'record.py');
    // -I does not include script directories on sys.path. Add only our staged engine.
    const stdout = python(exe, ['-I', '-B', '-c', [
        'import os, runpy, sys',
        'entry, recordings = sys.argv[1:]',
        'sys.path.insert(0, os.path.dirname(entry))',
        'sys.argv[:] = [entry, "--collections", recordings]',
        'runpy.run_path(entry, run_name="__main__")',
    ].join('\n'), entry, scratch], scratch);
    if (JSON.stringify(JSON.parse(stdout)) !== '[]') throw new Error('Unexpected headless recorder probe result.');
}

function stageRuntime({ pythonRoot, resources, withoutTk = false, wheelhouse, requirementsFile, buildVision = false }) {
    const source = fs.realpathSync(trustedPath(pythonRoot, 'Python source'));
    let destination = trustedPath(resources, 'Resources');
    if (within(source, destination) || within(destination, source)) throw new Error('Python source and resources must be separate.');
    const py = path.join(source, runtimeRelative);
    if (!fs.statSync(py).isFile()) throw new Error(`No runtime interpreter at ${runtimeRelative}.`);
    verifyRuntimeTree(source);
    if (Boolean(wheelhouse) !== Boolean(requirementsFile)) throw new Error('Supply both --wheelhouse and --requirements-file, or neither.');
    fs.mkdirSync(destination, { recursive: true });
    destination = fs.realpathSync(destination);
    if (within(source, destination) || within(destination, source)) throw new Error('Python source and resources must be separate.');
    if (backend.some(name => fs.existsSync(path.join(destination, name)))) {
        throw new Error('Resource staging refuses to overwrite existing Python or RPA files.');
    }
    const staging = fs.mkdtempSync(path.join(destination, '.stage-'));
    const moved = [];
    try {
        const scratch = fs.mkdtempSync(path.join(staging, 'probe-'));
        const runtime = path.join(staging, 'python');
        fs.cpSync(source, runtime, { recursive: true, verbatimSymlinks: true });
        if (withoutTk) stripTk(runtime);
        if (wheelhouse) {
            const lock = trustedPath(requirementsFile, 'Requirements file');
            checkLock(lock);
            const bin = path.join(runtime, runtimeRelative);
            const runtimePath = fs.realpathSync(runtime);
            const site = python(bin, ['-I', '-B', '-c', 'import sysconfig; print(sysconfig.get_path("purelib"))'], scratch).trim();
            if (!within(runtimePath, fs.realpathSync(site))) throw new Error('The runtime package directory points outside the bundle.');
            python(bin, ['-I', '-B', '-m', 'pip', '--isolated', '--disable-pip-version-check', 'install',
                '--no-input', '--no-index', '--require-hashes', '--only-binary=:all:', '--target', site,
                '--find-links', trustedPath(wheelhouse, 'Wheelhouse'),
                '-r', lock], scratch);
        }
        stageEngine(staging);
        const result = probe(staging, scratch);
        if (withoutTk && result.tkAvailable) throw new Error('The staged runtime still imports Tk.');
        if (buildVision) stageVision(staging, result.arch, scratch);
        smoke(staging, scratch);
        const manifest = {
            implementation: result.implementation, version: result.version, platform: process.platform, arch: result.arch,
            executable: path.posix.join('python', ...runtimeRelative.split('/')),
            recordEntry: 'rpa/record.py', mcpEntry: 'rpa/server.py',
            ...(buildVision ? { visionCache: 'vision-cache' } : {}), tkAvailable: result.tkAvailable, packages: result.packages,
        };
        fs.writeFileSync(path.join(staging, 'runtime.json'), JSON.stringify(manifest, null, 2) + '\n');
        for (const name of backend) {
            if (name === 'vision-cache' && !buildVision) continue;
            fs.renameSync(path.join(staging, name), path.join(destination, name));
            moved.push(name);
        }
        smoke(destination, scratch); // Prove the runtime still works after the bundle pieces were relocated.
        if (buildVision) {
            const result = JSON.parse(python(path.join(destination, 'python', runtimeRelative), [
                '-I', '-B', '-c',
                'import json, sys; sys.path.insert(0,sys.argv[1]); import apple_vision; print(json.dumps(apple_vision.vision_info()))',
                path.join(destination, 'rpa'),
            ], scratch, { RPA_VISION_CACHE: path.join(destination, 'vision-cache') }));
            if (!result.architecture) throw new Error('The staged Vision helper did not report its architecture.');
        }
        return manifest;
    } catch (error) {
        for (const name of moved) fs.rmSync(path.join(destination, name), { recursive: true, force: true });
        throw error;
    } finally {
        fs.rmSync(staging, { recursive: true, force: true });
    }
}

function args(argv) {
    const options = {};
    const names = { '--python-root': 'pythonRoot', '--resources': 'resources',
        '--wheelhouse': 'wheelhouse', '--requirements-file': 'requirementsFile' };
    for (let i = 0; i < argv.length; i++) {
        const arg = argv[i];
        if (arg === '--without-tk') options.withoutTk = true;
        else if (arg === '--build-vision') options.buildVision = true;
        else if (Object.hasOwn(names, arg) && argv[i + 1] && !argv[i + 1].startsWith('--')) options[names[arg]] = argv[++i];
        else throw new Error(`Unknown or incomplete argument: ${arg}`);
    }
    return options;
}

if (require.main === module) {
    try { console.log(JSON.stringify(stageRuntime(args(process.argv.slice(2))), null, 2)); }
    catch (error) { console.error(`Runtime staging: ${error.message}`); process.exitCode = 1; }
}
module.exports = { stageRuntime };
