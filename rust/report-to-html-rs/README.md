# report-to-html-rs

Rust port of `report_to_html` in
`ui/opensnitch/plugins/virustotal/_utils.py`, bridged with PyO3 using
Rust Anything 5.0.1. The Rust renderer appends into one buffer, avoiding
repeated copies of the accumulated HTML. Other functions remain in Python.

## Functions

- `report_to_html` (`ui/opensnitch/plugins/virustotal/_utils.py:99`)

## Validation

Run these commands from the repository root:

```sh
python3 benchmarks/rust_anything.py build rust/report-to-html-rs
python3 benchmarks/virustotal_cases.py --check
python3 benchmarks/rust_anything.py diff rust/report-to-html-rs
python3 benchmarks/rust_anything.py gate rust/report-to-html-rs
python3 benchmarks/rust_anything.py report rust/report-to-html-rs
```

The gate passes all 14 checks, including formatting, Clippy with warnings
denied, three Rust tests and 319 recorded cases. An additional 86 direct
Python/native comparisons cover representative report structures and malformed
inputs. The recorded benchmark measured a 3.1x speedup including bridge
overhead on an AMD Ryzen 7 7700. Measurements use synthetic reports, not a
live VirusTotal response or an interactive GUI session. The `report` command
above regenerates the local report; reports and temporary inputs are ignored
by Git. The bridge metadata locates the repository relative to the crate, so
it does not depend on a particular checkout path.

The benchmark-only namespace packages bypass the GUI plugin initializer's
circular import. The runner also links the interpreter's shared library for
Rust tests on Linux: PyO3's generated `extension-module` configuration leaves
Python symbols unresolved in standalone test executables without this link.
Neither adjustment changes production imports.

## Reproduce the workload

```sh
python3 benchmarks/virustotal_report.py
RUST_ANYTHING_UNIT_REPORT_TO_HTML=original python3 benchmarks/virustotal_report.py
python3 benchmarks/rust_anything.py go --lang python -- python3 benchmarks/virustotal_report.py
```

Each workload renders 12 synthetic 500-engine reports, 115,616 characters each.
Both implementations produce the same SHA-256:
`cb9cad2b4939a693d1e2d4c0c9ba4d2edc562bd5d441fd77637ecbe879e05294`.

To add characterization inputs, generate them and record against Python:

```sh
python3 benchmarks/virustotal_cases.py > rust/report-to-html-rs/domain-inputs.jsonl
python3 benchmarks/rust_anything.py record rust/report-to-html-rs --inputs rust/report-to-html-rs/domain-inputs.jsonl --from-tests -- python3 "$PWD/benchmarks/virustotal_report.py"
```

## Activation and scope

`go` enabled the native renderer with a marked block in the original module.
If the native module is absent, the generated loader retains the Python
implementation. Use `RUST_ANYTHING_UNIT_REPORT_TO_HTML=original` for one run,
or `rust-anything disable rust/report-to-html-rs` to remove the activation block.
The `.so` is a local build artifact; distribution packaging does not yet include
the Rust crate or native module.

This port targets ordinary VirusTotal JSON responses and string `report` and
`spaces` arguments. The generated bridge does not preserve arbitrary Python
subclasses or cyclic objects. Its transport reserves singleton dictionaries
such as `{"$int": "123"}` as type markers, so report data containing valid
marker-shaped dictionaries can differ. Malformed integer markers are handled
as ordinary dictionaries. These bridge limitations are not a claim of full
equivalence for arbitrary Python objects. The headless GUI suite passes 98
tests. The Go daemon and interactive GUI were not tested or ported.
