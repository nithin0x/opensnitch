"""Render a large, synthetic VirusTotal response without Qt or network access.

Run from the repository root: python3 benchmarks/virustotal_report.py
"""

import hashlib
import importlib
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/headless"))
import headless_bootstrap  # noqa: E402 -- isolate the GUI initializer for this workload
utils = importlib.import_module("opensnitch.plugins.virustotal._utils")


def sample_report(size=500):
    return {
        "data": {
            "id": "example.invalid",
            "attributes": {
                "last_analysis_results": {
                    f"engine_{index}": {
                        "engine_name": f"Scanner {index}",
                        "category": "harmless" if index % 3 else "malicious",
                        "result": "clean\nchecked" if index % 3 else "detected",
                        "method": "blacklist",
                    }
                    for index in range(size)
                },
                "last_analysis_stats": {"malicious": 3, "harmless": 70},
                "tags": ["network", "domain", "Unicode café 東京"],
                "verified": True,
                "reputation": -12,
            },
        }
    }


def main():
    report = sample_report()
    started = time.perf_counter()
    digest = hashlib.sha256()
    for _ in range(12):
        rendered = utils.report_to_html(report)
        digest.update(rendered.encode())
    print(f"12 reports, {len(rendered)} characters each, "
          f"{time.perf_counter() - started:.3f}s, sha256={digest.hexdigest()}")


if __name__ == "__main__":
    main()
