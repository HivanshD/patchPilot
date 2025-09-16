from dataclasses import dataclass, field
from typing import List, Dict, Any
import yaml, os, json

DEFAULT_CONFIG = {
    "max_comments": 15,
    "enable_autofix": False,
    "cost_cap_usd": 0.05,
    "languages": {"python": True, "javascript": True},
    "style_paths": ["styles/guide-python.md", "styles/guide-js.md"],
    "risk": {"sensitive_paths": ["infra/", ".github/workflows/", "auth", "secrets", "payment"],
             "high_change_lines": 800},
}

@dataclass
class Config:
    max_comments: int = 15
    enable_autofix: bool = False
    cost_cap_usd: float = 0.05
    languages: Dict[str, bool] = field(default_factory=lambda: {"python": True, "javascript": True})
    style_paths: List[str] = field(default_factory=lambda: ["styles/guide-python.md", "styles/guide-js.md"])
    risk: Dict[str, Any] = field(default_factory=lambda: {"sensitive_paths": [], "high_change_lines": 800})

def load_config(path: str = ".patchpilot.yml") -> Config:
    cfg = DEFAULT_CONFIG.copy()
    if os.path.exists(path):
        with open(path, "r") as f:
            user = yaml.safe_load(f) or {}
        def deep_merge(a,b):
            for k,v in b.items():
                if isinstance(v, dict) and k in a:
                    deep_merge(a[k], v)
                else:
                    a[k] = v
            return a
        cfg = deep_merge(cfg, user)
    return Config(
        max_comments=cfg["max_comments"],
        enable_autofix=bool(cfg.get("enable_autofix", cfg.get("enable_autofix", False))),
        cost_cap_usd=float(cfg["cost_cap_usd"]),
        languages=cfg["languages"],
        style_paths=cfg["style_paths"],
        risk=cfg["risk"],
    )
