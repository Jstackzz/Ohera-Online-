//! The session layer of OPFG Rollback.
//!
//! Two players, one word of input per side per frame (the game's own 16-bit battle word, see
//! docs\engine\MAP.md section 2). Each side runs the game ahead on the words it has, guesses the
//! other side's words it has not got yet, and when a guess turns out wrong goes back to the frame
//! of the guess and runs the frames again with the right words.
//!
//! This crate knows nothing of the emulator. It drives a [`Game`] (the console with its checkpoints
//! in Zakuro's core, a toy in the tests here) and talks through a [`Transport`] (UDP, or a pipe in
//! memory with delay, jitter and loss for tests). Rust and not C because the host it is compiled into
//! (Zakuro) is Rust: no boundary to cross for every frame, and `cargo test` runs the whole logic
//! without the game.

pub mod input;
pub mod peer;
pub mod source;
pub mod transport;
pub mod wire;

pub use input::{Line, Word, NEUTRAL};
pub use peer::{Config, Desync, Game, Greeting, Peer, Stats, Tick};
pub use source::Mash;
pub use transport::{pipe, Lag, Pipe, Transport, Udp};
pub use wire::Message;
