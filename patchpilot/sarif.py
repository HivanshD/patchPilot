import json, os
from typing import List, Dict

def sarif_from_flake8(findings: List[Dict]) -> Dict:
    runs = [{
        "tool": {
            "driver": {"name": "flake8", "informationUri": "https://flake8.pycqa.org/"}
        },
        "results": []
    }]
    for f in findings:
        results = runs[0]["results"]
        results.append({
            "ruleId": f.get("code","F000"),
            "message": {"text": f.get("message","")},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.get("path","")},
                    "region": {"startLine": f.get("line",1), "startColumn": f.get("col",1)}
                }
            }]
        })
    return {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0", "runs": runs}

def save_sarif(obj: Dict, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
