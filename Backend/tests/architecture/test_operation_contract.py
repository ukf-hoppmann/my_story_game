"""Root rule 2: every operation has ``apply`` with one typed request and a closed result.

The result is ``Success[...]`` or ``Success[...] | Failure[...]``, also through an
alias such as ``OperationResult``. The name of the request parameter is free.
What counts as an operation is described in ``tests/helpers/operations.py``.
"""

from __future__ import annotations

import ast

from tests.helpers.operations import (
    application_tree,
    location,
    methods,
    operations,
    unquoted,
)
from tests.helpers.source_tree import Definition, SourceTree

_CONTRACTS = "story_game.application.contracts"
_UNTYPED = {"Any", "object"}
_RULE = "rule 2 (typed operation contract)"


def contract_violations(tree: SourceTree) -> list[str]:
    found: list[str] = []
    for operation in operations(tree):
        for problem in _problems(tree, operation):
            found.append(f"{location(operation)}: {_RULE}: {problem}")
    return found


def _problems(tree: SourceTree, operation: Definition) -> list[str]:
    apply = methods(tree, operation).get("apply")
    if apply is None:
        return ["there is no 'apply' method. Add apply(request: <Name>Request) -> OperationResult[...]."]
    module, node = apply
    problems: list[str] = []
    arguments = node.args
    positional = [*arguments.posonlyargs, *arguments.args][1:]
    count = len(positional) + len(arguments.kwonlyargs)
    if count != 1 or arguments.vararg or arguments.kwarg:
        problems.append("apply must take exactly one request and nothing else. Put all input into one request type.")
    for parameter in positional[:1]:
        if parameter.annotation is None or _is_untyped(unquoted(parameter.annotation)):
            problems.append(f"the request '{parameter.arg}' of apply has no precise type. Annotate it with the request type.")
    if node.returns is None:
        problems.append("apply has no return type. Annotate it with OperationResult[Data, Error] or Success[Data].")
    elif not _is_closed_result(tree, module, node.returns):
        problems.append(
            f"apply returns '{ast.unparse(node.returns)}'. Return Success[Data] or Success[Data] | Failure[Error] "
            "with precise types (no Any, no object)."
        )
    return problems


def _is_untyped(expression: ast.expr) -> bool:
    return ast.unparse(expression).rsplit(".", 1)[-1] in _UNTYPED


def _is_closed_result(tree: SourceTree, module: str, annotation: ast.expr) -> bool:
    variants = _variants(tree, module, annotation)
    return variants is not None and "Success" in variants


def _variants(
    tree: SourceTree, module: str, annotation: ast.expr, seen: frozenset[str] = frozenset()
) -> set[str] | None:
    """The result variants an annotation consists of, or ``None`` if it holds anything else."""
    annotation = unquoted(annotation)
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        left = _variants(tree, module, annotation.left, seen)
        right = _variants(tree, module, annotation.right, seen)
        return None if left is None or right is None else left | right
    base, arguments = annotation, []
    if isinstance(annotation, ast.Subscript):
        base = annotation.value
        inner = annotation.slice
        arguments = inner.elts if isinstance(inner, ast.Tuple) else [inner]
    if any(_is_untyped(argument) for argument in arguments):
        return None
    definition = tree.resolve(module, base)
    if definition is None or definition.qualified in seen:
        return None
    if definition.module == _CONTRACTS and definition.name in {"Success", "Failure"}:
        return {definition.name} if arguments else None
    value = getattr(definition.node, "value", None)
    if value is None:
        return None
    return _variants(tree, definition.module, value, seen | {definition.qualified})


def test_the_search_finds_the_operations() -> None:
    names = {operation.name for operation in operations(application_tree())}

    assert {"LoadGame", "PlayStoryTurn", "GenerateSceneImage", "SceneFactExpiryPolicy"} <= names
    assert "_Replacer" not in names
    assert "Operation" not in names


def test_every_operation_has_a_typed_apply() -> None:
    violations = contract_violations(application_tree())

    assert violations == [], "\n" + "\n".join(violations)


_EXAMPLE_CONTRACTS = """
from typing import Generic, TypeAlias
class Success(Generic[D]): ...
class Failure(Generic[E]): ...
OperationResult: TypeAlias = Success[D] | Failure[E]
"""


def _example(body: str) -> list[str]:
    source = (
        "from typing import Any\n"
        "from story_game.application.contracts import Failure, OperationResult, Success\n"
        "class DoRequest: ...\n" + body
    )
    return contract_violations(
        SourceTree({_CONTRACTS: _EXAMPLE_CONTRACTS, "story_game.application.example": source})
    )


def test_accepts_the_allowed_result_types() -> None:
    for returns in (
        "Success[int]",
        "Success[None]",
        "Success[int] | Failure[str]",
        "OperationResult[int, str]",
        "'OperationResult[int, str]'",
        "Outcome",
    ):
        body = (
            "Outcome = OperationResult[int, str]\n"
            f"class Do:\n    def apply(self, job: DoRequest) -> {returns}: ...\n"
        )
        assert _example(body) == [], returns


def test_reports_each_broken_contract() -> None:
    broken = {
        "def apply(self, request) -> Success[int]: ...": "no precise type",
        "def apply(self, request: Any) -> Success[int]: ...": "no precise type",
        "def apply(self, request: DoRequest, extra: int) -> Success[int]: ...": "exactly one request",
        "def apply(self, request: DoRequest, *, extra: int = 0) -> Success[int]: ...": "exactly one request",
        "def apply(self) -> Success[int]: ...": "exactly one request",
        "def apply(self, request: DoRequest): ...": "no return type",
        "def apply(self, request: DoRequest) -> int: ...": "apply returns",
        "def apply(self, request: DoRequest) -> Success: ...": "apply returns",
        "def apply(self, request: DoRequest) -> Success[Any]: ...": "apply returns",
        "def apply(self, request: DoRequest) -> Failure[str]: ...": "apply returns",
        "def apply(self, request: DoRequest) -> Success[int] | None: ...": "apply returns",
        "def run(self, request: DoRequest) -> Success[int]: ...": "no 'apply' method",
    }
    for method, message in broken.items():
        violations = _example(f"class Do:\n    {method}\n")

        assert len(violations) == 1, method
        assert message in violations[0], violations[0]
        assert "Backend/src/story_game/application/example.py: class Do: rule 2" in violations[0]


def test_private_helpers_protocols_and_values_are_not_operations() -> None:
    body = (
        "from typing import Protocol\n"
        "class _Helper:\n    def apply(self, text: str, found: list) -> str: ...\n"
        "class Port(Protocol):\n    def apply(self, request) -> None: ...\n"
        "class Do:\n    result: int\n"
    )

    assert _example(body) == []
