/* Build a local experimental .app. This is not a signed/notarized public installer. */
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const pkg = require('./package.json');
if (process.platform !== 'darwin') throw new Error('This prototype packager runs on macOS only.');
const input = process.env.RPA_ELECTRON_RESOURCES;
if (!input) throw new Error('Set RPA_ELECTRON_RESOURCES to the staged resources directory.');
const resources = path.resolve(input);
for (const sub of ['python/bin/python3', 'rpa/collection_store.py']) {
    if (!fs.existsSync(path.join(resources, sub))) throw new Error('Bundled runtime resources are incomplete.');
}
const directory = path.resolve(process.argv[2] || 'out');
const output = path.join(directory, 'RPA Sandbox Prototype.app');
if (fs.existsSync(output)) throw new Error('Choose a new output directory; the prototype app already exists.');
fs.mkdirSync(directory, { recursive: true });
const electron = path.dirname(path.dirname(path.dirname(require('electron'))));
execFileSync('/usr/bin/ditto', [electron, output], { stdio: 'inherit' });
const dest = path.join(output, 'Contents/Resources');
for (const name of ['python', 'rpa', 'vision-cache', 'runtime.json']) {
    const source = path.join(resources, name);
    if (fs.existsSync(source)) execFileSync('/usr/bin/ditto', [source, path.join(dest, name)], { stdio: 'inherit' });
}
// The bundled MCP looks for its skills next to rpa/, not inside it.
const project = path.resolve(__dirname, '../..');
execFileSync('/usr/bin/ditto', [path.join(project, 'integrations/rpa-mcp/skills'), path.join(dest, 'skills')], { stdio: 'inherit' });
fs.copyFileSync(path.join(project, 'AGENTS.md'), path.join(dest, 'AGENTS.md'));
const appDir = path.join(dest, 'app');
fs.mkdirSync(appDir);
for (const name of ['main.cjs', 'preload.cjs', 'workspace.cjs', 'viewer.cjs', 'services.cjs', 'http_bridge.py', 'library_bridge.py', 'renderer', 'test']) {
    fs.cpSync(path.join(__dirname, name), path.join(appDir, name), { recursive: true });
}
for (const name of ['activity.py','archives.py','collection_icons.py','http_connection.py']) {
    fs.copyFileSync(path.resolve(__dirname,'../',name),path.join(appDir,name));
}
fs.copyFileSync(path.resolve(__dirname,'../../vps/gateway.py'),path.join(appDir,'http_transport.py'));
fs.mkdirSync(path.join(dest,'examples'));
fs.copyFileSync(path.resolve(__dirname,'../collections/juice-shop.zip'),path.join(dest,'examples','juice-shop.zip'));
fs.writeFileSync(path.join(appDir, 'package.json'), JSON.stringify({
    name: pkg.name, productName: 'RPA Sandbox Prototype', version: pkg.version, main: pkg.main,
}));
const plist = path.join(output, 'Contents/Info.plist');
for (const [key, value] of [['CFBundleName','RPA Sandbox Prototype'],['CFBundleDisplayName','RPA Sandbox Prototype'],
    ['CFBundleIdentifier','local.rpasandbox.electron.prototype']]) {
    try {
        execFileSync('/usr/bin/plutil', ['-replace', key, '-string', value, plist], { stdio: 'pipe' });
    } catch {
        execFileSync('/usr/bin/plutil', ['-insert', key, '-string', value, plist], { stdio: 'inherit' });
    }
}
// Re-sign modified local resources with an ad-hoc signature. Distribution still needs
// Developer ID signing of embedded executables, notarization, and platform-specific packaging.
execFileSync('/usr/bin/codesign', ['--force', '--sign', '-', '--deep', output], { stdio: 'inherit' });
process.stdout.write(output + '\n');
