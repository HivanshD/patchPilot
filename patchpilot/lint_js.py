import subprocess, shlex, json, os, re
from typing import List, Dict

def run_eslint(targets: List[str]) -> Dict:
    # Try eslint with builtin recommended config if no config in repo
    cmd = f"npx eslint -f json {' '.join(shlex.quote(t) for t in targets)} || true"
    out = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.STDOUT)
    try:
        data = json.loads(out)
    except Exception:
        data = []
    findings = []
    for file in data:
        for msg in file.get('messages', []):
            findings.append({
                "path": file.get('filePath', ''),
                "line": msg.get('line', 1),
                "col": msg.get('column', 1),
                "rule": msg.get('ruleId', 'eslint'),
                "message": msg.get('message', 'lint issue')
            })
    return {"raw": out, "findings": findings}

def eslint_sarif_path():
    return "patchpilot/out/eslint.sarif.json"

def run_eslint_sarif(targets: List[str]) -> str:
    path = eslint_sarif_path()
    cmd = f"npx eslint -f sarif -o {shlex.quote(path)} {' '.join(shlex.quote(t) for t in targets)} || true"
    subprocess.call(cmd, shell=True)
    return path
