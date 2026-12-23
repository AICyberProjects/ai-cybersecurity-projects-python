"""Project 4: group authored event scores and create an
offline HTML view.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import html
import random

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

from lab_common import new_output, write_json

# Approximate capital coordinates for illustration, not
# event geolocation.
COUNTRIES = {
    "Canada": (45.42, -75.70),
    "USA": (38.90, -77.04),
    "Germany": (52.52, 13.40),
    "Japan": (35.68, 139.69),
    "Brazil": (-15.79, -47.88),
    "Australia": (-35.28, 149.13),
}


def make_events(seed=42):
    rng = random.Random(seed)
    rows = []
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    # These authored levels are arbitrary teaching choices,
    # not country ratings.
    for number, country in enumerate(COUNTRIES):
        centre = [0.18, 0.24, 0.47, 0.53, 0.76, 0.82][
            number
        ]
        for i in range(12):
            rows.append({
                "event_id": f"c{number}-e{i:02d}",
                "country": country,
                "timestamp": (
                    (
                        start + timedelta(hours=8 * i)
                    ).isoformat()
                ),
                "severity": round(
                    centre + rng.uniform(-0.05, 0.05), 3
                ),
                "category": ["login", "web", "resource"][
                    i % 3
                ],
                "description": (
                    f"Authored {country} exercise event"
                    f" {i}."
                ),
            })
    return pd.DataFrame(rows)


def ordered_labels(centres):
    flat = np.asarray(centres).reshape(-1)
    if len(flat) != 3 or len(set(flat)) != 3:
        raise ValueError(
            "Three distinct one-dimensional cluster centres"
            " are required."
        )
    return {
        int(cluster): label
        for cluster, label in zip(
            np.argsort(flat), ["lower", "middle", "higher"]
        )
    }


def analyze_events(events):
    required = [
        "event_id",
        "country",
        "timestamp",
        "severity",
    ]
    if (
        any(name not in events for name in required)
        or events.empty
    ):
        raise ValueError(
            f"Required non-empty event columns: {required}"
        )
    if (
        events.event_id.isna().any()
        or not events.event_id.is_unique
    ):
        raise ValueError(
            "event_id values must be present and unique."
        )
    if (
        events.country.isna().any()
        or not events.country.isin(COUNTRIES).all()
    ):
        raise ValueError(
            "Country is missing or lacks a declared"
            " illustrative coordinate."
        )
    data = events.copy()
    data["severity"] = pd.to_numeric(
        data.severity, errors="raise"
    )
    if not data.severity.between(0, 1).all():
        raise ValueError(
            "Authored severity must be finite and between 0"
            " and 1."
        )
    data["timestamp"] = pd.to_datetime(
        data.timestamp,
        format="ISO8601",
        utc=True,
        errors="raise",
    )
    if data.timestamp.isna().any():
        raise ValueError(
            "Missing timestamps are not supported."
        )
    grouped = (
        data.groupby("country", sort=True)
        .severity.agg(
            mean_severity="mean", event_count="count"
        )
        .reset_index()
    )
    if grouped.mean_severity.nunique() < 3:
        raise ValueError(
            "At least three distinct country means are"
            " required."
        )
    model = KMeans(n_clusters=3, n_init=10, random_state=42)
    grouped["cluster_id"] = model.fit_predict(
        grouped[["mean_severity"]]
    )
    labels = ordered_labels(model.cluster_centers_)
    grouped["relative_group"] = grouped.cluster_id.map(
        labels
    )
    daily = (
        data.groupby(data.timestamp.dt.strftime("%Y-%m-%d"))
        .severity.agg(
            event_count="count", mean_severity="mean"
        )
        .reset_index()
    )
    return grouped, daily


def write_html(grouped, path):
    colours = {
        "lower": "#3e7b59",
        "middle": "#a07016",
        "higher": "#ae3c35",
    }
    marks = []
    for row in grouped.itertuples():
        latitude, longitude = COUNTRIES[row.country]
        x, y = (longitude + 180) * 2, (90 - latitude) * 2
        name = html.escape(row.country)
        colour = colours[row.relative_group]
        marks.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6"'
            f' fill="{colour}"/><text x="{x + 8:.2f}"'
            f' y="{y:.2f}" font-size="12">{name}</text>'
        )
    table = grouped.to_html(
        index=False,
        escape=True,
        float_format=lambda n: f"{n:.3f}",
    )
    page = (
        '<!doctype html><html lang="en"><meta'
        ' charset="utf-8"><title>Authored event'
        " exploration</title><h1>Authored event"
        " exploration</h1><p>Synthetic teaching records."
        " Groups describe supplied scores only. No"
        " country-risk assessment or future prediction is"
        ' made.</p><svg xmlns="http://www.w3.org/2000/svg"'
        ' viewBox="0 0 720 360" role="img"'
        ' aria-label="Illustrative capital'
        ' coordinates"><rect width="720" height="360"'
        ' fill="#edf2f5"/>'
        + "".join(marks)
        + "</svg><p>Longitude runs left to right; latitude"
        " runs top to bottom. Positions use approximate"
        " capitals, not incident locations.</p>"
        + table
        + "</html>"
    )
    path.write_text(page, encoding="utf-8")


def run(output):
    output = new_output(output)
    events = make_events()
    events.to_csv(
        output / "synthetic_events.csv", index=False
    )
    grouped, daily = analyze_events(events)
    grouped.to_csv(
        output / "country_groups.csv", index=False
    )
    daily.to_csv(output / "daily_summary.csv", index=False)
    write_html(grouped, output / "event_view.html")
    summary = {
        "events": len(events),
        "countries": len(grouped),
        "days": len(daily),
        "groups": (
            grouped.set_index(
                "country"
            ).relative_group.to_dict()
        ),
    }
    write_json(output / "summary.json", summary)
    print(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="runs/project04"
    )
    args = parser.parse_args()
    try:
        run(args.output)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Project 4: {error}\n")


if __name__ == "__main__":
    main()
