//! Atlases from the fonts installed with Windows, rasterised by GDI at run
//! time (`GetGlyphOutlineW`, 65 levels of grey). Nothing of a font is in
//! the repository or the build: the faces are looked up by name on the
//! player's system, and GDI's font mapper substitutes one it has if a name
//! is missing.
//!
//! The Chinese UI needs a font with CJK coverage, so the faces fall back to
//! Microsoft YaHei (installed with Windows). Every glyph is rasterised with
//! a fresh memory DC, which keeps [`Gdi`] safe to share across threads.

use std::sync::Arc;

use windows_sys::Win32::Graphics::Gdi::{
    ANTIALIASED_QUALITY, CLIP_DEFAULT_PRECIS, CreateCompatibleDC, CreateFontW, DEFAULT_CHARSET,
    DEFAULT_PITCH, DeleteDC, DeleteObject, FIXED, FW_BLACK, FW_BOLD, FW_NORMAL, FW_SEMIBOLD,
    GGO_GRAY8_BITMAP, GLYPHMETRICS, GetGlyphOutlineW, GetTextMetricsW, MAT2, OUT_TT_PRECIS,
    SelectObject, TEXTMETRICW,
};

use crate::font::{Atlas, Face, FontSource, Glyph, Raster};

/// GDI's error return.
const GDI_ERROR: u32 = u32::MAX;

/// The faces by name: Segoe UI Black for the wordmark, Segoe UI / Semibold for the rows
/// (installed with Windows 10 and 11), then Microsoft YaHei which also covers Chinese.
pub struct Gdi;

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}

/// (name, weight) candidates for a face, in preference order.
fn candidates(face: Face) -> &'static [(&'static str, i32)] {
    match face {
        Face::Display => &[
            ("Segoe UI Black", FW_BLACK as i32),
            ("Microsoft YaHei", FW_BOLD as i32),
            ("Segoe UI", FW_BOLD as i32),
        ],
        Face::Body => &[("Segoe UI", FW_NORMAL as i32), ("Microsoft YaHei", FW_NORMAL as i32)],
        Face::Bold => &[
            ("Segoe UI Semibold", FW_SEMIBOLD as i32),
            ("Microsoft YaHei", FW_BOLD as i32),
            ("Segoe UI", FW_BOLD as i32),
        ],
    }
}

fn identity() -> MAT2 {
    MAT2 {
        eM11: FIXED { fract: 0, value: 1 },
        eM12: FIXED { fract: 0, value: 0 },
        eM21: FIXED { fract: 0, value: 0 },
        eM22: FIXED { fract: 0, value: 1 },
    }
}

