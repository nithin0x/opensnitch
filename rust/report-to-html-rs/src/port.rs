//! Append the report into one Rust buffer, preserving Python's dynamic semantics.
#![forbid(unsafe_code)]

use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyInt, PyList, PyString};

// Malformed marker-shaped dictionaries are ordinary report dictionaries, not
// transport tags. Valid tags are interpreted by the generated Python bridge.
fn report_value(py: Python<'_>, value: &serde_json::Value) -> PyResult<Py<PyAny>> {
    match crate::pyconv::to_py(py, value) {
        Ok(value) => Ok(value),
        Err(error) => {
            if let Some(entries) = value.as_object() {
                let dict = PyDict::new(py);
                for (key, value) in entries {
                    dict.set_item(key, report_value(py, value)?)?;
                }
                Ok(dict.into_any().unbind())
            } else {
                Err(error)
            }
        }
    }
}

fn string_key(key: &Bound<'_, PyAny>) -> PyResult<String> {
    PyString::new(key.py(), "").add(key)?.extract()
}

fn append_report(input: &Bound<'_, PyAny>, output: &mut String, spaces: &str) -> PyResult<()> {
    for key in input.try_iter()? {
        let key = key?;
        let value = input.get_item(&key)?;
        let name = string_key(&key);
        // The original uses exact type comparisons, rather than isinstance.
        if value.is_exact_instance_of::<PyDict>() {
            output.push_str(spaces);
            output.push_str("<ul><strong>");
            output.push_str(&name?);
            output.push_str("</strong>\n");
            append_report(&value, output, spaces)?;
            output.push_str("</ul>\n");
        } else if value.is_exact_instance_of::<PyString>() {
            output.push_str(spaces);
            output.push_str("<li><strong>");
            output.push_str(&name?);
            output.push_str(":</strong>  ");
            output.push_str(&value.extract::<String>()?.replace('\n', "<br>"));
            output.push_str("</li>\n");
        } else if value.is_exact_instance_of::<PyInt>() || value.is_exact_instance_of::<PyBool>() {
            output.push_str(spaces);
            output.push_str("<li><strong>");
            output.push_str(&key.str()?.to_cow()?);
            output.push_str(":</strong>  ");
            output.push_str(&value.str()?.to_cow()?);
            output.push_str("</li>\n");
        } else if value.is_exact_instance_of::<PyList>() {
            output.push_str(spaces);
            output.push_str("\n<p><strong>");
            output.push_str(&name?);
            output.push_str("</strong>: \n");
            output.push_str(spaces);
            for item in value.try_iter()? {
                output.push_str(&item?.str()?.to_cow()?);
                output.push(',');
            }
            output.push_str("</p>\n");
        } else if key.is_exact_instance_of::<PyString>() {
            output.push_str(spaces);
            output.push_str("<ul><strong>");
            output.push_str(&name?);
            output.push_str("</strong>: ");
            // This branch wraps the entire accumulated report in a list item.
            output.insert_str(0, "<li>");
            output.push_str(&value.str()?.to_cow()?);
            output.push_str("</li>\n");
            output.push_str(spaces);
            output.push_str("</ul>\n");
        }
    }
    Ok(())
}

/// Render with one buffer; Python supplies indexing and scalar string semantics.
pub fn report_to_html(
    json_obj: serde_json::Value,
    report: Option<String>,
    spaces: Option<String>,
) -> Result<String, String> {
    Python::attach(|py| -> PyResult<String> {
        let input = report_value(py, &json_obj)?;
        let report = report.into_pyobject(py)?.to_owned().into_any();
        let spaces = spaces.into_pyobject(py)?.to_owned().into_any();
        // Preserve evaluation order for invalid inputs before concatenation.
        let mut output = report.extract::<String>();
        let mut indentation = spaces.extract::<String>();
        if output.is_err() || indentation.is_err() {
            let mut iter = input.bind(py).try_iter()?;
            if let Some(key) = iter.next() {
                input.bind(py).get_item(key?)?;
                report.add(spaces)?;
            }
            let prefix = PyString::new(py, "<html><style>ul {list-style: none;}</style><body>");
            prefix.call_method1("__add__", (&report,))?;
            output = report.extract::<String>();
            indentation = Ok(String::new());
        }
        let mut output = output?;
        append_report(input.bind(py), &mut output, &indentation?)?;
        Ok(format!(
            "<html><style>ul {{list-style: none;}}</style><body>{output}</body></html>"
        ))
    })
    .map_err(|error| error.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn input(value: serde_json::Value) -> serde_json::Value {
        Python::initialize();
        value
    }

    #[test]
    fn preserves_order_unicode_and_newlines() {
        let result = report_to_html(
            input(json!({"東京": {"z": "café\n😀", "a": true}})),
            Some("seed".into()),
            Some(" ".into()),
        )
        .unwrap();
        assert!(result.contains("seed <ul><strong>東京</strong>\n <li><strong>z:</strong>  café<br>😀</li>\n <li><strong>a:</strong>  True</li>\n</ul>\n"));
    }

    #[test]
    fn fallback_wraps_accumulated_report_and_lists_use_python_repr() {
        let result = report_to_html(
            input(json!({"items": [true, null, ["x"]], "empty": null})),
            Some("seed".into()),
            Some("".into()),
        )
        .unwrap();
        assert!(result.contains("<li>seed\n<p><strong>items</strong>: \nTrue,None,['x'],</p>\n<ul><strong>empty</strong>: None</li>\n</ul>\n"));
    }

    #[test]
    fn invalid_input_preserves_python_error() {
        assert_eq!(
            report_to_html(input(json!("x")), Some("".into()), Some("".into())).unwrap_err(),
            "TypeError: string indices must be integers, not 'str'"
        );
    }
}
