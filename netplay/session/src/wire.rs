//! What two peers send each other, as bytes: little endian, one message a datagram.

use crate::Word;

const MAGIC: u16 = 0x464F; // "OF"
const HELLO: u8 = 1;
const INPUT: u8 = 2;
const CHOICE: u8 = 3;
const LOADED: u8 = 4;

/// The most bytes a greeting carries about the match.
pub const MOST_ABOUT: usize = 200;

/// The most words one message carries; a peer sends every word the other has not confirmed, up to this.
pub const MOST_WORDS: usize = 48;
/// The most state hashes one message carries.
pub const MOST_HASHES: usize = 4;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Message {
    /// Before the first frame: which build I run, which side I play, a token both must agree on (a hash of
    /// the state both start from), and what this side brings to the match (its team, its settings: bytes
    /// the session hands on as they are).
    Hello { build: [u8; 16], side: u8, token: u64, about: Vec<u8> },
    /// After both greetings: this side has the fight loaded, and a hash of it both must agree on.
    Loaded { token: u64 },
    /// The running match. `epoch` counts matches of the session, `frame` is the next frame the sender
    /// will run, `ahead` how far it believes to be ahead of the other, `ack` how many of the other's
    /// words it has, `words` its own words for the frames from `start` on, `hashes` its state hashes
    /// (frame, hash of the state before that frame) for frames whose inputs are all confirmed.
    Input { epoch: u8, frame: u32, ahead: i8, ack: u32, start: u32, words: Vec<Word>, hashes: Vec<(u32, u64)> },
    /// After a match: 1 again, 2 leave.
    Choice { epoch: u8, choice: u8 },
}

pub fn encode(message: &Message) -> Vec<u8> {
    let mut out = MAGIC.to_le_bytes().to_vec();
    match message {
        Message::Hello { build, side, token, about } => {
            out.push(HELLO);
            out.extend_from_slice(build);
            out.push(*side);
            out.extend_from_slice(&token.to_le_bytes());
            let about = &about[..about.len().min(MOST_ABOUT)];
            out.push(about.len() as u8);
            out.extend_from_slice(about);
        }
        Message::Loaded { token } => {
            out.push(LOADED);
            out.extend_from_slice(&token.to_le_bytes());
        }
        Message::Input { epoch, frame, ahead, ack, start, words, hashes } => {
            out.push(INPUT);
            out.push(*epoch);
            out.extend_from_slice(&frame.to_le_bytes());
            out.push(*ahead as u8);
            out.extend_from_slice(&ack.to_le_bytes());
            out.extend_from_slice(&start.to_le_bytes());
            let words = &words[..words.len().min(MOST_WORDS)];
            out.push(words.len() as u8);
            for word in words {
                out.extend_from_slice(&word.to_le_bytes());
            }
            let hashes = &hashes[..hashes.len().min(MOST_HASHES)];
            out.push(hashes.len() as u8);
            for (frame, hash) in hashes {
                out.extend_from_slice(&frame.to_le_bytes());
                out.extend_from_slice(&hash.to_le_bytes());
            }
        }
        Message::Choice { epoch, choice } => {
            out.push(CHOICE);
            out.push(*epoch);
            out.push(*choice);
        }
    }
    out
}

struct Reader<'a>(&'a [u8]);

impl Reader<'_> {
    fn take<const N: usize>(&mut self) -> Option<[u8; N]> {
        let (head, rest) = self.0.split_first_chunk::<N>()?;
        self.0 = rest;
        Some(*head)
    }
    fn u8(&mut self) -> Option<u8> {
        self.take::<1>().map(|bytes| bytes[0])
    }
    fn u16(&mut self) -> Option<u16> {
        self.take().map(u16::from_le_bytes)
    }
    fn u32(&mut self) -> Option<u32> {
        self.take().map(u32::from_le_bytes)
    }
    fn u64(&mut self) -> Option<u64> {
        self.take().map(u64::from_le_bytes)
    }
}

/// None for anything that is not one of our messages, whole.
pub fn decode(bytes: &[u8]) -> Option<Message> {
    let mut reader = Reader(bytes);
    if reader.u16()? != MAGIC {
        return None;
    }
    let message = match reader.u8()? {
        HELLO => {
            let (build, side, token) = (reader.take()?, reader.u8()?, reader.u64()?);
            let count = reader.u8()? as usize;
            if count > MOST_ABOUT || reader.0.len() < count {
                return None;
            }
            let (about, rest) = reader.0.split_at(count);
            reader.0 = rest;
            Message::Hello { build, side, token, about: about.to_vec() }
        }
        LOADED => Message::Loaded { token: reader.u64()? },
        INPUT => {
            let (epoch, frame, ahead, ack, start) = (reader.u8()?, reader.u32()?, reader.u8()? as i8, reader.u32()?, reader.u32()?);
            let count = reader.u8()? as usize;
            if count > MOST_WORDS {
                return None;
            }
            let words = (0..count).map(|_| reader.u16()).collect::<Option<Vec<_>>>()?;
            let count = reader.u8()? as usize;
            if count > MOST_HASHES {
                return None;
            }
            let hashes = (0..count).map(|_| Some((reader.u32()?, reader.u64()?))).collect::<Option<Vec<_>>>()?;
            Message::Input { epoch, frame, ahead, ack, start, words, hashes }
        }
        CHOICE => Message::Choice { epoch: reader.u8()?, choice: reader.u8()? },
        _ => return None,
    };
    reader.0.is_empty().then_some(message)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn messages_come_back_as_sent_and_junk_does_not() {
        let messages = [
            Message::Hello { build: *b"0123456789abcdef", side: 1, token: 0xDEAD_BEEF_0BAD_F00D, about: vec![1, 2, 3, 0xFF] },
            Message::Hello { build: *b"0123456789abcdef", side: 0, token: 0, about: vec![] },
            Message::Loaded { token: 77 },
            Message::Input { epoch: 3, frame: 70000, ahead: -4, ack: 69990, start: 69995, words: vec![5, 0x1036, 0x2504], hashes: vec![(69990, 7), (69960, u64::MAX)] },
            Message::Input { epoch: 0, frame: 0, ahead: 0, ack: 0, start: 0, words: vec![], hashes: vec![] },
            Message::Choice { epoch: 9, choice: 2 },
        ];
        for message in messages {
            let bytes = encode(&message);
            assert_eq!(decode(&bytes), Some(message));
            assert_eq!(decode(&bytes[..bytes.len() - 1]), None);
            let mut longer = bytes.clone();
            longer.push(0);
            assert_eq!(decode(&longer), None);
        }
        assert_eq!(decode(b"hello there"), None);
        assert_eq!(decode(&[]), None);
    }
}
