use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use unicode_bidi::{BidiInfo, Level};
use unicode_bidi_mirroring::get_mirrored;
use unicode_properties::{GeneralCategoryGroup, UnicodeGeneralCategory};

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

        let levels = bidi_info.reordered_levels(para, line.clone());

        // Group base characters with their following combining marks (L3),
        // keeping each cluster intact when reordering.
        let mut clusters: Vec<(usize, usize, Level)> = Vec::new();
        for (offset, ch) in text[line.clone()].char_indices() {
            let start = line.start + offset;
            let end = start + ch.len_utf8();
            if ch.general_category_group() == GeneralCategoryGroup::Mark {
                if let Some(cluster) = clusters.last_mut() {
                    cluster.1 = end;
                    continue;
                }
            }
            clusters.push((start, end, levels[start]));
        }

        // Apply L2 reordering and L4 mirroring per character cluster.
        let cluster_levels: Vec<Level> = clusters.iter().map(|&(_, _, level)| level).collect();
        for idx in BidiInfo::reorder_visual(&cluster_levels) {
            let (start, end, _) = clusters[idx];
            for (offset, ch) in text[start..end].char_indices() {
                if levels[start + offset].is_rtl() {
                    display.push(get_mirrored(ch).unwrap_or(ch));
                } else {
                    display.push(ch);
                }
            }
        }
    }
    // LRE, RLE, PDF, LRO and RLO affect ordering but not the display text.
    // Keep boundary neutrals such as joiners and the soft hyphen (issue #20).
    display.retain(|ch| !matches!(ch, '\u{202a}'..='\u{202e}'));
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
