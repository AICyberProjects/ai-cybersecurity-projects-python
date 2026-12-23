"""Six optional, source-linked portfolio exercises; see the
final teaching chapter.
"""

from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from lab_common import new_output, read_json, write_json


def review_queue(decisions, limit=5):
    required = ["row_id", "flagged", "decision_score"]
    if (
        any(c not in decisions for c in required)
        or limit < 1
    ):
        raise ValueError(
            "Review queue needs row_id, flagged,"
            " decision_score and a positive limit."
        )
    scores = pd.to_numeric(decisions.decision_score)
    if not np.isfinite(scores).all():
        raise ValueError("Decision scores must be finite.")
    if (
        not decisions.flagged.isin([0, 1]).all()
        or not decisions.row_id.is_unique
    ):
        raise ValueError(
            "Use binary flags and unique record"
            " identifiers."
        )
    queue = (
        decisions.assign(decision_score=scores)
        .loc[decisions.flagged == 1]
        .sort_values("decision_score", kind="stable")
        .head(limit)
        .copy()
    )
    queue.insert(
        0, "review_order", range(1, len(queue) + 1)
    )
    queue["review_note"] = ""
    return queue


def monitor_summary(state):
    decisions = pd.DataFrame(state["decisions"])
    count = int(state["processed"])
    if count == 0 and decisions.empty:
        return {
            "processed": 0,
            "retained_decisions": 0,
            "flagged": 0,
            "unflagged": 0,
        }
    if not {"row_id", "flagged"}.issubset(
        decisions.columns
    ):
        raise ValueError(
            "Retained decisions need row_id and flagged"
            " columns."
        )
    if (
        count != len(decisions)
        or not decisions.row_id.is_unique
    ):
        raise ValueError(
            "State count or identifier consistency check"
            " failed."
        )
    if not decisions.flagged.isin([0, 1]).all():
        raise ValueError("Flags must be 0 or 1.")
    return {
        "processed": count,
        "retained_decisions": len(decisions),
        "flagged": int(decisions.flagged.sum()),
        "unflagged": int((decisions.flagged == 0).sum()),
    }


def area_policy(events, pixels=19200, fraction=0.1):
    if pixels < 1 or not 0 < fraction <= 1:
        raise ValueError(
            "Use positive frame pixels and a fraction above"
            " 0 and at most 1."
        )
    counts = pd.to_numeric(
        events.changed_pixels, errors="raise"
    )
    if not counts.between(0, pixels).all():
        raise ValueError(
            "Changed-pixel counts must fit the stated frame"
            " size."
        )
    result = events.copy()
    result["changed_fraction"] = counts / pixels
    result["area_policy_flag"] = (
        result.changed_fraction >= fraction
    ).astype(int)
    return result


def weighted_mean(groups):
    if groups.empty:
        raise ValueError("At least one group is required.")
    counts = pd.to_numeric(
        groups.event_count, errors="raise"
    )
    means = pd.to_numeric(
        groups.mean_severity, errors="raise"
    )
    if (
        not np.isfinite(counts).all()
        or (counts <= 0).any()
        or not means.between(0, 1).all()
    ):
        raise ValueError(
            "Use positive finite counts and finite mean"
            " scores between 0 and 1."
        )
    if not (counts % 1 == 0).all():
        raise ValueError("Event counts must be integers.")
    return {
        "events": int(counts.sum()),
        "unweighted_country_mean": float(means.mean()),
        "event_weighted_mean": float(
            (means * counts).sum() / counts.sum()
        ),
    }


def review_policy(decisions, threshold=0.9):
    if not 0 <= threshold <= 1:
        raise ValueError(
            "Score threshold must be between 0 and 1."
        )
    scores = decisions[
        ["score_benign", "score_malicious"]
    ].apply(pd.to_numeric)
    if (
        not np.isfinite(scores.to_numpy()).all()
        or not ((scores >= 0) & (scores <= 1)).all().all()
    ):
        raise ValueError(
            "Class scores must be finite and between 0"
            " and 1."
        )
    if not np.allclose(scores.sum(axis=1), 1):
        raise ValueError(
            "These two class scores must sum to one."
        )
    result = decisions.copy()
    result["review_required"] = (
        scores.max(axis=1) < threshold
    ).astype(int)
    result["label_agreement"] = (
        result.label == result.prediction
    ).astype(int)
    return result


def compare_observations(before, after):
    keys = ["host", "port"]
    for frame in [before, after]:
        if any(c not in frame for c in keys + ["status"]):
            raise ValueError(
                "Observation columns are incomplete."
            )
        if frame.duplicated(keys).any():
            raise ValueError(
                "One observation per host and port is"
                " required."
            )
        if not frame.status.isin(
            ["connected", "refused", "unresolved"]
        ).all():
            raise ValueError(
                "Unexpected connection status."
            )
    result = before[keys + ["status"]].merge(
        after[keys + ["status"]],
        on=keys,
        how="outer",
        suffixes=("_before", "_after"),
        validate="one_to_one",
    )
    result[["status_before", "status_after"]] = result[
        ["status_before", "status_after"]
    ].fillna("not_observed")
    result["changed"] = (
        result.status_before != result.status_after
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        type=int,
        choices=range(1, 7),
        required=True,
    )
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        output = new_output(args.output)
        if args.project == 1:
            review_queue(
                pd.read_csv(args.run / "decisions.csv")
            ).to_csv(
                output / "review_queue.csv", index=False
            )
        elif args.project == 2:
            write_json(
                output / "monitor_summary.json",
                monitor_summary(
                    read_json(args.run / "state.json")
                ),
            )
        elif args.project == 3:
            area_policy(
                pd.read_csv(args.run / "motion_events.csv")
            ).to_csv(
                output / "area_policy.csv", index=False
            )
        elif args.project == 4:
            write_json(
                output / "weighted_summary.json",
                weighted_mean(
                    pd.read_csv(
                        args.run / "country_groups.csv"
                    )
                ),
            )
        elif args.project == 5:
            review_policy(
                pd.read_csv(
                    args.run / "evaluation_decisions.csv"
                )
            ).to_csv(
                output / "review_policy.csv", index=False
            )
        elif args.project == 6:
            compare_observations(
                pd.read_csv(args.run / "before.csv"),
                pd.read_csv(args.run / "after.csv"),
            ).to_csv(output / "changes.csv", index=False)
        print(f"Extension results saved to {output}")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f"Extension: {error}\n")


if __name__ == "__main__":
    main()
