"""Which classes of the application layer are operations.

An operation is a public class (no leading underscore) below ``application`` that
is not a ``Protocol`` and either has ``apply`` (its own or inherited), or has
behaviour (at least one method) and a request type named ``<ClassName>Request``.
The second half keeps an operation visible when its ``apply`` is missing or
renamed. So a private helper such as ``_Replacer`` is not an operation, and
neither are ports, values without methods, resolvers, validators, or policies
without ``apply``.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

from tests.helpers.source_tree import Definition, SourceTree, package_sources, source_path

APPLICATION = "story_game.application"
FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


def application_tree() -> SourceTree:
    return SourceTree(package_sources("story_game/application"))


def classes(tree: SourceTree) -> Iterator[Definition]:
    return (d for d in tree.definitions.values() if isinstance(d.node, ast.ClassDef))


def ancestry(tree: SourceTree, definition: Definition) -> Iterator[Definition]:
    """A class and its base classes found in the tree, the class first."""
    yield definition
    assert isinstance(definition.node, ast.ClassDef)
    for base in definition.node.bases:
        parent = tree.resolve(definition.module, _unsubscripted(base))
        if parent is not None and isinstance(parent.node, ast.ClassDef):
            yield from ancestry(tree, parent)


def methods(tree: SourceTree, definition: Definition) -> dict[str, tuple[str, FunctionNode]]:
    """Method name -> (defining module, node), inherited ones included."""
    found: dict[str, tuple[str, FunctionNode]] = {}
    for owner in ancestry(tree, definition):
        assert isinstance(owner.node, ast.ClassDef)
        for node in owner.node.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.setdefault(node.name, (owner.module, node))
    return found


def operations(tree: SourceTree) -> list[Definition]:
    """The operations of the tree, sorted by qualified name."""
    names = {definition.name for definition in classes(tree)}
    return sorted(
        (
            definition
            for definition in classes(tree)
            if not definition.name.startswith("_")
            and not _is_protocol(definition)
            and _executes(methods(tree, definition), definition.name, names)
        ),
        key=lambda definition: definition.qualified,
    )


def _executes(found: dict[str, tuple[str, FunctionNode]], name: str, names: set[str]) -> bool:
    return "apply" in found or (bool(found) and f"{name}Request" in names)


def request_annotation(tree: SourceTree, operation: Definition) -> tuple[str, ast.expr] | None:
    """(module, annotation) of the request parameter of ``apply``, if typed."""
    apply = methods(tree, operation).get("apply")
    if apply is None:
        return None
    module, node = apply
    parameters = [*node.args.posonlyargs, *node.args.args][1:]
    if not parameters or parameters[0].annotation is None:
        return None
    return module, unquoted(parameters[0].annotation)


def location(operation: Definition) -> str:
    return f"{source_path(operation.module)}: class {operation.name}"


def unquoted(expression: ast.expr) -> ast.expr:
    """A forward reference written as a string, parsed."""
    if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
        return ast.parse(expression.value, mode="eval").body
    return expression


def _unsubscripted(expression: ast.expr) -> ast.expr:
    return expression.value if isinstance(expression, ast.Subscript) else expression


def _is_protocol(definition: Definition) -> bool:
    assert isinstance(definition.node, ast.ClassDef)
    return any(
        ast.unparse(_unsubscripted(base)).rsplit(".", 1)[-1] == "Protocol"
        for base in definition.node.bases
    )
