"""Read Python source as syntax trees, without importing it.

A tree is built from ``{module name: source}``, so a check can run on the real
package as well as on a few lines written next to its test.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

SOURCE_DIR = Path(__file__).parents[2] / "src"


def module_name(path: Path) -> str:
    """``story_game.a.b`` for a file below ``src``; a package is its ``__init__``."""
    parts = path.relative_to(SOURCE_DIR).with_suffix("").parts
    return ".".join(parts)


def source_path(module: str) -> str:
    """The file of a module as written in messages."""
    return f"Backend/src/{module.replace('.', '/')}.py"


def package_sources(folder: str) -> dict[str, str]:
    """All modules below ``src/<folder>``."""
    return {
        module_name(path): path.read_text(encoding="utf-8")
        for path in sorted((SOURCE_DIR / folder).rglob("*.py"))
    }


def import_base(module: str, node: ast.ImportFrom) -> str:
    """The absolute module of a ``from`` import written in ``module``."""
    if node.level == 0:
        return node.module or ""
    package = module.split(".")[:-1]
    package = package[: len(package) - (node.level - 1)]
    return ".".join([*package, *([node.module] if node.module else [])])


def imported_modules(module: str, source: str) -> set[str]:
    """Every name a module imports, absolute; relative imports are resolved.

    ``from a import b`` yields ``a`` and ``a.b``, because ``b`` may be a module.
    """
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = import_base(module, node)
            found.add(base)
            found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def is_within(name: str, packages: Iterable[str]) -> bool:
    return any(name == package or name.startswith(f"{package}.") for package in packages)


@dataclass(frozen=True)
class Definition:
    """A module-level class, function, or assigned name."""

    module: str
    name: str
    node: ast.stmt

    @property
    def qualified(self) -> str:
        return f"{self.module}.{self.name}"


class SourceTree:
    """The module-level definitions of some modules and what their names mean."""

    def __init__(self, sources: Mapping[str, str]) -> None:
        self.definitions: dict[str, Definition] = {}
        self._imports: dict[str, dict[str, str]] = {}
        for module, source in sources.items():
            # A package's ``__init__`` resolves relative imports from itself.
            self._read(module, ast.parse(source, filename=source_path(module)))

    def _read(self, module: str, tree: ast.Module) -> None:
        imports = self._imports.setdefault(module.removesuffix(".__init__"), {})
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                base = import_base(module, node)
                for alias in node.names:
                    imports[alias.asname or alias.name] = f"{base}.{alias.name}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports[alias.asname or alias.name] = alias.name
        owner = module.removesuffix(".__init__")
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                self._add(owner, node.name, node)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self._add(owner, target.id, node)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                self._add(owner, node.target.id, node)

    def _add(self, module: str, name: str, node: ast.stmt) -> None:
        definition = Definition(module, name, node)
        self.definitions[definition.qualified] = definition

    def resolve(self, module: str, expression: ast.expr) -> Definition | None:
        """The definition a name or dotted name in ``module`` stands for."""
        dotted = _dotted(expression)
        if dotted is None:
            return None
        head, *rest = dotted.split(".")
        imports = self._imports.get(module, {})
        if f"{module}.{head}" in self.definitions:
            return self.definitions[f"{module}.{head}"]
        if head not in imports:
            return None
        return self._follow(".".join([imports[head], *rest]), seen=set())

    def _follow(self, qualified: str, seen: set[str]) -> Definition | None:
        """Follow re-exports until the defining module is reached."""
        if qualified in self.definitions:
            return self.definitions[qualified]
        if qualified in seen:
            return None
        seen.add(qualified)
        module, _, name = qualified.rpartition(".")
        target = self._imports.get(module, {}).get(name)
        return None if target is None else self._follow(target, seen)


def _dotted(expression: ast.expr) -> str | None:
    if isinstance(expression, ast.Name):
        return expression.id
    if isinstance(expression, ast.Attribute):
        base = _dotted(expression.value)
        return None if base is None else f"{base}.{expression.attr}"
    return None
