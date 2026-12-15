//! One side of a match: runs the game ahead on guesses, goes back when a guess was wrong.

use std::collections::{BTreeMap, VecDeque};

use crate::wire::{self, Message, MOST_HASHES, MOST_WORDS};
use crate::{Line, Transport, Word, NEUTRAL};

/// What the session needs of the thing it drives. A checkpoint is the state between two frames; the game
/// keeps at least `Config::window + 1` of them.
pub trait Game {
    /// Keeps the state as it stands now.
    fn checkpoint(&mut self);
    /// Puts the state back to the checkpoint `frames` before the newest one, which becomes the newest.
    fn rewind(&mut self, frames: u32);
    /// Runs one frame with these words, `[side 0, side 1]`. `again` says this frame ran before with other
    /// words and was shown and heard then.
    fn run(&mut self, frame: u32, words: [Word; 2], again: bool);
    /// A hash of the state as it stands now, the same on both peers when they agree.
    fn hash(&mut self) -> u64;
}

#[derive(Debug, Clone)]
pub struct Config {
    /// The side the local player plays, 0 or 1.
    pub local: usize,
    /// Frames between a press and the frame it counts in. The same on both sides or not, as each likes.
    pub delay: u32,
    /// The most frames run on guesses, which is the most frames a correction goes back.
    pub window: u32,
    /// A state hash every this many frames.
    pub hash_every: u32,
    /// The greeting before the match. None: no greeting, the match starts at once.
    pub hello: Option<Greeting>,
}

/// What a side says before the match: its build, a token for the state both start from, and what it brings
/// to the match (handed to the other side's host as it is).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Greeting {
    pub build: [u8; 16],
    pub token: u64,
    pub about: Vec<u8>,
}

impl Default for Config {
    fn default() -> Config {
        Config { local: 0, delay: 2, window: 8, hash_every: 30, hello: None }
    }
}

/// The two peers computed different states for a frame whose inputs both knew.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Desync {
    pub frame: u32,
    pub ours: u64,
    pub theirs: u64,
}

