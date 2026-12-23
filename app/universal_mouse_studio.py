"""
Universal Mouse Studio - Precision Trackpad, Gesture Engine & 3D Configurator
=============================================================================
Works globally on Windows with ANY mouse (5-button, horizontal-wheel/thumb-roller,
ergonomic wing, or standard 3-button mice), plus optional native Win32 HID
hardware adapters (e.g., Amkette XS Flow Plus / PAW3395 2.4G).

Core Features:
- Zero-lag Win32 Low-Level Hooks (async action_queue worker + WM_MOUSEMOVE fast-path)
- 8-Way Directional Flick Gestures (Window Snap, Maximize/Minimize, Tab Controls)
- Full Precision Trackpad Emulation (Pinch-to-Zoom, Virtual Desktops, Task View, Alt-Tab)
- Smart Per-Application Profiles (Browsers, Code Editors, Media Apps, Desktop)
- Embedded 3D Web Studio (http://127.0.0.1:57124) with live SSE telemetry
- Windows System Tray Icon + Startup Integration
"""

import errno
import os
import sys
import time
import math
import json
import queue
import ctypes
import winreg
import mimetypes
import threading
import webbrowser
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pystray
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
APP_NAME = "MouseFlowStudio"
DISPLAY_NAME = "MouseFlow Studio"
PORT = 57124
MUTEX_NAME = "Local\\MouseFlowStudio_SingleInstance_v1"

WH_MOUSE_LL = 14
WH_KEYBOARD_LL = 13

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C
WM_MOUSEHWHEEL = 0x020E

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_QUIT = 0x0012

SW_MAXIMIZE = 3
SW_MINIMIZE = 6

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNTHETIC_MARKER = 0x999999
SCAN_LEFT_ALT = 0x38
SCAN_TAB = 0x0F
SCAN_LEFT_SHIFT = 0x2A

# Optional Vendor HID Adapters (extensible registry)
DEVICE_ADAPTERS = [
    {
        "id": "amkette_xs_flow_plus",
        "name": "Amkette XS Flow Plus (PAW3395)",
        "vid": "04f3",
        "pids": ["026f", "026e"],
        "interface_tag": "col04",
    }
]

ARCHETYPES = {
    "ergo_thumb_roller": {
        "id": "ergo_thumb_roller",
        "label": "Tier 1: Ergonomic + Thumb Roller",
        "modelUrl": "/mouse.glb",
        "capabilities": {
            "sideButtons": True,
            "horizontalRoller": True,
            "wingButton": True,
            "dpiButton": True,
            "modeButton": True,
        },
    },
    "gaming_tilt": {
        "id": "gaming_tilt",
        "label": "Tier 1: Gaming + Tilt Wheel",
        "modelUrl": "/models/gaming_tilt.glb",
        "capabilities": {
            "sideButtons": True,
            "horizontalRoller": True,
            "wingButton": False,
            "dpiButton": True,
            "modeButton": True,
        },
    },
    "symmetrical_5btn": {
        "id": "symmetrical_5btn",
        "label": "Tier 2: 5-Button Mouse",
        "modelUrl": "/models/symmetrical_5btn.glb",
        "capabilities": {
            "sideButtons": True,
            "horizontalRoller": False,
            "wingButton": False,
            "dpiButton": True,
            "modeButton": False,
        },
    },
    "vertical_ergo": {
        "id": "vertical_ergo",
        "label": "Tier 2: Vertical / Trackball",
        "modelUrl": "/models/vertical_ergo.glb",
        "capabilities": {
            "sideButtons": True,
            "horizontalRoller": False,
            "wingButton": False,
            "dpiButton": True,
            "modeButton": False,
        },
    },
    "basic_3btn": {
        "id": "basic_3btn",
        "label": "Tier 3: 3-Button Office Mouse",
        "modelUrl": "/models/basic_3btn.glb",
        "capabilities": {
            "sideButtons": False,
            "horizontalRoller": False,
            "wingButton": False,
            "dpiButton": False,
            "modeButton": False,
        },
    },
}

# Win32 API Setup
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
hid = ctypes.windll.hid
setupapi = ctypes.windll.setupapi

HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = ctypes.c_longlong
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetCursorPos.argtypes = [ctypes.c_void_p]
user32.GetCursorPos.restype = wintypes.BOOL
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.TranslateMessage.restype = wintypes.BOOL
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = ctypes.c_longlong
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_ulonglong]
user32.keybd_event.restype = None
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short

setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
setupapi.SetupDiDestroyDeviceInfoList.restype = wintypes.BOOL
setupapi.SetupDiEnumDeviceInterfaces.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    wintypes.DWORD, ctypes.c_void_p,
]
setupapi.SetupDiEnumDeviceInterfaces.restype = wintypes.BOOL
setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
]
setupapi.SetupDiGetDeviceInterfaceDetailW.restype = wintypes.BOOL

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.QueryFullProcessImageNameW.argtypes = [
    ctypes.c_void_p, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CreateFileW.restype = ctypes.c_void_p
kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p
]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
kernel32.CloseHandle.restype = wintypes.BOOL

hid.HidD_SetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
hid.HidD_SetFeature.restype = wintypes.BOOL
hid.HidD_GetAttributes.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidD_GetAttributes.restype = wintypes.BOOL
hid.HidD_GetProductString.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetProductString.restype = wintypes.BOOL
hid.HidD_GetPreparsedData.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
hid.HidD_GetPreparsedData.restype = wintypes.BOOL
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidD_FreePreparsedData.restype = wintypes.BOOL
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidP_GetCaps.restype = ctypes.c_long


class HIDD_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Size", wintypes.ULONG),
        ("VendorID", wintypes.USHORT),
        ("ProductID", wintypes.USHORT),
        ("VersionNumber", wintypes.USHORT),
    ]


HID_GUID_TYPE = ctypes.c_byte * 16


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("InterfaceClassGuid", HID_GUID_TYPE),
        ("Flags", wintypes.DWORD),
        ("Reserved", ctypes.POINTER(ctypes.c_ulong)),
    ]


class SP_DEVICE_INTERFACE_DETAIL_DATA_W(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("DevicePath", wintypes.WCHAR * 500),
    ]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [
        ("Usage", wintypes.USHORT),
        ("UsagePage", wintypes.USHORT),
        ("InputReportByteLength", wintypes.USHORT),
        ("OutputReportByteLength", wintypes.USHORT),
        ("FeatureReportByteLength", wintypes.USHORT),
        ("Reserved", wintypes.USHORT * 17),
        ("NumberLinkCollectionNodes", wintypes.USHORT),
        ("NumberInputButtonCaps", wintypes.USHORT),
        ("NumberInputValueCaps", wintypes.USHORT),
        ("NumberInputDataIndices", wintypes.USHORT),
        ("NumberOutputButtonCaps", wintypes.USHORT),
        ("NumberOutputValueCaps", wintypes.USHORT),
        ("NumberOutputDataIndices", wintypes.USHORT),
        ("NumberFeatureButtonCaps", wintypes.USHORT),
        ("NumberFeatureValueCaps", wintypes.USHORT),
        ("NumberFeatureDataIndices", wintypes.USHORT),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


# ---------------------------------------------------------------------------
# Resource, Persistent Config & Startup Helpers
# ---------------------------------------------------------------------------
def get_web_root():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "web")
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "web")


