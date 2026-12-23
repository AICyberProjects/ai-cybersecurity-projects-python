"""Print the interpreter and confirm this release's direct
dependencies.
"""

import importlib.metadata
import platform
import sys

EXPECTED = {
    "numpy": "2.3.5",
    "pandas": "2.2.3",
    "scikit-learn": "1.8.0",
    "joblib": "1.5.3",
    "Pillow": "13.0.0",
}


def main():
    print("Python:", platform.python_version())
    print("Interpreter:", sys.executable)
    print("Platform:", platform.platform())
    differences = []
    for package, expected in EXPECTED.items():
        try:
            actual = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            actual = "missing"
        print(f"{package}: {actual} (reference {expected})")
        if actual != expected:
            differences.append(package)
    if sys.version_info[:2] != (3, 12):
        differences.append("Python 3.12")
    if differences:
        print(
            "Outside the recorded reference environment:",
            ", ".join(differences),
        )
        return 1
    print(
        "Direct dependency versions match the recorded"
        " reference environment."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
