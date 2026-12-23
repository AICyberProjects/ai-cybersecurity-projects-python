"""Short motion practice with one changed array position."""

import numpy as np
from project03_motion import compare_frames


def main():
    before = np.zeros((3, 3), dtype=np.uint8)
    after = before.copy()
    after[1, 1] = 30
    count, flagged, box, mask = compare_frames(
        before, after, 25, 1
    )
    print("Changed positions:", count)
    print("Flagged:", flagged, "box:", box)
    print(mask.astype(int))
    count, flagged, _, _ = compare_frames(
        before, after, 31, 1
    )
    print("At threshold 31:", count, flagged)


if __name__ == "__main__":
    main()
