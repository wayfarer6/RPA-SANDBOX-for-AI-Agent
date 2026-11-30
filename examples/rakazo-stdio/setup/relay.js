"use strict";
const net = require("node:net");
const socket = net.createConnection({ path: "/rpa-ipc/rpa.sock" });
socket.on("error", e => { console.error("RPA Sandbox MCP:", e.message); process.exit(1); });
process.stdout.on("error", () => { socket.destroy(); process.exit(1); });
process.stdin.pipe(socket);
socket.pipe(process.stdout);
