"""The emergency engine must work without Gemini/LLMs, RAG, OCR, disease
models, external APIs or internet access (GDM-E5)."""

import ast
import socket
import subprocess
import sys
from pathlib import Path

import pytest

import generaldoctor.safety as safety_pkg
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.models import EvaluationStatus as S
from generaldoctor.safety.gate import CaseSafetyContext, Checkpoint, SafetyGate

SAFETY_DIR = Path(safety_pkg.__file__).parent
SRC_DIR = SAFETY_DIR.parent.parent

# Standard-library modules that can reach the network or spawn processes.
FORBIDDEN_STDLIB = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "xmlrpc",
                    "subprocess", "asyncio", "webbrowser"}
POISONED_PACKAGES = ["google", "google.genai", "google.generativeai", "openai", "anthropic",
                     "langchain", "torch", "torchvision", "tensorflow", "sklearn",
                     "pytesseract", "easyocr", "requests", "httpx", "aiohttp", "fastapi"]


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module


SAFETY_FILES = sorted(SAFETY_DIR.rglob("*.py"))


@pytest.mark.parametrize("path", SAFETY_FILES, ids=lambda p: p.relative_to(SAFETY_DIR).as_posix())
def test_safety_code_imports_only_standard_library_without_network(path):
    for name in _imports(path):
        top = name.split(".")[0]
        assert top in sys.stdlib_module_names or top == "generaldoctor", \
            f"{path.name} imports non-stdlib module {name!r}"
        assert top not in FORBIDDEN_STDLIB, f"{path.name} imports network/process module {name!r}"
        if top == "generaldoctor":
            assert name.startswith("generaldoctor.safety"), f"{path.name} imports {name!r} outside safety"


def test_engine_works_with_networking_disabled(monkeypatch):
    def no_network(*args, **kwargs):
        raise OSError("network disabled for this test")

    monkeypatch.setattr(socket, "socket", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    engine = EmergencySafetyEngine()
    assert engine.evaluate("I have severe chest pain and difficulty breathing").status is S.MATCHED
    case = CaseSafetyContext("offline")
    case.add("I can't breathe", source=__import__(
        "generaldoctor.safety.emergency.models", fromlist=["InputSource"]).InputSource.USER_MESSAGE)
    assert SafetyGate(engine).check(case, Checkpoint.BEFORE_LLM).proceed is False


def test_engine_works_when_llm_rag_ocr_and_model_packages_cannot_be_imported():
    poison = "; ".join(f"sys.modules[{name!r}] = None" for name in POISONED_PACKAGES)
    code = (
        "import sys; " + poison + "; "
        "from generaldoctor.safety.emergency.engine import EmergencySafetyEngine; "
        "from generaldoctor.safety.gate import SafetyGate; "
        "r = EmergencySafetyEngine().evaluate('I am coughing blood'); "
        "print(r.status.value, r.message.message_id)"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=SRC_DIR, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.split() == ["matched", "MSG-URGENT-EMR-005"]