impl Raster for Gdi {
    fn glyph(&self, face: Face, px: u32, c: char) -> Option<Glyph> {
        // A space has no outline but has an advance; handle it from metrics.
        let code = u32::from(c);
        let identity = identity();
        // SAFETY: plain GDI object creation and queries on a memory DC of our
        // own; every buffer is as large as GDI said; all objects are freed.
        unsafe {
            let dc = CreateCompatibleDC(std::ptr::null_mut());
            if dc.is_null() {
                return None;
            }
            let mut chosen: Option<usize> = None;
            for (i, &(name, weight)) in candidates(face).iter().enumerate() {
                let name = wide(name);
                let font = CreateFontW(
                    -(px as i32),
                    0,
                    0,
                    0,
                    weight,
                    0,
                    0,
                    0,
                    DEFAULT_CHARSET as u32,
                    OUT_TT_PRECIS as u32,
                    CLIP_DEFAULT_PRECIS as u32,
                    ANTIALIASED_QUALITY as u32,
                    DEFAULT_PITCH as u32,
                    name.as_ptr(),
                );
                if font.is_null() {
                    continue;
                }
                let old = SelectObject(dc, font);
                let mut gm: GLYPHMETRICS = std::mem::zeroed();
                let size = GetGlyphOutlineW(
                    dc,
                    code,
                    GGO_GRAY8_BITMAP,
                    &mut gm,
                    0,
                    std::ptr::null_mut(),
                    &identity,
                );
                SelectObject(dc, old);
                // GDI_ERROR means the face has no glyph for this char; try the next.
                if size != GDI_ERROR {
                    chosen = Some(i);
                    break;
                }
                DeleteObject(font);
            }
            let Some(i) = chosen else {
                DeleteDC(dc);
                return None;
            };
            let name = wide(candidates(face)[i].0);
            let weight = candidates(face)[i].1;
            let font = CreateFontW(
                -(px as i32),
                0,
                0,
                0,
                weight,
                0,
                0,
                0,
                DEFAULT_CHARSET as u32,
                OUT_TT_PRECIS as u32,
                CLIP_DEFAULT_PRECIS as u32,
                ANTIALIASED_QUALITY as u32,
                DEFAULT_PITCH as u32,
                name.as_ptr(),
            );
            if font.is_null() {
                DeleteDC(dc);
                return None;
            }
            let old = SelectObject(dc, font);
            let mut gm: GLYPHMETRICS = std::mem::zeroed();
            let size = GetGlyphOutlineW(
                dc,
                code,
                GGO_GRAY8_BITMAP,
                &mut gm,
                0,
                std::ptr::null_mut(),
                &identity,
            );
            let (w, h) = (gm.gmBlackBoxX, gm.gmBlackBoxY);
            let mut alpha = Vec::new();
            if size != GDI_ERROR && size > 0 && w > 0 && h > 0 {
                let mut raw = vec![0u8; size as usize];
                GetGlyphOutlineW(
                    dc,
                    code,
                    GGO_GRAY8_BITMAP,
                    &mut gm,
                    size,
                    raw.as_mut_ptr().cast(),
                    &identity,
                );
                // Rows of one byte a pixel, 0 to 64, each padded to four bytes.
                let pitch = (w as usize).next_multiple_of(4);
                alpha = (0..h as usize)
                    .flat_map(|y| {
                        raw[y * pitch..y * pitch + w as usize]
                            .iter()
                            .map(|&v| (u32::from(v.min(64)) * 255 / 64) as u8)
                    })
                    .collect();
            }
            let blank = alpha.is_empty();
            let glyph = Glyph {
                width: if blank { 0 } else { w },
                height: if blank { 0 } else { h },
                left: gm.gmptGlyphOrigin.x,
                top: gm.gmptGlyphOrigin.y,
                advance: i32::from(gm.gmCellIncX),
                alpha,
            };
            SelectObject(dc, old);
            DeleteObject(font);
            DeleteDC(dc);
            Some(glyph)
        }
    }

    fn metrics(&self, face: Face, px: u32) -> (i32, i32) {
        // SAFETY: our own memory DC, font selected then restored, all freed.
        unsafe {
            let dc = CreateCompatibleDC(std::ptr::null_mut());
            if dc.is_null() {
                return (px as i32, 0);
            }
            let name = wide(candidates(face)[0].0);
            let font = CreateFontW(
                -(px as i32),
                0,
                0,
                0,
                candidates(face)[0].1,
                0,
                0,
                0,
                DEFAULT_CHARSET as u32,
                OUT_TT_PRECIS as u32,
                CLIP_DEFAULT_PRECIS as u32,
                ANTIALIASED_QUALITY as u32,
                DEFAULT_PITCH as u32,
                name.as_ptr(),
            );
            if font.is_null() {
                DeleteDC(dc);
                return (px as i32, 0);
            }
            let old = SelectObject(dc, font);
            let mut m: TEXTMETRICW = std::mem::zeroed();
            GetTextMetricsW(dc, &mut m);
            SelectObject(dc, old);
            DeleteObject(font);
            DeleteDC(dc);
            (m.tmAscent, m.tmDescent)
        }
    }
}

impl FontSource for Gdi {
    fn atlas(&self, face: Face, px: u32) -> Atlas {
        Atlas::new(Arc::new(Gdi), face, px)
    }

    fn raster(&self) -> Arc<dyn Raster> {
        Arc::new(Gdi)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn system_fonts_give_glyphs() {
        let a = Gdi.atlas(Face::Body, 22);
        assert_eq!(a.glyphs.len(), 95);
        let g = a.glyph('W').unwrap();
        assert!(g.width > 4 && g.height > 4 && g.alpha.contains(&255));
        assert!(a.measure("Leonida") > 40);
        assert!(a.glyph(' ').unwrap().advance > 0);
    }

    #[test]
    fn chinese_glyphs_are_rasterised_on_demand() {
        let a = Gdi.atlas(Face::Body, 22);
        let g = a.glyph('中').expect("YaHei has a glyph for 中");
        assert!(g.width > 4 && g.height > 4 && !g.alpha.is_empty());
        // Cached: the second call returns the same dimensions.
        let g2 = a.glyph('中').unwrap();
        assert_eq!((g.width, g.height), (g2.width, g2.height));
    }
}
