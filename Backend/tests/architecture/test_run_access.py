"""Root rule 12: an operation on a run takes the caller's identity and checks the membership.

A request "with a run" has a field ``run_id`` (or ``..._run_id``). It must also
hold ``initiator``, or ``issuer`` and ``subject``. The operation must use the
shared check of ``application/game_state/membership.py``: by calling it from
``apply`` (or a method ``apply`` calls), by calling a function that uses it, or
by calling ``apply`` of an injected operation that uses it.
"""

from __future__ import annotations

import ast

from tests.helpers.operations import (
    application_tree,
    ancestry,
    location,
    methods,
    operations,
    request_annotation,
    unquoted,
)
from tests.helpers.source_tree import Definition, SourceTree

_MEMBERSHIP = "story_game.application.game_state.membership"
_SHARED_CHECKS = {f"{_MEMBERSHIP}.check_run_membership", f"{_MEMBERSHIP}.load_member_run"}
_RULE = "rule 12 (access to a run)"

# Operations that run only inside an operation that checked the membership.
EXEMPT = {
    "story_game.application.game_state.commit_completed_turn.CommitCompletedTurn": (
        "Commits the finished turn; only PlayStoryTurn calls it, after LoadGame checked the caller."
    ),
}


def access_violations(tree: SourceTree, exempt: dict[str, str]) -> list[str]:
    checked = _checking(tree)
    failing: dict[str, list[str]] = {}
    for operation in operations(tree):
        fields = _run_request_fields(tree, operation)
        if fields is None:
            continue
        problems = []
        if "initiator" not in fields and not {"issuer", "subject"} <= fields:
            problems.append(
                "the request has a run_id but no caller. Add 'initiator', or 'issuer' and 'subject'."
            )
        if operation.qualified not in checked:
            problems.append(
                "it does not check the membership. Use load_member_run or check_run_membership "
                "from application/game_state/membership.py."
            )
        if problems:
            failing[operation.qualified] = [
                f"{location(operation)}: {_RULE}: {problem}" for problem in problems
            ]
    found = [line for name, lines in failing.items() if name not in exempt for line in lines]
    found += [
        f"EXEMPT in test_run_access.py: {_RULE}: the entry '{name}' is out of date "
        "(no such operation, no run_id, or it now passes). Remove it."
        for name in exempt
        if name not in failing
    ]
    return found


def _run_request_fields(tree: SourceTree, operation: Definition) -> set[str] | None:
    """The fields of the request, if it names a run."""
    annotation = request_annotation(tree, operation)
    if annotation is None:
        return None
    request = tree.resolve(*annotation)
    if request is None or not isinstance(request.node, ast.ClassDef):
        return None
    fields = {
        statement.target.id
        for owner in ancestry(tree, request)
        for statement in owner.node.body  # type: ignore[attr-defined]
        if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name)
    }
    named = any(field == "run_id" or field.endswith("_run_id") for field in fields)
    return fields if named else None


def _checking(tree: SourceTree) -> set[str]:
    """Functions and operations that use the shared check, directly or not."""
    checked = set(_SHARED_CHECKS)
    candidates = [
        definition
        for definition in tree.definitions.values()
        if isinstance(definition.node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ] + operations(tree)
    while True:
        more = {
            definition.qualified
            for definition in candidates
            if definition.qualified not in checked and _uses(tree, definition, checked)
        }
        if not more:
            return checked
        checked |= more


def _uses(tree: SourceTree, definition: Definition, checked: set[str]) -> bool:
    if isinstance(definition.node, ast.ClassDef):
        bodies = _reached_from_apply(tree, definition)
        collaborators = _collaborators(tree, definition)
    else:
        bodies = [(definition.module, definition.node)]
        collaborators = {}
    for module, body in bodies:
        for node in ast.walk(body):
            if not isinstance(node, ast.Call):
                continue
            target = tree.resolve(module, node.func)
            if target is not None and target.qualified in checked:
                return True
            function = node.func
            if isinstance(function, ast.Attribute) and function.attr == "apply":
                if collaborators.get(_self_attribute(function.value)) in checked:
                    return True
    return False


def _reached_from_apply(tree: SourceTree, operation: Definition) -> list[tuple[str, ast.AST]]:
    available = methods(tree, operation)
    pending, reached = ["apply"], {}
    while pending:
        name = pending.pop()
        if name in reached or name not in available:
            continue
        reached[name] = available[name]
        for node in ast.walk(available[name][1]):
            if isinstance(node, ast.Attribute):
                pending.append(_self_attribute(node) or "")
    return list(reached.values())


def _collaborators(tree: SourceTree, operation: Definition) -> dict[str, str]:
    """``self`` attribute -> the class its constructor argument or field is typed with."""
    found: dict[str, str] = {}
    for owner in ancestry(tree, operation):
        for statement in owner.node.body:  # type: ignore[attr-defined]
            if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                _remember(tree, found, statement.target.id, owner.module, statement.annotation)
    constructor = methods(tree, operation).get("__init__")
    if constructor is None:
        return found
    module, node = constructor
    annotations = {
        parameter.arg: parameter.annotation
        for parameter in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        if parameter.annotation is not None
    }
    for statement in ast.walk(node):
        if isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Name):
            for target in statement.targets:
                name = _self_attribute(target)
                if name and statement.value.id in annotations:
                    _remember(tree, found, name, module, annotations[statement.value.id])
    return found


