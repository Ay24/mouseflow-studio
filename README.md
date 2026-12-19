<div align="center">

# MouseFlow Studio

**Universal Zero-Lag Mouse Gesture Engine, Smart Per-App Profile Switcher & Interactive 3D Hardware Studio for Windows**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?style=flat-square&logo=windows)](https://github.com/Ay24/mouseflow-studio/releases)
[![Release](https://img.shields.io/github/v/release/Ay24/mouseflow-studio?style=flat-square&color=d4af37)](https://github.com/Ay24/mouseflow-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](requirements.txt)

*Turn any 5-button, horizontal-wheel, or ergonomic mouse into a precision trackpad & gesture powerhouse—zero vendor bloatware, zero cloud accounts, zero cursor lag.*

[Download Latest `.exe`](https://github.com/Ay24/mouseflow-studio/releases/latest) &bull; [Supported Mice](SUPPORTED_MICE.md) &bull; [Gesture Cheat Sheet](#-gesture-cheat-sheet) &bull; [Quick Start](#-quick-start)

</div>

---

## Preview

<div align="center">
  <img src="docs/screenshots/studio_hero.png" alt="MouseFlow Studio 3D Hardware Digital Twin" width="100%" />
</div>

---

## Key Features

- **Universal Compatibility**: Works out of the box on **any** Windows mouse reporting standard Back/Forward (`XButton1` / `XButton2`) or Horizontal/Tilt Wheel (`WM_MOUSEHWHEEL`)—Logitech MX Master & G-Series, Razer Basilisk & DeathAdder, Keychron M-Series, Rapoo, Amkette XS Flow Plus, Redragon, and more. See [SUPPORTED_MICE.md](SUPPORTED_MICE.md).
- **5 Auto-Detected 3D Mouse Archetypes**: Automatically enumerates connected Windows HID mice (`SetupAPI` + `HidD_GetAttributes`) over USB, 2.4G, or Bluetooth, loads the matching 3D `.glb` CAD model, and adapts the UI to only show controls your mouse physically supports.
- **Zero-Lag Async Hook Architecture**: `WM_MOUSEMOVE` uses an instant 2-boolean fast-path bypass, while all keystrokes, Win32 window actions, and SSE telemetry run on a background `action_queue` worker—keeping cursor movement at full native 500–1000 Hz responsiveness.
- **Full Precision Trackpad Emulation**: 8-way directional flick gestures, Pinch-to-Zoom, Interactive `Alt+Tab` switcher, Task View, and Virtual Desktop navigation.
- **Smart Per-Application Profiles**: Automatically tracks the active foreground process (`GetForegroundWindow` → `QueryFullProcessImageNameW`) and adapts horizontal scroll behavior for Browsers, Code Editors, Media Players, and Desktop.
- **Optional Native HID / EEPROM Bridge**: Auto-detects compatible hardware (e.g., **Amkette XS Flow Plus / PAW3395**) to unlock onboard EEPROM button sync, 5-stage DPI, polling rate (125–1000 Hz), lift-off distance (LOD), and RGB lighting.
- **Standalone Windows Tray App**: Runs quietly in the system tray with single-instance protection, one-click engine toggle, and Windows Startup integration.

---

## Auto-Detected 3D Mouse Archetypes

| Tier | Archetype | Example Mice | Active UI & Controls |
| :--- | :--- | :--- | :--- |
| **Tier 1** | **Ergonomic + Thumb Roller** | Amkette XS Flow Plus, Logitech MX Master 1–4, Keychron M6, Rapoo MT760 | All 10 buttons, Thumb Roller, Wing, Per-App Tabs/Desktops (+ HID/EEPROM on supported adapters) |
| **Tier 1** | **Gaming + Tilt Wheel** | Logitech G502 / G604 / G903, Razer Basilisk V3 / Pro, M720 | Buttons 1–7 + Tilt Left/Right (8/9), Per-App Tabs/Desktops |
| **Tier 2** | **5-Button Mouse** | Razer DeathAdder / Viper, Logitech G Pro / G305 / MX Anywhere, Redragon, Pulsar | Buttons 1–5 + DPI, 8-Way Flicks, Zoom, `Alt+Tab`, `R+SCROLL VOL` |
| **Tier 2** | **Vertical / Trackball** | Logitech MX Vertical, Lift, MX Ergo, M575, Elecom, Evoluent | Vertical button layout (1–5), 8-Way Flicks, Zoom, `Alt+Tab`, `R+SCROLL VOL` |
| **Tier 3** | **3-Button Office Mouse** | Logitech Pebble M350, B100, M185, basic office mice | Left, Right, Middle Double-Click (`Win+Tab`), `R+SCROLL VOL` |

---

## Gesture Cheat Sheet

| Input | Action |
| :--- | :--- |
| **Rear Side Button** (`1x` / `2x` / `3x` Tap) | Browser Back (`Alt+Left`) / Instant `Alt+Tab` / Action Center (`Win+A`) |
| **Front Side Button** (`1x` / `2x` / `3x` Tap) | Browser Forward (`Alt+Right`) / Windows Search (`Win+S`) / Screenshot (`Win+Shift+S`) |
| **Middle Wheel** (`1x` / `2x` Click) | Standard Middle Click / Task View (`Win+Tab`) |
| **Thumb Wing Button** (`1x` Tap) | Show Desktop (`Win+D`) *(on supported firmware)* |
| **Hold Side/Wing + Flick** (`←` / `→` / `↑` / `↓`) | Snap Window Left / Snap Window Right / Maximize / Minimize |
| **Hold Side/Wing + Flick** (`↗` / `↘` / `↖` / `↙`) | Task View / Close Tab (`Ctrl+W`) / New Tab (`Ctrl+T`) / Reopen Tab (`Ctrl+Shift+T`) |
| **Hold Front Side + Vertical Scroll** | Pinch-to-Zoom In / Out (`Ctrl++` / `Ctrl+-`) |
| **Hold Rear Side + Vertical Scroll** | Interactive `Alt+Tab` Window Switcher *(release to select)* |
| **Hold Right-Click + Horizontal Roller** | Master Volume Up / Down *(context menu suppressed; or enable `R+SCROLL VOL` for vertical wheel)* |
| **Horizontal Roller Alone** | Smart Per-App Action *(Browser Tabs / Editor Tabs / Media Seek / Virtual Desktops)* |

---

## Smart Per-App Profiles

MouseFlow Studio automatically adapts your horizontal/tilt wheel based on the focused application:

| Foreground Application | Horizontal Roller Action | Shortcut Sent |
| :--- | :--- | :--- |
| **Browsers** (`chrome.exe`, `msedge.exe`, `firefox.exe`, `brave.exe`, `opera.exe`) | Switch Browser Tabs | `Ctrl+Tab` / `Ctrl+Shift+Tab` |
| **Code Editors** (`code.exe`, `cursor.exe`, `devenv.exe`, `pycharm64.exe`) | Switch Editor Tabs | `Ctrl+PgDn` / `Ctrl+PgUp` |
| **Media Players** (`vlc.exe`, `mpv.exe`, `spotify.exe`) | Seek / Skip | `Right` / `Left` |
| **Desktop & All Other Apps** | Switch Virtual Desktops | `Ctrl+Win+Right` / `Ctrl+Win+Left` |

---

## Architecture

```text
+-------------------------------------------------------------------+
|                      MouseFlowStudio.exe                          |
|                                                                   |
|  [Win32 Low-Level Hooks] --(zero-blocking)--> [action_queue]      |
|   WH_MOUSE_LL / WH_KEYBOARD_LL                 -> keybd_event     |
|   (WM_MOUSEMOVE fast-path)                     -> ShowWindow      |
|                                                -> SSE Broadcast   |
|                                                                   |
|  [HID Monitor & Classifier]                   [HTTP/SSE Server]   |
|   SetupAPI + HidD_GetAttributes ------------> 127.0.0.1:57124     |
|   5 Archetypes + COL04 Bridge                 3D Three.js Studio  |
+-------------------------------------------------------------------+
```

---

## Quick Start

### Option 1: Standalone `.exe` (Recommended)
1. Download **`MouseFlowStudio.exe`** from the [Releases](https://github.com/Ay24/mouseflow-studio/releases/latest) page.
2. Double-click `MouseFlowStudio.exe` (no Python or Node.js required).
3. It starts in your Windows System Tray and opens the 3D Studio at `http://127.0.0.1:57124`.

### Option 2: Run from Source (Python 3.10+)
```bash
git clone https://github.com/Ay24/mouseflow-studio.git
cd mouseflow-studio
pip install -r requirements.txt
python app/universal_mouse_studio.py
```

### Build `.exe` & Run Tests
```powershell
# Build standalone executable -> dist\MouseFlowStudio.exe
.\build_exe.ps1

# Run automated unit + live .exe end-to-end verification
python tests\test_mouseflow.py
```

---

## License

Released under the [MIT License](LICENSE).
