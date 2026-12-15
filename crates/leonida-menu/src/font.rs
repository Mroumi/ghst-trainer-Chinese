//! Glyphs as coverage bitmaps, and where they come from: a system font
//! rasterised at run time (`crate::gdi` on Windows; nothing of a font is
//! shipped), or the built-in 5x7 dot font, which needs nothing and is what
//! tests and other platforms get.
//!
//! Characters outside printable ASCII (notably Chinese) are rasterised on
//! demand through [`Raster`] and cached in the atlas, so the localized UI
//! shows real glyphs instead of `?`.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};

/// The faces the menu uses.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Face {
    /// The wordmark: a heavy sans (Segoe UI Black on Windows).
    Display,
    /// Row text and the search field.
    Body,
    /// Section bar, chips, hints (semibold).
    Bold,
}

/// One character's picture: `alpha` is `width * height` coverage bytes
/// (0 to 255); `left` and `top` place its top-left corner from the pen
/// position on the baseline (`top` upwards).
#[derive(Clone, Debug, Default)]
pub struct Glyph {
    pub width: u32,
    pub height: u32,
    pub left: i32,
    pub top: i32,
    pub advance: i32,
    pub alpha: Vec<u8>,
}

/// Rasterises a single character of a face at a pixel size. Implemented by
/// GDI on Windows; the dot font implements it for tests and other platforms.
pub trait Raster: Send + Sync {
    /// The coverage bitmap of `c`, or `None` if it cannot be drawn.
    fn glyph(&self, face: Face, px: u32, c: char) -> Option<Glyph>;
    /// Above and below the baseline, in pixels, for this face and size.
    fn metrics(&self, face: Face, px: u32) -> (i32, i32);
}

/// A face at one size: printable ASCII plus an on-demand cache for the rest.
#[derive(Clone)]
pub struct Atlas {
    /// Characters 32 to 126 (the fast path).
    pub glyphs: Vec<Glyph>,
    /// Above and below the baseline, in pixels.
    pub ascent: i32,
    pub descent: i32,
    /// On-demand glyphs (Chinese and other non-ASCII characters).
    extra: Arc<Mutex<HashMap<char, Option<Glyph>>>>,
    /// The raster source used for on-demand glyphs.
    raster: Option<Arc<dyn Raster>>,
    face: Face,
    px: u32,
}

impl std::fmt::Debug for Atlas {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Atlas")
            .field("glyphs", &self.glyphs.len())
            .field("ascent", &self.ascent)
            .field("descent", &self.descent)
            .field("extra", &self.extra.lock().map(|m| m.len()).unwrap_or(0))
            .finish()
    }
}

impl Default for Atlas {
    fn default() -> Self {
        Atlas {
            glyphs: Vec::new(),
            ascent: 0,
            descent: 0,
            extra: Arc::new(Mutex::new(HashMap::new())),
            raster: None,
            face: Face::Body,
            px: 0,
        }
    }
}

impl Atlas {
    /// Builds an atlas backed by `raster`, pre-filling printable ASCII.
    pub fn new(raster: Arc<dyn Raster>, face: Face, px: u32) -> Atlas {
        let mut glyphs = Vec::with_capacity(95);
        for c in 32u32..=126 {
            glyphs.push(
                raster
                    .glyph(face, px, char::from_u32(c).unwrap())
                    .unwrap_or_default(),
            );
        }
        let (ascent, descent) = raster.metrics(face, px);
        Atlas {
            glyphs,
            ascent,
            descent,
            extra: Arc::new(Mutex::new(HashMap::new())),
            raster: Some(raster),
            face,
            px,
        }
    }

    /// A plain atlas with only the ASCII glyphs given (for hand-built tests).
    pub fn plain(glyphs: Vec<Glyph>, ascent: i32, descent: i32) -> Atlas {
        Atlas {
            glyphs,
            ascent,
            descent,
            ..Atlas::default()
        }
    }

    /// The glyph of `c`; `?` for one that cannot be drawn.
    pub fn glyph(&self, c: char) -> Option<Glyph> {
        let at = |c: u32| {
            c.checked_sub(32)
                .and_then(|i| self.glyphs.get(i as usize))
                .cloned()
        };
        if let Some(g) = at(c as u32) {
            return Some(g);
        }
        let Some(raster) = self.raster.as_ref() else {
            return at(u32::from(b'?'));
        };
        // Non-ASCII: rasterise once and cache.
        let mut cache = match self.extra.lock() {
            Ok(m) => m,
            Err(e) => e.into_inner(),
        };
        if let Some(g) = cache.get(&c) {
            return g.clone().or_else(|| at(u32::from(b'?')));
        }
        let g = raster.glyph(self.face, self.px, c);
        cache.insert(c, g.clone());
        g.or_else(|| at(u32::from(b'?')))
    }

    /// How wide `text` is.
    pub fn measure(&self, text: &str) -> i32 {
        self.measure_tracking(text, 0)
    }

    /// How wide `text` is with `tracking` extra pixels between glyphs.
    pub fn measure_tracking(&self, text: &str, tracking: i32) -> i32 {
        let mut n = 0i32;
        let mut w = 0i32;
        for c in text.chars() {
            if let Some(g) = self.glyph(c) {
                if n > 0 {
                    w += tracking;
                }
                w += g.advance;
                n += 1;
            }
        }
        w
    }

