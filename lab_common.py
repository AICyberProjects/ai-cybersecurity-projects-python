"""Small shared helpers for the six beginner projects."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

VERSION = "2.0.0"
RESOURCE_FEATURES = [
    "cpu_usage",
    "memory_usage",
    "network_in",
    "network_out",
]


def new_output(path):
    """Create a fresh output directory; never delete an
    earlier run.
    """
    path = Path(path)
    if path.exists() and any(path.iterdir()):
        raise ValueError(
            f"Output is not empty: {path}. Choose a new"
            " --output path."
        )
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path, value):
    """Replace one JSON file atomically, using a temporary
    file beside it.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (
        json.dumps(value, indent=2, allow_nan=False) + "\n"
    )
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".writing-",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def read_json(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def numeric_features(frame, columns):
    """Select named features in their training order and
    reject bad values.
    """
    if frame.columns.duplicated().any():
        raise ValueError(
            "Duplicate column names are not supported."
        )
    missing = [
        column
        for column in columns
        if column not in frame.columns
    ]
    if missing:
        raise ValueError(
            f"Missing feature columns: {missing}"
        )
    if frame.empty:
        raise ValueError(
            "At least one data row is required."
        )
    try:
        selected = frame.loc[:, columns].apply(
            pd.to_numeric, errors="raise"
        )
    except (ValueError, TypeError) as error:
        raise ValueError(
            "Feature values must be numeric."
        ) from error
    if not np.isfinite(
        selected.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Feature values must be finite and non-missing."
        )
    return selected


def resource_features(frame):
    selected = numeric_features(frame, RESOURCE_FEATURES)
    for column in ["cpu_usage", "memory_usage"]:
        if not selected[column].between(0, 100).all():
            raise ValueError(
                f"{column} must be between 0 and 100."
            )
    if (
        (selected[["network_in", "network_out"]] < 0)
        .any()
        .any()
    ):
        raise ValueError(
            "Network measurements cannot be negative."
        )
    return selected


def binary_counts(actual, predicted):
    actual = np.asarray(actual)
    predicted = np.asarray(predicted)
    if (
        actual.shape != predicted.shape
        or actual.ndim != 1
        or actual.size == 0
    ):
        raise ValueError(
            "Expected equally sized, non-empty"
            " one-dimensional labels."
        )
    if (
        not np.isin(actual, [0, 1]).all()
        or not np.isin(predicted, [0, 1]).all()
    ):
        raise ValueError(
            "Only binary labels 0 and 1 are accepted."
        )
    tp = int(((actual == 1) & (predicted == 1)).sum())
    fp = int(((actual == 0) & (predicted == 1)).sum())
    fn = int(((actual == 1) & (predicted == 0)).sum())
    tn = int(((actual == 0) & (predicted == 0)).sum())
    return {
        "rows": int(actual.size),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "accuracy": (tp + tn) / actual.size,
    }


def digest(path):
    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


def record_environment(path):
    import importlib.metadata
    import platform

    packages = {}
    for name in [
        "numpy",
        "pandas",
        "scikit-learn",
        "joblib",
        "Pillow",
    ]:
        packages[name] = importlib.metadata.version(name)
    write_json(
        path,
        {
            "release": VERSION,
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": packages,
        },
    )
