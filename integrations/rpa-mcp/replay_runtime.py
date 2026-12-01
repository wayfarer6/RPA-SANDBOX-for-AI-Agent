"""Run a recorded Python workflow and capture its replay result."""

import json
import math
import os
import subprocess
import sys


def replay(recorder, path, arguments, *, runtime_values=None):
    command = [
        sys.executable, "-B", str(recorder), "--exec-replay", str(path),
        "--host", os.environ.get("RPA_VNC_HOST", "127.0.0.1"),
        "--port", os.environ.get("RPA_VNC_PORT", "5900"),
    ]
    arguments = {"speed": 0.8, **arguments}
    for name in ("speed", "scale", "ocr_retries"):
        if name not in arguments:
            continue
        value = arguments[name]
        if name == "ocr_retries":
            if type(value) is not int or value < 0:
                raise ValueError("ocr_retries must be a nonnegative integer.")
        elif type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number.")
        command.extend(("--" + name.replace("_", "-"), str(value)))

    timeout = int(os.environ.get("RPA_REPLAY_TIMEOUT", "120"))
    if timeout <= 0:
        raise ValueError("RPA_REPLAY_TIMEOUT must be a positive number of seconds.")
    env = dict(os.environ, RPA_RECORDER_FILE=str(recorder), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    from human_control import HumanControl, epoch, result as takeover_result, workspace, EXIT
    root = workspace()
    if root:
        try:
            env.update(RPA_OPERATOR_WORKSPACE=root, RPA_OPERATOR_EPOCH=os.environ.get("RPA_PIPELINE_CONTROL_EPOCH") or epoch(root))
        except HumanControl:
            return {"workflow": path.stem, "exit_code": EXIT, **takeover_result()}
    if runtime_values:
        env["RPA_REPLAY_VARS_JSON"] = json.dumps(runtime_values)
    has_run_values = bool(env.get("RPA_REPLAY_VARS_JSON"))
    try:
        completed = subprocess.run(
            command, cwd=path.parent, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"workflow": path.stem, "exit_code": 124,
                "error": f"Replay exceeded {timeout} seconds and was stopped."}
    if completed.returncode == EXIT and root:
        return {"workflow": path.stem, "exit_code": EXIT, **takeover_result()}
    result = {
        "workflow": path.stem,
        "exit_code": completed.returncode,
        "stdout": "" if has_run_values else completed.stdout[-4000:],
        "stderr": "" if has_run_values else completed.stderr[-4000:],
    }
    if completed.returncode == 3:
        prefix = "[CUA_HANDOVER] "
        for line in completed.stderr.splitlines():
            if line.startswith(prefix):
                try:
                    handover = json.loads(line[len(prefix):])
                    if has_run_values:
                        handover = {key: handover[key] for key in (
                            "schema", "reason", "region_name", "bbox", "norm_bbox", "attempts",
                            "retries", "confidence", "min_confidence", "masked", "target",
                        ) if key in handover}
                    result["handover"] = handover
                except ValueError:
                    continue
                break
    return result
