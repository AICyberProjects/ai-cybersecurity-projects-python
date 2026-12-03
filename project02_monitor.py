"""Project 2: poll a controlled, append-only resource CSV
with saved progress.
"""

from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
import time

import joblib
import pandas as pd

from lab_common import (
    digest,
    new_output,
    read_json,
    resource_features,
    write_json,
)
from project01_resources import (
    make_records,
    fit_model,
    score_records,
)


def initialize(output):
    output = new_output(output)
    training = make_records(500, 0, 42)
    training.to_csv(output / "training.csv", index=False)
    joblib.dump(
        fit_model(training),
        output / "resource_model.joblib",
    )
    make_records(3, 0, 100).to_csv(
        output / "stream.csv", index=False
    )
    return output


def read_snapshot(path):
    raw = Path(path).read_bytes()
    if not raw.endswith(b"\n"):
        raise ValueError(
            "Incomplete final CSV line; wait for the writer"
            " to finish."
        )
    frame = pd.read_csv(io.BytesIO(raw))
    resource_features(frame)
    if (
        "row_id" not in frame
        or frame.row_id.isna().any()
        or not frame.row_id.is_unique
    ):
        raise ValueError(
            "Every stream row needs a non-missing, unique"
            " row_id."
        )
    # This teaching stream permits one physical line per CSV
    # record.
    lines = raw.splitlines(keepends=True)
    if len(lines) != len(frame) + 1:
        raise ValueError(
            "Embedded line breaks are outside this CSV"
            " stream contract."
        )
    return frame, lines


def prefix_digest(lines, rows):
    return hashlib.sha256(
        b"".join(lines[: rows + 1])
    ).hexdigest()


def poll_once(output):
    output = Path(output)
    frame, lines = read_snapshot(output / "stream.csv")
    model_path = output / "resource_model.joblib"
    model_digest = digest(model_path)
    state_path = output / "state.json"
    if state_path.exists():
        state = read_json(state_path)
        if (
            state.get("format") != 1
            or state.get("model_sha256") != model_digest
        ):
            raise ValueError(
                "State/model mismatch; start a separate run"
                " directory."
            )
    else:
        state = {
            "format": 1,
            "model_sha256": model_digest,
            "processed": 0,
            "prefix_sha256": prefix_digest(lines, 0),
            "decisions": [],
        }
    processed = state["processed"]
    if len(frame) < processed:
        raise ValueError(
            "The stream was shortened; prior progress is"
            " unchanged."
        )
    if state["prefix_sha256"] != prefix_digest(
        lines, processed
    ):
        raise ValueError(
            "Previously processed CSV content changed;"
            " progress is unchanged."
        )
    incoming = frame.iloc[processed:]
    if len(incoming):
        # Never load an untrusted joblib model.
        scored = score_records(
            joblib.load(model_path), incoming
        )
        state["decisions"].extend(
            scored.to_dict(orient="records")
        )
        state["processed"] = len(frame)
        state["prefix_sha256"] = prefix_digest(
            lines, len(frame)
        )
        write_json(state_path, state)
    # Recreate exports from committed state even after an
    # earlier export failed.
    decisions = pd.DataFrame(state["decisions"])
    decisions.to_csv(output / "decisions.csv", index=False)
    decisions[decisions.flagged == 1].to_csv(
        output / "alerts.csv", index=False
    )
    print(
        f"New rows: {len(incoming)}; total processed:"
        f" {state['processed']}"
    )
    return len(incoming)


def append_demo(output):
    output = Path(output)
    frame, _ = read_snapshot(output / "stream.csv")
    # The row count supplies a different seed and therefore
    # fresh identifiers.
    added = make_records(2, 1, 1000 + len(frame))
    if list(added.columns) != list(frame.columns):
        raise ValueError(
            "Stream header differs from the supplied"
            " producer."
        )
    with (output / "stream.csv").open(
        "a", encoding="utf-8", newline=""
    ) as stream:
        added.to_csv(stream, header=False, index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["demo", "init", "poll", "append", "watch"],
    )
    parser.add_argument(
        "--output", default="runs/project02"
    )
    parser.add_argument("--polls", type=int, default=5)
    parser.add_argument(
        "--interval", type=float, default=2.0
    )
    args = parser.parse_args()
    if args.polls < 1 or args.interval <= 0:
        parser.error(
            "--polls must be positive and --interval must"
            " exceed zero."
        )
    try:
        if args.action in ["demo", "init"]:
            initialize(args.output)
        if args.action == "demo":
            poll_once(args.output)
            append_demo(args.output)
            poll_once(args.output)
            poll_once(args.output)
        elif args.action == "poll":
            poll_once(args.output)
        elif args.action == "append":
            append_demo(args.output)
        elif args.action == "watch":
            for poll_index in range(args.polls):
                if poll_index:
                    time.sleep(args.interval)
                poll_once(args.output)
    except (
        ValueError,
        OSError,
        KeyError,
        pd.errors.ParserError,
    ) as error:
        parser.exit(2, f"Project 2: {error}\n")


if __name__ == "__main__":
    main()
