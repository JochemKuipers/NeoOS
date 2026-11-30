//! Device gamepad via evdev (grab while OSK visible).
//! Face A/B/X/Y come from `devices/.../device.json` → [`crate::face_map::FaceMap`].

use crate::face_map::FaceMap;
use anyhow::{Context, Result};
use evdev::{AbsoluteAxisCode, Device, EventSummary, KeyCode};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PadAction {
    DpadUp,
    DpadDown,
    DpadLeft,
    DpadRight,
    A,
    B,
    X,
    Y,
    Lb,
    Rb,
    Lt,
    Rt,
    Start,
    Select,
    /// View / share — Ghost hold
    View,
}

pub struct Pad {
    device: Device,
    path: PathBuf,
    face: FaceMap,
    grabbed: bool,
    last_repeat: Instant,
    held_dir: Option<PadAction>,
    /// Analog LT/RT last pressed (edge-fire once per pull).
    trigger_down: [bool; 2],
}

impl Pad {
    pub fn open_odin() -> Result<Self> {
        let face = FaceMap::load();
        let path = find_odin_pad().context("find AYN Odin2 Gamepad")?;
        let device = Device::open(&path).with_context(|| format!("open {}", path.display()))?;
        device.set_nonblocking(true).context("pad O_NONBLOCK")?;
        Ok(Self {
            device,
            path,
            face,
            grabbed: false,
            last_repeat: Instant::now(),
            held_dir: None,
            trigger_down: [false, false],
        })
    }

    pub fn path(&self) -> &Path {
        self.path.as_path()
    }

    pub fn grab(&mut self) -> Result<()> {
        if !self.grabbed {
            self.device.grab().context("evdev grab")?;
            self.grabbed = true;
        }
        Ok(())
    }

    pub fn ungrab(&mut self) {
        if self.grabbed {
            let _ = self.device.ungrab();
            self.grabbed = false;
        }
    }

    pub fn poll(&mut self) -> Result<Vec<PadAction>> {
        let mut out = Vec::new();
        let fetched = {
            match self.device.fetch_events() {
                Ok(e) => e.collect::<Vec<_>>(),
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => Vec::new(),
                Err(e) => return Err(e.into()),
            }
        };
        if fetched.is_empty() {
            return Ok(self.maybe_repeat());
        }
        for ev in fetched {
            match ev.destructure() {
                EventSummary::Key(_, key, value) => {
                    let pressed = value != 0;
                    if let Some(a) = self.map_key(key) {
                        if matches!(
                            a,
                            PadAction::DpadUp
                                | PadAction::DpadDown
                                | PadAction::DpadLeft
                                | PadAction::DpadRight
                        ) {
                            if pressed {
                                self.held_dir = Some(a);
                                self.last_repeat = Instant::now();
                                out.push(a);
                            } else if self.held_dir == Some(a) {
                                self.held_dir = None;
                            }
                        } else if pressed {
                            out.push(a);
                        }
                    }
                }
                EventSummary::AbsoluteAxis(_, axis, value) => {
                    if let Some(a) = self.face.trigger_for(axis) {
                        let idx = usize::from(a == PadAction::Rt);
                        // Odin ABS_Z/RZ: 0..~1552. Fire once above ~25%.
                        let pressed = value >= TRIGGER_PRESS;
                        if pressed && !self.trigger_down[idx] {
                            out.push(a);
                        }
                        self.trigger_down[idx] = pressed;
                    } else if axis == AbsoluteAxisCode::ABS_HAT0Y {
                        match value {
                            -1 => {
                                self.held_dir = Some(PadAction::DpadUp);
                                self.last_repeat = Instant::now();
                                out.push(PadAction::DpadUp);
                            }
                            1 => {
                                self.held_dir = Some(PadAction::DpadDown);
                                self.last_repeat = Instant::now();
                                out.push(PadAction::DpadDown);
                            }
                            0 => {
                                if matches!(
                                    self.held_dir,
                                    Some(PadAction::DpadUp | PadAction::DpadDown)
                                ) {
                                    self.held_dir = None;
                                }
                            }
                            _ => {}
                        }
                    } else if axis == AbsoluteAxisCode::ABS_HAT0X {
                        match value {
                            -1 => {
                                self.held_dir = Some(PadAction::DpadLeft);
                                self.last_repeat = Instant::now();
                                out.push(PadAction::DpadLeft);
                            }
                            1 => {
                                self.held_dir = Some(PadAction::DpadRight);
                                self.last_repeat = Instant::now();
                                out.push(PadAction::DpadRight);
                            }
                            0 => {
                                if matches!(
                                    self.held_dir,
                                    Some(PadAction::DpadLeft | PadAction::DpadRight)
                                ) {
                                    self.held_dir = None;
                                }
                            }
                            _ => {}
                        }
                    }
                }
                _ => {}
            }
        }
        out.extend(self.maybe_repeat());
        Ok(out)
    }

    fn maybe_repeat(&mut self) -> Vec<PadAction> {
        let mut out = Vec::new();
        if let Some(dir) = self.held_dir {
            if self.last_repeat.elapsed() > Duration::from_millis(180) {
                self.last_repeat = Instant::now();
                out.push(dir);
            }
        }
        out
    }

    fn map_key(&self, key: KeyCode) -> Option<PadAction> {
        if let Some(a) = self.face.action_for(key) {
            return Some(a);
        }
        match key {
            KeyCode::BTN_TL => Some(PadAction::Lb),
            KeyCode::BTN_TR => Some(PadAction::Rb),
            KeyCode::BTN_TL2 => Some(PadAction::Lt),
            KeyCode::BTN_TR2 => Some(PadAction::Rt),
            KeyCode::BTN_START => Some(PadAction::Start),
            KeyCode::BTN_SELECT => Some(PadAction::Select),
            KeyCode::BTN_MODE => Some(PadAction::View),
            KeyCode::BTN_DPAD_UP => Some(PadAction::DpadUp),
            KeyCode::BTN_DPAD_DOWN => Some(PadAction::DpadDown),
            KeyCode::BTN_DPAD_LEFT => Some(PadAction::DpadLeft),
            KeyCode::BTN_DPAD_RIGHT => Some(PadAction::DpadRight),
            _ => None,
        }
    }
}

impl Drop for Pad {
    fn drop(&mut self) {
        self.ungrab();
    }
}

/// Analog trigger press threshold (Odin max ≈ 1552).
const TRIGGER_PRESS: i32 = 400;

fn find_odin_pad() -> Option<PathBuf> {
    let dir = Path::new("/dev/input");
    let entries = std::fs::read_dir(dir).ok()?;
    for ent in entries.flatten() {
        let name = ent.file_name();
        let name = name.to_string_lossy();
        if !name.starts_with("event") {
            continue;
        }
        let path = ent.path();
        if let Ok(dev) = Device::open(&path) {
            let n = dev.name().unwrap_or("");
            if n.contains("Odin2 Gamepad") || n.contains("Odin 2 Gamepad") {
                return Some(path);
            }
        }
    }
    let p = PathBuf::from("/dev/input/event4");
    if p.exists() { Some(p) } else { None }
}
