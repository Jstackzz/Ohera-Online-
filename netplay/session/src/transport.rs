//! How datagrams get to the other peer: UDP, a pipe in memory, and a wrapper that adds what a bad line does.
//!
//! Every call takes `now`, the time in milliseconds on whatever clock the caller keeps (the wall clock in
//! play, frames times 16.7 in a test), so the same code runs in real time and in a test that takes none.

use std::collections::VecDeque;
use std::net::{SocketAddr, UdpSocket};
use std::sync::{Arc, Mutex};

use crate::source::mix;

/// Datagrams: they may get lost, arrive twice or out of order, and never arrive in part.
pub trait Transport {
    fn send(&mut self, now: u64, bytes: &[u8]);
    fn receive(&mut self, now: u64) -> Option<Vec<u8>>;
}

impl<T: Transport + ?Sized> Transport for Box<T> {
    fn send(&mut self, now: u64, bytes: &[u8]) {
        (**self).send(now, bytes);
    }
    fn receive(&mut self, now: u64) -> Option<Vec<u8>> {
        (**self).receive(now)
    }
}

/// One end of a pipe in memory, see [`pipe`].
pub struct Pipe {
    queues: Arc<Mutex<[VecDeque<Vec<u8>>; 2]>>,
    end: usize,
}

/// Two ends: what one sends the other receives, at once and in order.
pub fn pipe() -> (Pipe, Pipe) {
    let queues = Arc::new(Mutex::new([VecDeque::new(), VecDeque::new()]));
    (Pipe { queues: queues.clone(), end: 0 }, Pipe { queues, end: 1 })
}

impl Transport for Pipe {
    fn send(&mut self, _now: u64, bytes: &[u8]) {
        self.queues.lock().unwrap()[1 - self.end].push_back(bytes.to_vec());
    }
    fn receive(&mut self, _now: u64) -> Option<Vec<u8>> {
        self.queues.lock().unwrap()[self.end].pop_front()
    }
}

/// UDP to one other peer. Nothing blocks: what cannot be sent or read right now is as good as lost.
pub struct Udp {
    socket: UdpSocket,
}

impl Udp {
    /// Binds `local` and talks to `peer` only.
    pub fn open(local: SocketAddr, peer: SocketAddr) -> std::io::Result<Udp> {
        let socket = UdpSocket::bind(local)?;
        socket.connect(peer)?;
        socket.set_nonblocking(true)?;
        Ok(Udp { socket })
    }
}

impl Transport for Udp {
    fn send(&mut self, _now: u64, bytes: &[u8]) {
        let _ = self.socket.send(bytes);
    }
    fn receive(&mut self, _now: u64) -> Option<Vec<u8>> {
        let mut buffer = [0u8; 1500];
        // an error is "nothing there" (would block) or the other side's port being closed for now
        self.socket.recv(&mut buffer).ok().map(|len| buffer[..len].to_vec())
    }
}

/// A line with lag: everything sent through it leaves `delay` ms later, give or take up to `jitter` ms (so
/// datagrams overtake each other), and `loss` in a thousand never leave. The same for a seed.
pub struct Lag<T> {
    inner: T,
    pub delay: u64,
    pub jitter: u64,
    pub loss: u32,
    state: u64,
    held: Vec<(u64, Vec<u8>)>,
    pub sent: u64,
    pub lost: u64,
}

impl<T: Transport> Lag<T> {
    pub fn new(inner: T, delay: u64, jitter: u64, loss: u32, seed: u64) -> Lag<T> {
        Lag { inner, delay, jitter, loss, state: mix(seed ^ 0x6C61_6721), held: Vec::new(), sent: 0, lost: 0 }
    }

    fn random(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        mix(self.state)
    }

    fn release(&mut self, now: u64) {
        let mut index = 0;
        while index < self.held.len() {
            if self.held[index].0 <= now {
                let (_, bytes) = self.held.remove(index);
                self.inner.send(now, &bytes);
            } else {
                index += 1;
            }
        }
    }
}

impl<T: Transport> Transport for Lag<T> {
    fn send(&mut self, now: u64, bytes: &[u8]) {
        self.sent += 1;
        if self.random() % 1000 < self.loss as u64 {
            self.lost += 1;
        } else {
            let late = if self.jitter == 0 { 0 } else { self.random() % (2 * self.jitter + 1) };
            self.held.push(((now + self.delay + late).saturating_sub(self.jitter), bytes.to_vec()));
        }
        self.release(now);
    }
    fn receive(&mut self, now: u64) -> Option<Vec<u8>> {
        self.release(now);
        self.inner.receive(now)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_lagged_pipe_delays_loses_and_reorders() {
        let (a, mut b) = pipe();
        let mut a = Lag::new(a, 50, 20, 100, 7);
        let mut got = Vec::new();
        for now in 0..2000u64 {
            if now < 1000 {
                a.send(now, &(now as u32).to_le_bytes());
            } else {
                a.receive(now); // lets what is held go
            }
            while let Some(bytes) = b.receive(now) {
                let sent = u32::from_le_bytes(bytes.try_into().unwrap()) as u64;
                assert!((30..=71).contains(&(now - sent)), "sent at {sent}, there at {now}");
                got.push(sent);
            }
        }
        assert_eq!(a.sent, 1000);
        assert_eq!(got.len() as u64, 1000 - a.lost);
        assert!((50..200).contains(&a.lost));
        assert!(got.windows(2).any(|pair| pair[0] > pair[1]), "nothing overtook anything");
    }

    #[test]
    fn udp_on_localhost() {
        let free = |_| UdpSocket::bind("127.0.0.1:0").unwrap().local_addr().unwrap();
        let (one, two) = (free(0), free(1));
        let (mut a, mut b) = (Udp::open(one, two).unwrap(), Udp::open(two, one).unwrap());
        assert_eq!(b.receive(0), None);
        a.send(0, b"ping");
        let started = std::time::Instant::now();
        let got = loop {
            if let Some(bytes) = b.receive(0) {
                break bytes;
            }
            assert!(started.elapsed().as_secs() < 5);
            std::thread::yield_now();
        };
        assert_eq!(got, b"ping");
    }
}
