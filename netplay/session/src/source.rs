//! Input sources for tests: words a player might press, the same for a seed and a frame on any machine.

use crate::Word;

/// Scrambles 64 bits (splitmix64's finisher).
pub fn mix(mut x: u64) -> u64 {
    x = (x ^ (x >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    x ^ (x >> 31)
}

/// A player who mashes: a direction held for a few frames, buttons pressed and held in short bursts, now
/// and then a touch action. A pure function of the seed and the frame, so a frame run again or looked up
/// later gets the same word without any state.
#[derive(Debug, Clone, Copy)]
pub struct Mash {
    pub seed: u64,
}

impl Mash {
    pub fn new(seed: u64) -> Mash {
        Mash { seed }
    }

    pub fn word(&self, frame: u32) -> Word {
        let pick = |salt: u64, block: u32| mix(self.seed ^ salt.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ block as u64);
        // a direction for 12 frames: forward and back more often than the rest, neutral a third of the time
        let direction = match pick(1, frame / 12) % 12 {
            0..=3 => 5,
            4 | 5 => 6,
            6 | 7 => 4,
            8 => 2,
            9 => 8,
            10 => 3,
            _ => 1,
        } as Word;
        let mut word = direction;
        // each of the six buttons on its own rhythm, held 3 frames when pressed
        for (index, bit) in [0x10, 0x20, 0x40, 0x80, 0x1000, 0x2000].into_iter().enumerate() {
            if pick(10 + index as u64, frame / 3) % 5 == 0 {
                word |= bit;
            }
        }
        // a touch action (switch or assist) once in a while, for one frame
        let touch = pick(20, frame);
        if touch % 240 == 0 {
            word |= (1 + (touch >> 32) % 5) as Word * 0x100;
        }
        word
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mash_words_are_valid_and_differ_by_seed() {
        let (a, b) = (Mash::new(1), Mash::new(2));
        let mut same = 0;
        for frame in 0..5000 {
            let word = a.word(frame);
            assert!((1..=9).contains(&(word & 0xF)));
            assert_eq!(word & 0xC800, 0);
            assert!(((word >> 8) & 7) <= 5);
            assert_eq!(word, a.word(frame));
            same += (word == b.word(frame)) as u32;
        }
        assert!(same < 2500);
    }
}