def get_config_path():
    base = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "UniversalMouseStudio")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "profiles_config.json")


DEFAULT_CONFIG = {
    "per_app_enabled": True,
    "selected_archetype": "auto",
    "right_click_vertical_volume": False,  # Enable for mice without a horizontal thumb roller
    "flick_threshold_px": 20,
    "browser_tabs_apps": ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"],
    "editor_tabs_apps": ["code.exe", "cursor.exe", "devenv.exe", "pycharm64.exe"],
    "media_apps": ["vlc.exe", "mpv.exe", "spotify.exe"],
    "gesture_map": {
        "R":  {"desc": "Snap Window Right",  "keys": ["WIN", "RIGHT"]},
        "L":  {"desc": "Snap Window Left",   "keys": ["WIN", "LEFT"]},
        "U":  {"desc": "Maximize Window",    "keys": ["WIN", "UP"]},
        "D":  {"desc": "Minimize Window",    "keys": ["WIN", "DOWN"]},
        "UR": {"desc": "Task View",          "keys": ["WIN", "TAB"]},
        "DR": {"desc": "Close Tab / Window", "keys": ["CTRL", "W"]},
        "UL": {"desc": "New Tab",            "keys": ["CTRL", "T"]},
        "DL": {"desc": "Reopen Closed Tab",  "keys": ["CTRL", "SHIFT", "T"]},
    },
}


def load_config():
    path = get_config_path()
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_CONFIG)
            merged.update(data)
            threshold = merged["flick_threshold_px"]
            if type(threshold) is not int or not 5 <= threshold <= 100:
                merged["flick_threshold_px"] = DEFAULT_CONFIG["flick_threshold_px"]
            return merged
    except Exception:
        pass
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(cfg):
    path = get_config_path()
    try:
        temporary_path = path + ".tmp"
        with open(temporary_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(temporary_path, path)
        return True
    except Exception:
        return False


def get_exe_path():
    if getattr(sys, "frozen", False):
        return sys.executable
    return os.path.abspath(__file__)


def is_startup_enabled():
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ,
        )
        val, _ = winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return bool(val)
    except OSError:
        return False


def set_startup_enabled(enable: bool):
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        )
        if enable:
            exe = get_exe_path()
            cmd = f'"{exe}" --background' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{exe}" --background'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except OSError:
        return False


def get_foreground_process_name() -> str:
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        h_proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not h_proc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(512)
            size = wintypes.DWORD(512)
            if kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(size)):
                return os.path.basename(buf.value).lower()
        finally:
            kernel32.CloseHandle(h_proc)
    except Exception:
        pass
    return ""


# ---------------------------------------------------------------------------
# Global Shared State & Event Bus
# ---------------------------------------------------------------------------
profiles_config = load_config()
config_lock = threading.Lock()

app_state = {
    "hardware_connected": False,
    "adapter_name": "Universal Mouse (OS Mode)",
    "archetype": "ergo_thumb_roller",
    "detected_archetype": "ergo_thumb_roller",
    "mouse_name": "Universal Mouse",
    "capabilities": dict(ARCHETYPES["ergo_thumb_roller"]["capabilities"], hidSync=False),
    "model_url": "/mouse.glb",
    "col04_path": None,
    "engine_enabled": True,
    "running": True,
    "hook_thread_id": None,
    "active_app": "desktop",
    "active_roller_mode": "Virtual Desktops",
    "hm": 0,
    "hk": 0,
    "mouse_events": 0,
    "kbd_events": 0,
    "last_events": [],
    "last_errors": [],
}

hid_lock = threading.Lock()
sse_Lock = threading.Lock()
sse_clients = []
action_queue = queue.SimpleQueue()


def broadcast_event(payload: dict):
    msg = f"data: {json.dumps(payload)}\n\n".encode("utf-8")
    with sse_Lock:
        dead = []
        for q in sse_clients:
            try:
                q.put_nowait(msg)
            except Exception:
                dead.append(q)
        for q in dead:
            sse_clients.remove(q)


def resolve_roller_mode(proc_name: str) -> str:
    if not profiles_config.get("per_app_enabled", True) or not proc_name:
        return "Virtual Desktops"
    if proc_name in profiles_config.get("browser_tabs_apps", []):
        return "Browser Tabs"
    if proc_name in profiles_config.get("editor_tabs_apps", []):
        return "Editor Tabs"
    if proc_name in profiles_config.get("media_apps", []):
        return "Media Seek"
    return "Virtual Desktops"


# ---------------------------------------------------------------------------
# Optional Native HID Adapter Discovery (COL04)
# ---------------------------------------------------------------------------
def find_adapter_device():
    try:
        hid_guid = HID_GUID_TYPE()
        hid.HidD_GetHidGuid(ctypes.byref(hid_guid))
        dev_info = setupapi.SetupDiGetClassDevsW(ctypes.byref(hid_guid), None, None, 18)
        if not dev_info or dev_info == ctypes.c_void_p(-1).value:
            return None, None

        idx = 0
        found_path = None
        found_adapter = None
        while True:
            data = SP_DEVICE_INTERFACE_DATA()
            data.cbSize = ctypes.sizeof(SP_DEVICE_INTERFACE_DATA)
            if not setupapi.SetupDiEnumDeviceInterfaces(dev_info, None, ctypes.byref(hid_guid), idx, ctypes.byref(data)):
                break
            needed = wintypes.DWORD()
            detail = SP_DEVICE_INTERFACE_DETAIL_DATA_W()
            detail.cbSize = 8
            if setupapi.SetupDiGetDeviceInterfaceDetailW(
                dev_info, ctypes.byref(data), ctypes.byref(detail),
                ctypes.sizeof(detail), ctypes.byref(needed), None
            ):
                p = detail.DevicePath.lower()
                for adapter in DEVICE_ADAPTERS:
                    if adapter["vid"] in p and any(pid in p for pid in adapter["pids"]) and adapter["interface_tag"] in p:
                        found_path = detail.DevicePath
                        found_adapter = adapter
                        break
                if found_path:
                    break
            idx += 1

        setupapi.SetupDiDestroyDeviceInfoList(dev_info)
        return found_path, found_adapter
    except Exception:
        return None, None


class HIDP_RANGE(ctypes.Structure):
    _fields_ = [
        ("UsageMin", wintypes.USHORT),
        ("UsageMax", wintypes.USHORT),
        ("StringMin", wintypes.USHORT),
        ("StringMax", wintypes.USHORT),
        ("DesignatorMin", wintypes.USHORT),
        ("DesignatorMax", wintypes.USHORT),
        ("DataIndexMin", wintypes.USHORT),
        ("DataIndexMax", wintypes.USHORT),
    ]


class HIDP_CAPS_UNION(ctypes.Union):
    _fields_ = [("Range", HIDP_RANGE), ("Raw", wintypes.USHORT * 8)]


