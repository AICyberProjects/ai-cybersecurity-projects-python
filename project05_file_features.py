"""Project 5: classify authored file-feature rows, without
opening executables.
"""

from __future__ import annotations

import argparse
import random

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split

from lab_common import (
    new_output,
    numeric_features,
    write_json,
)

FEATURES = ["size_kb", "entropy", "sections", "imports"]


def make_dataset(seed=42):
    rng = random.Random(seed)
    rows = []
    for index in range(240):
        scenario = index % 2
        label = "malicious" if scenario else "benign"
        # Controlled overlap and occasional changed labels
        # make errors inspectable.
        if index % 17 == 0:
            label = (
                "benign"
                if label == "malicious"
                else "malicious"
            )
        rows.append({
            "record_id": f"feature-{index:03d}",
            "size_kb": round(rng.uniform(30, 5000), 2),
            "entropy": round(
                (
                    rng.uniform(5.5, 8)
                    if scenario
                    else rng.uniform(2, 6.8)
                ),
                3,
            ),
            "sections": (
                rng.randint(3, 11)
                if scenario
                else rng.randint(2, 7)
            ),
            "imports": (
                rng.randint(1, 90)
                if scenario
                else rng.randint(20, 180)
            ),
            "label": label,
        })
    return pd.DataFrame(rows)


def validate_features(frame):
    extra = (
        set(frame.columns)
        - set(FEATURES)
        - {"record_id", "label"}
    )
    if extra:
        raise ValueError(
            f"Unexpected feature columns: {sorted(extra)}"
        )
    features = numeric_features(frame, FEATURES)
    if (
        features.size_kb <= 0
    ).any() or not features.entropy.between(0, 8).all():
        raise ValueError(
            "Use positive size_kb and byte entropy between"
            " 0 and 8."
        )
    for name in ["sections", "imports"]:
        if (features[name] < 0).any() or not (
            features[name] % 1 == 0
        ).all():
            raise ValueError(
                f"{name} must contain non-negative integer"
                " counts."
            )
    return features


def predict_checked(bundle, frame):
    if (
        bundle.get("format") != 1
        or bundle.get("feature_names") != FEATURES
    ):
        raise ValueError(
            "Unexpected file-feature model format."
        )
    features = validate_features(frame)
    result = frame.copy()
    result["prediction"] = bundle["model"].predict(features)
    # Columns follow the estimator's saved class names, not
    # an assumed 0/1 mapping.
    probabilities = bundle["model"].predict_proba(features)
    for i, name in enumerate(bundle["model"].classes_):
        result[f"score_{name}"] = probabilities[:, i]
    return result


def run(output):
    output = new_output(output)
    data = make_dataset()
    validate_features(data)
    train, test = train_test_split(
        data,
        test_size=0.25,
        random_state=42,
        stratify=data.label,
    )
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=1,
    )
    model.fit(validate_features(train), train.label)
    bundle = {
        "format": 1,
        "feature_names": FEATURES,
        "model": model,
        "classes": model.classes_.tolist(),
    }
    joblib.dump(bundle, output / "feature_model.joblib")
    # This local model is trusted because this run just
    # created it.
    loaded = joblib.load(output / "feature_model.joblib")
    decisions = predict_checked(loaded, test)
    data.to_csv(
        output / "authored_features.csv", index=False
    )
    train.to_csv(output / "training.csv", index=False)
    test.to_csv(output / "evaluation.csv", index=False)
    decisions.to_csv(
        output / "evaluation_decisions.csv", index=False
    )
    report = classification_report(
        test.label,
        decisions.prediction,
        labels=["benign", "malicious"],
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(
        test.label,
        decisions.prediction,
        labels=["benign", "malicious"],
    )
    report["matrix_label_order"] = ["benign", "malicious"]
    report["confusion_matrix"] = matrix.tolist()
    write_json(output / "metrics.json", report)
    samples = pd.DataFrame([
        {
            "size_kb": 600,
            "entropy": 3.8,
            "sections": 4,
            "imports": 120,
        },
        {
            "size_kb": 500,
            "entropy": 7.8,
            "sections": 10,
            "imports": 5,
        },
        {
            "size_kb": 1200,
            "entropy": 6.1,
            "sections": 5,
            "imports": 60,
        },
    ])
    samples.to_csv(output / "new_samples.csv", index=False)
    predict_checked(loaded, samples).to_csv(
        output / "sample_predictions.csv", index=False
    )
    print(
        f"Training rows: {len(train)}; evaluation rows:"
        f" {len(test)}"
    )
    print(
        f"Authored-data accuracy: {report['accuracy']:.6f}"
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="runs/project05"
    )
    args = parser.parse_args()
    try:
        run(args.output)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Project 5: {error}\n")


if __name__ == "__main__":
    main()
