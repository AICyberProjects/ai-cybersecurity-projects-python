"""Short, in-memory practice for the resource-model chapter.
"""

from lab_common import resource_features
from project01_resources import (
    make_records,
    fit_model,
    score_records,
)


def main():
    training = make_records(60, 0, seed=5)
    features = resource_features(training)
    print("Feature order:", list(features.columns))
    bundle = fit_model(training)
    evaluation = make_records(4, 1, seed=6)
    decisions = score_records(bundle, evaluation)
    print(
        decisions[
            ["row_id", "injected", "flagged"]
        ].to_string(index=False)
    )
    print("Training rows:", len(training))
    print("Evaluation rows:", len(evaluation))


if __name__ == "__main__":
    main()