class HIDP_ITEM_CAPS(ctypes.Structure):
    _fields_ = [
        ("UsagePage", wintypes.USHORT),
        ("ReportID", ctypes.c_ubyte),
        ("IsAlias", ctypes.c_ubyte),
        ("BitField", wintypes.USHORT),
        ("LinkCollection", wintypes.USHORT),
        ("LinkUsage", wintypes.USHORT),
        ("LinkUsagePage", wintypes.USHORT),
        ("IsRange", ctypes.c_ubyte),
        ("IsStringRange", ctypes.c_ubyte),
        ("IsDesignatorRange", ctypes.c_ubyte),
        ("IsAbsolute", ctypes.c_ubyte),
        ("ReportCount", wintypes.USHORT),
        ("Reserved2", wintypes.USHORT),
        ("Reserved", wintypes.ULONG * 9),
        ("u", HIDP_CAPS_UNION),
    ]


hid.HidP_GetButtonCaps.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(wintypes.USHORT), ctypes.c_void_p]
hid.HidP_GetButtonCaps.restype = ctypes.c_long
hid.HidP_GetValueCaps.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(wintypes.USHORT), ctypes.c_void_p]
hid.HidP_GetValueCaps.restype = ctypes.c_long


def classify_mouse_archetype(vid: int, pid: int, name: str, button_count: int = 5, has_ac_pan: bool = False):
    """Maps any connected Windows HID mouse to its 3D & capability archetype using name + live HID descriptor."""
    n = (name or "").lower()

    # 1. Amkette XS Flow Plus (2.4G or Bluetooth 04F3:026D/026E/026F)
    if vid == 0x04F3 and pid in (0x026F, 0x026E, 0x026D):
        return "ergo_thumb_roller", (name or "Amkette XS Flow Plus")

    # 2. Tier 1: Ergonomic + Thumb Roller
    if any(k in n for k in ("mx master", "xs flow", "keychron m6", "mt760")):
        return "ergo_thumb_roller", (name or "Ergonomic Thumb-Roller Mouse")

    # 3. Tier 2: Vertical / Trackball
    if any(k in n for k in ("vertical", "mx ergo", "m575", "lift", "trackball", "elecom", "evoluent")):
        return "vertical_ergo", (name or "Vertical / Trackball Mouse")

    # 4. Tier 1: Gaming / Multi-Button + Tilt/Horizontal Wheel (Name OR real HID AC Pan descriptor!)
    if has_ac_pan and button_count >= 5:
        return "gaming_tilt", (name or "Tilt-Wheel Multi-Button Mouse")
    if any(k in n for k in ("g502", "g604", "g903", "basilisk v3", "m720", "m705")):
        return "gaming_tilt", (name or "Gaming Tilt-Wheel Mouse")

    # 5. Tier 3: Basic 3-Button Office Mouse (Name OR real HID <=3 buttons!)
    if any(k in n for k in ("pebble", "m350", "b100", "m90", "m171", "m185", "m186", "m235", "magic mouse")):
        return "basic_3btn", (name or "3-Button Office Mouse")
    if button_count > 0 and button_count <= 3 and not has_ac_pan:
        return "basic_3btn", (name or "3-Button Office Mouse")

    # 6. Tier 2: Standard 5-Button Mouse
    return "symmetrical_5btn", (name or "5-Button Mouse")


def detect_connected_mouse():
    """Enumerates active Windows HID mice (UsagePage=1, Usage=2) to identify brand/tier."""
    try:
        hid_guid = HID_GUID_TYPE()
        hid.HidD_GetHidGuid(ctypes.byref(hid_guid))
        dev_info = setupapi.SetupDiGetClassDevsW(ctypes.byref(hid_guid), None, None, 18)
        if not dev_info or dev_info == ctypes.c_void_p(-1).value:
            return None

        best = None
        idx = 0
        while True:
            data = SP_DEVICE_INTERFACE_DATA()
            data.cbSize = ctypes.sizeof(SP_DEVICE_INTERFACE_DATA)
            if not setupapi.SetupDiEnumDeviceInterfaces(dev_info, None, ctypes.byref(hid_guid), idx, ctypes.byref(data)):
                break
            needed = wintypes.DWORD()
            detail = SP_DEVICE_INTERFACE_DETAIL_DATA_W()
            detail.cbSize = 8
            if setupapi.SetupDiGetDeviceInterfaceDetailW(
                dev_info, ctypes.byref(data), ctypes.byref(detail),
                ctypes.sizeof(detail), ctypes.byref(needed), None
            ):
                p = detail.DevicePath
                h = kernel32.CreateFileW(p, 0, 3, None, 3, 0, None)
                if h and h != ctypes.c_void_p(-1).value:
                    try:
                        ppd = ctypes.c_void_p()
                        is_mouse = False
                        button_count = 5
                        has_ac_pan = False
                        if hid.HidD_GetPreparsedData(h, ctypes.byref(ppd)):
                            caps = HIDP_CAPS()
                            if hid.HidP_GetCaps(ppd, ctypes.byref(caps)) >= 0:
                                is_mouse = (caps.UsagePage == 1 and caps.Usage == 2)
                                if is_mouse:
                                    if 0 < caps.NumberInputButtonCaps < 64:
                                        bc_len = wintypes.USHORT(caps.NumberInputButtonCaps)
                                        bc = (HIDP_ITEM_CAPS * bc_len.value)()
                                        if hid.HidP_GetButtonCaps(0, bc, ctypes.byref(bc_len), ppd) >= 0:
                                            btns = 0
                                            for bi in range(bc_len.value):
                                                if bc[bi].UsagePage == 9:
                                                    btns = max(btns, bc[bi].u.Range.UsageMax if bc[bi].IsRange else 1)
                                            if btns > 0:
                                                button_count = btns
                                    if 0 < caps.NumberInputValueCaps < 64:
                                        vc_len = wintypes.USHORT(caps.NumberInputValueCaps)
                                        vc = (HIDP_ITEM_CAPS * vc_len.value)()
                                        if hid.HidP_GetValueCaps(0, vc, ctypes.byref(vc_len), ppd) >= 0:
                                            has_ac_pan = any(
                                                vc[vi].UsagePage == 0x0C and (vc[vi].u.Range.UsageMin == 0x238 or vc[vi].u.Range.UsageMax == 0x238)
                                                for vi in range(vc_len.value)
                                            )
                            hid.HidD_FreePreparsedData(ppd)
                        attr = HIDD_ATTRIBUTES()
                        attr.Size = ctypes.sizeof(HIDD_ATTRIBUTES)
                        if hid.HidD_GetAttributes(h, ctypes.byref(attr)):
                            buf = ctypes.create_unicode_buffer(256)
                            hid.HidD_GetProductString(h, buf, 512)
                            pname_low = buf.value.lower()
                            if "touchpad" not in pname_low and "trackpad" not in pname_low:
                                is_known_mouse = (attr.VendorID == 0x04F3 and attr.ProductID in (0x026F, 0x026E, 0x026D)) or ("mouse" in pname_low)
                                if is_mouse or is_known_mouse:
                                    arch, mname = classify_mouse_archetype(attr.VendorID, attr.ProductID, buf.value, button_count, has_ac_pan)
                                    priority = 3 if (attr.VendorID == 0x04F3 and attr.ProductID in (0x026F, 0x026E, 0x026D)) else (2 if buf.value else 1)
                                    if not best or priority > best["priority"]:
                                        best = {
                                            "archetype": arch, "mouseName": mname,
                                            "vid": attr.VendorID, "pid": attr.ProductID,
                                            "buttonCount": button_count, "hasAcPan": has_ac_pan,
                                            "priority": priority,
                                        }
                    finally:
                        kernel32.CloseHandle(h)
            idx += 1

        setupapi.SetupDiDestroyDeviceInfoList(dev_info)
        return best
    except Exception:
        return None


