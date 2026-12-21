"""Package scanning: import every module under some roots and collect what is decorated."""

import importlib
import logging
import pkgutil
from collections.abc import Container, Iterable, Iterator
from pathlib import Path
from types import ModuleType

from ._markers import Marker, marker_of

_logger = logging.getLogger("mediary")


def discover(
    roots: Iterable[str | ModuleType], kinds: Container[str]
) -> tuple[list[object], list[Exception]]:
    """Import each root and all its submodules; return what they define, and any import errors.

    What is collected: the module-level classes and functions whose marker kind is in ``kinds``.
    Each is collected from the module that defines it, so re-exports don't repeat it.
    Modules are visited in a stable order: each root, then its submodules sorted by name.

    Folders with Python files but no ``__init__.py`` are logged, not imported: they often hold
    scripts, such as migrations.
    """
    problems: list[Exception] = []
    found: dict[object, None] = {}
    seen: set[str] = set()
    skipped: list[str] = []
    for root in roots:
        name = root if isinstance(root, str) else root.__name__
        for module in _walk(name, seen, problems):
            for value in vars(module).values():
                marker = _marker(value)
                if (
                    marker is not None
                    and marker.kind in kinds
                    and getattr(value, "__module__", None) == module.__name__
                ):
                    found[value] = None
            _find_skipped(module, skipped)
    for name in skipped:
        if name not in seen:
            _logger.info("scan skipped %s: its folder has no __init__.py", name)
    return list(found), problems


def _find_skipped(module: ModuleType, skipped: list[str]) -> None:
    """Add to ``skipped`` the subpackages of ``module`` that lack an ``__init__.py``."""
    if not _logger.isEnabledFor(logging.INFO):
        return
    for entry in getattr(module, "__path__", ()):
        folders = {file.parent for file in Path(entry).glob("*/*.py")}
        skipped.extend(
            f"{module.__name__}.{folder.name}"
            for folder in sorted(folders)
            if not (folder / "__init__.py").exists()
        )


def _marker(value: object) -> Marker | None:
    try:
        return marker_of(value)
    except Exception:  # a proxy whose target isn't available yet; nothing mediary decorated
        return None


def _walk(name: str, seen: set[str], problems: list[Exception]) -> Iterator[ModuleType]:
    if name in seen:
        return
    seen.add(name)
    try:
        module = importlib.import_module(name)
    except Exception as exc:
        exc.add_note(f"raised while mediary was importing {name!r} during scan")
        problems.append(exc)
        return
    yield module
    path = getattr(module, "__path__", None)
    if path is not None:
        for info in pkgutil.iter_modules(path, prefix=f"{name}."):
            if info.name != f"{name}.__main__":  # importing it would run the package's program
                yield from _walk(info.name, seen, problems)
