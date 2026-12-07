"""Bundled institutional JSON datasets and package-data fallback loaders."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

_PACKAGE_DATA_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _PACKAGE_DATA_DIR.parents[2]


def resolve_data_path(
    filename: str,
    explicit_path: str | Path | None = None,
    *,
    must_exist: bool = False,
) -> Path:
    """Resolve an explicit dataset path or fall back to cwd, repo ``data/``, or package data."""
    if explicit_path is not None:
        direct = Path(explicit_path)
        if direct.is_file():
            return direct
        if not direct.is_absolute():
            repo_relative = _REPO_ROOT / direct
            if repo_relative.is_file():
                return repo_relative
        if must_exist:
            raise FileNotFoundError(
                f"Dataset not found at {str(explicit_path)!r} "
                f"(checked {direct.resolve()})."
            )
        return direct

    for candidate in (
        Path.cwd() / "data" / filename,
        _REPO_ROOT / "data" / filename,
        _PACKAGE_DATA_DIR / filename,
    ):
        if candidate.is_file():
            return candidate
    return _PACKAGE_DATA_DIR / filename


def read_data_text(
    filename: str,
    explicit_path: str | Path | None = None,
) -> tuple[Path, str]:
    """Read UTF-8 text from an explicit dataset path or bundled ``perennial.data`` fallback."""
    resolved = resolve_data_path(
        filename,
        explicit_path,
        must_exist=explicit_path is not None,
    )
    if resolved.is_file():
        return resolved, resolved.read_text(encoding="utf-8")
    if explicit_path is None:
        resource = resources.files(__name__).joinpath(filename)
        if resource.is_file():
            return resolved, resource.read_text(encoding="utf-8")
    raise FileNotFoundError(f"Bundled dataset {filename!r} not found at {resolved}.")


__all__ = ["read_data_text", "resolve_data_path"]