def apply_active_archetype(detected_info=None, hid_adapter_connected=False):
    if detected_info:
        app_state["detected_archetype"] = detected_info["archetype"]
        app_state["mouse_name"] = detected_info["mouseName"]
    sel = profiles_config.get("selected_archetype", "auto")
    active_arch = app_state["detected_archetype"] if sel == "auto" else sel
    if active_arch not in ARCHETYPES:
        active_arch = "symmetrical_5btn"
    spec = ARCHETYPES[active_arch]
    app_state["archetype"] = active_arch
    app_state["model_url"] = spec["modelUrl"]
    caps = dict(spec["capabilities"])
    caps["hidSync"] = bool(hid_adapter_connected)
    app_state["capabilities"] = caps


def send_hid_feature(report_id: int, payload: list) -> bool:
    with hid_lock:
        path, _ = find_adapter_device()
        if not path:
            return False
        h = kernel32.CreateFileW(path, 0xC0000000, 3, None, 3, 0, None)
        if not h or h == ctypes.c_void_p(-1).value:
            return False
        try:
            buf = (ctypes.c_ubyte * 32)()
            buf[0] = report_id & 0xFF
            for i, b in enumerate(payload[:31]):
                buf[i + 1] = b & 0xFF
            return bool(hid.HidD_SetFeature(h, ctypes.byref(buf), 32))
        finally:
            kernel32.CloseHandle(h)


def ensure_hardware_buttons_stock() -> bool:
    """Flashes compatible adapter EEPROM so side buttons report native Back & Forward."""
    try:
        def set_checksum(b):
            s = 6 + sum(b)
            b.insert(3, s & 0xFF)
            return b

        buttons = [
            [16, 1, 0],   # 0: Left Click
            [16, 2, 0],   # 1: Right Click
            [16, 4, 0],   # 2: Middle Click
            [16, 16, 0],  # 3: Front Thumb (Forward - XBUTTON2)
            [16, 8, 0],   # 4: Rear Thumb (Back - XBUTTON1)
            [96, 1, 0],   # 5: Mode Switch
            [64, 1, 0],   # 6: DPI Cycle
            [96, 6, 0],   # 7: Thumb Wheel Up
            [96, 7, 0],   # 8: Thumb Wheel Down
        ]

        G = [1, 99, 2]
        for ie in range(9):
            Be = ie
            if ie == 3:
                Be = 4
            elif ie == 4:
                Be = 3
            G.extend(buttons[Be])
        while len(G) < 30:
            G.append(255)
        set_checksum(G)

        ok1 = send_hid_feature(6, G)
        time.sleep(0.08)

        q = [1, 100, 18, 96, 8, 0]
        while len(q) < 30:
            q.append(255)
        set_checksum(q)

        ok2 = send_hid_feature(6, q)
        return bool(ok1 and ok2)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Universal Precision Trackpad & Gesture Engine (Zero-Lag Async Worker)
# ---------------------------------------------------------------------------
engine_state = {
    "is_gesture_active": False,
    "gesture_button": None,
    "start_x": 0,
    "start_y": 0,
    "start_time": 0,
    "expire_time": 0,
    "direction_locked": None,
    "rbutton_down": False,
    "rbutton_used_for_volume": False,
    "alt_tab_open": False,
    "win_key_down": False,
    "tap_counts": {},
    "tap_timers": {},
    "mbutton_last_tap": 0,
    "last_vdesktop_time": 0,
}


def send_key_fast(vk, scan=0, flags=0):
    user32.keybd_event(vk, scan, flags, SYNTHETIC_MARKER)


def send_shortcut_instant(keys):
    vk_map = {
        "WIN": 0x5B, "ALT": 0x12, "CTRL": 0x11, "SHIFT": 0x10, "TAB": 0x09,
        "PGUP": 0x21, "PGDN": 0x22,
        "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
        "W": 0x57, "T": 0x54, "S": 0x53, "C": 0x43, "V": 0x56, "D": 0x44, "A": 0x41,
        "Z": 0x5A, "Y": 0x59, "F": 0x46, "R": 0x52,
        "PLUS": 0xBB, "MINUS": 0xBD,
        "VOLUME_UP": 0xAF, "VOLUME_DOWN": 0xAE,
    }
    vks = [vk_map[k] for k in keys if k in vk_map]
    ext_vks = (0x5B, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0xAF, 0xAE)
    for vk in vks:
        flags = 0x0001 if vk in ext_vks else 0
        send_key_fast(vk, 0, flags)
    time.sleep(0.015)
    for vk in reversed(vks):
        flags = 0x0002 | (0x0001 if vk in ext_vks else 0)
        send_key_fast(vk, 0, flags)


def trigger_volume(up=True):
    vk = 0xAF if up else 0xAE
    send_key_fast(vk, 0, 0x0001)
    send_key_fast(vk, 0, 0x0001 | 0x0002)
    broadcast_event({"gesture": "Volume UP" if up else "Volume DOWN"})


def trigger_thumb_roller_action(direction="RIGHT"):
    now = time.time()
    if now - engine_state["last_vdesktop_time"] < 0.16:
        return
    engine_state["last_vdesktop_time"] = now

    mode = app_state["active_roller_mode"]
    if mode == "Browser Tabs":
        if direction == "RIGHT":
            send_shortcut_instant(["CTRL", "TAB"])
            broadcast_event({"gesture": "Next Browser Tab"})
        else:
            send_shortcut_instant(["CTRL", "SHIFT", "TAB"])
            broadcast_event({"gesture": "Prev Browser Tab"})
    elif mode == "Editor Tabs":
        if direction == "RIGHT":
            send_shortcut_instant(["CTRL", "PGDN"])
            broadcast_event({"gesture": "Next Editor Tab"})
        else:
            send_shortcut_instant(["CTRL", "PGUP"])
            broadcast_event({"gesture": "Prev Editor Tab"})
    elif mode == "Media Seek":
        send_shortcut_instant(["RIGHT"] if direction == "RIGHT" else ["LEFT"])
        broadcast_event({"gesture": f"Seek {direction}"})
    else:
        send_key_fast(0x11, 0, 0)
        send_key_fast(0x5B, 0, 0x0001)
        arrow = 0x27 if direction == "RIGHT" else 0x25
        send_key_fast(arrow, 0, 0x0001)
        time.sleep(0.015)
        send_key_fast(arrow, 0, 0x0001 | 0x0002)
        send_key_fast(0x5B, 0, 0x0001 | 0x0002)
        send_key_fast(0x11, 0, 0x0002)
        broadcast_event({"gesture": f"Desktop {direction}"})


