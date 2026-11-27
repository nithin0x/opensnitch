"""Generate domain cases for Rust Anything, or compare the Python/Rust renderers.

No network or GUI is needed. With no arguments, writes JSONL inputs to stdout.
With --check, loads the built bridge and compares results and exceptions.
"""

import json
import os
import sys

# Compare to Python even after `go` has enabled the native renderer.
os.environ["RUST_ANYTHING_UNIT_REPORT_TO_HTML"] = "original"
from virustotal_report import ROOT, sample_report, utils


def inputs():
    examples = [
        {}, sample_report(0), sample_report(2), sample_report(),
        {"z": "first", "a": "second", "10": "third", "2": "fourth"},
        {"unicode": "café\n東京 😀\n", "literal": "<tag>&\"'"},
        {"values": [True, False, None, -3, 1.5, ["x"], {"z": "v"}]},
        {"empty": None, "negative": -2, "big": 10 ** 80},
        {"float": 1e21, "fraction": 0.1, "negative_zero": -0.0},
        {"nested": {"none": None, "more": {"list": [1, 2, 3]}}},
        {"$int": "an ordinary report key"},
        [], [0], [True, False], [3, 1, 2], "", "invalid", 3, True, None,
    ]
    for value in examples:
        for report, spaces in [("", ""), ("seed", "  "), (None, " "), ("seed", None)]:
            yield {"fn": "report_to_html", "args": [value, report, spaces]}
    yield {"fn": "report_to_html", "args": [{"text": "keyword"}],
           "kwargs": {"spaces": "::", "report": "prefix"}}


def outcome(fn, args, kwargs):
    try:
        return ("ok", fn(*args, **kwargs))
    except Exception as error:
        return ("error", f"{type(error).__name__}: {error}")


def transport(value):
    # Explicit dictionaries avoid collisions with the recorder's scalar tags.
    if isinstance(value, dict):
        return {"$dict": [[key, transport(item)] for key, item in value.items()]}
    if isinstance(value, list):
        return [transport(item) for item in value]
    return value


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.path.insert(0, str(ROOT / "rust/report-to-html-rs/python"))
        from report_to_html_rs import report_to_html
        count = 0
        for case in inputs():
            args, kwargs = case["args"], case.get("kwargs", {})
            old = outcome(utils.report_to_html, args, kwargs)
            new = outcome(report_to_html, args, kwargs)
            assert old == new, (args, kwargs, old, new)
            count += 1
        # Non-string dictionary keys must keep Python's concatenation errors.
        for value in ({2: "text"}, {2: {}}, {2: []}, {2: 7}, {2: None}):
            assert outcome(utils.report_to_html, [value], {}) == outcome(report_to_html, [value], {})
            count += 1
        print(f"{count} domain and malformed-input checks match")
    else:
        for case in inputs():
            case["args"] = transport(case["args"])
            if "kwargs" in case:
                case["kwargs"] = {key: transport(value) for key, value in case["kwargs"].items()}
            print(json.dumps(case, ensure_ascii=False))
