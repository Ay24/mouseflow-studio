# Supported Mice Compatibility Guide

> **Note:** Universal Mouse Studio does **not** require a mouse to be on this list to work. Any Windows mouse that reports standard **Back and Forward (`XButton1` / `XButton2`)** works automatically via Windows OS-level hooks. This list is a reference guide to common mouse families and their feature tiers.

---

## Tier 1: Back/Forward + Horizontal or Tilt Wheel (Full Feature Set)

Supports **all** features: taps, 8-way flicks, Pinch-to-Zoom, Interactive `Alt+Tab`, Smart Per-App Tabs / Virtual Desktops, and Right-Click + Roller Volume.

| Brand | Models | Hardware Sync (HID/EEPROM) | Tested |
| :--- | :--- | :---: | :---: |
| **Amkette** | XS Flow Plus (PAW3395) | Yes (`04F3:026F` / `026E`) | Yes |
| **Logitech** | MX Master 1, 2S, 3, 3S, 4 | OS Mode | Community |
| **Logitech** | M720 Triathlon, M705 Marathon | OS Mode | Community |
| **Logitech** | G502 HERO, G502 X, G502 X Plus, G502 Lightspeed, G604, G903 | OS Mode | Community |
| **Razer** | Basilisk V3, Basilisk V3 Pro | OS Mode | Community |
| **Keychron** | M6 | OS Mode | Community |
| **Rapoo** | MT760 | OS Mode | Community |

---

## Tier 2: Back/Forward Side Buttons Only

Gets **taps, 8-way flicks, Pinch-to-Zoom, and Interactive `Alt+Tab`**. Since there is no horizontal roller, enable **`R+SCROLL VOL: ON`** in the Gestures tab or Tray menu for Right-Click + Vertical Scroll volume control.

- **Logitech**: MX Anywhere 2S/3/3S, MX Ergo / Ergo S, MX Vertical, Lift, Ergo M575/M575S, M650/M650 L, M590, M585, M500, G300s, G304/G305, G400s, G402, G403, G603, G703, G Pro Wireless, G Pro X Superlight / Superlight 2
- **Razer**: DeathAdder Essential / V2 / V3 / V3 Pro / Elite, Viper / Ultimate / Mini / V2 Pro / V3 Pro, Basilisk V2 / X HyperSpeed, Orochi V2, Cobra
- **Corsair**: Harpoon RGB, Nightsabre, Sabre, M65 RGB Elite, Scimitar RGB Elite / Pro, Dark Core RGB Pro
- **SteelSeries**: Rival 3 / 5 / 310 / 600 / 650, Aerox 3 / 5 / 9, Prime
- **Glorious / Pulsar / Endgame Gear / Lamzu / Zowie**: Model O / O- / D / I / O 2, Pulsar X2 / X2V2 / Xlite, Endgame Gear XM1 / XM2 / OP1, Lamzu Atlantis / Maya, Zowie EC / FK / S / ZA series
- **HyperX / Asus / MSI / Cooler Master / Lenovo**: Pulsefire Haste / Haste 2 / Core / Surge / Dart; TUF M3/M4, ROG Gladius / Keris / Chakram / Harpe / Strix Impact; Clutch GM08/11/41/51; MM710/711/720/730/830; Legion M300/M500/M600
- **Keychron / Rapoo**: Keychron M1–M5, M7; Rapoo MT750S, VT-series
- **Microsoft / Dell / HP**: Classic IntelliMouse, Surface Precision Mouse, Dell MS5320W, HP 930 Creator Wireless, HP Omen gaming mice
- **Budget & Indian-Market Brands**: Redragon (M601, M607, M711 Cobra, M719 Invader, M901, M908), Fantech (X5s, X9, X11, Helios XD3, VX7), Zebronics / Ant Esports / Cosmic Byte / Portronics / Evofox gaming models with Back/Forward buttons
- **Trackballs & Vertical Mice**: Elecom Huge / Deft / Deft Pro, Evoluent VerticalMouse, Anker & generic vertical mice with Back/Forward buttons

---

## Tier 3: Standard 3-Button Mice (No Side Buttons)

Only **Middle double-click (`Win+Tab`)** and optional **Right-Click + Vertical Scroll volume** (`R+SCROLL VOL: ON`) work.
- Basic office mice (Logitech B100, M90, M171, M185, M186, M235, Pebble M350, basic Dell/HP/Lenovo mice, Apple Magic Mouse).

---

## Limitations & Caveats

- **Windows Only**: Uses Win32 `WH_MOUSE_LL` / `WH_KEYBOARD_LL` hooks (macOS and Linux are not supported).
- **Vendor Software**: If Logi Options+, Razer Synapse, or G HUB is running, leave side buttons mapped to default **Back / Forward** and horizontal/tilt wheel mapped to **Horizontal Scroll** so Windows receives standard OS events.
- **MMO Thumb Grids**: 12-button MMO grids (Naga, G600, Scimitar) usually send keyboard keys rather than `XButton1`/`XButton2`; the primary Back/Forward side buttons still work.
- **Horizontal Scroll**: On Tier 1 mice, `WM_MOUSEHWHEEL` is used for Virtual Desktops / Smart Per-App Tabs while the engine is active (toggleable in one click from the System Tray).
- **Thumb Wing Button**: Only triggers automatically on mice whose wing firmware sends `Win+D` (e.g., Amkette XS Flow Plus).

---

## How to Test Any Mouse in 10 Seconds

1. Start **Universal Mouse Studio**.
2. Press your mouse's side buttons or roll the horizontal wheel.
3. Open `http://127.0.0.1:57124/api/debug`.
4. If `mouse_events` increases and `last_events` shows `M:0x20b` (`WM_XBUTTONDOWN`) or `M:0x20e` (`WM_MOUSEHWHEEL`), your mouse is supported.
