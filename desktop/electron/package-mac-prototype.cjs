// Keep this entry point for existing local build scripts; use the shared packager.
'use strict';
const path = require('node:path');
if (process.platform !== 'darwin') throw new Error('Use a native macOS builder.');
process.argv[2] = path.resolve(process.argv[2] || 'out', 'RPA Sandbox.app');
require('./package-desktop.cjs');
