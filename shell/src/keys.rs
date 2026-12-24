//! Tasti fisici del telefono (volume e accensione) letti da evdev,
//! in un thread: i Lumia li espongono come gpio-keys o pm8941-pwrkey.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Key {
    VolumeUp,
    VolumeDown,
    Power,
    PowerLong,
    /// Power and volume down together: a screenshot
    Screenshot,
    /// Hardware Home key (KEY_HOME): back to the home screen
    Home,
    /// Hardware Back key (KEY_BACK): one step back, as the back gesture
    Back,
    /// Hardware Menu / recent apps key (KEY_MENU, KEY_APPSELECT): the app
    /// switcher, as the recents button
    Recents,
}

/// This fork's Mido uses separate GPIO/PMIC keys without reliable EV_KEY repeat.
pub(crate) fn is_mido() -> bool {
    static MIDO: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *MIDO.get_or_init(|| std::fs::read("/proc/device-tree/compatible")
        .map(|v| v.split(|b| *b == 0).any(|s| s == b"xiaomi,mido"))
        .unwrap_or(false))
}

const VOLUME_HOLD_DELAY: std::time::Duration = std::time::Duration::from_millis(400);
const VOLUME_HOLD_PERIOD: std::time::Duration = std::time::Duration::from_millis(100);

/// Power held right now (the keys sit on two input devices: the combo for a
/// screenshot needs both)
static POWER_DOWN: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
static VOLDOWN_DOWN: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
/// The power press under way: its id, bit 31 once it is used (long press or
/// screenshot) so its release is not a short press too
static POWER_HELD: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);

/// Seconds since the epoch of the last touch or key (screen timeout)
pub static LAST_ACTIVITY: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// Seconds since the shell started, on a monotonic clock: setting the date or
/// time must not look like hours of inactivity and turn the screen off
pub fn mono_secs() -> u64 {
    static START: std::sync::OnceLock<web_time::Instant> = std::sync::OnceLock::new();
    START.get_or_init(web_time::Instant::now).elapsed().as_secs() + 1
}

/// Milliseconds on the same clock (double presses)
pub fn mono_ms() -> u64 {
    static START: std::sync::OnceLock<web_time::Instant> = std::sync::OnceLock::new();
    START.get_or_init(web_time::Instant::now).elapsed().as_millis() as u64 + 1
}

pub fn touch_activity() {
    LAST_ACTIVITY.store(mono_secs(), std::sync::atomic::Ordering::Relaxed);
}

// USB mice and keyboards can appear after the shell has started.
#[cfg(feature = "native")]
fn watch_mido_usb_activity() {
    std::thread::spawn(|| {
        use std::{collections::HashMap, path::PathBuf, thread, time::Duration};
        let mut readers = HashMap::<PathBuf, thread::JoinHandle<()>>::new();
        loop {
            readers.retain(|_, h| !h.is_finished());
            if let Ok(entries) = std::fs::read_dir("/sys/class/input") {
                for entry in entries.flatten() {
                    let name = entry.file_name();
                    if !name.to_string_lossy().starts_with("event") { continue; }
                    let Ok(sys) = entry.path().canonicalize() else { continue };
                    if !sys.components().any(|c| c.as_os_str().to_string_lossy().starts_with("usb")) { continue; }
                    let path = PathBuf::from("/dev/input").join(name);
                    if readers.contains_key(&path) { continue; }
                    if let Some(mut dev) = crate::evdev_lite::open_path(&path) {
                        readers.insert(path, thread::spawn(move || {
                            while let Ok(events) = dev.read_events() {
                                if events.iter().any(|e| matches!(e.kind, 1 | 2 | 3)) {
                                    touch_activity();
                                }
                            }
                        }));
                    }
                }
            }
            thread::sleep(Duration::from_secs(2));
        }
    });
}

