"""
Run individual steps of the Agent_ia pipeline with consistent JSON outputs.

Usage examples (Windows PowerShell in n8n Execute Command):

  # Collect step
  $env:MISTRAL_API_KEY="{{ $json.MISTRAL_API_KEY }}"; \
  & "{{ $json.PYTHON_EXE }}" "d:\\Stage\\Tootle\\Agent_ia\\run_step.py" collect \
    --run-id "{{ $json.RUN_ID }}" --project-root "d:\\Stage\\Tootle" --results-dir "Agent_ia\\results_md"

  # Analyze step
  & "{{ $json.PYTHON_EXE }}" "d:\\Stage\\Tootle\\Agent_ia\\run_step.py" analyze \
    --run-id "{{ $json.RUN_ID }}" --project-root "d:\\Stage\\Tootle" --results-dir "Agent_ia\\results_md"

  # Report step
  & "{{ $json.PYTHON_EXE }}" "d:\\Stage\\Tootle\\Agent_ia\\run_step.py" report \
    --run-id "{{ $json.RUN_ID }}" --project-root "d:\\Stage\\Tootle" --results-dir "Agent_ia\\results_md"

This script wraps existing repo scripts:
  - agent_langchain_togo.py (collect)
  - agent_analyse_exploratoire.py (analyze)
  - generate_reports.py (report)
  - agent_principal_integre.py (integrated)

It prints a small JSON status to stdout so n8n can chain nodes easily.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


def run_cmd(cmd: str, cwd: Path | None = None, env: dict | None = None) -> dict:
    start = time.time()
    proc = subprocess.run(
        cmd,
        shell=True,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        env=env,
    )
    duration = round(time.time() - start, 3)
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout[-5000:],  # cap to 5KB
        "stderr": proc.stderr[-5000:],
        "duration_s": duration,
        "cmd": cmd,
        "cwd": str(cwd) if cwd else None,
    }


def write_step_result(results_dir: Path, step: str, run_id: str, payload: dict) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    out = results_dir / f"step_{step}_{run_id}.json"
    with out.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a single Agent_ia step with JSON output")
    parser.add_argument("step", choices=["collect", "analyze", "report", "integrated"], help="Step to run")
    parser.add_argument("--run-id", required=True, help="Run identifier (e.g., ISO timestamp)")
    parser.add_argument("--project-root", default=str(Path(__file__).resolve().parents[1]), help="Project root directory")
    parser.add_argument("--results-dir", default="Agent_ia/results_md", help="Relative path to results directory from project root")
    parser.add_argument("--python-exe", default=sys.executable, help="Python executable to use for child scripts")
    parser.add_argument("--extra-args", default="", help="Extra args to pass to underlying script")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    results_dir = (project_root / args.results_dir).resolve()

    timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    step = args.step

    # Build command per step
    if step == "collect":
        target = project_root / "Agent_ia" / "agent_langchain_togo.py"
        base_cmd = f'"{args.python_exe}" "{target}"'
        # Allow passing mode if supported by the script; keep minimal by default
        cmd = f"{base_cmd} {args.extra_args}".strip()
    elif step == "analyze":
        target = project_root / "Agent_ia" / "agent_analyse_exploratoire.py"
        # Common flags seen in repo; safe if script ignores unknown
        base_cmd = f'"{args.python_exe}" "{target}" --auto --save'
        cmd = f"{base_cmd} {args.extra_args}".strip()
    elif step == "report":
        target = project_root / "Agent_ia" / "generate_reports.py"
        out_dir = results_dir
        base_cmd = f'"{args.python_exe}" "{target}" --format html,json --output "{out_dir}"'
        cmd = f"{base_cmd} {args.extra_args}".strip()
    else:  # integrated
        target = project_root / "Agent_ia" / "agent_principal_integre.py"
        base_cmd = f'"{args.python_exe}" "{target}" --run-complete'
        cmd = f"{base_cmd} {args.extra_args}".strip()

    # Inject RUN_ID to child via environment so underlying scripts can optionally read it
    env = os.environ.copy()
    env["RUN_ID"] = args.run_id

    result = run_cmd(cmd, cwd=project_root, env=env)

    status = "success" if result["returncode"] == 0 else "error"
    payload = {
        "timestamp": timestamp,
        "project_root": str(project_root),
        "results_dir": str(results_dir),
        "run_id": args.run_id,
        "step": step,
        "status": status,
        "duration_s": result["duration_s"],
        "cmd": result["cmd"],
    }
    # Include brief logs only on failure to keep output small
    if status == "error":
        payload["stderr_tail"] = result["stderr"]
        payload["stdout_tail"] = result["stdout"]

    out_file = write_step_result(results_dir, step, args.run_id, payload)

    # Print compact JSON for n8n
    print(json.dumps({
        "step": step,
        "status": status,
        "run_id": args.run_id,
        "results_file": str(out_file),
        "duration_s": result["duration_s"],
    }))

    return 0 if status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
