// Assemble a native unpacked Electron application before making the installer.
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const pkg = require('./package.json');
const project = path.resolve(__dirname, '../..');
const resources = process.env.RPA_ELECTRON_RESOURCES;
const output = process.argv[2];
if (!output || !path.isAbsolute(output) || !resources || !path.isAbsolute(resources)) {
    throw new Error('Specify an absolute output and set RPA_ELECTRON_RESOURCES to the absolute staged runtime.');
}
const manifest = JSON.parse(fs.readFileSync(path.join(resources, 'runtime.json'), 'utf8'));
const platform = process.platform;
const arch = { AMD64: 'x64', amd64: 'x64', x86_64: 'x64', arm64: 'arm64', aarch64: 'arm64' }[manifest.arch];
const python = platform === 'win32' ? 'python/python.exe' : 'python/bin/python3';
if (manifest.platform !== platform || arch !== process.arch || manifest.executable !== python || manifest.tkAvailable ||
    !['novnc', 'websockify', 'robot', 'PIL'].every(name => manifest.packages[name] === true)) {
    throw new Error('Stage the native no-Tk Python and recorder dependencies before packaging.');
}
if (fs.existsSync(output)) throw new Error('Choose a new output directory.');
const electron = require('electron');
const mac = platform === 'darwin';
const source = mac ? path.dirname(path.dirname(path.dirname(electron))) : path.dirname(electron);
const copy = (from, to) => {
    if (mac) execFileSync('/usr/bin/ditto', [from, to]);
    else fs.cpSync(from, to, { recursive: true, verbatimSymlinks: true });
};
copy(source, output);
const dest = path.join(output, ...(mac ? ['Contents', 'Resources'] : ['resources']));
fs.rmSync(path.join(dest, 'default_app.asar'), { force: true });
for (const name of ['python', 'rpa', 'skills', 'vision-cache', 'runtime.json']) {
    const input = path.join(resources, name);
    if (name !== 'vision-cache' || fs.existsSync(input)) copy(input, path.join(dest, name));
}
copy(path.join(project, 'AGENTS.md'), path.join(dest, 'AGENTS.md'));
copy(path.join(project, 'integrations/rpa-mcp/media/icon.png'), path.join(dest, 'icon.png'));
const app = path.join(dest, 'app');
fs.mkdirSync(app);
for (const name of ['main.cjs', 'preload.cjs', 'workspace.cjs', 'viewer.cjs', 'services.cjs',
    'http_bridge.py', 'library_bridge.py', 'renderer', 'test']) copy(path.join(__dirname, name), path.join(app, name));
for (const name of ['activity.py', 'archives.py', 'collection_icons.py', 'http_connection.py']) {
    copy(path.join(project, 'desktop', name), path.join(app, name));
}
copy(path.join(project, 'vps/gateway.py'), path.join(app, 'http_transport.py'));
fs.mkdirSync(path.join(dest, 'examples'));
copy(path.join(project, 'desktop/collections/juice-shop.zip'), path.join(dest, 'examples/juice-shop.zip'));
const version = /<key>CFBundleShortVersionString<\/key>\s*<string>([\d.]+)<\/string>/.exec(
    fs.readFileSync(path.join(project, 'desktop/Info.plist'), 'utf8'))?.[1];
if (!version) throw new Error('Desktop version not found.');
fs.writeFileSync(path.join(app, 'package.json'), JSON.stringify({
    name: pkg.name, productName: 'RPA Sandbox', version, main: pkg.main,
}));
if (mac) {
    const plist = path.join(output, 'Contents/Info.plist');
    for (const key of ['CFBundleName', 'CFBundleDisplayName']) {
        try { execFileSync('/usr/bin/plutil', ['-replace', key, '-string', 'RPA Sandbox', plist]); }
        catch { execFileSync('/usr/bin/plutil', ['-insert', key, '-string', 'RPA Sandbox', plist]); }
    }
    // Preserve compatibility with the existing Electron profile and local signing.
    execFileSync('/usr/bin/plutil', ['-replace', 'CFBundleIdentifier', '-string', 'local.rpasandbox.electron.prototype', plist]);
    execFileSync('/usr/bin/codesign', ['--force', '--sign', '-', '--deep', output], { stdio: 'inherit' });
} else {
    fs.renameSync(path.join(output, path.basename(electron)), path.join(output, platform === 'win32' ? 'RPA-Sandbox.exe' : 'rpa-sandbox'));
}
console.log(output);