    /// The height of a line: ascent and descent.
    pub fn height(&self) -> i32 {
        self.ascent + self.descent
    }
}

/// Makes atlases backed by a shared raster source.
pub trait FontSource: Send + Sync {
    /// Builds an atlas for `face` at `px` pixels of em height. The atlas keeps
    /// a handle to the source so non-ASCII characters (Chinese) can be
    /// rasterised on demand.
    fn atlas(&self, face: Face, px: u32) -> Atlas;
    /// The underlying raster, for building atlases directly.
    fn raster(&self) -> Arc<dyn Raster>;
}

/// The built-in dot font, scaled to whole dots; Display and Bold are the heavier face.
pub struct Dots;

impl Raster for Dots {
    fn glyph(&self, face: Face, px: u32, c: char) -> Option<Glyph> {
        if !c.is_ascii() {
            return None;
        }
        // Seven dots of letter and two below, in an em of ten.
        let dot = (px / 10).max(1);
        let bold = face != Face::Body;
        let rows = dots(c as u8);
        let extra = u32::from(bold);
        let (w, h) = ((5 + extra) * dot, 7 * dot);
        let mut alpha = vec![0u8; (w * h) as usize];
        for (y, row) in rows.iter().enumerate() {
            for x in 0..5u32 {
                if row >> (4 - x) & 1 == 0 {
                    continue;
                }
                for bx in 0..=extra {
                    for dy in 0..dot {
                        for dx in 0..dot {
                            let px = (x + bx) * dot + dx;
                            let py = y as u32 * dot + dy;
                            alpha[(py * w + px) as usize] = 255;
                        }
                    }
                }
            }
        }
        Some(Glyph {
            width: w,
            height: h,
            left: 0,
            top: 7 * dot as i32,
            advance: ((6 + extra) * dot) as i32,
            alpha,
        })
    }

    fn metrics(&self, _face: Face, px: u32) -> (i32, i32) {
        let dot = (px / 10).max(1);
        (8 * dot as i32, 2 * dot as i32)
    }
}

impl FontSource for Dots {
    fn atlas(&self, face: Face, px: u32) -> Atlas {
        Atlas::new(Arc::new(Dots), face, px)
    }

    fn raster(&self) -> Arc<dyn Raster> {
        Arc::new(Dots)
    }
}

/// Seven rows of five dots, the leftmost the highest bit; small letters
/// are drawn as capitals.
#[rustfmt::skip]
fn dots(c: u8) -> [u8; 7] {
    match c.to_ascii_uppercase() {
        b'0' => [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
        b'1' => [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
        b'2' => [0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111],
        b'3' => [0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110],
        b'4' => [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
        b'5' => [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
        b'6' => [0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
        b'7' => [0b11111, 0b00001, 0b00010, 0b00010, 0b00100, 0b00100, 0b00100],
        b'8' => [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
        b'9' => [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100],
        b'A' => [0b00100, 0b01010, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001],
        b'B' => [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
        b'C' => [0b01111, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b01111],
        b'D' => [0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110],
        b'E' => [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111],
        b'F' => [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000],
        b'G' => [0b01111, 0b10000, 0b10000, 0b10011, 0b10001, 0b10001, 0b01111],
        b'H' => [0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
        b'I' => [0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
        b'J' => [0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100],
        b'K' => [0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001],
        b'L' => [0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111],
        b'M' => [0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001],
        b'N' => [0b10001, 0b11001, 0b11001, 0b10101, 0b10011, 0b10011, 0b10001],
        b'O' => [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
        b'P' => [0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000],
        b'Q' => [0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101],
        b'R' => [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
        b'S' => [0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110],
        b'T' => [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
        b'U' => [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
        b'V' => [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
        b'W' => [0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001],
        b'X' => [0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001],
        b'Y' => [0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100],
        b'Z' => [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111],
        b'.' => [0, 0, 0, 0, 0, 0b01100, 0b01100],
        b',' => [0, 0, 0, 0, 0b01100, 0b00100, 0b01000],
        b':' => [0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0],
        b'/' => [0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000],
        b'-' => [0, 0, 0, 0b11111, 0, 0, 0],
        b'+' => [0, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0],
        b'<' => [0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010],
        b'>' => [0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000],
        b'(' => [0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010],
        b')' => [0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000],
        b'%' => [0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011],
        b'\'' => [0b00100, 0b00100, 0b01000, 0, 0, 0, 0],
        b'!' => [0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100],
        b'?' => [0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100],
        b'_' => [0, 0, 0, 0, 0, 0, 0b11111],
        b'=' => [0, 0, 0b11111, 0, 0b11111, 0, 0],
        b'"' => [0b01010, 0b01010, 0, 0, 0, 0, 0],
        b' ' => [0; 7],
        _ => [0b11111, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11111],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dots_cover_ascii_and_measure() {
        let a = Dots.atlas(Face::Body, 20);
        assert_eq!(a.glyphs.len(), 95);
        assert_eq!(a.measure("AB"), 2 * 12);
        assert_eq!(a.height(), 20);
        // A character it has no glyph for is drawn as `?`.
        assert_eq!(
            a.glyph('\u{e9}').unwrap().alpha,
            a.glyph('?').unwrap().alpha
        );
        // Bold is wider.
        assert!(Dots.atlas(Face::Bold, 20).measure("A") > a.measure("A"));
    }
}
