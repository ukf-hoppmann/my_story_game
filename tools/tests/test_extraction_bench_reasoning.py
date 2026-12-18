"""Denk-Einstellung des Vergleichs-Tools (``--reasoning``): Anfrage, Messschlüssel, V0-Basis."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from tools.extraction_bench.bench import done_keys, run_bench
from tools.extraction_bench.cli import content_path_for
from tools.extraction_bench.model import ModelRunner, ReasoningChoice, ReasoningClient, ResponseRecorder
from tools.extraction_bench.report import render
from tools.extraction_bench.variants import Services, variants_from
from tools.tests import extraction_bench_support as s


def test_reasoning_client_adds_reasoning_effort_only_when_set() -> None:
    bodies: list[dict[str, object]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={})

    client = ReasoningClient(transport=httpx.MockTransport(answer), base_url="http://lm/")
    client.post("chat/completions", json={"model": "m", "max_tokens": 10})
    client.effort = "none"
    client.post("chat/completions", json={"model": "m", "max_tokens": 10})

    assert "reasoning_effort" not in bodies[0]
    assert bodies[1] == {"model": "m", "max_tokens": 10, "reasoning_effort": "none"}


def test_choice_per_step_and_label() -> None:
    assert ReasoningChoice().label(two_step=True) is None
    only = ReasoningChoice("none")
    assert only.for_step("events") == only.for_step("extraction") == "none"
    assert only.label(two_step=False) == "none" and only.label(two_step=True) == "none"

    mixed = ReasoningChoice(events="none", extraction="low")
    assert mixed.label(two_step=True) == "none/low"
    assert mixed.label(two_step=False) == "low"  # ein Aufruf: nur die Zuordnung zählt
    assert ReasoningChoice(events="none").label(two_step=True) == "none/an"
    assert ReasoningChoice(events="none").label(two_step=False) is None


class EffortSpy:
    """Client-Doppel, das sich merkt, welche Denk-Einstellung beim Aufruf gesetzt war."""

    def __init__(self, inner: s.FakeClient, http: ReasoningClient) -> None:
        self._inner, self._http = inner, http
        self.efforts: list[str | None] = []
        self.requests = inner.requests

    def complete(self, request):  # type: ignore[no-untyped-def]
        self.efforts.append(self._http.effort)
        return self._inner.complete(request)


def reasoning_services(replies: list[object], choice: ReasoningChoice | None) -> tuple[Services, EffortSpy, ReasoningClient]:
    recorder = ResponseRecorder()
    http = ReasoningClient()
    spy = EffortSpy(s.FakeClient(recorder, replies), http)
    runner = ModelRunner({"lmstudio": spy}, recorder, reasoning=choice, http=http)  # type: ignore[dict-item]
    return Services(s.FilePromptPackageCatalog(s.PROMPTS), s.FixedResolver(8192), runner), spy, http


def run_with(tmp_path: Path, variants: str, choice: ReasoningChoice | None, replies: list[object]) -> tuple[Path, int, EffortSpy, ReasoningClient]:
    bench = tmp_path / "bench" / "bench.jsonl"
    services, spy, http = reasoning_services(replies, choice)
    with open(tmp_path / "out.txt", "a", encoding="utf-8") as out:
        written = run_bench(
            [s.stored_turn()], variants_from(variants), repeat=1, limit=None, reasoning=choice,
            world=s.FakeWorld(), services_for=lambda: services, generation_of=lambda: {},
            bench_path=bench, content_path=content_path_for(bench), summary_segments=2, out=out,
        )
    return bench, written, spy, http


def lines(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_effort_is_set_during_the_call_recorded_and_reset(tmp_path: Path) -> None:
    bench, _, spy, http = run_with(tmp_path, "V0", ReasoningChoice("none"), [s.brot_answer()])

    assert spy.efforts == ["none"] and http.effort is None
    (line,) = lines(bench)
    assert line["reasoning_override"] == "none"
    assert [call["reasoning_effort"] for call in line["calls"]] == ["none"]  # type: ignore[index]


def test_without_option_nothing_is_sent_and_the_line_says_so(tmp_path: Path) -> None:
    bench, _, spy, _ = run_with(tmp_path, "V0", None, [s.brot_answer()])

    assert spy.efforts == [None]
    assert lines(bench)[0]["reasoning_override"] is None


def test_a_reasoning_setting_is_its_own_measurement_compared_with_v0_at_full_thinking(tmp_path: Path) -> None:
    bench, first, _, _ = run_with(tmp_path, "V0", None, [s.brot_answer()])
    _, second, _, _ = run_with(tmp_path, "V0", ReasoningChoice("none"), [s.brot_answer()])

    assert first == second == 1  # nichts übersprungen
    assert {key[4] for key in done_keys(bench)} == {None, "none"}
    full, without = lines(bench)
    assert full["agreement"]["with_v0"] is None  # type: ignore[index]  # V0 selbst
    assert without["agreement"]["with_v0"]["same"] > 0  # type: ignore[index]  # gegen V0 mit Denken
    assert "V0 denken=none" in render(bench)


def test_v3_steps_get_their_own_setting(tmp_path: Path) -> None:
    events = json.dumps(
        {"events": [{"title": "Brot", "handles": [s.handle("Maren")], "new": True, "evidence": s.QUOTE}]}
    )
    choice = ReasoningChoice(events="none", extraction="low")

    bench, _, spy, _ = run_with(tmp_path, "V3", choice, [events, s.brot_answer()])

    assert spy.efforts == ["none", "low"]
    assert lines(bench)[0]["reasoning_override"] == "none/low"


def matrix_run(tmp_path: Path, variants: str, replies: list[object]) -> tuple[Path, int, EffortSpy]:
    bench = tmp_path / "bench" / "bench.jsonl"
    services, spy, _ = reasoning_services(replies, None)
    with open(tmp_path / "out.txt", "a", encoding="utf-8") as out:
        written = run_bench(
            [s.stored_turn()], variants_from(variants), repeat=1, limit=None, matrix=True,
            world=s.FakeWorld(), services_for=lambda: services, generation_of=lambda: {},
            bench_path=bench, content_path=content_path_for(bench), summary_segments=2, out=out,
        )
    return bench, written, spy


def events_answer() -> str:
    return json.dumps(
        {"events": [{"title": "Brot", "handles": [s.handle("Maren")], "new": True, "evidence": s.QUOTE}]}
    )


def test_matrix_measures_every_setting_with_v0_at_full_thinking_first(tmp_path: Path) -> None:
    replies: list[object] = [s.brot_answer()] * 3 + [events_answer(), s.brot_answer()] * 4

    bench, written, spy = matrix_run(tmp_path, "V0,V3", replies)

    assert written == 7
    assert [(line["variant"], line["reasoning_override"]) for line in lines(bench)] == [
        ("V0", None), ("V0", "none"), ("V0", "low"),
        ("V3", None), ("V3", "none"), ("V3", "none/low"), ("V3", "none/an"),
    ]
    assert spy.efforts == [None, "none", "low", None, None, "none", "none", "none", "low", "none", None]
    compared = [line for line in lines(bench) if line["agreement"]["with_v0"]]  # type: ignore[index]
    assert len(compared) == 6  # alle außer der Basis

    report = render(bench, "markdown")
    assert "## Denk-Matrix" in report
    assert "| V0 | an (Spiel) |" in report and "Basis" in report
    assert "| V3 | none/an |" in report


def test_matrix_skips_what_is_already_measured(tmp_path: Path) -> None:
    run_with(tmp_path, "V0", None, [s.brot_answer()])

    _, written, spy = matrix_run(tmp_path, "V0", [s.brot_answer()])

    assert written == 2 and spy.efforts == ["none", "low"]


def test_matrix_and_reasoning_options_do_not_mix(capsys) -> None:  # type: ignore[no-untyped-def]
    from tools.extraction_bench.cli import Dependencies, main

    never = Dependencies(
        world=lambda args: (_ for _ in ()).throw(AssertionError("keine DB")),
        services=lambda args, world: (_ for _ in ()).throw(AssertionError("kein Modell")),
        generation=lambda services: {},
        summary_segments=lambda args: 2,
    )
    assert main(["run", "--matrix", "--reasoning", "none"], dependencies=never) == 2
    assert "--matrix" in capsys.readouterr().err
