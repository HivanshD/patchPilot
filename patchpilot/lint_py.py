import subprocess, shlex, os, tempfile, json, re, pathlib, sys
from typing import List, Dict
from .sarif import sarif_from_flake8

def run_flake8(paths: List[str]) -> Dict:
    cmd = f"flake8 {' '.join(shlex.quote(p) for p in paths)}"
    try:
        out = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True)
        output = out.strip()
    except subprocess.CalledProcessError as e:
        output = e.output.strip()
    # flake8 format: path:line:col: CODE message
    findings = []
    for line in output.splitlines():
        m = re.match(r"(.+?):(\d+):(\d+):\s*([A-Z]\d{3})\s*(.*)", line)
        if not m: 
            continue
        path, ln, col, code, msg = m.groups()
        findings.append({"path": path, "line": int(ln), "col": int(col), "code": code, "message": msg})
    return {"raw": output, "findings": findings}

def sarif_for_py(findings: List[Dict]) -> Dict:
    return sarif_from_flake8(findings)