def trigger_pinch_zoom(zoom_in=True):
    send_key_fast(0x11, 0, 0)
    key = 0xBB if zoom_in else 0xBD
    send_key_fast(key, 0, 0)
    time.sleep(0.01)
    send_key_fast(key, 0, 0x0002)
    send_key_fast(0x11, 0, 0x0002)
    broadcast_event({"gesture": "Zoom IN" if zoom_in else "Zoom OUT"})


def trigger_instant_alt_tab():
    send_key_fast(0x12, SCAN_LEFT_ALT, 0)
    send_key_fast(0x09, SCAN_TAB, 0)
    time.sleep(0.015)
    send_key_fast(0x09, SCAN_TAB, 0x0002)
    send_key_fast(0x12, SCAN_LEFT_ALT, 0x0002)
    broadcast_event({"gesture": "Alt+Tab Switch"})


def classify_8way(dx, dy, threshold=20):
    dist = math.hypot(dx, dy)
    if dist < threshold:
        return None
    angle = math.atan2(dy, dx) * 180.0 / math.pi
    if -22.5 <= angle <= 22.5:
        return "R"
    elif 22.5 < angle <= 67.5:
        return "DR"
    elif 67.5 < angle <= 112.5:
        return "D"
    elif 112.5 < angle <= 157.5:
        return "DL"
    elif angle > 157.5 or angle < -157.5:
        return "L"
    elif -157.5 <= angle < -112.5:
        return "UL"
    elif -112.5 <= angle < -67.5:
        return "U"
    elif -67.5 <= angle < -22.5:
        return "UR"
    return None


def execute_gesture(dir_code):
    gmap = profiles_config.get("gesture_map", DEFAULT_CONFIG["gesture_map"])
    item = gmap.get(dir_code)
    if not item:
        return
    desc = item.get("desc", dir_code)
    keys = item.get("keys", [])
    hwnd = user32.GetForegroundWindow()
    if dir_code == "U" and keys == ["WIN", "UP"] and hwnd:
        user32.ShowWindow(hwnd, SW_MAXIMIZE)
    elif dir_code == "D" and keys == ["WIN", "DOWN"] and hwnd:
        user32.ShowWindow(hwnd, SW_MINIMIZE)
    send_shortcut_instant(keys)
    broadcast_event({"gesture": desc})


def cancel_gesture():
    engine_state["is_gesture_active"] = False
    if engine_state["alt_tab_open"]:
        engine_state["alt_tab_open"] = False
        action_queue.put_nowait(("release_alt",))


def toggle_gesture_engine():
    app_state["engine_enabled"] = not app_state["engine_enabled"]
    cancel_gesture()
    engine_state["rbutton_down"] = False
    engine_state["rbutton_used_for_volume"] = False
    engine_state["win_key_down"] = False
    broadcast_event({"engineActive": app_state["engine_enabled"]})


def action_worker_fn():
    """Executes all keystrokes, Win32 window actions, and SSE broadcasts off the hook thread."""
    alt_deadline = 0.0
    while True:
        if alt_deadline and (
            not app_state["running"] or not app_state["engine_enabled"] or time.monotonic() >= alt_deadline
        ):
            send_key_fast(0x12, SCAN_LEFT_ALT, 0x0002)
            alt_deadline = 0.0
        if not app_state["running"]:
            return
        try:
            timeout = min(0.5, max(0, alt_deadline - time.monotonic())) if alt_deadline else 0.5
            item = action_queue.get(timeout=timeout)
        except queue.Empty:
            continue
        if not app_state["running"]:
            continue
        try:
            kind = item[0]
            if not app_state["engine_enabled"] and kind != "release_alt":
                continue
            if kind == "gesture":
                execute_gesture(item[1])
            elif kind == "shortcut":
                send_shortcut_instant(item[1])
                if len(item) > 2 and item[2]:
                    broadcast_event({"gesture": item[2]})
            elif kind == "volume":
                trigger_volume(up=item[1])
            elif kind == "roller":
                trigger_thumb_roller_action(direction=item[1])
            elif kind == "zoom":
                trigger_pinch_zoom(zoom_in=item[1])
            elif kind == "alt_tab_instant":
                trigger_instant_alt_tab()
            elif kind == "alt_tab_step":
                up_dir = item[1]
                deadline = item[2] + 3.0
                if time.monotonic() >= deadline:
                    continue
                if alt_deadline != deadline:
                    if alt_deadline:
                        send_key_fast(0x12, SCAN_LEFT_ALT, 0x0002)
                    alt_deadline = deadline
                    send_key_fast(0x12, SCAN_LEFT_ALT, 0)
                    time.sleep(0.015)
                if up_dir:
                    send_key_fast(0x10, SCAN_LEFT_SHIFT, 0)
                    send_key_fast(0x09, SCAN_TAB, 0)
                    time.sleep(0.01)
                    send_key_fast(0x09, SCAN_TAB, 0x0002)
                    send_key_fast(0x10, SCAN_LEFT_SHIFT, 0x0002)
                else:
                    send_key_fast(0x09, SCAN_TAB, 0)
                    time.sleep(0.01)
                    send_key_fast(0x09, SCAN_TAB, 0x0002)
            elif kind == "release_alt":
                if alt_deadline:
                    send_key_fast(0x12, SCAN_LEFT_ALT, 0x0002)
                    alt_deadline = 0.0
                    broadcast_event({"gesture": "Alt+Tab Committed"})
            elif kind == "btn10_timeout":
                if (
                    engine_state["is_gesture_active"]
                    and engine_state["gesture_button"] == "BUTTON_10"
                    and engine_state["start_time"] == item[1]
                    and not engine_state["direction_locked"]
                    and not engine_state["alt_tab_open"]
                ):
                    engine_state["is_gesture_active"] = False
                    send_shortcut_instant(["WIN", "D"])
                    broadcast_event({"gesture": "Show Desktop"})
        except Exception as e:
            app_state["last_errors"] = (app_state["last_errors"] + [f"worker:{e}"])[-10:]


