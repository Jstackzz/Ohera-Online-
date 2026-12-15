//! One side's input words by frame.

/// The game's battle input word: direction as a numpad digit in the low nibble, six buttons
/// (0x10, 0x20, 0x40, 0x80, 0x1000, 0x2000), the touch action 1 to 5 in bits 8 to 10.
pub type Word = u16;

/// Nothing held: direction 5, no button.
pub const NEUTRAL: Word = 5;

/// The words of one side that are known for sure, from frame 0 on without a gap.
#[derive(Debug, Default, Clone)]
pub struct Line {
    known: Vec<Word>,
}

impl Line {
    /// How many frames are known: frames `0..have()`.
    pub fn have(&self) -> u32 {
        self.known.len() as u32
    }

    pub fn known(&self, frame: u32) -> Option<Word> {
        self.known.get(frame as usize).copied()
    }

    /// The word for a frame: the known one, or the guess for a frame not known yet, which is the
    /// last known word held on (what a player's hands most often do from one frame to the next).
    pub fn word(&self, frame: u32) -> Word {
        self.known(frame).unwrap_or_else(|| self.known.last().copied().unwrap_or(NEUTRAL))
    }

    /// Takes words for the frames from `start` on. The ones known already are skipped, and nothing is
    /// taken when they would leave a gap. Returns the first frame that became known, if any did.
    pub fn add(&mut self, start: u32, words: &[Word]) -> Option<u32> {
        let have = self.have();
        if start > have || start + words.len() as u32 <= have {
            return None;
        }
        self.known.extend_from_slice(&words[(have - start) as usize..]);
        Some(have)
    }

    pub fn push(&mut self, word: Word) {
        self.known.push(word);
    }

    /// Up to `most` known words from `from` on.
    pub fn from(&self, from: u32, most: usize) -> &[Word] {
        let from = (from as usize).min(self.known.len());
        &self.known[from..(from + most).min(self.known.len())]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_line_takes_words_in_any_overlap_and_guesses_the_last() {
        let mut line = Line::default();
        assert_eq!(line.word(3), NEUTRAL);
        assert_eq!(line.add(0, &[1, 2, 3]), Some(0));
        assert_eq!(line.add(1, &[2, 3]), None); // nothing new
        assert_eq!(line.add(5, &[9]), None); // a gap
        assert_eq!(line.add(2, &[3, 4, 6]), Some(3));
        assert_eq!(line.have(), 5);
        assert_eq!(line.word(4), 6);
        assert_eq!(line.word(40), 6); // held on
        assert_eq!(line.from(3, 8), &[4, 6]);
    }
}
