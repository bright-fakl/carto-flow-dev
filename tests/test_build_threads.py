"""Tests for scripts/build_threads.py: status derivation, closed-ref flag, stale check."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_threads.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("build_threads", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


THREAD = """
title = "T"
components = ["voronoi", "nonsense"]
updated = 2026-12-01

[[items]]
pr = 1

[[pending]]
id = "q"
question = "Q?"
ref = "pr:1"
asked = 2026-12-01
"""


def build(mod, tmp_path, pr_state):
    (tmp_path / "threads" / "t").mkdir(parents=True)
    (tmp_path / "threads" / "t" / "thread.toml").write_text(THREAD, encoding="utf-8")
    gh = {mod.DEFAULT_REPO: {"items": {"1": pr_state}, "open_prs": []}}
    (tmp_path / "threads" / mod.CACHE_NAME).write_text(json.dumps(gh), encoding="utf-8")
    sys.argv = ["build_threads", "--root", str(tmp_path), "--offline"]
    mod.main()
    return (tmp_path / "threads" / "t" / "index.html").read_text(encoding="utf-8")


def test_open_pr_with_question_is_waiting_and_unknown_component_is_flagged(mod, tmp_path):
    page = build(mod, tmp_path, {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"})
    assert "Waiting for you" in page
    assert "unknown component" in page
    assert "Newer than this page" not in page


def test_merged_pr_flags_the_question_and_activity_after_update_is_stale(mod, tmp_path):
    page = build(
        mod,
        tmp_path,
        {
            "title": "x",
            "state": "MERGED",
            "merged": True,
            "createdAt": "2026-12-01T00:00:00Z",
            "mergedAt": "2026-12-05T12:00:00Z",
        },
    )
    assert "is merged: resolve this entry" in page
    assert "Newer than this page" in page
