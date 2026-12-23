"""Short classifier practice with named labels and selected
features.
"""

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from project05_file_features import (
    make_dataset,
    validate_features,
    predict_checked,
    FEATURES,
)


def main():
    data = make_dataset()
    training, evaluation = train_test_split(
        data,
        test_size=0.25,
        random_state=42,
        stratify=data.label,
    )
    model = RandomForestClassifier(
        n_estimators=20, max_depth=3, random_state=42
    )
    model.fit(validate_features(training), training.label)
    bundle = {
        "format": 1,
        "feature_names": FEATURES,
        "model": model,
    }
    decisions = predict_checked(bundle, evaluation.iloc[:3])
    print("Model class order:", model.classes_.tolist())
    print(
        decisions[
            ["record_id", "label", "prediction"]
        ].to_string(index=False)
    )
    print(
        "This small variant has different settings from the"
        " reference build."
    )


if __name__ == "__main__":
    main()