def mouse_proc(nCode, wParam, lParam):
    info = MSLLHOOKSTRUCT.from_address(lParam)
    if info.dwExtraInfo == SYNTHETIC_MARKER:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    now = time.monotonic()
    if engine_state["is_gesture_active"] and now - engine_state["start_time"] >= 3.0:
        cancel_gesture()

    if wParam == WM_MOUSEMOVE:
        if engine_state["is_gesture_active"]:
            if engine_state["alt_tab_open"] or (
                engine_state["gesture_button"] == "BUTTON_10" and now > engine_state["expire_time"]
            ):
                return user32.CallNextHookEx(None, nCode, wParam, lParam)

            dx = info.pt.x - engine_state["start_x"]
            dy = info.pt.y - engine_state["start_y"]
            thresh = profiles_config["flick_threshold_px"]
            d = classify_8way(dx, dy, threshold=thresh)
            if d and d != engine_state["direction_locked"]:
                engine_state["direction_locked"] = d
                if engine_state["gesture_button"] == "BUTTON_10":
                    engine_state["is_gesture_active"] = False
                    action_queue.put_nowait(("gesture", d))

    elif wParam == WM_RBUTTONDOWN:
        engine_state["rbutton_down"] = True
        engine_state["rbutton_used_for_volume"] = False
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    elif wParam == WM_RBUTTONUP:
        engine_state["rbutton_down"] = False
        if engine_state["rbutton_used_for_volume"]:
            engine_state["rbutton_used_for_volume"] = False
            return 1
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    elif wParam == WM_XBUTTONDOWN:
        cancel_gesture()
        btn_id = (info.mouseData >> 16) & 0xFFFF
        b_name = "BUTTON_5" if btn_id == 1 else "BUTTON_4"
        engine_state["is_gesture_active"] = True
        engine_state["gesture_button"] = b_name
        engine_state["start_x"] = info.pt.x
        engine_state["start_y"] = info.pt.y
        engine_state["start_time"] = now
        engine_state["direction_locked"] = None
        engine_state["alt_tab_open"] = False
        return 1

    elif wParam == WM_XBUTTONUP:
        btn_id = (info.mouseData >> 16) & 0xFFFF
        b_name = "BUTTON_5" if btn_id == 1 else "BUTTON_4"
        if engine_state["is_gesture_active"] and engine_state["gesture_button"] == b_name:
            engine_state["is_gesture_active"] = False
            if engine_state["alt_tab_open"]:
                engine_state["alt_tab_open"] = False
                action_queue.put_nowait(("release_alt",))
                return 1
            if engine_state["direction_locked"]:
                action_queue.put_nowait(("gesture", engine_state["direction_locked"]))
                return 1

            last_time = engine_state["tap_timers"].get(b_name, 0)
            dt = now - last_time
            count = (engine_state["tap_counts"].get(b_name, 0) + 1) if dt < 0.35 else 1
            engine_state["tap_counts"][b_name] = count
            engine_state["tap_timers"][b_name] = now

            if b_name == "BUTTON_5":
                if count == 1:
                    action_queue.put_nowait(("shortcut", ["ALT", "LEFT"], "Browser Back"))
                elif count == 2:
                    action_queue.put_nowait(("alt_tab_instant",))
                elif count >= 3:
                    action_queue.put_nowait(("shortcut", ["WIN", "A"], "Action Center"))
            elif b_name == "BUTTON_4":
                if count == 1:
                    action_queue.put_nowait(("shortcut", ["ALT", "RIGHT"], "Browser Forward"))
                elif count == 2:
                    action_queue.put_nowait(("shortcut", ["WIN", "S"], "Windows Search"))
                elif count >= 3:
                    action_queue.put_nowait(("shortcut", ["WIN", "SHIFT", "S"], "Screenshot Snip"))
            return 1

    elif wParam == WM_MBUTTONDOWN:
        dt_m = now - engine_state["mbutton_last_tap"]
        if dt_m < 0.35:
            engine_state["mbutton_last_tap"] = 0
            action_queue.put_nowait(("shortcut", ["WIN", "TAB"], "Task View"))
            return 1
        else:
            engine_state["mbutton_last_tap"] = now
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    elif wParam == WM_MOUSEWHEEL:
        delta = ctypes.c_short((info.mouseData >> 16) & 0xFFFF).value
        if engine_state["rbutton_down"]:
            if not (user32.GetAsyncKeyState(0x02) & 0x8000):
                engine_state["rbutton_down"] = False
            elif profiles_config.get("right_click_vertical_volume", False):
                engine_state["rbutton_used_for_volume"] = True
                action_queue.put_nowait(("volume", delta > 0))
                return 1
        if engine_state["is_gesture_active"] and engine_state["gesture_button"] == "BUTTON_4":
            action_queue.put_nowait(("zoom", delta > 0))
            return 1
        elif engine_state["is_gesture_active"] and engine_state["gesture_button"] in ("BUTTON_5", "BUTTON_10"):
            engine_state["alt_tab_open"] = True
            action_queue.put_nowait(("alt_tab_step", delta > 0, engine_state["start_time"]))
            return 1

    elif wParam == WM_MOUSEHWHEEL:
        delta = ctypes.c_short((info.mouseData >> 16) & 0xFFFF).value
        if engine_state["rbutton_down"]:
            if not (user32.GetAsyncKeyState(0x02) & 0x8000):
                engine_state["rbutton_down"] = False
            else:
                engine_state["rbutton_used_for_volume"] = True
                action_queue.put_nowait(("volume", delta > 0))
                return 1
        action_queue.put_nowait(("roller", "RIGHT" if delta > 0 else "LEFT"))
        return 1

    return user32.CallNextHookEx(None, nCode, wParam, lParam)


def kbd_proc(nCode, wParam, lParam):
    info = KBDLLHOOKSTRUCT.from_address(lParam)
    if info.dwExtraInfo == SYNTHETIC_MARKER:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    vk = info.vkCode
    is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)

    if vk in (0x5B, 0x5C):
        engine_state["win_key_down"] = is_down
        if not is_down and engine_state["alt_tab_open"] and engine_state["gesture_button"] == "BUTTON_10":
            cancel_gesture()

    if vk == 0x44:  # 'D'
        now = time.monotonic()
        if is_down and engine_state["win_key_down"]:
            if engine_state["is_gesture_active"] and engine_state["gesture_button"] == "BUTTON_10":
                return 1
            cancel_gesture()
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            engine_state["is_gesture_active"] = True
            engine_state["gesture_button"] = "BUTTON_10"
            engine_state["start_x"] = pt.x
            engine_state["start_y"] = pt.y
            engine_state["start_time"] = now
            engine_state["expire_time"] = now + 0.45
            engine_state["direction_locked"] = None
            threading.Timer(0.46, lambda: action_queue.put_nowait(("btn10_timeout", now))).start()
            return 1

    return user32.CallNextHookEx(None, nCode, wParam, lParam)


def hook_thread_fn():
    app_state["hook_thread_id"] = kernel32.GetCurrentThreadId()
    c_mouse = HOOKPROC(mouse_proc_safe)
    c_kbd = HOOKPROC(kbd_proc_safe)
    h_m = user32.SetWindowsHookExW(WH_MOUSE_LL, c_mouse, None, 0)
    h_k = user32.SetWindowsHookExW(WH_KEYBOARD_LL, c_kbd, None, 0)
    app_state["hm"] = int(h_m or 0)
    app_state["hk"] = int(h_k or 0)

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    if h_m:
        user32.UnhookWindowsHookEx(h_m)
    if h_k:
        user32.UnhookWindowsHookEx(h_k)


def mouse_proc_safe(nCode, wParam, lParam):
    if nCode < 0 or not app_state["engine_enabled"]:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)
    if wParam == WM_MOUSEMOVE and not engine_state["is_gesture_active"]:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)
    try:
        app_state["mouse_events"] += 1
        if wParam != WM_MOUSEMOVE:
            app_state["last_events"] = (app_state["last_events"] + [f"M:{hex(wParam)}"])[-15:]
        return mouse_proc(nCode, wParam, lParam)
    except Exception as e:
        app_state["last_errors"] = (app_state["last_errors"] + [f"mouse:{e}"])[-10:]
        return user32.CallNextHookEx(None, nCode, wParam, lParam)


