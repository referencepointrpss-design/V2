"""Pre-build sanity checks for local and GitHub Actions builds."""

import json
import py_compile
from pathlib import Path

REQUIRED_FILES = [
    "main.py",
    "menu.py",
    "add_device.py",
    "add_log.py",
    "equipment_profile.py",
    "database.py",
    "export_tools.py",
    "theme.py",
    "app_ui.py",
    "data_services.py",
    "buildozer.spec",
    "icon.png",
]

REQUIRED_SPEC_LINES = [
    "requirements = python3,kivy",
    "android.minapi = 24",
    "android.ndk_api = 24",
    "android.release_artifact = apk",
]


def check_required_files():
    missing = [name for name in REQUIRED_FILES if not Path(name).exists()]
    if missing:
        raise SystemExit("Missing required file(s): " + ", ".join(missing))


def check_python_files_compile():
    for py_file in Path(".").glob("*.py"):
        py_compile.compile(str(py_file), doraise=True)


def check_database_template():
    with open("survey_equipment_db.json", "r", encoding="utf-8") as file:
        json.load(file)


def check_buildozer_spec():
    spec = Path("buildozer.spec").read_text(encoding="utf-8")
    for required_line in REQUIRED_SPEC_LINES:
        if required_line not in spec:
            raise SystemExit(f"buildozer.spec missing: {required_line}")


if __name__ == "__main__":
    check_required_files()
    check_python_files_compile()
    check_database_template()
    check_buildozer_spec()
    print("Prebuild check passed.")
