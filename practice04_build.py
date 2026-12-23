"""Short event practice: reconcile counts and interpret
cluster identifiers.
"""

from project04_events import (
    make_events,
    analyze_events,
    ordered_labels,
)


def main():
    source = make_events()
    countries, days = analyze_events(source)
    print("Source rows:", len(source))
    print(
        "Country total:", int(countries.event_count.sum())
    )
    print("Daily total:", int(days.event_count.sum()))
    print(
        "Relative labels:",
        ordered_labels([[0.8], [0.2], [0.5]]),
    )
    print(
        countries[
            ["country", "mean_severity", "relative_group"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
