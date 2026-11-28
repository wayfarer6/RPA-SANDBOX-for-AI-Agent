const { execFile } = require("node:child_process");
const { promisify } = require("node:util");

const execute = promisify(execFile);
const cpu = { label: "CPU", package: "paddlepaddle" };
const cudaWheels = [
    { major: 13, minor: 0, index: "cu130" },
    { major: 12, minor: 9, index: "cu129" },
    { major: 12, minor: 6, index: "cu126" },
    { major: 11, minor: 8, index: "cu118" },
];

async function detectOcrBackend(interpreter) {
    const { stdout } = await execute(interpreter, ["-c",
        "import json, platform, sys; print(json.dumps([sys.platform, platform.machine().lower(), sys.implementation.name, sys.version_info.minor]))",
    ], { timeout: 15000, windowsHide: true });
    const [platform, machine, implementation, pythonMinor] = JSON.parse(stdout);
    if (platform === "darwin") {
        if (implementation !== "cpython" || !["arm64", "aarch64"].includes(machine)
            || pythonMinor < 10 || pythonMinor > 13) {
            throw new Error("RapidOCR on macOS requires native ARM64 CPython 3.10–3.13 on Apple Silicon. Select an interpreter outside Rosetta.");
        }
        return { label: "RapidOCR / Core ML (Apple Silicon)", package: "rapidocr" };
    }
    const visible = process.env.CUDA_VISIBLE_DEVICES?.trim();
    if (!["linux", "win32"].includes(platform) || !["x86_64", "amd64"].includes(machine)
        || implementation !== "cpython" || pythonMinor > 13 || visible === "" || visible === "-1") {
        return cpu;
    }
    const options = { timeout: 5000, windowsHide: true };
    try {
        const [{ stdout: summary }, { stdout: capabilities }] = await Promise.all([
            execute("nvidia-smi", [], options),
            execute("nvidia-smi", ["--query-gpu=compute_cap", "--format=csv,noheader"], options),
        ]);
        const version = summary.match(/CUDA Version:\s*(\d+)\.(\d+)/);
        if (!version || !capabilities.split(/\r?\n/).some(line => Number(line.trim()) >= 7.5)) {
            return cpu;
        }
        const [, major, minor] = version.map(Number);
        const wheel = cudaWheels.find(item => major > item.major || (major === item.major && minor >= item.minor));
        return wheel ? {
            label: `NVIDIA CUDA ${wheel.major}.${wheel.minor}`,
            package: "paddlepaddle-gpu",
            ...wheel,
        } : cpu;
    } catch {
        return cpu;
    }
}

async function installOcrBackend(interpreter, backend, log) {
    async function pip(...args) {
        const { stdout, stderr } = await execute(interpreter, ["-m", "pip", "--disable-pip-version-check", ...args],
            { timeout: 900000, maxBuffer: 4 * 1024 * 1024, windowsHide: true });
        log(stdout + stderr);
    }
    if (backend.package === "rapidocr") {
        await pip("install", "rapidocr==3.10.0", "onnxruntime==1.23.2");
        return;
    }
    const { stdout } = await execute(interpreter, ["-c", [
        "import json",
        "from importlib.metadata import distributions",
        "print(json.dumps([d.metadata['Name'] for d in distributions() if d.metadata['Name'] in ('paddlepaddle', 'paddlepaddle-gpu')]))",
    ].join("\n")], { timeout: 15000, windowsHide: true });
    const installed = JSON.parse(stdout);
    const probe = [
        "import paddle",
        "import paddleocr",
        backend.index
            ? `assert paddle.version.cuda().split('.')[:2] == ['${backend.major}', '${backend.minor}']; paddle.set_device('gpu:0')`
            : "assert not paddle.device.is_compiled_with_cuda(); paddle.set_device('cpu')",
        "assert paddle.ones([1]).numpy().item() == 1",
    ].join("\n");
    const verify = () => execute(interpreter, ["-c", probe], {
        timeout: 90000, windowsHide: true,
        env: { ...process.env, PYTHONOPTIMIZE: "", PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK: "True" },
    });

    await pip("install", "paddleocr==3.7.0");
    if (installed.length === 1 && installed[0] === backend.package) {
        try {
            await verify();
            return;
        } catch {
            // A different CUDA build can have the same package name and version.
        }
    }
    if (installed.length) {
        await pip("uninstall", "-y", ...installed);
    }
    const index = backend.index
        ? ["--index-url", `https://www.paddlepaddle.org.cn/packages/stable/${backend.index}/`] : [];
    await pip("install", ...index, `${backend.package}==3.3.1`);
    await verify();
}

module.exports = { cpu, detectOcrBackend, installOcrBackend };
