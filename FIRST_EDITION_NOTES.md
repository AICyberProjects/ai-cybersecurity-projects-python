# Original ten-project edition: identification and known issues

This file helps owners distinguish versions. The original book used W.A. Sigmund.
The revised six-project book uses William Andreas. For the projects in the original paperback,
open the [ten-project source snapshot](https://github.com/AICyberProjects/ai-cybersecurity-projects-python/tree/3fb5081aea20889a72730057e59938199d56b51b). Owners of the revised book can use
[version 2.0.0](https://github.com/AICyberProjects/ai-cybersecurity-projects-python/tree/v2.0.0). Project numbers and instructions changed between editions.

## Important cautions in the original uploaded source

- Chapter 2's monitor had a U+2003 character that caused a syntax error and lacked the
  complete fitting/producer/input route. Do not assume deleting one character completes it.
- Image/video deepfake examples could reverse the meaning of the fitted class labels.
  Folder class ordering and model metadata must be checked together. A score alone is
  not proof that a media item is authentic or fake.
- The original video frame extractor removed existing JPG files in the selected output
  directory. Do not run that old extractor on a directory containing images you need.
- The original camera build did not properly check its first read and could reuse
  second-resolution snapshot names. Its Pi setup was not a verified camera route.
- The NIDS example lacked compatible data and did not preserve category encodings.
- The global-threat source did not implement its claimed forecasting route and used an
  obsolete optional API interface. The revised route removes that dependency.
- The Splunk exercise mixed simulated uploads with live-detection claims and had fixture,
  query and platform issues. It is omitted here rather than presented as repaired.
- The six-row malware example's perfect two-record test was functional evidence, not a
  meaningful measure of real malware detection. It did not extract features from binaries.
- The old scanner executed a fixed target at import. The VM instructions overstated
  isolation and restoration. The new scanner has an explicit entry point and loopback scope.

These observations came from the original supplied source and audit. They are not a fresh
claim about a separately modified live commit. Use the six-project source and matching
book for the revised route. Do not load untrusted models or use the old destructive frame
extractor as a way to recover a missing input.