def kbd_proc_safe(nCode, wParam, lParam):
    if nCode < 0 or not app_state["engine_enabled"]:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)
    try:
        app_state["kbd_events"] += 1
        return kbd_proc(nCode, wParam, lParam)
    except Exception as e:
        app_state["last_errors"] = (app_state["last_errors"] + [f"kbd:{e}"])[-10:]
        return user32.CallNextHookEx(None, nCode, wParam, lParam)


# ---------------------------------------------------------------------------
# Hardware Hotplug & Per-App Foreground Monitor Thread
# ---------------------------------------------------------------------------
def monitor_thread_fn(tray_ref):
    was_connected = False
    last_hwnd = 0
    last_app = ""
    tick = 0
    while app_state["running"]:
        hwnd = user32.GetForegroundWindow() or 0
        if hwnd != last_hwnd:
            last_hwnd = hwnd
            proc = get_foreground_process_name() or "desktop"
            mode = resolve_roller_mode(proc)
            if proc != last_app or mode != app_state["active_roller_mode"]:
                last_app = proc
                app_state["active_app"] = proc
                app_state["active_roller_mode"] = mode
                label = f"{proc} ({mode})" if profiles_config.get("per_app_enabled", True) else "Global Mode"
                broadcast_event({"app": label, "rollerMode": mode})

        if tick % 5 == 0:
            path, adapter = find_adapter_device()
            is_conn = bool(path)
            app_state["col04_path"] = path
            app_state["hardware_connected"] = is_conn
            app_state["adapter_name"] = adapter["name"] if adapter else "Universal Mouse (OS Mode)"

            prev_arch = app_state["archetype"]
            prev_name = app_state["mouse_name"]
            detected = detect_connected_mouse()
            apply_active_archetype(detected, is_conn)
            if app_state["archetype"] != prev_arch or app_state["mouse_name"] != prev_name:
                broadcast_event({
                    "archetype": app_state["archetype"],
                    "mouseName": app_state["mouse_name"],
                    "modelUrl": app_state["model_url"],
                    "capabilities": app_state["capabilities"],
                })

            if is_conn and not was_connected:
                time.sleep(0.4)
                ensure_hardware_buttons_stock()
                broadcast_event({
                    "connected": True,
                    "adapterName": app_state["adapter_name"],
                    "archetype": app_state["archetype"],
                    "mouseName": app_state["mouse_name"],
                    "modelUrl": app_state["model_url"],
                    "capabilities": app_state["capabilities"],
                    "engineActive": app_state["engine_enabled"],
                    "gesture": f"{app_state['adapter_name']} Connected",
                })
                if tray_ref[0]:
                    tray_ref[0].title = f"{DISPLAY_NAME} - {app_state['adapter_name']}"
                    tray_ref[0].update_menu()
            elif not is_conn and was_connected:
                broadcast_event({
                    "connected": False,
                    "adapterName": app_state["adapter_name"],
                    "archetype": app_state["archetype"],
                    "mouseName": app_state["mouse_name"],
                    "modelUrl": app_state["model_url"],
                    "capabilities": app_state["capabilities"],
                    "engineActive": app_state["engine_enabled"],
                })
                if tray_ref[0]:
                    tray_ref[0].title = f"{DISPLAY_NAME} - {app_state['mouse_name']}"
                    tray_ref[0].update_menu()

            was_connected = is_conn

        tick += 1
        time.sleep(0.5)


# ---------------------------------------------------------------------------
# Embedded HTTP & Native HID Bridge Server
# ---------------------------------------------------------------------------
MIME_MAP = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".glb": "model/gltf-binary",
    ".gltf": "model/gltf+json",
}


class StudioHandler(BaseHTTPRequestHandler):
    web_root = get_web_root()

    def log_message(self, format, *args):
        pass

    def _send_json(self, code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        req_path = self.path.split("?")[0]

        if req_path == "/api/status":
            self._send_json(200, {
                "connected": app_state["hardware_connected"],
                "adapterName": app_state["adapter_name"],
                "archetype": app_state["archetype"],
                "detectedArchetype": app_state["detected_archetype"],
                "selectedArchetype": profiles_config.get("selected_archetype", "auto"),
                "mouseName": app_state["mouse_name"],
                "modelUrl": app_state["model_url"],
                "capabilities": app_state["capabilities"],
                "archetypes": {k: {"id": v["id"], "label": v["label"]} for k, v in ARCHETYPES.items()},
                "engineActive": app_state["engine_enabled"],
                "startupEnabled": is_startup_enabled(),
                "activeApp": app_state["active_app"],
                "rollerMode": app_state["active_roller_mode"],
                "perAppEnabled": profiles_config.get("per_app_enabled", True),
                "rightClickVerticalVolume": profiles_config.get("right_click_vertical_volume", False),
                "port": self.server.server_port,
            })
            return

        if req_path == "/api/profiles":
            self._send_json(200, {
                "config": profiles_config,
                "activeApp": app_state["active_app"],
                "rollerMode": app_state["active_roller_mode"],
            })
            return

        if req_path == "/api/debug":
            self._send_json(200, {
                "hm": app_state["hm"],
                "hk": app_state["hk"],
                "mouse_events": app_state["mouse_events"],
                "kbd_events": app_state["kbd_events"],
                "last_events": app_state["last_events"],
                "last_errors": app_state["last_errors"],
                "engine_state": {k: v for k, v in engine_state.items() if k not in ("tap_counts", "tap_timers")},
            })
            return

        if req_path == "/api/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            q = queue.Queue(maxsize=64)
            with sse_Lock:
                sse_clients.append(q)
            try:
                label = f"{app_state['active_app']} ({app_state['active_roller_mode']})"
                init_msg = f"data: {json.dumps({'connected': app_state['hardware_connected'], 'adapterName': app_state['adapter_name'], 'engineActive': app_state['engine_enabled'], 'app': label})}\n\n".encode("utf-8")
                self.wfile.write(init_msg)
                self.wfile.flush()
                while app_state["running"]:
                    try:
                        msg = q.get(timeout=15)
                        self.wfile.write(msg)
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except Exception:
                pass
            finally:
                with sse_Lock:
                    if q in sse_clients:
                        sse_clients.remove(q)
            return

        if req_path in ("/", ""):
            req_path = "/index.html"

        safe_rel = os.path.normpath(req_path.lstrip("/"))
        file_path = os.path.abspath(os.path.join(self.web_root, safe_rel))
        if not file_path.startswith(os.path.abspath(self.web_root)) or not os.path.isfile(file_path):
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"404 Not Found")
            return

        ext = os.path.splitext(file_path)[1].lower()
        ctype = MIME_MAP.get(ext) or mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        with open(file_path, "rb") as f:
            data = f.read()

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        global profiles_config
        req_path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}

        if req_path == "/api/hid/feature":
            report_id = int(body.get("reportId", 6))
            payload = body.get("payload", [])
            ok = send_hid_feature(report_id, payload)
            self._send_json(200, {"ok": ok})
            return

        if req_path == "/api/sync-stock":
            ok = ensure_hardware_buttons_stock()
            self._send_json(200, {"ok": ok})
            return

        if req_path == "/api/engine/toggle":
            toggle_gesture_engine()
            self._send_json(200, {"engineActive": app_state["engine_enabled"]})
            return

        if req_path == "/api/profiles":
            if not isinstance(body, dict):
                self._send_json(400, {"error": "Expected a JSON object"})
                return
            threshold = body.get("flick_threshold_px", DEFAULT_CONFIG["flick_threshold_px"])
            if type(threshold) is not int or not 5 <= threshold <= 100:
                self._send_json(400, {"error": "Flick distance must be an integer from 5 to 100 px"})
                return

            with config_lock:
                updated = profiles_config.copy()
                for key in ("per_app_enabled", "right_click_vertical_volume"):
                    if key in body:
                        updated[key] = bool(body[key])
                if "flick_threshold_px" in body:
                    updated["flick_threshold_px"] = threshold
                if isinstance(body.get("gesture_map"), dict):
                    updated["gesture_map"] = body["gesture_map"]
                if "selected_archetype" in body:
                    updated["selected_archetype"] = str(body["selected_archetype"])
                if not save_config(updated):
                    self._send_json(500, {"error": "Could not save profiles"})
                    return
                profiles_config = updated

            if "selected_archetype" in body:
                apply_active_archetype(None, app_state["hardware_connected"])
                broadcast_event({
                    "archetype": app_state["archetype"],
                    "mouseName": app_state["mouse_name"],
                    "modelUrl": app_state["model_url"],
                    "capabilities": app_state["capabilities"],
                })
            app_state["active_roller_mode"] = resolve_roller_mode(app_state["active_app"])
            broadcast_event({"gesture": "Profiles Saved"})
            self._send_json(200, {"ok": True, "config": profiles_config, "archetype": app_state["archetype"], "modelUrl": app_state["model_url"], "capabilities": app_state["capabilities"]})
            return

        self._send_json(404, {"error": "Unknown endpoint"})


