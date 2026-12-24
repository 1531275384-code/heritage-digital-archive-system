"""实际宿主与解释器信息，用于标识实验记录。"""
import ctypes
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
import os
from pathlib import Path
import platform
import re
import sqlite3
import struct
import subprocess
import sys


def source_revision(root: Path) -> str | None:
    """Read the revision from the current checkout or an exported source archive."""
    if (root / ".git").exists():
        try:
            candidate = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            candidate = ""
        if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", candidate):
            return candidate
    try:
        candidate = (root / "benchmarks" / "source_revision.txt").read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None
    return candidate if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", candidate) else None


def windows_hardware():
    import winreg

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        brand = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    memory = (ctypes.c_ulonglong * 8)()
    ctypes.cast(memory, ctypes.POINTER(ctypes.c_uint32))[0] = ctypes.sizeof(memory)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError(ctypes.get_last_error())
    size = ctypes.c_uint32()
    kernel.GetLogicalProcessorInformationEx(0, None, ctypes.byref(size))
    topology = ctypes.create_string_buffer(size.value)
    if not kernel.GetLogicalProcessorInformationEx(0, topology, ctypes.byref(size)):
        raise ctypes.WinError(ctypes.get_last_error())
    offset, cores = 0, 0
    while offset < size.value:
        relationship, length = struct.unpack_from("<II", topology, offset)
        if relationship == 0:
            cores += 1
        offset += length
    return {"cpu_model": brand, "physical_cores": cores, "memory_bytes": memory[1]}


def peak_rss():
    if sys.platform != "win32":
        import resource
        raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return raw if sys.platform == "darwin" else raw * 1024

    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("page_faults", ctypes.c_uint32),
                    *((name, ctypes.c_size_t) for name in ("peak_rss", "rss", "quota_peak_paged", "quota_paged",
                        "quota_peak_nonpaged", "quota_nonpaged", "pagefile", "peak_pagefile"))]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    process = kernel.GetCurrentProcess()
    stats = Counters()
    stats.cb = ctypes.sizeof(stats)
    query = kernel.K32GetProcessMemoryInfo
    query.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_uint32)
    if not query(process, ctypes.byref(stats), stats.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return stats.peak_rss


def environment():
    hardware = windows_hardware() if sys.platform == "win32" else {
        "cpu_model": platform.processor(), "physical_cores": None, "memory_bytes": None,
    }
    return {**hardware, "logical_cpus": os.cpu_count(), "os": platform.platform(), "machine": platform.machine(),
            "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "packages": {name: version(name) for name in ("Flask", "Werkzeug", "Waitress")},
            "algorithm_implementation": "Python standard library, repository algorithms package",
            "start_time": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
            "git_commit": source_revision(Path(__file__).resolve().parents[1])}
