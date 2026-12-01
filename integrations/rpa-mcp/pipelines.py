"""Generate Robot suites and track reviewed repairs to recorded stages."""

from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4

from collection_store import WORKFLOW_ID
from replay_runtime import replay

ID = re.compile(r"[0-9a-f]{32}")
MARKER = "[RPA_STAGE] "
RECORDER = Path(__file__).with_name("gui_recorder-v7.py")


def _storage(root, bucket):
    parent = root / bucket
    if parent.resolve() != parent:
        raise ValueError(f"Invalid {bucket} directory.")
    return parent


def _identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Use an ID returned by an RPA tool.")
    return value


def _text(value, label, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f"{label} must be text of at most {limit} characters.")
    return value.strip()


def _load(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"{path.stem} was not found.")
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as file:
        tmp = Path(file.name)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def workflow_path(root, workflow):
    if not isinstance(workflow, str) or not WORKFLOW_ID.fullmatch(workflow):
        raise ValueError("Use a workflow ID returned by rpa_list_workflows.")
    path = root / workflow / f"{workflow}.py"
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f"Recording not found: {workflow}")
    return path


def pipeline_path(root, pipeline_id):
    return _storage(root, "pipelines") / _identifier(pipeline_id) / "pipeline.json"


def _safe_comment(text):
    return " ".join(text.splitlines()).replace("$", "").replace("%", "").replace("@", "")


def render_robot(stages):
    lines = [
        "*** Settings ***",
        "Library    Process",
        "",
        "*** Variables ***",
        "${RPA_PYTHON}    %{RPA_PYTHON=python3}",
        "${RPA_STAGE_RUNNER}    %{RPA_STAGE_RUNNER=${CURDIR}${/}pipelines.py}",
        "${START_STAGE}    %{RPA_START_STAGE=1}",
        "",
        "*** Test Cases ***",
        "Run RPA pipeline",
    ]
    for stage in stages:
        index = stage["number"]
        lines.extend([
            f"    # Stage {index:02d} [{stage['workflow']}] {_safe_comment(stage['name'])}",
            f"    # {_safe_comment(stage['comment'])}",
            f"    IF    int($START_STAGE) <= {index}",
            f"        Run recorded stage    {index}",
            "    END",
        ])
    lines.extend([
        "",
        "*** Keywords ***",
        "Run recorded stage",
        "    [Arguments]    ${number}",
        "    ${result}=    Run Process    ${RPA_PYTHON}    ${RPA_STAGE_RUNNER}",
        "    ...    --stage    ${CURDIR}${/}pipeline.json    ${number}    output_encoding=UTF-8",
        "    Log To Console    ${result.stdout}",
        "    Should Be Equal As Integers    ${result.rc}    0    RPA stage ${number} failed",
    ])
    return "\n".join(lines) + "\n"


def create_pipeline(root, name, stages, replaces=None, identifier=None):
    name = _text(name, "Pipeline name", 160)
    if not isinstance(stages, list) or not 1 <= len(stages) <= 30:
        raise ValueError("Provide one to thirty recorded stages in order.")
    normalized = []
    for number, stage in enumerate(stages, 1):
        if not isinstance(stage, dict) or set(stage) - {"name", "workflow", "comment", "number"}:
            raise ValueError("Each stage needs a name, workflow ID and comment.")
        normalized.append({
            "number": number,
            "workflow": workflow_path(root, stage.get("workflow")).stem,
            "name": _text(stage.get("name"), "Stage name", 160),
            "comment": _text(stage.get("comment"), "Stage comment", 500),
        })
    parent = _storage(root, "pipelines")
    parent.mkdir(exist_ok=True)
    identifier = identifier or uuid4().hex
    plan_path = parent / identifier / "pipeline.json"
    if plan_path.is_file():
        return _load(plan_path)
    plan = {"id": identifier, "name": name, "stages": normalized}
    if replaces:
        plan["replaces"] = replaces
    plan["robot_path"] = (Path("pipelines") / identifier / "workflow.robot").as_posix()
    with TemporaryDirectory(dir=parent) as tmp:
        bundle = Path(tmp) / identifier
        bundle.mkdir()
        _write_json(bundle / "pipeline.json", plan)
        (bundle / "workflow.robot").write_text(render_robot(normalized), encoding="utf-8")
        # A CLI user can run the exported Robot suite without the MCP server.
        for module in ("pipelines.py", "collection_store.py", "replay_runtime.py"):
            copyfile(Path(__file__).with_name(module), bundle / module)
        try:
            bundle.rename(parent / identifier)
        except OSError:
            if plan_path.is_file():
                return _load(plan_path)
            raise
    return plan


def _handover_summary(handover):
    if not isinstance(handover, dict):
        return {}
    summary = {key: handover[key] for key in (
        "schema", "reason", "region_name", "bbox", "norm_bbox",
        "min_confidence", "confidence", "attempts", "retries", "masked", "expected_var",
    ) if key in handover}
    target = handover.get("target")
    if isinstance(target, dict):
        summary["target"] = {key: target[key] for key in ("host", "port", "resolution") if key in target}
    return summary


