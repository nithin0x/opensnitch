"""Create namespace packages for importing the pure VirusTotal helpers."""

from pathlib import Path
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2] / "ui"
for name in ("opensnitch", "opensnitch.plugins", "opensnitch.plugins.virustotal"):
    package = ModuleType(name)
    package.__path__ = [str(ROOT.joinpath(*name.split(".")))]
    sys.modules.setdefault(name, package)