def _remember(
    tree: SourceTree, found: dict[str, str], name: str, module: str, annotation: ast.expr
) -> None:
    target = tree.resolve(module, unquoted(annotation))
    if target is not None:
        found[name] = target.qualified


def _self_attribute(expression: ast.expr) -> str | None:
    if isinstance(expression, ast.Attribute) and isinstance(expression.value, ast.Name):
        if expression.value.id == "self":
            return expression.attr
    return None


def test_every_operation_on_a_run_checks_the_membership() -> None:
    violations = access_violations(application_tree(), EXEMPT)

    assert violations == [], "\n" + "\n".join(violations)


_EXAMPLE_MEMBERSHIP = """
def check_run_membership(run, issuer, subject): ...
def load_member_run(reader, run_id, issuer, subject): ...
"""
_EXAMPLE_HEAD = """
from story_game.application.game_state.membership import load_member_run

class Request:
    run_id: int
    initiator: str

class OpenRequest:
    run_id: int

class Load:
    def apply(self, request: Request) -> None:
        load_member_run(None, request.run_id, "i", "s")

def is_member(reader, run_id):
    return load_member_run(reader, run_id, "i", "s")
"""


def _example(body: str, exempt: dict[str, str] | None = None) -> list[str]:
    tree = SourceTree(
        {
            _MEMBERSHIP: _EXAMPLE_MEMBERSHIP,
            "story_game.application.example": _EXAMPLE_HEAD + body,
        }
    )
    return access_violations(tree, exempt or {})


def _operation(apply: str, request: str = "Request", more: str = "") -> str:
    return (
        f"class Do:\n{more}"
        f"    def apply(self, request: {request}) -> None:\n        {apply}\n"
    )


def test_accepts_the_check_directly_and_through_others() -> None:
    injected = "    def __init__(self, load: Load) -> None:\n        self._load = load\n"
    for body in (
        _operation("load_member_run(None, request.run_id, 'i', 's')"),
        _operation("is_member(None, request.run_id)"),
        _operation("self._load.apply(request)", more=injected),
        _operation("self._helper()", more="    def _helper(self):\n        is_member(None, 1)\n"),
    ):
        assert _example(body) == [], body


def test_reports_a_missing_check_and_a_missing_caller() -> None:
    unused = "    def __init__(self, load: Load) -> None:\n        self._load = load\n"
    for body in (
        _operation("pass", more=unused),
        _operation("pass", more="    def _other(self):\n        is_member(None, 1)\n"),
    ):
        violations = _example(body)

        assert len(violations) == 1, body
        assert "class Do: rule 12" in violations[0] and "membership" in violations[0]

    open_request = _example(_operation("is_member(None, 1)", request="OpenRequest"))

    assert len(open_request) == 1
    assert "no caller" in open_request[0]


def test_an_exempt_entry_is_accepted_and_an_out_of_date_one_fails() -> None:
    name = "story_game.application.example.Do"

    assert _example(_operation("pass", request="OpenRequest"), {name: "inside another"}) == []
    for stale in (_operation("is_member(None, 1)"), ""):
        violations = _example(stale, {name: "inside another"})

        assert len(violations) == 1
        assert "out of date" in violations[0]
