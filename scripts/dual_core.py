#!/usr/bin/env python3
"""Muse + Codex dual-core orchestrator helper.

Deterministic parts only: health check, complexity routing, test detection,
test running, and a guarded Codex invocation with classified retries.
Never prints secret values. Never uses --dangerously-bypass-* flags.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

CODEX_BIN = shutil.which("codex") or "/opt/hatch-image/bin/codex"

HIGH_RISK_WORDS = ["auth", "payment", "billing", "migration", "schema", "concurrency",
                   "security", "crypto", "delete", "production", "deploy",
                   "支付", "鉴权", "认证", "迁移", "并发", "安全", "删除", "生产", "部署", "数据库"]
COMPLEX_WORDS = ["refactor", "architecture", "redesign", "rewrite", "multi-file",
                 "重构", "架构", "重写", "跨模块", "全栈"]

def health():
    result = {"codex_binary": None, "version": None, "config_exists": False,
              "provider": None, "model": None, "auth_env": None,
              "auth_ready": False, "blockers": []}
    if not Path(CODEX_BIN).exists():
        result["blockers"].append("codex_binary_missing")
        return result
    result["codex_binary"] = CODEX_BIN
    try:
        v = subprocess.run([CODEX_BIN, "--version"], capture_output=True, text=True, timeout=15)
        result["version"] = (v.stdout or v.stderr).strip().splitlines()[0] if (v.stdout or v.stderr).strip() else None
    except Exception as e:
        result["blockers"].append(f"codex_version_failed:{type(e).__name__}")
    cfg = Path.home() / ".codex" / "config.toml"
    result["config_exists"] = cfg.exists()
    env_key = None
    if cfg.exists():
        text = cfg.read_text(errors="ignore")
        m = re.search(r'env_key\s*=\s*"([^"]+)"', text)
        if m: env_key = m.group(1)
        pm = re.search(r'model_provider\s*=\s*"([^"]+)"', text)
        if pm: result["provider"] = pm.group(1)
        mm = re.search(r'(?m)^model\s*=\s*"([^"]+)"', text)
        if mm: result["model"] = mm.group(1)
    result["auth_env"] = env_key
    if env_key:
        result["auth_ready"] = bool(os.environ.get(env_key))
        if not result["auth_ready"]:
            result["blockers"].append(f"auth_env_missing:{env_key}")
    else:
        # No env_key in config: rely on codex login state, treat as unknown.
        result["blockers"].append("auth_env_not_in_config:run_codex_doctor")
    return result

def classify_task(description, files, independent_tasks, risk):
    desc = (description or "").lower()
    score = 0
    reasons = []
    if files <= 2:
        score += 1; reasons.append("files<=2:+1")
    elif files <= 5:
        score += 3; reasons.append("files 3-5:+3")
    else:
        score += 5; reasons.append("files>5:+5")
    hits = [w for w in COMPLEX_WORDS if w.lower() in desc]
    if hits:
        add = min(3, len(hits)); score += add; reasons.append(f"complex_keywords{hits}:+{add}")
    risk_hits = [w for w in HIGH_RISK_WORDS if w.lower() in desc]
    effective_risk = risk
    if risk_hits and effective_risk == "low":
        effective_risk = "medium"; reasons.append(f"risk_keywords{risk_hits}:risk->medium")
    if effective_risk == "medium": score += 2; reasons.append("risk=medium:+2")
    if effective_risk == "high": score += 4; reasons.append("risk=high:+4")
    if independent_tasks >= 3:
        score += 3; reasons.append("independent_tasks>=3:+3")
    if score <= 3:
        route = "direct"
    elif independent_tasks >= 3 and files > 3:
        route = "parallel"
    elif score >= 9:
        route = "parallel" if independent_tasks >= 2 else "codex"
    else:
        route = "codex"
    return {"route": route, "score": score, "risk": effective_risk,
            "files": files, "independent_tasks": independent_tasks, "reasons": reasons,
            "codex_required": route in ("codex", "parallel"),
            "user_confirmation_required": effective_risk == "high"}

def detect_tests(cwd):
    cwd = Path(cwd); cmds = []
    if (cwd / "package.json").exists():
        try:
            pkg = json.loads((cwd / "package.json").read_text(errors="ignore"))
            if "test" in (pkg.get("scripts") or {}): cmds.append(["npm", "test", "--silent"])
        except Exception: pass
    if any((cwd / f).exists() for f in ("pytest.ini", "pyproject.toml", "setup.cfg")) and list(cwd.rglob("test_*.py"))[:1]:
        cmds.append([sys.executable, "-m", "pytest", "-q"])
    if (cwd / "Cargo.toml").exists(): cmds.append(["cargo", "test"])
    if (cwd / "go.mod").exists(): cmds.append(["go", "test", "./..."])
    if (cwd / "Makefile").exists():
        t = (cwd / "Makefile").read_text(errors="ignore")
        if re.search(r"(?m)^test\s*:", t): cmds.append(["make", "test"])
    return cmds

def classify_error(text):
    t = (text or "").lower()
    if any(k in t for k in ("invalid_api_key", "401", "unauthorized", "auth_env_missing", "api key")):
        return "auth_no_retry"
    if any(k in t for k in ("429", "rate limit", "timeout", "timed out", "502", "503", "connection reset", "temporarily")):
        return "transient_retry"
    return "other_no_retry"

def run_codex(prompt_file, cwd, out_file, max_retries=2, timeout=900):
    h = health()
    if not h["auth_ready"]:
        return {"status": "blocked", "reason": "codex_auth_not_ready", "health": h, "attempts": 0}
    prompt = Path(prompt_file).read_text(errors="ignore")
    attempts = 0; last = ""
    while attempts <= max_retries:
        attempts += 1
        try:
            p = subprocess.run([CODEX_BIN, "exec", "--sandbox", "workspace-write",
                                "--skip-git-repo-check", "-C", str(cwd),
                                "-o", str(out_file), prompt],
                               capture_output=True, text=True, timeout=timeout)
            last = (p.stdout + "\n" + p.stderr)[-4000:]
            if p.returncode == 0:
                return {"status": "done", "attempts": attempts, "output_file": str(out_file), "tail": last[-1000:]}
        except subprocess.TimeoutExpired:
            last = "timeout"; 
        kind = classify_error(last)
        if kind != "transient_retry" or attempts > max_retries:
            return {"status": "failed", "attempts": attempts, "error_kind": kind, "tail": last[-1000:]}
        time.sleep(min(30, 5 * (2 ** (attempts - 1))))
    return {"status": "failed", "attempts": attempts, "error_kind": classify_error(last), "tail": last[-1000:]}

def run_tests(cwd, timeout=600):
    cmds = detect_tests(cwd); results = []
    for c in cmds:
        try:
            p = subprocess.run(c, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
            results.append({"cmd": c, "returncode": p.returncode,
                            "tail": (p.stdout + p.stderr)[-2000:]})
        except subprocess.TimeoutExpired:
            results.append({"cmd": c, "returncode": None, "tail": "timeout"})
    return {"commands": cmds, "results": results,
            "passed": bool(cmds) and all(r["returncode"] == 0 for r in results),
            "no_tests_found": not cmds}

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    c = sub.add_parser("classify"); c.add_argument("--description", default=""); c.add_argument("--files", type=int, default=1); c.add_argument("--independent-tasks", type=int, default=1); c.add_argument("--risk", choices=["low","medium","high"], default="low")
    t = sub.add_parser("test-detect"); t.add_argument("--cwd", default=".")
    rt = sub.add_parser("run-tests"); rt.add_argument("--cwd", default="."); rt.add_argument("--timeout", type=int, default=600)
    r = sub.add_parser("codex-run"); r.add_argument("--prompt-file", required=True); r.add_argument("--cwd", default="."); r.add_argument("--out-file", required=True); r.add_argument("--max-retries", type=int, default=2)
    a = ap.parse_args()
    if a.cmd == "health": out = health()
    elif a.cmd == "classify": out = classify_task(a.description, a.files, a.independent_tasks, a.risk)
    elif a.cmd == "test-detect": out = {"cwd": str(Path(a.cwd).resolve()), "commands": detect_tests(a.cwd)}
    elif a.cmd == "run-tests": out = run_tests(a.cwd, a.timeout)
    elif a.cmd == "codex-run": out = run_codex(a.prompt_file, a.cwd, a.out_file, a.max_retries)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if a.cmd == "codex-run" and out.get("status") == "blocked": sys.exit(3)
    if a.cmd == "run-tests" and not out.get("passed"): sys.exit(1)

if __name__ == "__main__":
    main()