def _failure_reason(code):
    if code == 3:
        return "OCR checkpoint failed"
    if code == 124:
        return "Replay timed out"
    if code == 2:
        return "Replay arguments were rejected"
    return "Replay runtime failed"


def save_failure(root, result, pipeline=None, stage=None):
    identifier = uuid4().hex
    data = {
        "id": identifier,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "workflow": result["workflow"],
        "exit_code": result["exit_code"],
        "reason": _failure_reason(result["exit_code"]),
        "pipeline_id": pipeline["id"] if pipeline else None,
        "stage_number": stage["number"] if stage else None,
        "stage_name": stage["name"] if stage else None,
        "stage_comment": stage["comment"] if stage else None,
        "handover": _handover_summary(result.get("handover")),
    }
    _write_json(_storage(root, "rpa-failures") / f"{identifier}.json", data)
    return data



def save_run(root, title, result, stages=None, *, actor=None):
    identifier = uuid4().hex
    if stages is None:
        stages = [{"name": title, "number": 1, "workflow": result["workflow"]}]
        executed = {1: result}
    else:
        executed = {stage["stage_number"]: stage for stage in result["stages"]}
    def display_status(record):
        if record.get("status") == "human_control":
            return "human_control"
        return "failed" if record["exit_code"] else record.get("status") or "passed"

    rows = []
    for stage in stages:
        stage_result = executed.get(stage["number"])
        code = stage_result["exit_code"] if stage_result else None
        rows.append({"number": stage["number"], "name": stage["name"], "workflow": stage["workflow"],
                     "exit_code": code,
                     "status": "skipped" if code is None else display_status(stage_result)})
    run = {
        "id": identifier, "timestamp": datetime.now(timezone.utc).isoformat(),
        "title": title, "status": display_status(result),
        "exit_code": result["exit_code"], "pipeline_id": result.get("pipeline_id"),
        "failure_id": (result.get("failure") or {}).get("id"), "stages": rows,
    }
    if actor is not None:
        run["actor"] = actor
    _write_json(_storage(root, "rpa-runs") / f"{identifier}.json", run)
    return run


def attach_run(root, title, result, stages=None, *, actor=None):
    try:
        result["run"] = save_run(root, title, result, stages, actor=actor)
    except (ValueError, OSError) as exc:
        result["history_error"] = str(exc)
    return result

def _stage_result(stage, result):
    return {"stage_number": stage["number"], "name": stage["name"], "workflow": stage["workflow"],
            "exit_code": result["exit_code"], "status": result.get("status"), "handover": _handover_summary(result.get("handover"))}


def run_stage(plan_path, number):
    plan_path = plan_path.resolve()
    plan = _load(plan_path)
    root = plan_path.parents[2]
    if not 1 <= number <= len(plan["stages"]):
        raise ValueError("Unknown Robot stage number.")
    stage = plan["stages"][number - 1]
    recorder = Path(os.environ.get("RPA_RECORDER_FILE", str(RECORDER))).resolve()
    try:
        result = replay(recorder, workflow_path(root, stage["workflow"]), {})
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        result = {"exit_code": 1}
    summary = _stage_result(stage, result)
    print(MARKER + json.dumps(summary, ensure_ascii=True), flush=True)
    return 0 if not result["exit_code"] else 1


def run_pipeline(root, pipeline_id, start_stage=1, *, check_inputs=None, runtime_values=None, actor=None):
    path = pipeline_path(root, pipeline_id)
    plan = _load(path)
    if type(start_stage) is not int or not 1 <= start_stage <= len(plan["stages"]):
        raise ValueError("start_stage must be a valid stage number.")
    if check_inputs is not None:
        paths = [workflow_path(root, stage["workflow"]) for stage in plan["stages"][start_stage - 1:]]
        missing = {item["variable"]: item for item in check_inputs(paths)}
        if missing:
            return {"pipeline": pipeline_id, "missing_inputs": list(missing.values())}
    if importlib.util.find_spec("robot") is None:
        raise ValueError("Robot Framework is missing. Run Install Required Python Packages or install robotframework.")
    suite = path.with_name("workflow.robot")
    if suite.resolve() != suite or not suite.is_file():
        raise ValueError("Robot suite not found.")
    env = dict(os.environ, RPA_PYTHON=sys.executable, RPA_START_STAGE=str(start_stage),
               RPA_STAGE_RUNNER=str(Path(__file__).resolve()), RPA_RECORDER_FILE=str(RECORDER.resolve()),
               PYTHONIOENCODING="utf-8")
    if runtime_values:
        env["RPA_REPLAY_VARS_JSON"] = json.dumps(runtime_values)
    from human_control import workspace, epoch, HumanControl, EXIT, result as takeover_result
    if workspace():
        try:
            env["RPA_PIPELINE_CONTROL_EPOCH"] = epoch(workspace())
        except HumanControl:
            return {"pipeline_id": pipeline_id, "exit_code": EXIT, **takeover_result()}
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "robot", "--output", "NONE", "--log", "NONE", "--report", "NONE", str(suite)],
        cwd=suite.parent, capture_output=True, encoding="utf-8", errors="replace", env=env,
        stdin=subprocess.DEVNULL,
    )
    results = []
    decoder = json.JSONDecoder()
    for line in completed.stdout.splitlines():
        _, marker, payload = line.partition(MARKER)
        if marker:
            # Robot may print the test name on the line of the first console log.
            result, _ = decoder.raw_decode(payload)
            if result["stage_number"] != start_stage + len(results):
                raise RuntimeError("Unexpected stage order in Robot output.")
            results.append(result)
    response = {"pipeline_id": pipeline_id, "exit_code": completed.returncode,
                "start_stage": start_stage, "stages": results}
    failed = next((item for item in results if item["exit_code"]), None)
    if failed and failed.get("status") == "human_control":
        from human_control import result as takeover_result
        response.update(takeover_result(), exit_code=failed["exit_code"])
    elif failed:
        stage = plan["stages"][failed["stage_number"] - 1]
        try:
            response["failure"] = save_failure(root, failed, plan, stage)
        except (ValueError, OSError) as exc:
            response["failure_error"] = str(exc)
        response["exit_code"] = failed["exit_code"]
    elif completed.returncode or len(results) != len(plan["stages"]) - start_stage + 1:
        response["exit_code"] = completed.returncode or 1
        response["error"] = "Robot Framework stopped without a stage result."
        if not runtime_values:
            response["details"] = (completed.stderr or completed.stdout)[-2000:]
    return attach_run(root, plan["name"], response, plan["stages"], actor=actor)


