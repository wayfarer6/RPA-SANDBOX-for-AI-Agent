/** Typed, local-only connection checks shared by the shell and tests. */
const net = require('node:net');
const fs = require('node:fs/promises');
const path = require('node:path');

function target(input) {
    if (!input || typeof input.host !== 'string' || typeof input.label !== 'string') throw Error('Enter a desktop name and VNC host.');
    const host = input.host.trim();
    const label = input.label.trim();
    if (!label || label.length > 64 || /[\u0000-\u001f\u007f]/.test(label)) throw Error('Enter a desktop name of up to 64 characters.');
    if (!net.isIP(host) && (!host || host.length > 253 || !host.split('.').every(part => /^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$/.test(part)))) {
        throw Error('Enter a VNC host name or IP address, not a URL.');
    }
    const port = typeof input.port === 'string' && /^\d{1,5}$/.test(input.port) ? Number(input.port) : input.port;
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error('The VNC port must be between 1 and 65535.');
    return { host, port, label };
}

function probeVnc(input) {
    const { host, port } = target(input);
    return new Promise(resolve => {
        let received = Buffer.alloc(0), complete = false;
        const connection = net.createConnection({ host, port });
        function finish(reachable) {
            if (complete) return;
            complete = true;
            connection.destroy();
            resolve({ reachable, checkedAt: new Date().toISOString() });
        }
        connection.setTimeout(2300, () => finish(false));
        connection.on('error', () => finish(false));
        connection.on('end', () => finish(false));
        connection.on('data', data => {
            received = Buffer.concat([received, data.subarray(0, 12 - received.length)]);
            if (received.length >= 12) finish(/^RFB \d{3}\.\d{3}\n$/.test(received.toString('ascii')));
        });
    });
}

function viewerAddress(raw) {
    if (typeof raw !== 'string') throw Error('Recorder returned an invalid address.');
    const address = new URL(raw);
    if (address.protocol !== 'http:' || address.hostname !== '127.0.0.1' || !address.port ||
        address.username || address.password || !/^\/session\/[A-Za-z0-9_-]{16,160}$/.test(address.pathname)) {
        throw Error('Recorder returned an invalid local address.');
    }
    return address;
}

function savedDesktops(data) {
    if (!Array.isArray(data)) return [];
    return data.slice(0, 24).flatMap(entry => { try { return [target(entry)]; } catch { return []; } });
}

function profile(dir) {
    const file = path.join(dir, 'shell-settings.json');
    return {
        async load() {
            try {
                const data = JSON.parse(await fs.readFile(file, 'utf8'));
                return {
                    directory: typeof data.directory === 'string' && path.isAbsolute(data.directory) ? data.directory : '',
                    desktop: data.desktop ? target(data.desktop) : null,
                    desktops: savedDesktops(data.desktops),
                    containerEngine: data.containerEngine === 'podman' ? 'podman' : 'docker',
                };
            } catch { return { directory: '', desktop: null, desktops: [], containerEngine: 'docker' }; }
        },
        async save(current) {
            const safe = { directory: current.directory ?? '', desktop: current.desktop ? target(current.desktop) : null,
                desktops: savedDesktops(current.desktops), containerEngine: current.containerEngine === 'podman' ? 'podman' : 'docker' };
            const scratch = file + '.' + require('node:crypto').randomUUID();
            try {
                await fs.writeFile(scratch, JSON.stringify(safe) + '\n', { mode: 0o600, flag: 'wx' });
                await fs.rename(scratch, file);
            } finally { await fs.rm(scratch, { force: true }); }
            return safe;
        },
    };
}

module.exports = { target, probeVnc, viewerAddress, profile };