#[derive(Debug, Default, Clone)]
pub struct Stats {
    /// calls of [`Peer::tick`]
    pub ticks: u64,
    /// ticks that ran no frame: the greeting, the window being full, being ahead of the other side
    pub greeting: u64,
    pub waits_window: u64,
    pub waits_ahead: u64,
    /// times it went back, the frames run again in all, the most in one go
    pub rollbacks: u64,
    pub frames_again: u64,
    pub longest: u32,
    /// frames that ran on a guess, and the guesses that were right
    pub guessed: u64,
    pub guessed_right: u64,
    pub sent: u64,
    pub received: u64,
    /// state hashes compared with the other side's
    pub compared: u64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Tick {
    /// The current frame ran, after `again` earlier frames were run again.
    Ran { again: u32 },
    /// No frame ran this time.
    Waited,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Phase {
    /// greeting sent, the other side's not in yet
    Hello,
    /// both greetings in: each host loads the fight and says so with [`Peer::loaded`]
    Load,
    Play,
}

pub struct Peer {
    pub config: Config,
    epoch: u8,
    phase: Phase,
    /// the next frame to run
    frame: u32,
    lines: [Line; 2],
    /// what the game was given, by frame
    used: Vec<[Word; 2]>,
    /// the first frame that ran on a wrong guess and has not been run again yet
    wrong: Option<u32>,
    started: bool,
    /// how many local words the other side has
    acked: u32,
    their_frame: u32,
    their_ahead: i32,
    heard: Option<u64>,
    /// time sync: the lead over the other side summed over the ticks of a stretch, and the waits it came to
    lead_sum: i64,
    lead_ticks: u32,
    owed: u32,
    /// hashes of the state before a frame: not final yet, final (the last few to send), and the other side's
    mine: BTreeMap<u32, u64>,
    final_up_to: u32,
    finals: VecDeque<(u32, u64)>,
    ours: BTreeMap<u32, u64>,
    theirs: BTreeMap<u32, u64>,
    /// every final hash of this match, for whoever writes them down
    pub hashes: Vec<(u32, u64)>,
    pub desync: Option<Desync>,
    /// why the other side's greeting was not accepted
    pub refused: Option<String>,
    /// what the other side's greeting said about the match, once it is in
    pub their_about: Option<Vec<u8>>,
    my_loaded: Option<u64>,
    their_loaded: Option<u64>,
    /// an input message of the other side came in: it has all of the greeting
    heard_input: bool,
    my_choice: u8,
    their_choice: u8,
    pub stats: Stats,
}

impl Peer {
    pub fn new(config: Config) -> Peer {
        let mut peer = Peer {
            phase: if config.hello.is_some() { Phase::Hello } else { Phase::Play },
            config,
            epoch: 0,
            frame: 0,
            lines: Default::default(),
            used: Vec::new(),
            wrong: None,
            started: false,
            acked: 0,
            their_frame: 0,
            their_ahead: 0,
            heard: None,
            lead_sum: 0,
            lead_ticks: 0,
            owed: 0,
            mine: BTreeMap::new(),
            final_up_to: 0,
            finals: VecDeque::new(),
            ours: BTreeMap::new(),
            theirs: BTreeMap::new(),
            hashes: Vec::new(),
            desync: None,
            refused: None,
            their_about: None,
            my_loaded: None,
            their_loaded: None,
            heard_input: false,
            my_choice: 0,
            their_choice: 0,
            stats: Stats::default(),
        };
        peer.prefill();
        peer
    }

    /// the frames before the first press can count are neutral
    fn prefill(&mut self) {
        for _ in 0..self.config.delay {
            self.lines[self.config.local].push(NEUTRAL);
        }
    }

    fn remote(&self) -> usize {
        1 - self.config.local
    }

    /// The next frame to run.
    pub fn frame(&self) -> u32 {
        self.frame
    }

    /// Which match of the session this is, from 0.
    pub fn epoch(&self) -> u8 {
        self.epoch
    }

    /// Frames `0..confirmed()` have both sides' real words.
    pub fn confirmed(&self) -> u32 {
        self.lines[0].have().min(self.lines[1].have())
    }

    /// The real words of a confirmed frame.
    pub fn words_of(&self, frame: u32) -> Option<[Word; 2]> {
        Some([self.lines[0].known(frame)?, self.lines[1].known(frame)?])
    }

    /// True once the other side has been heard in this session.
    pub fn connected(&self) -> bool {
        self.phase == Phase::Play && self.heard.is_some()
    }

    /// Both greetings are in and agree: the host loads the fight now and calls [`Peer::loaded`].
    pub fn loading(&self) -> bool {
        self.phase == Phase::Load
    }

    /// The match runs (the greeting, if there is one, is done).
    pub fn playing(&self) -> bool {
        self.phase == Phase::Play
    }

    /// The host has the fight loaded; `token` is a hash of it that must be the same on both sides.
    pub fn loaded(&mut self, token: u64) {
        self.my_loaded = Some(token);
    }

    /// Milliseconds since the other side was last heard, None before the first time.
    pub fn silence(&self, now: u64) -> Option<u64> {
        self.heard.map(|heard| now.saturating_sub(heard))
    }

    /// What the game gets for a frame: known words, and a guess where the other side's is not there yet.
    fn words(&self, frame: u32) -> [Word; 2] {
        [self.lines[0].word(frame), self.lines[1].word(frame)]
    }

    fn receive<T: Transport>(&mut self, link: &mut T, now: u64) {
        while let Some(bytes) = link.receive(now) {
            let Some(message) = wire::decode(&bytes) else { continue };
            self.stats.received += 1;
            self.heard = Some(now);
            match message {
                Message::Hello { build, side, token, about } => {
                    if let Some(Greeting { build: my_build, token: my_token, .. }) = self.config.hello.clone() {
                        if build != my_build {
                            self.refused = Some(format!(
                                "the other player's game is another build ({}, this one is {}): both need the same version of Ohera Online",
                                String::from_utf8_lossy(&build),
                                String::from_utf8_lossy(&my_build)
                            ));
                        } else if token != my_token {
                            // what it says of itself is kept: the host can tell from it what differs
                            self.their_about = Some(about.clone());
                            self.refused = Some("the other side starts from another state or other settings".into());
                        } else if side as usize == self.config.local {
                            self.refused = Some(format!("both sides want to be player {}", side + 1));
                        }
                    }
                    if self.refused.is_none() && self.phase == Phase::Hello {
                        self.their_about = Some(about);
                        self.phase = Phase::Load;
                    }
                }
                Message::Loaded { token } => self.their_loaded = Some(token),
                // an input message before this side plays waits for its next sending: the words in it come again
                Message::Input { epoch, frame, ahead, ack, start, words, hashes } if epoch == self.epoch && self.phase == Phase::Play => {
                    self.heard_input = true;
                    self.acked = self.acked.max(ack.min(self.lines[self.config.local].have()));
                    if frame >= self.their_frame {
                        self.their_frame = frame;
                        self.their_ahead = ahead as i32;
                    }
                    let remote = self.remote();
                    if let Some(first) = self.lines[remote].add(start, &words) {
                        // the frames that already ran on a guess: was it right
                        for frame in first..self.lines[remote].have().min(self.frame) {
                            let right = self.used[frame as usize][remote] == self.lines[remote].word(frame);
                            self.stats.guessed_right += right as u64;
                            if !right && self.wrong.is_none_or(|wrong| frame < wrong) {
                                self.wrong = Some(frame);
                            }
                        }
                    }
                    for (frame, hash) in hashes {
                        if frame >= self.final_up_to.saturating_sub(4096) {
                            self.theirs.insert(frame, hash);
                        }
                    }
                    self.compare();
                }
                // it is in the next match already: only "again" from both gets it there
                Message::Input { epoch, .. } if epoch == self.epoch.wrapping_add(1) => self.their_choice = 1,
                Message::Choice { epoch, choice } if epoch == self.epoch => self.their_choice = choice,
                _ => {}
            }
        }
    }

    fn send<T: Transport>(&mut self, link: &mut T, now: u64) {
        // the greeting goes on until the other side shows, by playing, that it has all of it
        if let Some(Greeting { build, token, about }) = self.config.hello.clone().filter(|_| !self.heard_input) {
            link.send(now, &wire::encode(&Message::Hello { build, side: self.config.local as u8, token, about }));
            if let Some(token) = self.my_loaded.filter(|_| self.phase != Phase::Hello) {
                link.send(now, &wire::encode(&Message::Loaded { token }));
            }
            self.stats.sent += 1;
            if self.phase != Phase::Play {
                return;
            }
        }
        let message = Message::Input {
            epoch: self.epoch,
            frame: self.frame,
            ahead: self.ahead().clamp(-127, 127) as i8,
            ack: self.lines[self.remote()].have(),
            start: self.acked,
            words: self.lines[self.config.local].from(self.acked, MOST_WORDS).to_vec(),
            hashes: self.finals.iter().rev().take(MOST_HASHES).copied().collect(),
        };
        link.send(now, &wire::encode(&message));
        self.stats.sent += 1;
        if self.my_choice != 0 {
            link.send(now, &wire::encode(&Message::Choice { epoch: self.epoch, choice: self.my_choice }));
        }
    }

    /// How far this side is ahead of where it last heard the other to be. With the same lag both ways both
    /// sides see the same number when they run level.
    fn ahead(&self) -> i32 {
        self.frame as i32 - self.their_frame as i32
    }

    /// Is this side ahead of the other: then it lets a tick pass now and then, so both guess equally much.
    /// One late datagram makes a side look ahead for a moment, so the lead is averaged over a stretch of ticks
    /// before anything is done about it, and what it comes to is paid off a tick at a time.
    fn too_far_ahead(&mut self) -> bool {
        const STRETCH: u32 = 40;
        if self.heard.is_none() {
            return false;
        }
        // each side sees the other late by the lag: half the difference of the two views is the lead
        self.lead_sum += (self.ahead() - self.their_ahead) as i64;
        self.lead_ticks += 1;
        if self.lead_ticks == STRETCH {
            let lead = self.lead_sum as f64 / (2.0 * STRETCH as f64);
            self.owed = if lead >= 0.75 { lead.round() as u32 } else { 0 };
            self.lead_sum = 0;
            self.lead_ticks = 0;
        }
        if self.owed > 0 && self.lead_ticks % 4 == 1 {
            self.owed -= 1;
            return true;
        }
        false
    }

    /// Before the match: hears and sends the greeting and runs nothing. True once the match can start
    /// (both greetings in and agreed, both sides loaded the same fight).
    pub fn greet<T: Transport>(&mut self, link: &mut T, now: u64) -> bool {
        if self.phase == Phase::Play {
            return true;
        }
        self.receive(link, now);
        self.agree_on_the_fight();
        self.stats.greeting += 1;
        self.send(link, now);
        self.phase == Phase::Play
    }

    fn agree_on_the_fight(&mut self) {
        if self.phase == Phase::Load && self.refused.is_none() {
            if let (Some(mine), Some(theirs)) = (self.my_loaded, self.their_loaded) {
                if mine == theirs {
                    self.phase = Phase::Play;
                } else {
                    self.refused = Some("the two sides loaded different fights".into());
                }
            }
        }
    }

    /// One call a displayed frame: hears the other side, hands out the local word, and runs the game one
    /// frame further unless it has to wait. `local` is what the local player holds now; `now` in ms.
    pub fn tick<G: Game, T: Transport>(&mut self, game: &mut G, link: &mut T, local: Word, now: u64) -> Tick {
        self.stats.ticks += 1;
        self.receive(link, now);
        self.agree_on_the_fight();
        if self.phase != Phase::Play {
            self.stats.greeting += 1;
            self.send(link, now);
            return Tick::Waited;
        }
        let remote = self.remote();
        // a frame run now could have to be run again from the first frame the other side's word is missing
        // for: never more than `window` frames back
        if self.frame >= self.lines[remote].have() + self.config.window {
            self.stats.waits_window += 1;
            self.send(link, now);
            return Tick::Waited;
        }
        if self.too_far_ahead() {
            self.stats.waits_ahead += 1;
            self.send(link, now);
            return Tick::Waited;
        }
        self.lines[self.config.local].push(local); // counts in frame `frame + delay`
        self.send(link, now);
        if !self.started {
            game.checkpoint();
            self.started = true;
        }
        let mut again = 0;
        if let Some(from) = self.wrong.take() {
            again = self.frame - from;
            game.rewind(again);
            for frame in from..self.frame {
                let words = self.words(frame);
                self.used[frame as usize] = words;
                self.note_hash(game, frame);
                game.run(frame, words, true);
                game.checkpoint();
            }
            self.stats.rollbacks += 1;
            self.stats.frames_again += again as u64;
            self.stats.longest = self.stats.longest.max(again);
        }
        let words = self.words(self.frame);
        self.stats.guessed += (self.frame >= self.lines[remote].have()) as u64;
        self.used.push(words);
        self.note_hash(game, self.frame);
        game.run(self.frame, words, false);
        game.checkpoint();
        self.frame += 1;
        self.settle();
        Tick::Ran { again }
    }

    fn note_hash<G: Game>(&mut self, game: &mut G, frame: u32) {
        if self.config.hash_every != 0 && frame % self.config.hash_every == 0 && frame >= self.final_up_to {
            self.mine.insert(frame, game.hash());
        }
    }

    /// Hashes of frames whose inputs are all known now and that ran on them are final: out they go.
    fn settle(&mut self) {
        let limit = self.confirmed().min(self.frame - 1);
        while let Some((&frame, &hash)) = self.mine.first_key_value() {
            if frame > limit {
                break;
            }
            self.mine.remove(&frame);
            self.final_up_to = frame + 1;
            self.hashes.push((frame, hash));
            self.finals.push_back((frame, hash));
            if self.finals.len() > MOST_HASHES {
                self.finals.pop_front();
            }
            self.ours.insert(frame, hash);
        }
        self.compare();
    }

    fn compare(&mut self) {
        let frames: Vec<u32> = self.ours.keys().filter(|frame| self.theirs.contains_key(frame)).copied().collect();
        for frame in frames {
            let (ours, theirs) = (self.ours.remove(&frame).unwrap(), self.theirs.remove(&frame).unwrap());
            self.stats.compared += 1;
            if ours != theirs && self.desync.is_none() {
                self.desync = Some(Desync { frame, ours, theirs });
            }
        }
        // what will never meet its other half (lost for good) does not pile up
        while self.ours.len() > 64 {
            self.ours.pop_first();
        }
        while self.theirs.len() > 64 {
            self.theirs.pop_first();
        }
    }

    /// After a match: 1 for another one, 2 to leave. Sent to the other side with every tick from now on.
    pub fn choose(&mut self, choice: u8) {
        self.my_choice = choice;
    }

    /// After the host stopped ticking (the session is over for it): hears, and says once more what it said
    /// last, its choice included, so the other side learns of the end even when the last datagrams got lost.
    /// A host that ends the session in the middle of a match says `choose(2)` first.
    pub fn farewell<T: Transport>(&mut self, link: &mut T, now: u64) {
        self.receive(link, now);
        self.send(link, now);
    }

    /// What the other side chose after this match: 0 nothing yet, 1 another one, 2 to leave. A 2 in the
    /// middle of a match: the other side ended the session.
    pub fn their_choice(&self) -> u8 {
        self.their_choice
    }

    /// What both chose, once both did: 1 when both want another match, 2 otherwise.
    pub fn decision(&self) -> Option<u8> {
        (self.my_choice != 0 && self.their_choice != 0).then(|| if self.my_choice == 1 && self.their_choice == 1 { 1 } else { 2 })
    }

    /// The next match of the session: frames start at 0 again, the game is at its start state.
    pub fn next_match(&mut self) {
        self.epoch = self.epoch.wrapping_add(1);
        self.frame = 0;
        self.lines = Default::default();
        self.used.clear();
        self.wrong = None;
        self.started = false;
        self.acked = 0;
        self.their_frame = 0;
        self.their_ahead = 0;
        self.lead_sum = 0;
        self.lead_ticks = 0;
        self.owed = 0;
        self.mine.clear();
        self.final_up_to = 0;
        self.finals.clear();
        self.ours.clear();
        self.theirs.clear();
        self.hashes.clear();
        self.my_choice = 0;
        self.their_choice = 0;
        self.prefill();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::source::mix;
    use crate::transport::{pipe, Lag, Pipe};
    use crate::Mash;

    /// A game whose state is a hash of every word it was ever given, in order: any wrong word, any frame
    /// run twice or skipped, shows in every state after.
    #[derive(Default)]
    struct Toy {
        state: u64,
        kept: Vec<u64>,
        frame: u32,
        ran: u64,
        shown_again: u64,
    }

    impl Toy {
        fn step(state: u64, words: [Word; 2]) -> u64 {
            mix(state ^ (words[0] as u64) << 16 ^ words[1] as u64)
        }
    }

    impl Game for Toy {
        fn checkpoint(&mut self) {
            self.kept.push(self.state);
        }
        fn rewind(&mut self, frames: u32) {
            assert!((frames as usize) < self.kept.len(), "going back {frames} with {} kept", self.kept.len());
            self.kept.truncate(self.kept.len() - frames as usize);
            self.state = *self.kept.last().unwrap();
            self.frame -= frames;
        }
        fn run(&mut self, frame: u32, words: [Word; 2], again: bool) {
            assert_eq!(frame, self.frame, "frames out of order");
            self.state = Toy::step(self.state, words);
            self.frame += 1;
            self.ran += 1;
            self.shown_again += again as u64;
            // only what a correction can reach is kept
            if self.kept.len() > 64 {
                self.kept.drain(..self.kept.len() - 64);
            }
        }
        fn hash(&mut self) -> u64 {
            self.state
        }
    }

    struct Table {
        peers: [Peer; 2],
        games: [Toy; 2],
        links: [Lag<Pipe>; 2],
        sources: [Mash; 2],
        /// what each side says its loaded fight hashes to, and how many ticks its loading takes
        fights: [(u64, u32); 2],
        loading: [u32; 2],
    }

    impl Table {
        fn new(delay: u64, jitter: u64, loss: u32, configs: [Config; 2]) -> Table {
            let (a, b) = pipe();
            Table {
                peers: configs.map(Peer::new),
                games: Default::default(),
                links: [Lag::new(a, delay, jitter, loss, 11), Lag::new(b, delay, jitter, loss, 12)],
                sources: [Mash::new(101), Mash::new(202)],
                fights: [(9, 5), (9, 40)],
                loading: [0; 2],
            }
        }

        /// both peers tick `ticks` times, side `late` only every time `slow` says so (a slower machine)
        fn run(&mut self, ticks: u64, slow: impl Fn(u64) -> bool) {
            for tick in 0..ticks {
                let now = tick * 1000 / 60;
                for side in 0..2 {
                    if side == 1 && slow(tick) {
                        continue;
                    }
                    if self.peers[side].loading() {
                        self.loading[side] += 1;
                        if self.loading[side] == self.fights[side].1 {
                            self.peers[side].loaded(self.fights[side].0);
                        }
                    }
                    let word = self.sources[side].word(self.peers[side].frame() + self.peers[side].config.delay);
                    self.peers[side].tick(&mut self.games[side], &mut self.links[side], word, now);
                }
            }
        }

        /// the state before every frame when the confirmed words are played straight, one after the other,
        /// by the side that knows more of them
        fn straight(&self) -> Vec<u64> {
            let knows = if self.peers[0].confirmed() >= self.peers[1].confirmed() { &self.peers[0] } else { &self.peers[1] };
            let mut state = 0;
            let mut before = vec![state];
            for frame in 0..knows.confirmed() {
                state = Toy::step(state, knows.words_of(frame).unwrap());
                before.push(state);
            }
            before
        }

        fn check(&self) {
            let confirmed = self.peers[0].confirmed().min(self.peers[1].confirmed());
            assert!(confirmed > 0);
            let straight = self.straight();
            for side in 0..2 {
                let peer = &self.peers[side];
                assert_eq!(peer.desync, None, "side {side}");
                assert_eq!(peer.refused, None);
                assert!(!peer.hashes.is_empty());
                for &(frame, hash) in &peer.hashes {
                    assert_eq!(hash, straight[frame as usize], "side {side}, the state before frame {frame}");
                }
                // each side's own words are the source's, shifted by its delay
                for frame in 0..confirmed {
                    let word = peer.words_of(frame).unwrap()[side];
                    let expected = if frame < peer.config.delay { NEUTRAL } else { self.sources[side].word(frame) };
                    assert_eq!(word, expected, "side {side} frame {frame}");
                    assert_eq!(self.peers[1 - side].words_of(frame).unwrap()[side], word);
                }
                assert!(peer.stats.longest <= peer.config.window);
            }
        }
    }

    fn sides(a: Config) -> [Config; 2] {
        let b = Config { local: 1, ..a.clone() };
        [a, b]
    }

    #[test]
    fn a_perfect_line_needs_no_guess_with_enough_delay() {
        let mut table = Table::new(0, 0, 0, sides(Config { delay: 2, hash_every: 1, ..Config::default() }));
        table.run(600, |_| false);
        table.check();
        for peer in &table.peers {
            assert_eq!(peer.stats.rollbacks, 0);
            assert!(peer.frame() >= 598);
            assert!(peer.stats.compared > 500);
        }
    }

    #[test]
    fn lag_makes_guesses_and_wrong_ones_get_run_again() {
        // 60 ms each way is 3.6 frames: with a delay of 1 frame about 3 frames run on guesses
        let mut table = Table::new(60, 0, 0, sides(Config { delay: 1, hash_every: 1, ..Config::default() }));
        table.run(3000, |_| false);
        table.check();
        for (peer, game) in table.peers.iter().zip(&table.games) {
            assert!(peer.frame() > 2900, "{:?}", peer.stats);
            assert!(peer.stats.rollbacks > 100, "{:?}", peer.stats);
            assert!(peer.stats.longest >= 3 && peer.stats.longest <= 5, "{:?}", peer.stats);
            assert_eq!(game.shown_again, peer.stats.frames_again);
            assert!(peer.stats.compared > 2000, "{:?}", peer.stats);
        }
    }

    #[test]
    fn jitter_and_loss_end_in_the_same_state() {
        for (delay, jitter, loss) in [(30, 25, 50), (80, 40, 150), (120, 60, 300), (10, 10, 600)] {
            let mut table = Table::new(delay, jitter, loss, sides(Config { delay: 2, hash_every: 1, ..Config::default() }));
            table.run(4000, |_| false);
            table.check();
            for peer in &table.peers {
                assert!(peer.frame() > 1500, "{delay} {jitter} {loss}: {:?}", peer.stats);
                assert!(peer.stats.rollbacks > 50, "{delay} {jitter} {loss}: {:?}", peer.stats);
                // two sides at the same speed: a late datagram now and then must not make either wait for the other
                assert!(peer.stats.waits_ahead * 50 < peer.stats.ticks, "{delay} {jitter} {loss}: {:?}", peer.stats);
            }
        }
    }

    #[test]
    fn a_dead_line_stops_at_the_window_and_goes_on_when_it_is_back() {
        let mut table = Table::new(20, 0, 0, sides(Config { delay: 2, hash_every: 1, ..Config::default() }));
        table.run(300, |_| false);
        let before = table.peers[0].frame();
        table.links.iter_mut().for_each(|link| link.loss = 1000);
        table.run(300, |_| false);
        for peer in &table.peers {
            assert!(peer.frame() <= before + peer.config.window + 4, "{} after {before}", peer.frame());
            assert!(peer.stats.waits_window > 250);
        }
        table.links.iter_mut().for_each(|link| link.loss = 0);
        table.run(300, |_| false);
        table.check();
        assert!(table.peers[0].frame() > before + 250);
    }

    #[test]
    fn a_slower_side_makes_the_other_wait_and_not_guess_everything() {
        // side 1 misses every 20th tick: side 0 has to let ticks pass too, or it would run ahead until the window is full
        let mut table = Table::new(40, 5, 0, sides(Config { delay: 2, hash_every: 1, ..Config::default() }));
        table.run(6000, |tick| tick % 20 == 0);
        table.check();
        let (fast, slow) = (&table.peers[0], &table.peers[1]);
        assert!(fast.frame().abs_diff(slow.frame()) <= 6, "{} and {}", fast.frame(), slow.frame());
        assert!(fast.stats.waits_ahead > 200, "{:?}", fast.stats);
        assert!(fast.stats.waits_window < 50, "{:?}", fast.stats);
    }

    #[test]
    fn a_greeting_comes_first_and_a_wrong_one_is_refused() {
        let hello = |token| Some(Greeting { build: *b"0123456789abcdef", token, about: vec![token as u8] });
        let mut table = Table::new(50, 20, 300, sides(Config { hash_every: 1, hello: hello(5), ..Config::default() }));
        table.run(1200, |_| false);
        table.check();
        assert!(table.peers.iter().all(|peer| peer.connected() && peer.stats.greeting > 0 && peer.frame() > 500));

        let configs = [Config { hello: hello(5), ..Config::default() }, Config { local: 1, hello: hello(6), ..Config::default() }];
        let mut table = Table::new(0, 0, 0, configs);
        table.run(100, |_| false);
        assert!(table.peers.iter().all(|peer| peer.refused.is_some() && peer.frame() == 0));

        // what each says about the match reaches the other, and no frame runs before both have loaded the same fight
        let mut table = Table::new(40, 10, 400, sides(Config { hello: hello(5), ..Config::default() }));
        table.peers[1].config.hello = Some(Greeting { build: *b"0123456789abcdef", token: 5, about: vec![7, 7, 7] });
        table.fights = [(1, 3), (2, 30)];
        table.run(600, |_| false);
        assert_eq!(table.peers[0].their_about.as_deref(), Some(&[7u8, 7, 7][..]));
        assert_eq!(table.peers[1].their_about.as_deref(), Some(&[5u8][..]));
        assert!(table.peers.iter().all(|peer| peer.refused.as_deref() == Some("the two sides loaded different fights") && peer.frame() == 0));
    }

    #[test]
    fn another_match_after_both_say_again() {
        let mut table = Table::new(50, 10, 100, sides(Config { hash_every: 1, ..Config::default() }));
        table.run(500, |_| false);
        table.check();
        table.peers[0].choose(1);
        assert_eq!(table.peers[0].decision(), None);
        table.peers[1].choose(1);
        // each learns of the other's choice at its own time, and the one who is first goes on first
        for tick in 500..700u64 {
            for side in 0..2 {
                if table.peers[side].decision() == Some(1) {
                    table.peers[side].next_match();
                    table.games[side] = Toy::default();
                }
                let word = table.sources[side].word(table.peers[side].frame() + 2);
                table.peers[side].tick(&mut table.games[side], &mut table.links[side], word, tick * 1000 / 60);
            }
        }
        assert!(table.peers.iter().all(|peer| peer.epoch() == 1 && peer.frame() > 100), "{} {}", table.peers[0].frame(), table.peers[1].frame());
        table.check();

        table.peers[0].choose(1);
        table.peers[1].choose(2);
        table.run(60, |_| false);
        assert!(table.peers.iter().all(|peer| peer.decision() == Some(2)));
    }
}
