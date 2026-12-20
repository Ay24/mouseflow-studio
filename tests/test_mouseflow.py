import os
import sys
import json
import time
import subprocess
import urllib.request

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))
EXE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "dist", "MouseFlowStudio", "MouseFlowStudio.exe"))
sys.path.insert(0, APP_DIR)

import universal_mouse_studio as mf


def test_classification_matrix():
    cases = [
        # Tier 1: Ergonomic + Thumb Roller
        (0x04F3, 0x026F, "XS Flow Plus", "ergo_thumb_roller"),
        (0x04F3, 0x026D, "", "ergo_thumb_roller"),
        (0x046D, 0xB034, "MX Master 3S", "ergo_thumb_roller"),
        (0x3434, 0x0001, "Keychron M6 Wireless Mouse", "ergo_thumb_roller"),
        (0x24AE, 0x0001, "Rapoo MT760", "ergo_thumb_roller"),
        # Tier 1: Gaming + Tilt Wheel
        (0x046D, 0xC08B, "Logitech G502 HERO Gaming Mouse", "gaming_tilt"),
        (0x1532, 0x00AA, "Razer Basilisk V3 Pro", "gaming_tilt"),
        (0x046D, 0x407F, "M720 Triathlon", "gaming_tilt"),
        # Tier 2: 5-Button Symmetrical / Gaming / Office
        (0x1532, 0x00B6, "Razer DeathAdder V3", "symmetrical_5btn"),
        (0x046D, 0xC094, "Logitech G Pro X Superlight", "symmetrical_5btn"),
        (0x046D, 0xB037, "MX Anywhere 3S", "symmetrical_5btn"),
        (0x258A, 0x0049, "Redragon M711 Cobra", "symmetrical_5btn"),
        (0x0000, 0x0000, "HID-compliant mouse", "symmetrical_5btn"),
        # Tier 2: Vertical / Trackball
        (0x046D, 0xB020, "MX Vertical Advanced Ergonomic Mouse", "vertical_ergo"),
        (0x046D, 0xB031, "Logitech Lift", "vertical_ergo"),
        (0x046D, 0x406F, "MX Ergo Trackball", "vertical_ergo"),
        # Tier 3: Basic 3-Button Office Mouse
        (0x046D, 0xB021, "Logitech Pebble M350", "basic_3btn"),
        (0x046D, 0xC077, "Logitech B100 Optical Mouse", "basic_3btn"),
        (0x046D, 0x4054, "M185 Wireless Mouse", "basic_3btn"),
    ]
    for vid, pid, name, expected in cases:
        arch, _ = mf.classify_mouse_archetype(vid, pid, name)
        assert arch == expected, f"Expected {expected} for {name!r}, got {arch}"
    print(f"[PASS] Mouse Classification Matrix ({len(cases)} models across all 5 archetypes)")


def test_8way_flicks():
    assert mf.classify_8way(5, 5, 20) is None
    assert mf.classify_8way(40, 0, 20) == "R"
    assert mf.classify_8way(-40, 0, 20) == "L"
    assert mf.classify_8way(0, -40, 20) == "U"
    assert mf.classify_8way(0, 40, 20) == "D"
    assert mf.classify_8way(35, -35, 20) == "UR"
    assert mf.classify_8way(35, 35, 20) == "DR"
    assert mf.classify_8way(-35, -35, 20) == "UL"
    assert mf.classify_8way(-35, 35, 20) == "DL"
    print("[PASS] 8-Way Flick Classifier (8 directions + 20px deadzone)")


