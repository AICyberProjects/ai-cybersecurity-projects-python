"""Project 3: compare saved image frames; no camera or
trained model required.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from lab_common import new_output, write_json


def generate_frames(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    positions = [None, None, 20, 30, 40, 50, 60, 60, 60, 60]
    paths = []
    for index, x in enumerate(positions):
        # Frame 8 changes the whole scene's brightness
        # without object movement.
        background = 25 if index < 8 else 100
        image = Image.new(
            "RGB", (160, 120), (background,) * 3
        )
        if x is not None:
            ImageDraw.Draw(image).rectangle(
                (x, 40, x + 19, 69), fill=(230, 230, 230)
            )
        path = directory / f"frame_{index:03d}.png"
        if path.exists():
            raise ValueError(
                f"Refusing to overwrite input frame: {path}"
            )
        image.save(path)
        paths.append(path)
    return paths


def compare_frames(
    previous, current, pixel_threshold=25, min_pixels=80
):
    if (
        previous.shape != current.shape
        or previous.ndim != 2
    ):
        raise ValueError(
            "Frames must be grayscale arrays with equal"
            " dimensions."
        )
    if not 1 <= pixel_threshold <= 255 or min_pixels < 1:
        raise ValueError(
            "Use a threshold of 1..255 and a positive pixel"
            " count."
        )
    # Signed arithmetic prevents uint8 wraparound when a
    # value gets darker.
    difference = np.abs(
        current.astype(np.int16) - previous.astype(np.int16)
    )
    mask = difference >= pixel_threshold
    count = int(mask.sum())
    flagged = count >= min_pixels
    box = None
    if flagged:
        y, x = np.where(mask)
        box = [
            int(x.min()),
            int(y.min()),
            int(x.max()),
            int(y.max()),
        ]
    return count, flagged, box, mask


def analyze_frames(
    paths, output, pixel_threshold=25, min_pixels=80
):
    output = Path(output)
    if len(paths) < 2:
        raise ValueError(
            "At least two PNG image frames are required."
        )
    rows = []
    previous = None
    for index, path in enumerate(paths):
        with Image.open(path) as source:
            if source.width * source.height > 10_000_000:
                raise ValueError(
                    "Frame exceeds the teaching limit of"
                    " ten million pixels."
                )
            image = source.convert("RGB")
        gray = np.asarray(image.convert("L"))
        if previous is not None:
            count, flagged, box, mask = compare_frames(
                previous, gray, pixel_threshold, min_pixels
            )
            saved = ""
            if flagged:
                saved = f"motion_{index:04d}.png"
                ImageDraw.Draw(image).rectangle(
                    box, outline="lime", width=2
                )
                destination = output / saved
                if destination.exists():
                    raise ValueError(
                        "Snapshot already exists:"
                        f" {destination}"
                    )
                image.save(destination)
                Image.fromarray(
                    mask.astype(np.uint8) * 255
                ).save(output / f"mask_{index:04d}.png")
            rows.append({
                "frame": Path(path).name,
                "changed_pixels": count,
                "flagged": int(flagged),
                "snapshot": saved,
            })
        previous = gray
    frame = pd.DataFrame(rows)
    frame.to_csv(output / "motion_events.csv", index=False)
    return frame


def run(
    output,
    input_dir=None,
    pixel_threshold=25,
    min_pixels=80,
):
    output = new_output(output)
    if input_dir is None:
        paths = generate_frames(output / "input_frames")
    else:
        paths = sorted(Path(input_dir).glob("*.png"))
    result = analyze_frames(
        paths, output, pixel_threshold, min_pixels
    )
    summary = {
        "frames": len(paths),
        "comparisons": len(result),
        "flagged_comparisons": int(result.flagged.sum()),
        "pixel_threshold": pixel_threshold,
        "min_pixels": min_pixels,
        "synthetic_input": input_dir is None,
    }
    write_json(output / "summary.json", summary)
    print(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="runs/project03"
    )
    parser.add_argument("--input-dir")
    parser.add_argument(
        "--pixel-threshold", type=int, default=25
    )
    parser.add_argument(
        "--min-pixels", type=int, default=80
    )
    args = parser.parse_args()
    try:
        run(
            args.output,
            args.input_dir,
            args.pixel_threshold,
            args.min_pixels,
        )
    except (ValueError, OSError) as error:
        parser.exit(2, f"Project 3: {error}\n")


if __name__ == "__main__":
    main()