#[cfg(feature = "native")]
pub fn listen<F: Fn(Key) + Send + Sync + Clone + 'static>(on_key: F) {
    use crate::evdev_lite::{enumerate, EV_KEY, KEY_APPSELECT, KEY_BACK, KEY_HOME, KEY_MENU, KEY_POWER, KEY_VOLUMEDOWN, KEY_VOLUMEUP};
    touch_activity();
    let software_repeat = is_mido();
    if software_repeat { watch_mido_usb_activity(); }
    for mut dev in enumerate() {
        if !(dev.has_key(KEY_VOLUMEUP) || dev.has_key(KEY_VOLUMEDOWN) || dev.has_key(KEY_POWER) || dev.has_key(KEY_HOME) || dev.has_key(KEY_BACK) || dev.has_key(KEY_MENU) || dev.has_key(KEY_APPSELECT)) {
            // Touchscreen and the rest: only note that the user is there
            let _ = std::thread::Builder::new().name("touch-watch".into()).spawn(move || loop {
                if dev.read_events().is_err() {
                    return;
                }
                touch_activity();
            });
            continue;
        }
        let on_key = on_key.clone();
        // Power: short press on release, long press after 600 ms held
        let held = &POWER_HELD;
        let _ = std::thread::Builder::new().name("keys".into()).spawn(move || {
            use std::time::Instant;
            // A deadline belongs to this device. Unplug/read failure drops it
            // automatically; no detached timer can keep changing the volume.
            let mut repeat = [None::<Instant>; 2];
            loop {
                let events = if software_repeat {
                    // Block indefinitely until input if neither volume key is held.
                    // While held, poll briefly so releases are processed before repeating.
                    let timeout = if repeat.iter().any(Option::is_some) { 25 } else { -1 };
                    match dev.wait_readable(timeout) {
                        Ok(true) => match dev.read_events() { Ok(e) => e, Err(_) => return },
                        Ok(false) => Vec::new(),
                        Err(_) => return,
                    }
                } else {
                    match dev.read_events() { Ok(e) => e, Err(_) => return }
                };
                for ev in events {
                    // SYN_DROPPED: a release may have been lost. Fail safe
                    // rather than continue changing volume indefinitely.
                    if software_repeat && ev.kind == 0 && ev.code == 3 {
                        if repeat[1].is_some() {
                            VOLDOWN_DOWN.store(false, std::sync::atomic::Ordering::SeqCst);
                        }
                        repeat = [None; 2];
                    }
                    if ev.kind != EV_KEY {
                        continue;
                    }
                    touch_activity();
                    if ev.code == KEY_POWER {
                        use std::sync::atomic::Ordering::SeqCst;
                        if ev.value == 1 {
                            POWER_DOWN.store(true, SeqCst);
                            let id = (held.fetch_add(1, SeqCst) + 1) & 0x7fff_ffff;
                            held.store(id, SeqCst);
                            if VOLDOWN_DOWN.load(SeqCst) {
                                held.store(id | 0x8000_0000, SeqCst);
                                on_key(Key::Screenshot);
                                continue;
                            }
                            let on_key = on_key.clone();
                            std::thread::spawn(move || {
                                std::thread::sleep(std::time::Duration::from_millis(600));
                                // Still the same press and not released: long press
                                if held.compare_exchange(id, id | 0x8000_0000, SeqCst, SeqCst).is_ok() {
                                    on_key(Key::PowerLong);
                                }
                            });
                        } else if ev.value == 0 {
                            POWER_DOWN.store(false, SeqCst);
                            let v = held.load(SeqCst);
                            if v & 0x8000_0000 == 0 {
                                // Released before 600 ms: short press. Bump so the timer sees a new id
                                held.store((v + 1) & 0x7fff_ffff, SeqCst);
                                on_key(Key::Power);
                            } else {
                                held.store((v + 1) & 0x7fff_ffff, SeqCst);
                            }
                        }
                        continue;
                    }
                    if software_repeat && matches!(ev.code, KEY_VOLUMEUP | KEY_VOLUMEDOWN) {
                        let index = if ev.code == KEY_VOLUMEDOWN { 1 } else { 0 };
                        match ev.value {
                            0 => repeat[index] = None,
                            1 => {
                                // A screenshot consumes volume-down, not a repeat.
                                repeat[index] = if index == 1 && POWER_DOWN.load(std::sync::atomic::Ordering::SeqCst) {
                                    None
                                } else {
                                    Some(Instant::now() + VOLUME_HOLD_DELAY)
                                };
                            }
                            // Only our timer repeats on Mido: avoid double steps if
                            // a kernel/keyboard also supplies value 2.
                            2 => continue,
                            _ => continue,
                        }
                    }
                    if ev.code == KEY_VOLUMEDOWN {
                        use std::sync::atomic::Ordering::SeqCst;
                        VOLDOWN_DOWN.store(ev.value != 0, SeqCst);
                        if ev.value == 1 && POWER_DOWN.load(SeqCst) {
                            // the power press becomes part of the screenshot
                            POWER_HELD.fetch_or(0x8000_0000, SeqCst);
                            on_key(Key::Screenshot);
                            continue;
                        }
                        if ev.value == 2 && POWER_DOWN.load(SeqCst) {
                            continue;
                        }
                    }
                    // Solo la pressione (1) e la ripetizione (2), non il rilascio
                    if ev.value == 0 {
                        continue;
                    }
                    match ev.code {
                        KEY_VOLUMEUP => on_key(Key::VolumeUp),
                        KEY_VOLUMEDOWN => on_key(Key::VolumeDown),
                        KEY_HOME if ev.value == 1 => on_key(Key::Home),
                        KEY_BACK if ev.value == 1 => on_key(Key::Back),
                        KEY_MENU | KEY_APPSELECT if ev.value == 1 => on_key(Key::Recents),
                        _ => {}
                    }
                }
                if software_repeat {
                    if POWER_DOWN.load(std::sync::atomic::Ordering::SeqCst) {
                        repeat[1] = None;
                    }
                    let now = Instant::now();
                    for (index, deadline) in repeat.iter_mut().enumerate() {
                        if deadline.is_some_and(|t| now >= t) {
                            touch_activity();
                            on_key(if index == 0 { Key::VolumeUp } else { Key::VolumeDown });
                            *deadline = Some(now + VOLUME_HOLD_PERIOD);
                        }
                    }
                }
            }
        });
    }
}

#[cfg(not(feature = "native"))]
pub fn listen<F: Fn(Key) + Send + Sync + Clone + 'static>(_on_key: F) {}
