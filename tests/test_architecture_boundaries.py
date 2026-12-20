import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[1] / "src"
MODULES_DIR = SRC_ROOT / "modules"
SHARED_DIR = SRC_ROOT / "shared"
APP_DIR = SRC_ROOT / "app"

ALLOWED_MODULE_DEPS: dict[str, set[str]] = {
    "data_sync": set(),
    "customer": set(),
    "nbo_agent": {"customer"},
    "rm_copilot": {"customer", "nbo_agent"},
}


def _iter_imports(py_file: Path) -> list[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found


def test_shared_never_imports_modules_or_app():
    for py_file in SHARED_DIR.rglob("*.py"):
        for mod in _iter_imports(py_file):
            assert not mod.startswith("modules"), f"{py_file} imports {mod}"
            assert not mod.startswith("app"), f"{py_file} imports {mod}"


def test_modules_follow_dag_and_import_only_public_init():
    for mod_dir in MODULES_DIR.iterdir():
        if not mod_dir.is_dir() or mod_dir.name.startswith("__"):
            continue
        mod_name = mod_dir.name
        assert mod_name in ALLOWED_MODULE_DEPS, f"Undeclared module: {mod_name}"
        allowed = ALLOWED_MODULE_DEPS[mod_name]

        for py_file in mod_dir.rglob("*.py"):
            if "tests" in py_file.parts:
                continue
            for imported in _iter_imports(py_file):
                if not imported.startswith("modules."):
                    continue
                parts = imported.split(".")
                target_mod = parts[1]
                if target_mod == mod_name:
                    continue
                assert target_mod in allowed, (
                    f"{py_file} violates DAG: {mod_name} -> {target_mod} ({imported})"
                )
                assert len(parts) == 2, (
                    f"{py_file} bypasses public __init__.py of {target_mod}: {imported}"
                )


def test_app_imports_modules_only_via_public_init():
    for py_file in APP_DIR.rglob("*.py"):
        for imported in _iter_imports(py_file):
            if imported.startswith("modules."):
                parts = imported.split(".")
                assert len(parts) == 2, f"{py_file} bypasses public __init__.py: {imported}"
