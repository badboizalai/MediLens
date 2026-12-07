"""SEC-AR-04 (code half): no module outside the AI Gateway can call an LLM.

The IAM half (Bedrock invoke denied to every non-gateway role) is in test_sec_in_waf_and_bedrock.py.
Scans shipped code and dependency manifests of every other app/package, Python and TypeScript.
"""

import ast
import json
import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[2]
GATEWAY = "apps/ai-gateway/"
LLM_MODULES = {
    "anthropic", "openai", "litellm", "langchain", "langchain_core", "langchain_openai",
    "langchain_anthropic", "llama_index", "cohere", "mistralai", "google.generativeai",
    "google.genai", "ollama", "vertexai", "groq", "together",
}  # fmt: skip
LLM_JS = re.compile(
    r"^(@anthropic-ai/|openai$|@google/generative-ai|@aws-sdk/client-bedrock|ai$|@ai-sdk/|langchain|cohere-ai$)"
)
BEDROCK_SERVICES = {"bedrock", "bedrock-runtime", "bedrock-agent", "bedrock-agent-runtime"}
# Offline eval harness: synthetic images only, key from env, never deployed (ml/eval/ocr_bakeoff).
OFFLINE_EVAL = ("ml/eval/ocr_bakeoff/",)


def _py_files():
    for p in sorted(ROOT.glob("**/*.py")):
        rel = p.relative_to(ROOT).as_posix()
        parts = rel.split("/")
        if rel.startswith((GATEWAY, *OFFLINE_EVAL)) or ".venv" in parts or "node_modules" in parts:
            continue
        if "tests" in parts or p.name.startswith("test_") or p.name == "conftest.py":
            continue
        if rel.split("/")[0] in {"apps", "packages", "ml", "tools", "data", "imaging", "tests"}:
            yield rel, p


def _llm_findings(tree: ast.AST) -> list[str]:
    found = []
    for n in ast.walk(tree):
        mods = []
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods = [n.module]
        found += [m for m in mods if any(m == x or m.startswith(x + ".") for x in LLM_MODULES)]
        if isinstance(n, ast.Constant) and n.value in BEDROCK_SERVICES:
            found.append(f"boto3 service {n.value!r}")  # boto3.client("bedrock-runtime")
    return found


def test_no_python_outside_the_gateway_imports_an_llm_client_or_bedrock():
    bad = {rel: f for rel, p in _py_files() if (f := _llm_findings(ast.parse(p.read_text())))}
    assert not bad, bad


def test_no_dependency_manifest_outside_the_gateway_declares_an_llm_sdk():
    bad = {}
    for p in sorted(ROOT.glob("**/pyproject.toml")):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith((GATEWAY, *OFFLINE_EVAL)) or ".venv" in rel or "node_modules" in rel:
            continue
        t = tomllib.loads(p.read_text())
        deps = list(t.get("project", {}).get("dependencies", []))
        for group in t.get("project", {}).get("optional-dependencies", {}).values():
            deps += group
        for group in t.get("dependency-groups", {}).values():
            deps += [d for d in group if isinstance(d, str)]
        hit = [
            d
            for d in deps
            if re.split(r"[<>=!~\[ ;]", d, maxsplit=1)[0].lower().replace("-", "_") in LLM_MODULES
        ]
        if hit:
            bad[rel] = hit
    for p in sorted(ROOT.glob("**/package.json")):
        rel = p.relative_to(ROOT).as_posix()
        if "node_modules" in rel:
            continue
        j = json.loads(p.read_text())
        names = [*j.get("dependencies", {}), *j.get("devDependencies", {})]
        if hit := [n for n in names if LLM_JS.match(n)]:
            bad[rel] = hit
    assert not bad, bad


def test_no_typescript_source_imports_an_llm_sdk():
    bad = []
    pat = re.compile(r"""(?:from|import|require\()\s*['"]([^'"]+)['"]""")
    for p in [*ROOT.glob("apps/web/src/**/*.ts*"), *ROOT.glob("packages/*/src/**/*.ts*")]:
        if "node_modules" in p.parts:
            continue
        bad += [
            (p.relative_to(ROOT).as_posix(), m)
            for m in pat.findall(p.read_text())
            if LLM_JS.match(m)
        ]
    assert not bad, bad


def test_scanner_flags_known_bad_patterns():
    """Self-check so the scan cannot go green by matching nothing."""
    src = "import anthropic\nfrom openai.types import X\nboto3.client('bedrock-runtime')\nimport boto3"
    assert len(_llm_findings(ast.parse(src))) == 3
    assert LLM_JS.match("@anthropic-ai/sdk") and not LLM_JS.match("react")
    assert any(rel.startswith("apps/api/") for rel, _ in _py_files())
