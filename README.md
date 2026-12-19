# Universal Mouse Studio

A lightweight, zero-lag Windows **Precision Trackpad & Gesture Engine**, **Smart Per-App Profile Switcher**, and **Interactive 3D Hardware Studio** that works globally with **any 5-button, horizontal-wheel/thumb-roller, or ergonomic mouse**—no proprietary bloatware or cloud accounts required.

Includes an optional native Win32 HID adapter bridge (with out-of-the-box support for **Amkette XS Flow Plus / PAW3395**) for onboard EEPROM button sync, DPI stages, polling rate, lift-off distance (LOD), and RGB lighting.

---

## Features

- **Universal Compatibility**: Works immediately via Win32 Low-Level Hooks (`WH_MOUSE_LL` / `WH_KEYBOARD_LL`) on Logitech MX Master, Keychron M6, Rapoo MT760, Amkette XS Flow Plus, gaming mice, and standard 5-button mice. See [SUPPORTED_MICE.md](SUPPORTED_MICE.md) for the full compatibility guide.
- **Zero-Lag Async Engine**: `WM_MOUSEMOVE` fast-path bypass + background `action_queue` worker ensures cursor movement stays at full native 500–1000 Hz responsiveness with zero stutters.
- **8-Way Directional Flick Gestures**: Hold any side button (or thumb wing button) and flick to snap windows, maximize/minimize, open Task View, or manage tabs.
- **Full Trackpad Emulation**:
  - **Pinch-to-Zoom**: Hold Front Thumb Button + Scroll Wheel
  - **Interactive `Alt+Tab` Switcher**: Hold Rear Thumb (or Wing) + Scroll Wheel
  - **Virtual Desktops / Smart Tabs**: Roll Horizontal Thumb Roller / Tilt Wheel
  - **Master Volume Control**: Hold Right-Click + Roll Thumb Roller *(or enable `R+SCROLL VOL` for mice without a horizontal roller)*
- **Smart Per-Application Profiles**: Automatically detects the active foreground window and adapts the horizontal roller:
  - **Browsers** (`chrome.exe`, `msedge.exe`, `firefox.exe`, `brave.exe`, `opera.exe`) → Switch Browser Tabs (`Ctrl+Tab` / `Ctrl+Shift+Tab`)
  - **Code Editors** (`code.exe`, `cursor.exe`, `devenv.exe`, `pycharm64.exe`) → Switch Editor Tabs (`Ctrl+PgDn` / `Ctrl+PgUp`)
  - **Media Apps** (`vlc.exe`, `mpv.exe`, `spotify.exe`) → Seek / Skip (`Left` / `Right`)
  - **Desktop / Other Apps** → Switch Windows Virtual Desktops (`Ctrl+Win+Left` / `Right`)
- **Interactive 3D Web Studio**: Served locally on `http://127.0.0.1:57124` with Three.js PBR rendering, clickable 3D mouse parts, live SSE gesture telemetry, and a gesture test sandbox.
- **System Tray & Windows Startup**: Runs quietly in the system tray with one-click toggles and optional Run-at-Startup integration.

---

## Gesture Cheat Sheet

| Input | Action |
| :--- | :--- |
| **Rear Side Button (1x / 2x / 3x Tap)** | Browser Back (`Alt+Left`) / Instant `Alt+Tab` / Action Center (`Win+A`) |
| **Front Side Button (1x / 2x / 3x Tap)** | Browser Forward (`Alt+Right`) / Windows Search (`Win+S`) / Screenshot (`Win+Shift+S`) |
| **Middle Wheel (1x / 2x Click)** | Normal Middle Click / Task View (`Win+Tab`) |
| **Thumb Wing Button (1x Tap)** | Show Desktop (`Win+D`) |
| **Hold Side/Wing + Flick ← / → / ↑ / ↓** | Snap Left / Snap Right / Maximize / Minimize |
| **Hold Side/Wing + Flick ↗ / ↘ / ↖ / ↙** | Task View / Close Tab / New Tab / Reopen Closed Tab |
| **Hold Front Side + Vertical Scroll** | Pinch-to-Zoom In / Out (`Ctrl++` / `Ctrl+-`) |
| **Hold Rear Side + Vertical Scroll** | Interactive `Alt+Tab` Window Switcher |
| **Hold Right-Click + Horizontal Roller** | Master Volume Up / Down *(context menu suppressed)* |
| **Horizontal Roller Alone** | Smart Per-App Mode (Browser Tabs / Editor Tabs / Virtual Desktops) |

---

## Quick Start

### Option 1: Download Standalone `.exe` (Recommended)
1. Download `UniversalMouseStudio.exe` from the [Releases](../../releases) page.
2. Double-click `UniversalMouseStudio.exe` (no Python or Node.js required).
3. It runs in your Windows System Tray and opens the 3D Studio at `http://127.0.0.1:57124`.

### Option 2: Run from Source (Python 3.10+)
```bash
git clone https://github.com/Ay24/universal-mouse-studio.git
cd universal-mouse-studio
pip install -r requirements.txt
python app/universal_mouse_studio.py
```

### Build Standalone `.exe`
```powershell
.\build_exe.ps1
# Output: dist\UniversalMouseStudio.exe
```

---

## Adding Custom Hardware Adapters

Universal OS Mode works for every mouse out of the box. To add native Win32 HID / EEPROM support for additional mice, add an entry to `DEVICE_ADAPTERS` in `app/universal_mouse_studio.py` with the device's USB `vid`, `pids`, and HID `interface_tag`.

---

## License

[MIT](LICENSE)
