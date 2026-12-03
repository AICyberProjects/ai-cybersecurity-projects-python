"""Short monitor practice in a disposable, automatically
cleaned directory.
"""

from pathlib import Path
import tempfile

from lab_common import read_json
from project02_monitor import (
    initialize,
    poll_once,
    append_demo,
)


def main():
    with tempfile.TemporaryDirectory() as temporary:
        output = initialize(Path(temporary) / "practice")
        poll_once(output)
        print(
            "First checkpoint:",
            read_json(output / "state.json")["processed"],
        )
        append_demo(output)
        poll_once(output)
        print(
            "Second checkpoint:",
            read_json(output / "state.json")["processed"],
        )
        poll_once(output)
    print(
        "The temporary practice directory has been removed."
    )


if __name__ == "__main__":
    main()