def repair_workflow(root, args):
    action = args.get("action")
    if action == "apply":
        if args.get("confirmed") is not True:
            raise ValueError("Get the user's approval for this repair first.")
        proposal = _load(_storage(root, "rpa-repairs") / f"{_identifier(args.get('repair_id'))}.json")
        failure = _load(_storage(root, "rpa-failures") / f"{proposal['failure_id']}.json")
        replacement = workflow_path(root, proposal["replacement_workflow"]).stem
        if failure["pipeline_id"]:
            original = _load(pipeline_path(root, failure["pipeline_id"]))
            stages = original["stages"]
            stages[failure["stage_number"] - 1] = {
                **stages[failure["stage_number"] - 1], "workflow": replacement,
            }
            name = f"{original['name'][:140]} (repaired)"
        else:
            name = "Repaired recording"
            stages = [{"name": "Repaired stage", "workflow": replacement, "comment": proposal["reason"][:500]}]
        plan = create_pipeline(root, name, stages, failure["pipeline_id"], identifier=proposal["repair_id"])
        return {"pipeline": plan, "replacement_workflow": replacement, "original_workflow": failure["workflow"]}
    failure = _load(_storage(root, "rpa-failures") / f"{_identifier(args.get('failure_id'))}.json")
    if action == "review":
        return {"failure": failure, "questions": [
            "What should have happened at this stage?",
            "What is visible on the target now, and did the failed step already change anything?",
            "Which action or OCR checkpoint should the replacement stage use?",
        ]}
    if action == "propose":
        replacement = workflow_path(root, args.get("replacement_workflow")).stem
        if replacement == failure["workflow"]:
            raise ValueError("Choose a newly recorded replacement workflow.")
        identifier = uuid4().hex
        proposal = {"repair_id": identifier, "failure_id": failure["id"],
                    "replacement_workflow": replacement, "original_workflow": failure["workflow"],
                    "reason": _text(args.get("reason"), "Repair reason", 500)}
        _write_json(_storage(root, "rpa-repairs") / f"{identifier}.json", proposal)
        return {"proposal": proposal, "approval_required": True, "stage_number": failure["stage_number"]}
    raise ValueError("Choose review, propose, or apply.")


def browse(root, kind):
    if kind == "pipelines":
        return [{"id": x["id"], "label": x["name"], "detail": x["id"], "path": str(path.with_name("workflow.robot"))}
                for path in sorted(_storage(root, "pipelines").glob("*/pipeline.json"))
                if path.resolve() == path and (x := _load(path))]
    if kind == "failures":
        return [{**x, "label": x.get("stage_name") or x["workflow"],
                 "detail": f"{x['timestamp']} · exit {x['exit_code']}", "path": str(path)}
                for path in sorted(_storage(root, "rpa-failures").glob("*.json"),
                                   key=lambda file: file.stat().st_mtime, reverse=True)
                if path.resolve() == path and (x := _load(path))]
    if kind == "runs":
        return [{**x, "path": str(path)}
                for path in sorted(_storage(root, "rpa-runs").glob("*.json"),
                                   key=lambda file: file.stat().st_mtime, reverse=True)[:20]
                if path.resolve() == path and (x := _load(path))]
    raise ValueError("Unknown AI Agent view.")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "--stage":
            sys.exit(run_stage(Path(sys.argv[2]), int(sys.argv[3])))
        if len(sys.argv) == 4 and sys.argv[1] == "--browse":
            print(json.dumps(browse(Path(sys.argv[2]).resolve(), sys.argv[3]), ensure_ascii=True))
        else:
            raise ValueError("Use --stage <pipeline.json> <number> or --browse <recordings directory> <kind>.")
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