def test_per_app_profiles():
    mf.profiles_config["per_app_enabled"] = True
    assert mf.resolve_roller_mode("chrome.exe") == "Browser Tabs"
    assert mf.resolve_roller_mode("msedge.exe") == "Browser Tabs"
    assert mf.resolve_roller_mode("code.exe") == "Editor Tabs"
    assert mf.resolve_roller_mode("vlc.exe") == "Media Seek"
    assert mf.resolve_roller_mode("explorer.exe") == "Virtual Desktops"
    mf.profiles_config["per_app_enabled"] = False
    assert mf.resolve_roller_mode("chrome.exe") == "Virtual Desktops"
    mf.profiles_config["per_app_enabled"] = True
    print("[PASS] Smart Per-App Profile Routing (Browser, Editor, Media, Desktop)")


def test_live_hid_detection():
    det = mf.detect_connected_mouse()
    print(f"[INFO] Live HID Detected Mouse: {det}")
    assert det is not None, "Expected at least one connected HID mouse on Windows"
    print("[PASS] Live Windows HID Mouse Enumeration")


def test_exe_live_e2e():
    assert os.path.isfile(EXE_PATH), f"Missing built exe at {EXE_PATH}"

    proc = subprocess.Popen([EXE_PATH, "--background"])
    for _ in range(20):
        try:
            with urllib.request.urlopen("http://127.0.0.1:57124/api/status", timeout=1) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.5)

    try:
        with urllib.request.urlopen("http://127.0.0.1:57124/api/status", timeout=5) as r:
            status = json.loads(r.read().decode("utf-8"))
        assert status["engineActive"] is True
        print(f"[PASS] /api/status live: archetype={status['archetype']}, mouse={status['mouseName']}")

        with urllib.request.urlopen("http://127.0.0.1:57124/api/debug", timeout=5) as r:
            dbg = json.loads(r.read().decode("utf-8"))
        assert dbg["hm"] > 0 and dbg["hk"] > 0, f"Hooks not installed: {dbg}"
        assert dbg["last_errors"] == [], f"Hook errors: {dbg['last_errors']}"
        print(f"[PASS] /api/debug live hooks: hm={dbg['hm']}, hk={dbg['hk']}, errors=0")

        # Verify all 5 embedded .glb models serve cleanly with valid glTF magic header
        models = [
            "/mouse.glb",
            "/models/gaming_tilt.glb",
            "/models/symmetrical_5btn.glb",
            "/models/vertical_ergo.glb",
            "/models/basic_3btn.glb",
        ]
        for m in models:
            with urllib.request.urlopen("http://127.0.0.1:57124" + m, timeout=5) as r:
                data = r.read()
            assert r.status == 200 and data[:4] == b"glTF", f"Invalid GLB {m}"
            print(f"  [OK] {m}: HTTP 200, {len(data)} bytes, valid glTF header")

        # Switch through all 5 archetypes via POST /api/profiles
        det_arch = mf.detect_connected_mouse()["archetype"]
        det_caps = mf.ARCHETYPES[det_arch]["capabilities"]
        for arch, exp_side, exp_roller, exp_wing in [
            ("ergo_thumb_roller", True, True, True),
            ("gaming_tilt", True, True, False),
            ("symmetrical_5btn", True, False, False),
            ("vertical_ergo", True, False, False),
            ("basic_3btn", False, False, False),
            ("auto", det_caps["sideButtons"], det_caps["horizontalRoller"], det_caps["wingButton"]),
        ]:
            req = urllib.request.Request(
                "http://127.0.0.1:57124/api/profiles",
                data=json.dumps({"selected_archetype": arch}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                res = json.loads(r.read().decode("utf-8"))
            caps = res["capabilities"]
            assert caps["sideButtons"] == exp_side
            assert caps["horizontalRoller"] == exp_roller
            assert caps["wingButton"] == exp_wing
        print("[PASS] Dynamic 5-Archetype Switching & Capability Adaptation via /api/profiles")
    finally:
        subprocess.run(["powershell", "-Command", "Get-Process -Name MouseFlowStudio -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)


if __name__ == "__main__":
    test_classification_matrix()
    test_8way_flicks()
    test_per_app_profiles()
    test_live_hid_detection()
    test_exe_live_e2e()
    print("\nALL TESTS PASSED!")
