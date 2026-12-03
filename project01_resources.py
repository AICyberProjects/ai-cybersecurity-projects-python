"""Project 1: fit an Isolation Forest and inspect separate
evaluation rows.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

from lab_common import (
    RESOURCE_FEATURES,
    binary_counts,
    new_output,
    record_environment,
    resource_features,
    write_json,
)


def make_records(normal=500, bursts=0, seed=42):
    if normal < 0 or bursts < 0 or normal + bursts == 0:
        raise ValueError(
            "Record counts must be non-negative, with at"
            " least one row."
        )
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(normal + bursts):
        injected = i >= normal
        rows.append({
            "row_id": f"s{seed}-r{i:05d}",
            "timestamp": (
                (start + timedelta(seconds=i)).isoformat()
            ),
            "cpu_usage": round(
                (
                    rng.uniform(90, 100)
                    if injected
                    else rng.uniform(0, 100)
                ),
                2,
            ),
            "memory_usage": round(
                (
                    rng.uniform(90, 100)
                    if injected
                    else rng.uniform(0, 100)
                ),
                2,
            ),
            "network_in": round(
                (
                    rng.uniform(2000, 3000)
                    if injected
                    else rng.uniform(0, 1000)
                ),
                2,
            ),
            "network_out": round(
                (
                    rng.uniform(2000, 3000)
                    if injected
                    else rng.uniform(0, 1000)
                ),
                2,
            ),
            "injected": int(injected),
        })
    return pd.DataFrame(rows)


def fit_model(training, contamination=0.02):
    features = resource_features(training)
    model = IsolationForest(
        n_estimators=100,
        contamination=contamination,
        random_state=42,
        n_jobs=1,
    )
    model.fit(features)
    return {
        "format": 1,
        "feature_names": RESOURCE_FEATURES,
        "model": model,
        "training_rows": len(training),
    }


def score_records(bundle, frame):
    if (
        bundle.get("format") != 1
        or bundle.get("feature_names") != RESOURCE_FEATURES
    ):
        raise ValueError(
            "Unexpected resource-model format or feature"
            " definition."
        )
    features = resource_features(frame)
    result = frame.copy()
    result["decision_score"] = bundle[
        "model"
    ].decision_function(features)
    result["flagged"] = (
        bundle["model"].predict(features) == -1
    ).astype(int)
    return result


def run(output, seed=42):
    output = new_output(output)
    training = make_records(500, 0, seed)
    evaluation = make_records(200, 20, seed + 1)
    training.to_csv(output / "training.csv", index=False)
    evaluation.to_csv(
        output / "evaluation.csv", index=False
    )
    bundle = fit_model(training)
    joblib.dump(bundle, output / "resource_model.joblib")
    # Load only a model you created or otherwise trust:
    # joblib uses pickle.
    loaded = joblib.load(output / "resource_model.joblib")
    scored = score_records(loaded, evaluation)
    scored.to_csv(output / "decisions.csv", index=False)
    scored[scored.flagged == 1].to_csv(
        output / "alerts.csv", index=False
    )
    counts = binary_counts(scored.injected, scored.flagged)
    write_json(output / "metrics.json", counts)
    record_environment(output / "environment.json")
    print(
        f"Training rows: {len(training)}; evaluation rows:"
        f" {len(evaluation)}"
    )
    print(counts)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="runs/project01"
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        run(args.output, args.seed)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Project 1: {error}\n")


if __name__ == "__main__":
    main()
