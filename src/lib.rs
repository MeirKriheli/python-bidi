use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use unicode_bidi::{BidiInfo, Level};
use unicode_bidi_mirroring::get_mirrored;

#[pyfunction]
#[pyo3(signature = (text, base_dir=None, debug=false))]
pub fn get_display_inner(text: &str, base_dir: Option<char>, debug: bool) -> PyResult<String> {
    let level: Option<Level> = match base_dir {
        Some('L') => Some(Level::ltr()),
        Some('R') => Some(Level::rtl()),
        None => None,
        _ => return Err(PyValueError::new_err("base_dir can be 'L', 'R' or None")),
    };
    let bidi_info = BidiInfo::new(text, level);

    if debug {
        return Ok(format!("{bidi_info:#?}"));
    }

    let mut display = String::with_capacity(text.len());
    for para in &bidi_info.paragraphs {
        let line = para.range.clone();

        // Fast path: no RTL levels in this line, so no reordering or mirroring.
        if !bidi_info.levels[line.clone()]
            .iter()
            .any(|level| level.is_rtl())
        {
            display.push_str(&text[line]);
            continue;
        }

        // Apply L2 reordering and L4 mirroring per level run.
        let (levels, runs) = bidi_info.visual_runs(para, line);
        for run in runs {
            let run_text = &text[run.clone()];
            if levels[run.start].is_rtl() {
                for ch in run_text.chars().rev() {
                    display.push(get_mirrored(ch).unwrap_or(ch));
                }
            } else {
                display.push_str(run_text);
            }
        }
    }
    Ok(display)
}

#[pyfunction]
pub fn get_base_level_inner(text: &str) -> PyResult<u8> {
    let bidi_info = BidiInfo::new(text, None);
    if bidi_info.paragraphs.is_empty() {
        return Err(PyValueError::new_err("Text contains no paragraphs"));
    }

    Ok(bidi_info.paragraphs[0].level.number())
}

#[pymodule(gil_used = false)]
fn bidi(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(get_display_inner, m)?)?;
    m.add_function(wrap_pyfunction!(get_base_level_inner, m)?)?;
    Ok(())
}
