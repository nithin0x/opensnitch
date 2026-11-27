"""Run Rust Anything with headless imports and libpython for Rust unit tests.

Example: python3 benchmarks/rust_anything.py gate rust/report-to-html-rs
"""

import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig


def main():
    root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    shim = str(root / "benchmarks/headless")
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [shim, env.get("PYTHONPATH")]))
    # Always characterize/profile the original, including after activation.
    # Rust Anything loads the native package separately for comparisons.
    env["RUST_ANYTHING_UNIT_REPORT_TO_HTML"] = "original"
    # PyO3's extension-module feature leaves Python symbols for the interpreter
    # to resolve. A Rust test executable also needs the shared Python library.
    if sys.platform.startswith("linux"):
        library = Path(sysconfig.get_config_var("LIBDIR")) / sysconfig.get_config_var("INSTSONAME")
        if not library.is_file():
            raise SystemExit(f"Python's shared library is required for Rust tests: {library}")
        flags = env.get("CARGO_ENCODED_RUSTFLAGS")
        flags = flags.split("\x1f") if flags is not None else shlex.split(env.get("RUSTFLAGS", ""))
        flags.extend(["-C", f"link-arg={library}"])
        env["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(flags)
        env.pop("RUSTFLAGS", None)
    return subprocess.run(["rust-anything", *sys.argv[1:]], cwd=root, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
