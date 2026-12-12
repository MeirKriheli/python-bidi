use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use unicode_bidi::{bidi_class, BidiClass, BidiInfo, Level};

/// Returns true for the characters removed by rule X9 of the Unicode
/// Bidirectional Algorithm: the explicit embedding/override controls
/// (LRE, RLE, LRO, RLO, PDF) and the boundary neutral characters (BN).
///
/// These characters are used only while resolving levels and have no
/// visual representation, so they must not be part of the display output.
///
/// See <https://www.unicode.org/reports/tr9/#X9>
fn removed_by_x9(ch: char) -> bool {
    matches!(
        bidi_class(ch),
        BidiClass::LRE
            | BidiClass::RLE
            | BidiClass::LRO
            | BidiClass::RLO
            | BidiClass::PDF
            | BidiClass::BN
    )
}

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

    // `reorder_line` reorders the characters but keeps the ones that the
    // algorithm removes in step X9, so filter them out of the display.
    let mut display = String::with_capacity(text.len());
    for para in &bidi_info.paragraphs {
        let line = bidi_info.reorder_line(para, para.range.clone());
        display.extend(line.chars().filter(|ch| !removed_by_x9(*ch)));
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

#[cfg(test)]
mod tests {
    use super::removed_by_x9;

    #[test]
    fn x9_removes_explicit_controls_and_bn() {
        for ch in [
            '\u{202A}', // LRE
            '\u{202B}', // RLE
            '\u{202D}', // LRO
            '\u{202E}', // RLO
            '\u{202C}', // PDF
            '\u{00AD}', // SOFT HYPHEN
            '\u{200B}', // ZERO WIDTH SPACE
            '\u{200C}', // ZERO WIDTH NON-JOINER
            '\u{200D}', // ZERO WIDTH JOINER
            '\u{2060}', // WORD JOINER
            '\u{FEFF}', // ZERO WIDTH NO-BREAK SPACE
        ] {
            assert!(removed_by_x9(ch), "U+{:04X} should be removed", ch as u32);
        }
    }

    #[test]
    fn x9_keeps_other_characters() {
        for ch in [
            'a', '1', ' ', '\n', 'א', '\u{2066}', // LRI - isolates are not removed by X9
            '\u{2069}', // PDI
        ] {
            assert!(!removed_by_x9(ch), "U+{:04X} should be kept", ch as u32);
        }
    }
}
