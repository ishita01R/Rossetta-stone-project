"""Web API smoke tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    path = ROOT / "web" / "app.py"
    spec = importlib.util.spec_from_file_location("webapp", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["webapp"] = mod
    spec.loader.exec_module(mod)

    mod.app.config["TESTING"] = True
    with mod.app.test_client() as c:
        yield c


def test_convert_and_run_hello(client):
    src = (ROOT / "examples" / "hello.c").read_text(encoding="utf-8")
    res = client.post("/api/convert_and_run", json={"source": src})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "def main" in data["python"]
    assert data["stdout"].strip() == "7"
    assert data["exit_code"] == 0


def test_convert_and_run_empty_source(client):
    res = client.post("/api/convert_and_run", json={"source": "   "})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is False
    assert "enter" in data["error"].lower()
