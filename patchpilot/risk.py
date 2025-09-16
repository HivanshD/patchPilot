from typing import List, Dict

def score_risk(files: List[Dict], sensitive_paths: List[str], high_change_lines: int = 800) -> str:
    lines = sum((f.get("additions",0)+f.get("deletions",0)) for f in files)
    sens = any(any(f.get("filename","").startswith(sp) or sp in f.get("filename","") for sp in sensitive_paths) for f in files)
    if lines > high_change_lines or sens:
        return "high"
    if lines > high_change_lines * 0.4:
        return "med"
    return "low"