# ---------------------------------------------------------------------------
# System Tray Icon & Main Entrypoint
# ---------------------------------------------------------------------------
def create_tray_icon_image():
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([2, 2, size - 3, size - 3], fill=(13, 15, 20, 255), outline=(212, 175, 55, 255), width=3)
    draw.ellipse([16, 12, 48, 52], fill=(22, 26, 36, 255), outline=(0, 229, 255, 220), width=2)
    draw.rounded_rectangle([28, 18, 36, 34], radius=3, fill=(212, 175, 55, 255))
    return img


def get_active_port_file():
    return os.path.join(os.path.dirname(get_config_path()), "active_port.txt")


def open_studio_ui(icon=None, item=None):
    port = PORT
    try:
        pf = get_active_port_file()
        if os.path.isfile(pf):
            with open(pf, "r", encoding="utf-8") as f:
                port = int(f.read().strip())
    except Exception:
        port = PORT
    webbrowser.open(f"http://127.0.0.1:{port}")


def main():
    mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    mutex_error = kernel32.GetLastError()
    if not mutex:
        raise ctypes.WinError(mutex_error)
    if mutex_error == 183:
        kernel32.CloseHandle(mutex)
        open_studio_ui()
        return

    is_bg = "--background" in sys.argv

    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), StudioHandler)
    except OSError as error:
        if error.errno != errno.EADDRINUSE and error.winerror not in (10013, 10048):
            raise
        server = ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler)

    actual_port = server.server_address[1]
    try:
        with open(get_active_port_file(), "w", encoding="utf-8") as f:
            f.write(str(actual_port))
    except Exception:
        pass

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    wk_thread = threading.Thread(target=action_worker_fn, daemon=True)
    wk_thread.start()

    hk_thread = threading.Thread(target=hook_thread_fn, daemon=True)
    hk_thread.start()

    tray_ref = [None]
    mon_thread = threading.Thread(target=monitor_thread_fn, args=(tray_ref,), daemon=True)
    mon_thread.start()

    def toggle_engine(icon, item):
        toggle_gesture_engine()
        icon.update_menu()

    def toggle_per_app(icon, item):
        global profiles_config
        with config_lock:
            updated = profiles_config.copy()
            updated["per_app_enabled"] = not updated.get("per_app_enabled", True)
            if not save_config(updated):
                broadcast_event({"gesture": "Could not save profiles"})
                return
            profiles_config = updated
        app_state["active_roller_mode"] = resolve_roller_mode(app_state["active_app"])
        icon.update_menu()

    def toggle_rc_vert_vol(icon, item):
        global profiles_config
        with config_lock:
            updated = profiles_config.copy()
            updated["right_click_vertical_volume"] = not updated.get("right_click_vertical_volume", False)
            if not save_config(updated):
                broadcast_event({"gesture": "Could not save profiles"})
                return
            profiles_config = updated
        icon.update_menu()

    sync_pending = threading.Lock()

    def sync_stock(icon, item):
        if not sync_pending.acquire(blocking=False):
            return

        def run_sync():
            try:
                ok = ensure_hardware_buttons_stock()
                broadcast_event({"gesture": "EEPROM Synced" if ok else "Universal OS Mode (No HID Adapter)"})
            finally:
                sync_pending.release()

        threading.Thread(target=run_sync, daemon=True).start()

    def toggle_startup(icon, item):
        set_startup_enabled(not is_startup_enabled())
        icon.update_menu()

    def quit_app(icon, item):
        app_state["running"] = False
        action_queue.put_nowait(("shutdown",))
        wk_thread.join(timeout=1)
        if app_state["hook_thread_id"]:
            user32.PostThreadMessageW(app_state["hook_thread_id"], WM_QUIT, 0, 0)
        try:
            server.shutdown()
        except Exception:
            pass
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem(
            lambda item: f"Mode: {app_state['adapter_name']}",
            None,
            enabled=False,
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open 3D Mouse Studio", open_studio_ui, default=True),
        pystray.MenuItem(
            "Gesture & Trackpad Engine",
            toggle_engine,
            checked=lambda item: app_state["engine_enabled"],
        ),
        pystray.MenuItem(
            "Smart Per-App Profiles",
            toggle_per_app,
            checked=lambda item: profiles_config.get("per_app_enabled", True),
        ),
        pystray.MenuItem(
            "Right-Click + Vertical Scroll = Volume",
            toggle_rc_vert_vol,
            checked=lambda item: profiles_config.get("right_click_vertical_volume", False),
        ),
        pystray.MenuItem("Re-Sync HID Adapter (Optional)", sync_stock),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            "Run at Windows Startup",
            toggle_startup,
            checked=lambda item: is_startup_enabled(),
        ),
        pystray.MenuItem("Exit", quit_app),
    )

    icon = pystray.Icon(APP_NAME, create_tray_icon_image(), DISPLAY_NAME, menu)
    tray_ref[0] = icon

    if not is_bg:
        threading.Timer(0.6, open_studio_ui).start()

    try:
        icon.run()
    finally:
        app_state["running"] = False
        if mutex:
            kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
