# Verification record for companion 2.0.0

On 3 December 2026 a fresh Linux x86_64 virtual environment running Python
3.12.16 installed the dependencies from `requirements.txt`. Direct versions were NumPy 2.3.5,
pandas 2.2.3, scikit-learn 1.8.0, joblib 1.5.3, Pillow 13.0.0.

- **52 automated tests passed.** Includes 40 core behaviour checks and 12 optional
  extension checks. Cases cover invalid/nonfinite inputs, hand-calculated counts,
  saved-model/feature order, disjoint evaluation identifiers, append/restart behaviour,
  edited/shortened input, incomplete trailing lines, model mismatch, export recovery,
  signed image subtraction, lighting changes, cluster ordering, grouped counts,
  named class scores, actual localhost TCP connections, contextual keyword matching,
  weighted means, review-policy errors, and unmatched endpoint observations.
- **28 command routes passed.** Environment check, full suite, six complete projects,
  two motion-policy variants, six short guided practice scripts, a six-command manual
  monitoring sequence, and all six portfolio-extension commands.
- Additional checks reran the seed-52 resource exercise, the custom image input
  route using the generated frames as input, the five-poll watch route, and the short
  learner-written count test. A timing check verified that a single poll waits
  zero times and five polls wait four times.
- The motion comparisons gave five flags at threshold 100. A minimum area of
  1,000 pixels retained the lighting change alone.
- Printed source listings are assembled from these same source files. The release
  includes a source manifest so the intended file set can be identified.

## Reference outcomes

Project 1: 500 fitting rows, 220 evaluation rows; TP 20, FP 7, FN 0, TN 193.
Project 2: demo new-row counts 3, 3, 0; final committed count 6.
Project 3: 10 PNG frames, 9 comparisons, 6 flags including the lighting change.
Project 4: 72 authored records, 6 country summaries, 4 UTC daily summaries.
Project 5: 180 fitting rows, 60 evaluation rows; matrix [[26, 4], [6, 24]],
rows actual and columns predicted, class order benign then malicious.
Project 6: two real loopback endpoints; connected/refused then refused/connected.
Actual ephemeral port numbers vary on each run.

## Limits

Native Windows and macOS runs remain unverified. The Linux test used
a clean copy of the six-project companion and an independently installed
virtual environment. The generated fixtures measure exercises under the
conditions described in the book. The reader runs use one monitor process
per output directory.

Model files are generated locally and are not included as trusted downloads.
Do not load untrusted pickle/joblib models. Output consistency checks are not independent
authentication or a general guarantee of operational reliability.

A GitHub Actions workflow is prepared for Ubuntu, Windows and macOS with Python 3.12.
Each runner prints the TCP before/after rows and native connection result codes.
It has not been run on GitHub in this session; its future status is not part of the
recorded reference coverage.

## Pre-publication portability check (23 December 2026)

The first public pull-request checks passed on Linux and Windows. On the macOS
ARM64 runner (Python 3.12.10, matching all five direct dependencies), 51 of 52
tests passed. The live Project 6 test expected a refusal but observed an
unresolved outcome on the non-listening socket. The initial log did not show
the numeric result code. The book already explains this distinction and
instructs readers to retain the native outcome.

The corrected test requires successful connections to the designated listening
port, rejects successful connections to non-listening ports, and checks that
a refusal has a refusal result code or an unresolved observation has a
timeout/pending result code. Separate mocked outcomes verify classification
of success, explicit refusals, timeouts and another error. Unexpected errors
still fail with the full before/after table. No printed Python listing or
reference result has been altered. Native re-verification of this correction
is required before the v2.0.0 release.

The corrected test suite also passed 52/52 on Linux x86_64 under Python
3.12.16 with the five pinned dependencies on 23 December 2026. The standalone
Project 6 run reproduced connected/refused and refused/connected with code 111.
Windows and macOS must rerun the corrected commit before release.
