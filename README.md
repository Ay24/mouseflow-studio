<div align="center">

<img src="docs/banner.svg" alt="MouseFlow Studio Banner" width="100%" />

<br/><br/>

[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Ay24/mouseflow-studio/releases)
[![Release](https://img.shields.io/github/v/release/Ay24/mouseflow-studio?style=for-the-badge&color=d4af37)](https://github.com/Ay24/mouseflow-studio/releases/latest)
[![License](https://img.shields.io/badge/License-MIT-10b981?style=for-the-badge)](LICENSE)
[![Zero Lag](https://img.shields.io/badge/Engine-Zero--Lag%20Async-00e5ff?style=for-the-badge)](#architecture)

**Turn any 5-button, horizontal-wheel, or ergonomic mouse into a precision trackpad & gesture powerhouse.**  
*No vendor bloatware. No cloud accounts. No cursor stutter.*

<p>
  <a href="https://github.com/Ay24/mouseflow-studio/releases/latest"><strong>Download MouseFlowStudio.exe</strong></a> &bull;
  <a href="#preview"><strong>Live 3D Preview</strong></a> &bull;
  <a href="#interactive-gesture-explorer"><strong>Gesture Explorer</strong></a> &bull;
  <a href="SUPPORTED_MICE.md"><strong>Supported Mice</strong></a> &bull;
  <a href="#quick-start"><strong>Quick Start</strong></a>
</p>

</div>

---

## Why MouseFlow Studio?

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>Universal by Design</h3>
      Hooks standard Windows mouse events (<code>XButton1</code>, <code>XButton2</code>, <code>WM_MOUSEHWHEEL</code>) so <strong>any brand</strong> works out of the box—Logitech, Razer, Keychron, Rapoo, Amkette, Redragon, and more.
    </td>
    <td width="33%" valign="top">
      <h3>Adaptive 3D Digital Twin</h3>
      Auto-detects your connected mouse over USB, 2.4G, or Bluetooth, loads one of <strong>5 authentic 3D CAD models</strong>, and hides controls your hardware doesn't have.
    </td>
    <td width="33%" valign="top">
      <h3>Zero-Lag Architecture</h3>
      <code>WM_MOUSEMOVE</code> runs an instant 2-boolean fast-path bypass while all keystrokes and UI broadcasts execute on a dedicated async worker thread.
    </td>
  </tr>
</table>

> [!TIP]
> **Using a standard mouse without a thumb roller?** Toggle **`R+SCROLL VOL: ON`** in the Gestures tab or System Tray to control Windows Master Volume by holding **Right-Click + Vertical Scroll**.

---

## Preview

<div align="center">
  <img src="docs/screenshots/studio_hero.png" alt="MouseFlow Studio 3D Hardware Digital Twin" width="100%" />
  <br/>
  <sub><i>MouseFlow Studio running at <code>http://127.0.0.1:57124</code> — interactive Three.js PBR viewport, auto-detected archetype switcher, and live foreground profile badge.</i></sub>
</div>

---

## 5 Auto-Detected 3D Mouse Archetypes

MouseFlow Studio queries Windows `SetupAPI` & `HID` attributes to match your mouse to its closest physical 3D model and capability tier:

| Tier | Archetype | Example Mice | Adapted Controls |
| :---: | :--- | :--- | :--- |
| **Tier 1** | **Ergonomic + Thumb Roller** | Amkette XS Flow Plus, MX Master 1–4, Keychron M6, Rapoo MT760 | All 10 buttons, Thumb Roller, Wing, Per-App Profiles *(+ HID/EEPROM sync on supported adapters)* |
| **Tier 1** | **Gaming + Tilt Wheel** | Logitech G502 / G604 / G903, Razer Basilisk V3 / Pro, M720 | Buttons 1–7 + Tilt Left/Right (8/9), Per-App Profiles |
| **Tier 2** | **5-Button Mouse** | DeathAdder, Viper, G Pro, G305, MX Anywhere, Redragon, Pulsar | Buttons 1–5 + DPI, 8-Way Flicks, Zoom, `Alt+Tab`, `R+SCROLL VOL` |
| **Tier 2** | **Vertical / Trackball** | MX Vertical, Lift, MX Ergo, M575, Elecom, Evoluent | Vertical button layout (1–5), 8-Way Flicks, Zoom, `Alt+Tab`, `R+SCROLL VOL` |
| **Tier 3** | **3-Button Office Mouse** | Pebble M350, B100, M185, standard 3-button mice | Left, Right, Middle Double-Click (`Win+Tab`), `R+SCROLL VOL` |

> [!NOTE]
> Don't see your exact model? You don't need to—**any** mouse with Back/Forward buttons works automatically without being on any list. See [SUPPORTED_MICE.md](SUPPORTED_MICE.md) for the full compatibility guide.

---

## Interactive Gesture Explorer

Click any section below to inspect the exact controls and shortcuts:

<details open>
<summary><strong>1. 8-Way Directional Flick Gestures</strong> — <em>Hold Rear Thumb, Front Thumb, or Thumb Wing &amp; flick</em></summary>

| Direction | Action | Shortcut |
| :---: | :--- | :--- |
| **→ Right** | Snap Window Right Half | `Win + Right` |
| **← Left** | Snap Window Left Half | `Win + Left` |
| **↑ Up** | Maximize Active Window | `ShowWindow` + `Win + Up` |
| **↓ Down** | Minimize / Restore Window | `ShowWindow` + `Win + Down` |
| **↗ Up-Right** | Task View / Mission Control | `Win + Tab` |
| **↘ Down-Right** | Close Current Tab / Window | `Ctrl + W` |
| **↖ Up-Left** | Open New Tab | `Ctrl + T` |
| **↙ Down-Left** | Reopen Closed Tab | `Ctrl + Shift + T` |

</details>

<details>
<summary><strong>2. Multi-Tap Cadence &amp; Trackpad Taps</strong> — <em>1x / 2x / 3x rapid taps (&lt;350ms)</em></summary>

| Physical Button | 1x Tap | 2x Double-Tap | 3x Triple-Tap |
| :--- | :--- | :--- | :--- |
| **Rear Side (`XButton1`)** | Browser Back (`Alt+Left`) | Instant `Alt+Tab` Toggle | Action Center (`Win+A`) |
| **Front Side (`XButton2`)** | Browser Forward (`Alt+Right`) | Windows Search (`Win+S`) | Screenshot Snip (`Win+Shift+S`) |
| **Middle Wheel (`MButton`)** | Normal Middle Click | Task View (`Win+Tab`) | — |
| **Thumb Wing (`Win+D`)** | Show Desktop (`Win+D`) | — | — |

</details>

<details>
<summary><strong>3. Scroll Wheel &amp; Thumb Roller Combos</strong> — <em>Pinch-to-Zoom, Volume &amp; Window Switcher</em></summary>

| Combo | Action |
| :--- | :--- |
| **Front Side (Hold) + Vertical Scroll** | **Pinch-to-Zoom** In / Out (`Ctrl++` / `Ctrl+-`) |
| **Rear Side / Wing (Hold) + Vertical Scroll** | **Interactive `Alt+Tab` Switcher** *(scroll through windows, release to switch)* |
| **Right-Click (Hold) + Horizontal Roller** | **Master Volume Up / Down** *(context menu suppressed)* |
| **Right-Click (Hold) + Vertical Scroll** | **Master Volume Up / Down** *(when `R+SCROLL VOL: ON` is enabled)* |

</details>

<details>
<summary><strong>4. Smart Per-Application Profiles</strong> — <em>Automatic foreground window switching</em></summary>

| Foreground App Category | Detected Processes | Horizontal Roller Action |
| :--- | :--- | :--- |
| **Browsers** | `chrome.exe`, `msedge.exe`, `firefox.exe`, `brave.exe`, `opera.exe` | **Switch Browser Tabs** (`Ctrl+Tab` / `Ctrl+Shift+Tab`) |
| **Code Editors** | `code.exe`, `cursor.exe`, `devenv.exe`, `pycharm64.exe` | **Switch Editor Tabs** (`Ctrl+PgDn` / `Ctrl+PgUp`) |
| **Media Players** | `vlc.exe`, `mpv.exe`, `spotify.exe` | **Seek / Skip** (`Right` / `Left`) |
| **Desktop &amp; Others** | Everything else *(or when Per-App is OFF)* | **Virtual Desktops** (`Ctrl+Win+Right` / `Left`) |

</details>

---

## Architecture

```mermaid
flowchart LR
    A["Any Mouse (USB / 2.4G / BT)"] --> B["Win32 Low-Level Hooks\n(WH_MOUSE_LL / WH_KEYBOARD_LL)"]
    B -->|"Normal Move (Fast-Path)"| C["OS Cursor (<0.02ms)"]
    B -->|"Gesture / Tap / Combo"| D["Async action_queue Worker"]
    D --> E["keybd_event / ShowWindow"]
    D --> F["SSE Event Stream"]
    G["HID Monitor\n(SetupAPI + HidD)"] -->|"Auto-Detect Tier & Adapter"| H["HTTP Bridge\n127.0.0.1:57124"]
    F --> H
    H --> I["Interactive 3D Web Studio\n(5x GLB Models + Controls)"]
```

<details>
<summary><strong>Under the Hood: Why It Never Lags</strong></summary>

1. **Zero-Blocking Hook Thread**: Windows silently drops `WH_MOUSE_LL` hooks if a callback stalls past `LowLevelHooksTimeout`. MouseFlow Studio never calls `time.sleep()`, `ShowWindow()`, or locks inside the hook callback—everything is pushed to a lock-free `queue.SimpleQueue`.
2. **2-Boolean `WM_MOUSEMOVE` Fast-Path**: When no gesture button is held (99.9% of mouse movement), `mouse_proc_safe` immediately returns `CallNextHookEx` with zero math or struct parsing.
3. **Single-Instance &amp; System Tray**: Uses a local Win32 mutex (`Local\MouseFlowStudio_SingleInstance_v1`) so launching the `.exe` again simply opens `http://127.0.0.1:57124` in your browser.

</details>

---

## Quick Start

### Option 1: One-Line PowerShell Install (Recommended — Bypasses Browser SmartScreen)
Open PowerShell and run:
```powershell
irm https://raw.githubusercontent.com/Ay24/mouseflow-studio/main/install.ps1 | iex
```
*Automatically downloads `MouseFlowStudio-win64.zip` from the latest GitHub Release, verifies its SHA-256 checksum, installs to `%LOCALAPPDATA%\MouseFlowStudio`, creates a Start Menu shortcut, and launches without browser Mark-of-the-Web.*

### Option 2: Portable `.zip` Download
1. Download **`MouseFlowStudio-win64.zip`** from [**Latest Releases**](https://github.com/Ay24/mouseflow-studio/releases/latest).
2. Right-click the `.zip` → **Properties** → check **Unblock** (or run `Unblock-File .\MouseFlowStudio-win64.zip`), then extract and run **`MouseFlowStudio.exe`**.

### Option 3: Run from Source (Python 3.10+)
```bash
git clone https://github.com/Ay24/mouseflow-studio.git
cd mouseflow-studio
pip install -r requirements.txt
python app/universal_mouse_studio.py
```

### Build `.exe` &amp; Run End-to-End Tests
```powershell
# Build standalone executable -> dist\MouseFlowStudio.exe
.\build_exe.ps1

# Run classification, 8-way flick, per-app, live HID, and .exe E2E tests
python tests\test_mouseflow.py
```

<details>
<summary><strong>10-Second Mouse Diagnostic Check</strong></summary>

1. Start **MouseFlow Studio**.
2. Press your side buttons or horizontal wheel.
3. Open `http://127.0.0.1:57124/api/debug` in your browser.
4. Confirm `hm > 0`, `hk > 0`, `errors: []`, and `last_events` logs `M:0x20b` (`WM_XBUTTONDOWN`) or `M:0x20e` (`WM_MOUSEHWHEEL`).

</details>

---

<details>
<summary><strong>Security, SHA-256 Verification &amp; Windows SmartScreen</strong></summary>

1. **Verifiable Clean Builds**: Releases are built from source on clean `windows-latest` GitHub Actions runners (see `.github/workflows/release.yml`) with a published `.sha256` checksum.
2. **Verify Checksum (PowerShell)**:
   ```powershell
   Get-FileHash .\MouseFlowStudio.exe -Algorithm SHA256
   ```
   Compare the output against `MouseFlowStudio.exe.sha256` on the [Releases](https://github.com/Ay24/mouseflow-studio/releases/latest) page.
3. **Windows SmartScreen ("Unknown publisher")**: Because MouseFlow Studio is free open-source software without a paid commercial Authenticode certificate, Windows SmartScreen may show a warning on first run. Click **More info** → **Run anyway** after verifying the SHA-256 hash.

</details>

---

<div align="center">

Released under the [MIT License](LICENSE) &bull; <a href="#mouseflow-studio">Back to Top ↑</a>

</div>
