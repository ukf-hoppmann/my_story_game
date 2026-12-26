"""Root rules 2 and 4: an operation never creates another operation.

Forbidden inside an operation class: creating an operation in the constructor, in
``apply`` or a helper method; naming one as a default value; calling a function
or helper class that creates one. ``build_...`` functions outside of operations
may create operations. Values and ``NullDiagnosticsLog()`` are no operations.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

from tests.helpers.operations import application_tree, location, operations
from tests.helpers.source_tree import Definition, SourceTree

_RULE = "rules 2 and 4 (operations are wired, not created)"


def construction_violations(tree: SourceTree) -> list[str]:
    wanted = {operation.qualified for operation in operations(tree)}
    creators = _creators(tree, wanted)
    found: list[str] = []
    for operation in operations(tree):
        for target in sorted(_created(tree, operation, wanted | creators)):
            found.append(
                f"{location(operation)}: {_RULE}: it creates or defaults to '{target.rsplit('.', 1)[-1]}'. "
                "Take it as a constructor argument and wire it in a build_... function or the composition root."
            )
    return found


def _creators(tree: SourceTree, wanted: set[str]) -> set[str]:
    """Functions, helper classes, and module values that create an operation, directly or not."""
    creators: set[str] = set()
    while True:
        more = {
            definition.qualified
            for definition in tree.definitions.values()
            if definition.qualified not in wanted | creators
            and any(_called(tree, definition, wanted | creators))
        }
        if not more:
            return creators
        creators |= more


def _called(tree: SourceTree, definition: Definition, targets: set[str]) -> Iterator[str]:
    """The targets a definition calls, also through ``Target.factory()``."""
    for node in ast.walk(definition.node):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        while True:
            target = tree.resolve(definition.module, function)
            if target is not None:
                if target.qualified in targets and target.qualified != definition.qualified:
                    yield target.qualified
                break
            if not isinstance(function, ast.Attribute):
                break
            function = function.value


def _created(tree: SourceTree, operation: Definition, targets: set[str]) -> set[str]:
    found = set(_called(tree, operation, targets))
    for node in ast.walk(operation.node):
        defaults: list[ast.expr | None] = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = [*node.args.defaults, *node.args.kw_defaults]
        elif isinstance(node, ast.ClassDef):
            defaults = [
                statement.value
                for statement in node.body
                if isinstance(statement, (ast.Assign, ast.AnnAssign))
            ]
        elif isinstance(node, ast.BoolOp):
            # ``collaborator or Default`` is a default value as well.
            defaults = list(node.values)
        for default in defaults:
            if default is None:
                continue
            for name in ast.walk(default):
                if isinstance(name, (ast.Name, ast.Attribute)):
                    target = tree.resolve(operation.module, name)
                    if target is not None and target.qualified in targets:
                        found.add(target.qualified)
    return found - {operation.qualified}


def test_no_operation_creates_another() -> None:
    violations = construction_violations(application_tree())

    assert violations == [], "\n" + "\n".join(violations)


_OTHER = """
class Other:
    def apply(self, request: OtherRequest) -> None: ...

class Value: ...

def build_other():
    return Other()

def indirect():
    return build_other()

SHARED = Other()
"""


def _example(body: str, imports: str = "from .other import Other, Value, build_other, indirect, SHARED") -> list[str]:
    return construction_violations(
        SourceTree(
            {
                "story_game.application.other": _OTHER,
                "story_game.application.example": f"{imports}\n{body}",
            }
        )
    )


def _operation(lines: str) -> str:
    return f"class Do:\n{lines}\n    def apply(self, request: int) -> None: ...\n"


def test_accepts_injection_builders_and_values() -> None:
    body = _operation(
        "    def __init__(self, other: Other, log=NullDiagnosticsLog()) -> None:\n"
        "        self._other = other\n"
        "        self._value = Value()"
    ) + "def build_do():\n    return Do(Other())\n"

    assert _example(body) == []


def test_reports_every_way_of_creating_an_operation() -> None:
    broken = (
        "    def __init__(self):\n        self._other = Other()",
        "    def __init__(self, other=None):\n        self._other = other or Other()",
        "    def __init__(self, other=None):\n        self._other = other or Other",
        "    def __init__(self, other=Other()):\n        self._other = other",
        "    def __init__(self, *, factory=Other):\n        self._other = factory()",
        "    def __init__(self, other=SHARED):\n        self._other = other",
        "    def __init__(self):\n        self._other = build_other()",
        "    def __init__(self):\n        self._other = indirect()",
        "    def _helper(self):\n        return Other.create()",
        "    def _helper(self):\n        return Other().apply(None)",
    )
    for lines in broken:
        violations = _example(_operation(lines))

        assert len(violations) == 1, lines
        assert "application/example.py: class Do: rules 2 and 4" in violations[0]


def test_follows_import_aliases_and_modules() -> None:
    body = _operation("    def _helper(self):\n        return Renamed(), other.Other()")

    violations = _example(body, "from .other import Other as Renamed\nfrom story_game.application import other")

    assert len(violations) == 1
