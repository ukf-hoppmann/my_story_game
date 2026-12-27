"""Live-Aktualisierung der Log-Viewer-Seite: kein unnötiges Neuzeichnen, Lesepositionen bleiben."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path("tools/content_log_web.html")


def run_js(start_marker: str, end_marker: str, setup: str, check: str) -> object:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node nicht verfügbar")
    html = HTML.read_text(encoding="utf-8")
    start = html.index(start_marker)
    source = html[start:html.index(end_marker, start)]
    out = subprocess.run([node, "-e", f"{setup}\n{source}\n{check}"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_live_update_redraws_only_changed_data() -> None:
    setup = """
let turns, dropped, calls, groups, notes, detail, detailTurn = null, tab = "turns", grid;
let version = 1, renders = 0;
const api = async () => ({ version, groups: [], files: {} });
const $ = () => ({ value: "", checked: false });
const textSel = {}, dropQuery = () => "";
const renderAll = () => { renders++; };
"""
    check = """
(async () => {
  const seen = [];
  await load(); seen.push(renders);       // erster Aufbau
  await load(true); seen.push(renders);   // live, unverändert
  version = 2;
  await load(true); seen.push(renders);   // live, geändert
  await load(); seen.push(renders);       // Bedienung zeichnet immer
  console.log(JSON.stringify(seen));
})();
"""
    assert run_js("async function load(", "\nfunction dropQuery", setup, check) == [1, 1, 2, 3]


def test_redraw_keeps_the_scroll_position_of_the_same_text() -> None:
    setup = """
let elements = [{ dataset: { keep: "a" }, scrollTop: 120 }, { dataset: { keep: "b" }, scrollTop: 40 }];
const document = { querySelectorAll: () => elements };
"""
    check = """
keepScroll(() => {
  elements = [{ dataset: { keep: "a" }, scrollTop: 0 }, { dataset: { keep: "c" }, scrollTop: 0 }];
});
console.log(JSON.stringify(elements.map((e) => e.scrollTop)));
"""
    assert run_js("function keepScroll(", "\nfunction renderAll", setup, check) == [120, 0]
