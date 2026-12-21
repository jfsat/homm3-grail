#!/usr/bin/env python3
# debug_linux.py - Diagnostics for HoMM3 / HotA processes running under Wine on Linux
import os
import sys
import re

print("=" * 70)
print("  HoMM3 Linux / Wine Memory Diagnostics")
print("=" * 70)

# Check ptrace scope
if os.path.exists("/proc/sys/kernel/yama/ptrace_scope"):
    with open("/proc/sys/kernel/yama/ptrace_scope") as f:
        scope = f.read().strip()
    print(f"[*] /proc/sys/kernel/yama/ptrace_scope: {scope} (0 = allow, >0 = restricted)")

# Scan all processes in /proc
candidates = []
for entry in sorted(os.listdir("/proc"), key=lambda x: int(x) if x.isdigit() else 999999):
    if not entry.isdigit():
        continue
    pid = int(entry)
    cmdline_path = f"/proc/{pid}/cmdline"
    try:
        with open(cmdline_path, "rb") as f:
            raw = f.read()
    except OSError:
        continue

    args = [a.decode("latin1", errors="ignore") for a in raw.split(b"\x00") if a]
    full_cmd = " ".join(args)
    lower = full_cmd.lower()

    if any(k in lower for k in ("hero", "h3", "hota", "wine")):
        comm = ""
        try:
            with open(f"/proc/{pid}/comm") as f:
                comm = f.read().strip()
        except OSError:
            pass
        candidates.append((pid, comm, args))

print(f"\n[*] Found {len(candidates)} candidate processes matching 'hero', 'h3', 'hota', or 'wine':")
for pid, comm, args in candidates:
    print(f"\n  PID {pid} [{comm}]:")
    for i, a in enumerate(args[:6]):
        print(f"    argv[{i}]: {repr(a)}")

# Search for Orrin in candidates
print("\n" + "=" * 70)
print("  Scanning Candidate Processes for HoMM3 Hero Array (Orrin)")
print("=" * 70)

found_any = False
for pid, comm, args in candidates:
    # Try opening /proc/<pid>/mem
    try:
        mem = open(f"/proc/{pid}/mem", "rb", buffering=0)
    except PermissionError:
        print(f"\n[-] PID {pid} [{comm}]: Permission denied opening /proc/{pid}/mem (try: sudo sysctl -w kernel.yama.ptrace_scope=0)")
        continue
    except OSError as e:
        print(f"\n[-] PID {pid} [{comm}]: Cannot open /proc/{pid}/mem: {e}")
        continue

    # Read /proc/<pid>/maps
    maps_path = f"/proc/{pid}/maps"
    try:
        with open(maps_path, "r") as f:
            lines = f.readlines()
    except OSError:
        mem.close()
        continue

    rw_regions = []
    for line in lines:
        parts = line.split()
        if len(parts) >= 2 and ("r" in parts[1] or "w" in parts[1]):
            s_str, e_str = parts[0].split("-")
            start = int(s_str, 16)
            end = int(e_str, 16)
            rw_regions.append((start, end, parts[1], parts[-1] if len(parts) > 5 else ""))

    # Search for Orrin in all readable regions
    needle = b"Orrin\x00"
    valeska = b"Valeska\x00"
    matches = []

    for start, end, perm, path in rw_regions:
        # Scan regions up to 4GB (32-bit Windows space) and general mappings
        size = end - start
        if size > 64 * 1024 * 1024:  # skip gigantic >64MB regions
            continue
        try:
            mem.seek(start)
            data = mem.read(size)
        except OSError:
            continue
        if not data:
            continue

        pos = data.find(needle)
        while pos != -1:
            cand = start + pos
            # Check if Valeska is 1170 bytes later
            has_valeska = False
            if pos + 1170 + 8 <= len(data):
                if data[pos + 1170 : pos + 1170 + 8].startswith(valeska):
                    has_valeska = True
            matches.append((cand, perm, path, has_valeska))
            pos = data.find(needle, pos + 1)

    mem.close()

    if matches:
        found_any = True
        print(f"\n[+] PID {pid} [{comm}]: FOUND {len(matches)} match(es) for 'Orrin\\0':")
        for addr, perm, path, has_v in matches:
            v_str = "YES (+1170 Valeska found -> TRUE HERO ARRAY!)" if has_v else "No (string only)"
            print(f"    Address: 0x{addr:08X} [{perm}] ({path}) - Hero Array: {v_str}")
    else:
        print(f"[-] PID {pid} [{comm}]: {len(rw_regions)} mapped regions checked, 'Orrin' not found.")

if not found_any:
    print("\n[!] No running process contained the Hero array.")
    print("    Make sure the game is currently inside a map (not at the main menu).")
print("=" * 70)
