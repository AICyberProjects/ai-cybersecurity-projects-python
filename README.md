# AI Cybersecurity Projects in Python

Six-project revised edition by William Andreas (originally published as W.A. Sigmund).
Companion version **2.0.0**. This source matches *Six Beginner Builds for a Practical Portfolio*.
The separate book *Applied AI for Cybersecurity with Python* has a different four-build companion.
Choose the files for the edition on your cover.

- **Six projects, William Andreas.** Open [version 2.0.0](https://github.com/AICyberProjects/ai-cybersecurity-projects-python/tree/v2.0.0), then use **Code → Download ZIP**. Extract the ZIP and open the folder containing `requirements.txt`. If your download only has ten chapter folders, use the version link to get the six-project files.
- **Ten projects, W.A. Sigmund.** Open the [original first-edition files](https://github.com/AICyberProjects/ai-cybersecurity-projects-python/tree/3fb5081aea20889a72730057e59938199d56b51b) to follow the chapters in that paperback. See [first-edition notes](FIRST_EDITION_NOTES.md) for known issues.

These are beginner learning projects using generated or authored data. Three methods
are fitted: Isolation Forest, K-Means, and Random Forest. The monitor reuses the resource
model. Image differencing and TCP connection checks are fixed software rules.
No live malware, GPU, paid AI account, camera, or virtual machine is required.

## Install

The reference run used **Python 3.12.16 on Linux**. Start with Python 3.12 installed.
Python.org supplied its last regular Windows and macOS binary installers for
3.12 at 3.12.10. For a newer 3.12 patch, use a maintained Python distribution
for your operating system. Check that the interpreter reports the patch you
intended to use. [Python 3.12 release schedule](https://peps.python.org/pep-0693/)

The commands below cover Windows PowerShell and Linux/macOS shells. The
recorded tests ran on Linux. [Verification record](VERIFICATION.md)

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe check_environment.py
```

Linux/macOS, using an installed Python 3.12 interpreter:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check_environment.py
```

In the examples below, `python` means the selected environment's interpreter. On Windows,
you can use `.venv\Scripts\python.exe` directly instead. Start in this directory.
Keep all project scripts beside `lab_common.py`.

## Run

Every ordinary build needs a fresh output directory. Existing non-empty directories
are refused, never automatically deleted. Choose another `--output` name for a rerun.
The monitor's poll/append/watch actions intentionally reuse its initialised directory.

```sh
python -m unittest discover -s tests -v
python project01_resources.py --output p1
python project02_monitor.py demo --output p2
python project03_motion.py --output p3
python project04_events.py --output p4
python project05_file_features.py --output p5
python project06_local_lab.py --output p6
```

All six projects generate the teaching inputs they require. Project 2 imports functions
from Project 1 but does not require a previous Project 1 output. No script makes a network
connection merely by being imported. Project 6 opens real sockets only on IPv4 loopback.

## Inspect the outcomes

| Script | Files to inspect |
| --- | --- |
| project01_resources.py | training.csv, evaluation.csv, decisions.csv, metrics.json |
| project02_monitor.py | stream.csv, state.json, decisions.csv, alerts.csv |
| project03_motion.py | input_frames, motion_events.csv, motion and mask PNG files |
| project04_events.py | synthetic_events.csv, country_groups.csv, daily_summary.csv, event_view.html |
| project05_file_features.py | authored_features.csv, training.csv, evaluation_decisions.csv, metrics.json |
| project06_local_lab.py | before.csv, after.csv, keyword_matches.json, investigation.md |

Read the complete result context. Generated labels are teaching choices; a model flag
is not a confirmed attack. Country groups describe authored scores and do not forecast
risk. The file-feature classifier never opens executables. A TCP connection is not a
vulnerability finding. Keep those boundaries in a public portfolio description.

## Monitor actions

```sh
python project02_monitor.py init --output runs/monitor_manual
python project02_monitor.py poll --output runs/monitor_manual
python project02_monitor.py append --output runs/monitor_manual
python project02_monitor.py poll --output runs/monitor_manual
python project02_monitor.py watch --polls 5 --interval 2 --output runs/monitor_manual
```

One monitor process per directory. This is a small append-only CSV design, not a queue or
concurrent database. Edited processed bytes, shortened input, duplicate identifiers,
partial final lines, and a changed model are rejected. Preserve the run when investigating
an error. The JSON progress record is local consistency evidence, not an independent audit.

## Image comparison variants

```sh
python project03_motion.py --pixel-threshold 100 --output runs/motion_threshold100
python project03_motion.py --min-pixels 1000 --output runs/motion_area1000
python project03_motion.py --input-dir my_frames --output runs/motion_custom
```

Custom inputs: at least two equal-sized lowercase `.png` frames with zero-padded names.
Inputs are not deleted or annotated in place. Retain a private copy of personal material;
use the generated fixture for a public demonstration when appropriate.

## Model trust

The exercises train and load their own local models. **Do not load untrusted `.joblib` or
`.pkl` files.** Their persistence mechanism can execute code. Recreate models from reviewed
source in the declared environment rather than accepting arbitrary binaries.

## First-edition readers

The first edition contained ten projects. This revision retains six themes and removes
or replaces routes that did not match their claims or lacked complete data/setup.
Readers following the ten-project paperback can download the [original source snapshot](https://github.com/AICyberProjects/ai-cybersecurity-projects-python/tree/3fb5081aea20889a72730057e59938199d56b51b). [First-edition notes](FIRST_EDITION_NOTES.md) and the [change log](CHANGELOG.md) explain the differences.

## Portfolio use and licence

The companion code and accompanying software documentation are MIT-licensed; retain the
copyright and licence notice. This does not license republication of the book text.
Credit the baseline, describe your own changes, and report your actual run outcomes.
`PORTFOLIO_TEMPLATE.md` provides a structure without invented achievements.

## Guided practice and portfolio extensions

Run `python practice01_build.py` through `python practice06_build.py` for the short
mechanism exercises. Project 2 practice uses a disposable temporary directory.
The final teaching chapter supplies six optional extensions, for example:

```sh
python portfolio_extensions.py --project 1 --run p1 --output e1
```

Use projects 1 through 6 with their matching completed run. Read the book before
interpreting review order, class scores, missing observations or weighted means.
