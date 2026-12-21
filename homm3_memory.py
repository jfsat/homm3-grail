# homm3_memory.py - HoMM3 Memory Engine (SoD / Complete and Horn of the Abyss)
#
# Platform backends:
#   * Windows: Win32 API via ctypes (ReadProcessMemory / WriteProcessMemory)
#   * Linux:   the game runs under Wine; memory is accessed through /proc/<pid>/mem
#
# All hero offsets below are relative to the hero's *name* field (struct + 0x23),
# which is the convention the rest of the trainer uses for "hero_addr".
import os
import re
import sys
import time
import struct
import threading

import game_data

IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

PROCESS_ALL_ACCESS = 0x1F0FFF
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008

HERO_STRUCT_SIZE = 1170  # 0x492 bytes per hero struct in HoMM3 Complete / HotA

# Executable names we recognise (lower-case)
SOD_EXE_NAMES = ("heroes3_hd.exe", "heroes3.exe", "heroes3hd.exe", "heroes3 hd.exe")
HOTA_EXE_NAMES = ("h3hota hd.exe", "h3hota.exe", "h3hota_hd.exe")
GAME_EXE_NAMES = SOD_EXE_NAMES + HOTA_EXE_NAMES

# Static pointers (exe is always loaded at 0x00400000, no ASLR)
PTR_GP_GAME = 0x00299538        # -> H3Main / game manager
PTR_CUR_PLAYER = 0x0029CCFC     # -> player struct whose turn it currently is
SOD_HERO_ARRAY_OFFSET = 0x21620  # gpGame + this = hero[0] (SoD layout)

# Hero struct offsets (relative to name field)
OFF_OWNER = -1          # int8 player color (0..7, -1 = unowned / prison / tavern)
OFF_HERO_ID = -9        # int32 hero id
OFF_MANA = -11          # int16
OFF_MAX_MV = 0x26
OFF_CUR_MV = 0x2A
OFF_EXP = 0x2E
OFF_LEVEL = 0x32
OFF_TROOP_TYPES = 0x6E
OFF_TROOP_COUNTS = 0x8A
OFF_SEC_MASTERY = 0xA6
OFF_SEC_POS_SOD = 0xC2  # 28 bytes of 1-based slot order (SoD only)
OFF_SEC_COUNT = 0xDE
OFF_EQUIPPED = 0x10A    # 19 x {int32 id, int32 subtype}
OFF_BACKPACK = 0x1B1    # 64 x {int32 id, int32 subtype}
OFF_SPELLS_KNOWN = 0x3C7
OFF_SPELLS_AVAIL = 0x40D
OFF_PRIMARY = 0x453
OFF_HOTA_EXT = 0x457    # HotA: pointer to extension struct; ext + 0x08 -> skill slot-order array

# Legacy block used by snapshot / restore (covers equipped + locks + backpack)
INV_BLOCK_START = 0x106
INV_BLOCK_SIZE = 684

PLAYER_COLORS = ["Red", "Blue", "Tan", "Green", "Orange", "Purple", "Teal", "Pink"]


# =============================================================================
# Platform backends
# =============================================================================
class _WindowsBackend:
    def __init__(self):
        self.kernel32 = ctypes.windll.kernel32
        self.handle = None
        self.pid = None

    def find_process(self):
        class PROCESSENTRY32(ctypes.Structure):
            _fields_ = [
                ('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG),
                ('dwFlags', wintypes.DWORD), ('szExeFile', ctypes.c_char * 260)
            ]
        snap = self.kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        entry = PROCESSENTRY32()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32)
        found = (None, None)
        if self.kernel32.Process32First(snap, ctypes.byref(entry)):
            while True:
                exe = entry.szExeFile.decode('ansi', errors='ignore')
                if exe.lower() in GAME_EXE_NAMES:
                    found = (entry.th32ProcessID, exe)
                    break
                if not self.kernel32.Process32Next(snap, ctypes.byref(entry)):
                    break
        self.kernel32.CloseHandle(snap)
        return found

    def open(self, pid):
        self.pid = pid
        self.handle = self.kernel32.OpenProcess(
            PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION,
            False, pid)
        if not self.handle:
            return False, 'Try running as Administrator.'
        return True, ''

    def close(self):
        if self.handle:
            try:
                self.kernel32.CloseHandle(self.handle)
            except Exception:
                pass
        self.handle = None
        self.pid = None

    def is_alive(self):
        if not self.handle:
            return False
        exit_code = wintypes.DWORD()
        if self.kernel32.GetExitCodeProcess(self.handle, ctypes.byref(exit_code)):
            return exit_code.value == 259  # STILL_ACTIVE
        return False

    def read(self, addr, length):
        buf = ctypes.create_string_buffer(length)
        read = ctypes.c_size_t()
        if self.kernel32.ReadProcessMemory(self.handle, ctypes.c_void_p(addr), buf, length, ctypes.byref(read)):
            return buf.raw[:read.value]
        return None

    def write(self, addr, data):
        written = ctypes.c_size_t()
        buf = ctypes.create_string_buffer(bytes(data), len(data))
        return bool(self.kernel32.WriteProcessMemory(self.handle, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(written)))

    def module_base(self, exe_name):
        class MODULEENTRY32(ctypes.Structure):
            _fields_ = [
                ('dwSize', wintypes.DWORD), ('th32ModuleID', wintypes.DWORD),
                ('th32ProcessID', wintypes.DWORD), ('GlblcntUsage', wintypes.DWORD),
                ('ProccntUsage', wintypes.DWORD), ('modBaseAddr', ctypes.c_void_p),
                ('modBaseSize', wintypes.DWORD), ('hModule', wintypes.HMODULE),
                ('szModule', ctypes.c_char * 256), ('szExePath', ctypes.c_char * 260)
            ]
        base = None
        snap = self.kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, self.pid)
        me = MODULEENTRY32()
        me.dwSize = ctypes.sizeof(MODULEENTRY32)
        if self.kernel32.Module32First(snap, ctypes.byref(me)):
            while True:
                if me.szModule.decode('ansi', errors='ignore').lower() == exe_name.lower():
                    base = me.modBaseAddr
                    break
                if not self.kernel32.Module32Next(snap, ctypes.byref(me)):
                    break
        self.kernel32.CloseHandle(snap)
        return base

    def writable_regions(self, lo=0x00400000, hi=0x7FFF0000):
        class MEMORY_BASIC_INFORMATION(ctypes.Structure):
            _fields_ = [
                ('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wintypes.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wintypes.DWORD), ('Protect', wintypes.DWORD), ('Type', wintypes.DWORD)
            ]
        mbi = MEMORY_BASIC_INFORMATION()
        cur = lo
        while cur < hi:
            if not self.kernel32.VirtualQueryEx(self.handle, ctypes.c_void_p(cur), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                break
            size = mbi.RegionSize or 0x1000
            # MEM_COMMIT and PAGE_READWRITE / PAGE_WRITECOPY / PAGE_EXECUTE_READWRITE
            if mbi.State == 0x1000 and (mbi.Protect & 0x04 or mbi.Protect & 0x08 or mbi.Protect & 0x40):
                yield cur, size
            cur += size


class _LinuxBackend:
    """Accesses a Wine-hosted HoMM3 process via /proc/<pid>/mem."""

    def __init__(self):
        self.pid = None
        self.mem = None

    @staticmethod
    def _exe_basename(path):
        return re.split(r'[\\/]', path.strip())[-1].lower()

    def find_process(self):
        matches = []
        for entry in os.listdir('/proc'):
            if not entry.isdigit():
                continue
            pid = int(entry)
            try:
                with open(f'/proc/{pid}/cmdline', 'rb') as fh:
                    raw = fh.read()
            except OSError:
                continue
            argv = raw.split(b'\x00')
            for arg in argv:
                if not arg:
                    continue
                name = self._exe_basename(arg.decode('utf-8', errors='ignore'))
                if name in GAME_EXE_NAMES:
                    matches.append((pid, name))
                    break
        if not matches:
            return None, None
        # Prioritize HotA executables over SoD, and newer processes (higher PID) over older ones
        matches.sort(key=lambda item: (1 if item[1] in HOTA_EXE_NAMES or 'hota' in item[1] else 0, item[0]), reverse=True)
        return matches[0]

    def open(self, pid):
        self.pid = pid
        try:
            self.mem = open(f'/proc/{pid}/mem', 'r+b', buffering=0)
            # Probe a read to surface permission problems immediately
            self.mem.seek(0x00400000)
            self.mem.read(2)
        except PermissionError:
            self.close()
            return False, ('Permission denied reading game memory. Run the launcher again and allow the '
                           'ptrace setting change, or run: sudo sysctl -w kernel.yama.ptrace_scope=0')
        except OSError as e:
            self.close()
            return False, f'Could not open game memory: {e}'
        return True, ''

    def close(self):
        if self.mem:
            try:
                self.mem.close()
            except Exception:
                pass
        self.mem = None
        self.pid = None

    def is_alive(self):
        return bool(self.mem) and self.pid is not None and os.path.exists(f'/proc/{self.pid}')

    def read(self, addr, length):
        try:
            self.mem.seek(addr)
            return self.mem.read(length)
        except (OSError, ValueError, OverflowError):
            return None

    def write(self, addr, data):
        try:
            self.mem.seek(addr)
            return self.mem.write(bytes(data)) == len(data)
        except (OSError, ValueError, OverflowError):
            return False

    def module_base(self, exe_name):
        return None  # Wine loads the (non-relocatable) exe at 0x00400000

    def writable_regions(self, lo=0x00010000, hi=0xFFFFFFFFFFFF):
        try:
            with open(f'/proc/{self.pid}/maps', 'r') as fh:
                lines = fh.readlines()
        except OSError:
            return
        for line in lines:
            parts = line.split()
            if len(parts) < 2 or 'r' not in parts[1]:
                continue
            # Skip read-only file mappings that aren't anonymous or heap/stack
            perm = parts[1]
            if 'w' not in perm and len(parts) > 5 and parts[5].endswith(('.so', '.dll', '.exe', '.lod', '.snd', '.vid')):
                continue
            start, end = (int(x, 16) for x in parts[0].split('-'))
            if end <= lo or start >= hi:
                continue
            size = end - start
            if size > 128 * 1024 * 1024:  # skip gigantic >128MB mappings (e.g. GPU VRAM)
                continue
            yield start, size


# =============================================================================
# Main memory engine
# =============================================================================
class HoMM3Memory:
    def __init__(self):
        self.backend = _WindowsBackend() if IS_WINDOWS else _LinuxBackend()
        self.pid = None
        self.exe_name = None
        self.module_base = None
        self.first_hero_addr = None  # Orrin's name address
        self.hero_count = 0
        self.is_hota = False

        # Multi-Hero Freeze controls
        self._freeze_thread = None
        self._freeze_stop_event = threading.Event()
        self.frozen_skills_heroes = {}       # dict: hero_addr -> list[int] (skill masteries)
        self.frozen_movement_heroes = set()  # set: hero_addr
        self.frozen_mana_heroes = set()      # set: hero_addr
        self.freeze_interval = 0.20

    # ------------------------------------------------------------------ info
    @property
    def game_name(self):
        return "HotA" if self.is_hota else "SoD"

    @property
    def num_skills(self):
        return 30 if self.is_hota else 28

    @property
    def max_artifact_id(self):
        return 165 if self.is_hota else 143

    @property
    def num_equip_slots(self):
        # Slot 18 (Misc 5) only exists in HotA
        return 19 if self.is_hota else 18

    def is_connected(self):
        return self.backend.is_alive()

    # ------------------------------------------------------------ connection
    def connect(self):
        self.disconnect()
        pid, exe = self.backend.find_process()
        if not pid:
            return False, 'Heroes of Might and Magic III process not found.'

        ok, err = self.backend.open(pid)
        if not ok:
            return False, f'Failed to open process {exe} (PID: {pid}). {err}'

        self.pid = pid
        self.exe_name = exe
        self.is_hota = exe.lower() in HOTA_EXE_NAMES or 'hota' in exe.lower()
        self.module_base = self.backend.module_base(exe) or 0x00400000

        hero0 = self._locate_hero_array()
        if not hero0:
            self.backend.close()
            return False, 'Could not locate the Heroes structure in memory (is a map loaded?).'

        self.first_hero_addr = hero0
        self.hero_count = self._count_heroes(hero0)
        if self.hero_count > 156:
            self.is_hota = True
        self._start_freeze_thread()
        return True, f'Connected to {exe} [{self.game_name}] (PID: {pid}, {self.hero_count} heroes)'

    def disconnect(self):
        self._stop_freeze_thread()
        self.clear_all_hero_freezes()
        self.backend.close()
        self.pid = None
        self.first_hero_addr = None
        self.hero_count = 0

    def _looks_like_hero_array(self, name_addr):
        if not name_addr or name_addr < 0x10000:
            return False
        # The first 3 heroes across the 1170-byte struct stride are always Orrin, Valeska, Edric
        if not self.read_string(name_addr, 10).startswith("Orrin"):
            return False
        if not self.read_string(name_addr + HERO_STRUCT_SIZE, 10).startswith("Valeska"):
            return False
        if not self.read_string(name_addr + 2 * HERO_STRUCT_SIZE, 10).startswith("Edric"):
            return False
        return True

    def _count_heroes(self, name_addr):
        count = 0
        for i in range(256):
            name = self.read_string(name_addr + i * HERO_STRUCT_SIZE, 20)
            if not name or len(name) < 2 or not all(32 <= ord(c) < 127 for c in name):
                break
            count += 1
        return count

    def _locate_hero_array(self):
        # 1. Standard SoD layout: gpGame + 0x21620
        gp_game = self.read_uint32(self.module_base + PTR_GP_GAME)
        if gp_game:
            cand = gp_game + SOD_HERO_ARRAY_OFFSET + 0x23
            if self._looks_like_hero_array(cand):
                return cand
        # 2. Legacy: Red player struct + 0xB73 (what older trainer versions used)
        cur_player = self.read_uint32(self.module_base + PTR_CUR_PLAYER)
        if cur_player:
            cand = cur_player + 0xB73
            if self._looks_like_hero_array(cand):
                return cand
        # 3. HotA relocates the (enlarged) hero table to the heap -> pattern scan
        return self._scan_for_hero_array()

    def _scan_for_hero_array(self):
        chunk = 4 * 1024 * 1024
        needle = b'Orrin\x00'
        regions = list(self.backend.writable_regions())
        print(f"[*] Scanning {len(regions)} memory regions for Hero array (Orrin/Valeska)...")
        for base, size in regions:
            off = 0
            while off < size:
                n = min(chunk, size - off)
                data = self.backend.read(base + off, n)
                if data:
                    pos = data.find(needle)
                    while pos != -1:
                        cand = base + off + pos
                        if self._looks_like_hero_array(cand):
                            print(f"[+] Found Hero array at 0x{cand:08X}!")
                            return cand
                        pos = data.find(needle, pos + 1)
                if off + n >= size:
                    break
                off += n - len(needle)  # small overlap so a name split across chunks is still found
        print("[-] Hero array pattern scan finished: no valid hero array found.")
        return None

    # -------------------------------------------------- read/write primitives
    def read_bytes(self, addr, length):
        return self.backend.read(addr, length)

    def write_bytes(self, addr, data_bytes):
        return self.backend.write(addr, data_bytes)

    def _read_fmt(self, addr, fmt, default):
        size = struct.calcsize(fmt)
        b = self.backend.read(addr, size)
        if b and len(b) == size:
            return struct.unpack(fmt, b)[0]
        return default

    def _write_fmt(self, addr, fmt, value):
        return self.backend.write(addr, struct.pack(fmt, value))

    def read_int8(self, addr):
        return self._read_fmt(addr, '<b', -1)

    def read_uint8(self, addr):
        return self._read_fmt(addr, '<B', 0)

    def write_uint8(self, addr, value):
        return self._write_fmt(addr, '<B', value & 0xFF)

    def read_int16(self, addr):
        return self._read_fmt(addr, '<h', 0)

    def write_int16(self, addr, value):
        return self._write_fmt(addr, '<h', max(-32768, min(32767, int(value))))

    def read_uint32(self, addr):
        return self._read_fmt(addr, '<I', 0)

    def write_uint32(self, addr, value):
        return self._write_fmt(addr, '<I', int(value) & 0xFFFFFFFF)

    def read_int32(self, addr):
        return self._read_fmt(addr, '<i', 0)

    def write_int32(self, addr, value):
        return self._write_fmt(addr, '<i', int(value))

    def read_string(self, addr, max_len=32):
        b = self.read_bytes(addr, max_len)
        if not b:
            return ''
        null_idx = b.find(b'\x00')
        if null_idx != -1:
            b = b[:null_idx]
        return b.decode('latin1', errors='ignore')

    # ------------------------------------------------------- hero operations
    def get_all_heroes(self):
        if not self.first_hero_addr:
            return []
        heroes = []
        for i in range(self.hero_count):
            addr = self.first_hero_addr + i * HERO_STRUCT_SIZE
            name = self.read_string(addr, 20)
            if not name:
                continue
            owner = self.read_int8(addr + OFF_OWNER)  # 0 = Red player, -1 = unhired / prison
            heroes.append({
                'index': i,
                'name': name,
                'address': addr,
                'level': self.read_uint8(addr + OFF_LEVEL),
                'cur_movement': self.read_int32(addr + OFF_CUR_MV),
                'max_movement': self.read_int32(addr + OFF_MAX_MV),
                'mana': self.read_int16(addr + OFF_MANA),
                'owner': owner,
                'owner_name': PLAYER_COLORS[owner] if 0 <= owner < 8 else None,
                'is_active': 0 <= owner < 8,
            })
        return heroes

    def get_hero_details(self, hero_addr):
        ps_bytes = self.read_bytes(hero_addr + OFF_PRIMARY, 4) or b'\x00\x00\x00\x00'
        if len(ps_bytes) != 4:
            ps_bytes = b'\x00\x00\x00\x00'
        atk, dfn, pwr, knw = struct.unpack('<4b', ps_bytes)
        n = self.num_skills
        owner = self.read_int8(hero_addr + OFF_OWNER)
        return {
            'name': self.read_string(hero_addr, 20),
            'address': hero_addr,
            'mana': self.read_int16(hero_addr + OFF_MANA),
            'max_movement': self.read_int32(hero_addr + OFF_MAX_MV),
            'cur_movement': self.read_int32(hero_addr + OFF_CUR_MV),
            'experience': self.read_int32(hero_addr + OFF_EXP),
            'level': self.read_uint8(hero_addr + OFF_LEVEL),
            'owner': owner,
            'owner_name': PLAYER_COLORS[owner] if 0 <= owner < 8 else None,
            # Primary skills (Attack, Defense, Power, Knowledge) - signed int8
            'attack': atk, 'defense': dfn, 'power': pwr, 'knowledge': knw,
            # Secondary skills (28 SoD / 30 HotA mastery bytes)
            'secondary_skills': [min(3, v) for v in (self.read_bytes(hero_addr + OFF_SEC_MASTERY, n) or b'\x00' * n)],
            'secondary_skills_count': self.read_int32(hero_addr + OFF_SEC_COUNT),
            # Spells known (70 bytes)
            'spells_known': list(self.read_bytes(hero_addr + OFF_SPELLS_KNOWN, 70) or b'\x00' * 70),
            # Troops (7 slots)
            'troop_types': [self.read_int32(hero_addr + OFF_TROOP_TYPES + i * 4) for i in range(7)],
            'troop_counts': [self.read_int32(hero_addr + OFF_TROOP_COUNTS + i * 4) for i in range(7)],
        }

    def set_movement(self, hero_addr, val=None):
        if val is None:
            max_mv = self.read_int32(hero_addr + OFF_MAX_MV)
            val = max_mv if max_mv > 0 else 2500
        return self.write_int32(hero_addr + OFF_CUR_MV, val)

    def set_mana(self, hero_addr, val=999):
        return self.write_int16(hero_addr + OFF_MANA, val)

    def set_primary_skills(self, hero_addr, atk, dfn, pwr, knw):
        vals = [min(127, max(-128, int(v))) for v in (atk, dfn, pwr, knw)]
        return self.write_bytes(hero_addr + OFF_PRIMARY, struct.pack('<4b', *vals))

    def adjust_primary_skills(self, hero_addr, delta):
        ps_bytes = self.read_bytes(hero_addr + OFF_PRIMARY, 4) or b'\x00\x00\x00\x00'
        if len(ps_bytes) != 4:
            ps_bytes = b'\x00\x00\x00\x00'
        cur = struct.unpack('<4b', ps_bytes)
        updated = [min(127, max(-128, cur[i] + int(delta[i]))) for i in range(4)]
        return self.write_bytes(hero_addr + OFF_PRIMARY, struct.pack('<4b', *updated))

    def _skill_position_addr(self, hero_addr):
        """Address of the per-skill 1-based slot-order array.
        SoD: inline at hero + 0xC2 (28 bytes).
        HotA: moved to an extension struct, because skills 28/29 occupy +0xC2/+0xC3."""
        if not self.is_hota:
            return OFF_SEC_POS_SOD + hero_addr
        ext = self.read_uint32(hero_addr + OFF_HOTA_EXT)
        if ext < 0x10000:
            return None
        pos = self.read_uint32(ext + 0x08)
        return pos if pos >= 0x10000 else None

    def set_secondary_skills(self, hero_addr, skill_levels):
        """
        Safely modifies secondary skills, their slot positions, and the learned count:
        1. Mastery levels (0=None, 1=Basic, 2=Advanced, 3=Expert) at hero_addr + 0xA6 (28 SoD / 30 HotA bytes)
        2. Slot positions (1-based slot index 1..8 for active skills, 0 for inactive)
           SoD: hero_addr + 0xC2 | HotA: *(*(hero_addr + 0x457) + 8)
        3. 4-byte count of learned secondary skills at hero_addr + 0xDE
        This ensures skills stick permanently and naturally in the game engine without reverting!
        """
        n = self.num_skills
        levels = [min(3, max(0, int(v))) for v in list(skill_levels)[:n]]
        levels += [0] * (n - len(levels))

        pos_addr = self._skill_position_addr(hero_addr)
        if pos_addr is None:
            return False  # Never write a partial update

        current_pos = list(self.read_bytes(pos_addr, n) or b'\x00' * n)

        # Collect existing active skills by their existing slot order
        existing = sorted((current_pos[sid], sid) for sid in range(n) if current_pos[sid] > 0 and levels[sid] > 0)
        active_ordered = [sid for _, sid in existing]

        # Append any newly activated skills
        for sid in range(n):
            if levels[sid] > 0 and sid not in active_ordered:
                active_ordered.append(sid)

        # Compute new 1-based positions (1..8 for first 8 skills, 0 for inactive/overflow)
        new_pos = [0] * n
        for slot_idx, sid in enumerate(active_ordered[:8]):
            new_pos[sid] = slot_idx + 1

        res1 = self.write_bytes(hero_addr + OFF_SEC_MASTERY, bytes(levels))
        res2 = self.write_bytes(pos_addr, bytes(new_pos))
        res3 = self.write_int32(hero_addr + OFF_SEC_COUNT, min(8, len(active_ordered)))
        return res1 and res2 and res3

    def teach_spells(self, hero_addr, spell_mask_70):
        # spell_mask_70 is list of 70 ints (0 or 1)
        b = bytes([1 if v else 0 for v in spell_mask_70[:70]])
        res1 = self.write_bytes(hero_addr + OFF_SPELLS_KNOWN, b)
        res2 = self.write_bytes(hero_addr + OFF_SPELLS_AVAIL, b)
        return res1 and res2

    # Troops operations (7 slots)
    def get_troops(self, hero_addr):
        return [(self.read_int32(hero_addr + OFF_TROOP_TYPES + i * 4),
                 self.read_int32(hero_addr + OFF_TROOP_COUNTS + i * 4)) for i in range(7)]

    def set_troops(self, hero_addr, troops_list):
        for i in range(min(7, len(troops_list))):
            t_id, count = troops_list[i]
            self.write_int32(hero_addr + OFF_TROOP_TYPES + i * 4, int(t_id))
            self.write_int32(hero_addr + OFF_TROOP_COUNTS + i * 4, max(0, int(count)))
        return True

    # ------------------------------------------- artifacts & inventory
    def get_equipped_artifacts(self, hero_addr):
        # 19 equipment slots: 0-12 Paperdoll, 13-16 War Machines, 17 Spell Book, 18 Misc 5 (HotA)
        # Each slot is {int32 artifact id, int32 subtype (spell id for scrolls)}
        equipped = []
        for i in range(19):
            slot_base = hero_addr + OFF_EQUIPPED + i * 8
            equipped.append((self.read_int32(slot_base), self.read_int32(slot_base + 4)))
        return equipped

    def set_equipped_artifact(self, hero_addr, slot_idx, art_id, mod=-1, adjust_stats=True):
        if 0 <= slot_idx < self.num_equip_slots:
            slot_base = hero_addr + OFF_EQUIPPED + slot_idx * 8
            new_aid = int(art_id)
            old_aid = self.read_int32(slot_base)
            ok1 = self.write_int32(slot_base, new_aid)
            ok2 = self.write_int32(slot_base + 4, int(mod))
            if ok1 and ok2 and adjust_stats and old_aid != new_aid:
                old_b = game_data.ARTIFACT_PRIMARY_BONUSES.get(old_aid, (0, 0, 0, 0))
                new_b = game_data.ARTIFACT_PRIMARY_BONUSES.get(new_aid, (0, 0, 0, 0))
                delta = tuple(new_b[i] - old_b[i] for i in range(4))
                if any(delta):
                    self.adjust_primary_skills(hero_addr, delta)
            return ok1 and ok2
        return False

    def _war_machine_map(self):
        wm = {
            'ballista': (13, 4),
            'ammo_cart': (14, 5),
            'first_aid': (15, 6),
            'catapult': (16, 3),
            'spell_book': (17, 0),
        }
        if self.is_hota:
            wm['cannon'] = (13, 146)  # Shares the Ballista slot
        return wm

    def get_war_machines(self, hero_addr):
        equipped = self.get_equipped_artifacts(hero_addr)
        return {key: equipped[slot][0] == aid for key, (slot, aid) in self._war_machine_map().items()}

    def set_war_machine(self, hero_addr, machine_name, enabled: bool):
        wm_map = self._war_machine_map()
        if machine_name not in wm_map:
            return False
        slot_idx, art_id = wm_map[machine_name]
        if enabled:
            return self.set_equipped_artifact(hero_addr, slot_idx, art_id)
        # Only clear the slot if it actually holds this machine (Ballista / Cannon share slot 13)
        current = self.read_int32(hero_addr + OFF_EQUIPPED + slot_idx * 8)
        if current == art_id:
            return self.set_equipped_artifact(hero_addr, slot_idx, -1)
        return True

    def get_backpack_artifacts(self, hero_addr):
        # 64 backpack slots starting at hero_addr + 0x1B1
        return [(self.read_int32(hero_addr + OFF_BACKPACK + i * 8),
                 self.read_int32(hero_addr + OFF_BACKPACK + i * 8 + 4)) for i in range(64)]

    def add_backpack_artifact(self, hero_addr, art_id, mod=-1):
        for i in range(64):
            slot_addr = hero_addr + OFF_BACKPACK + i * 8
            current_id = self.read_int32(slot_addr)
            if current_id < 0 or current_id > self.max_artifact_id:
                self.write_int32(slot_addr, int(art_id))
                self.write_int32(slot_addr + 4, int(mod))
                return True, i
        return False, -1

    def set_backpack_artifacts(self, hero_addr, items):
        """Compacts valid artifacts into indices 0..N-1 and pads remaining slots up to 64 with (-1, -1)."""
        valid = [(int(aid), int(mod)) for aid, mod in items if 0 <= int(aid) <= self.max_artifact_id][:64]
        padded = valid + [(-1, -1)] * (64 - len(valid))
        payload = b''.join(struct.pack('<ii', aid, mod) for aid, mod in padded)
        return self.write_bytes(hero_addr + OFF_BACKPACK, payload)

    def trade_backpack_artifacts(self, hero_addr, remove_slot_indices, add_artifact_ids):
        current = self.get_backpack_artifacts(hero_addr)
        remove_set = set(remove_slot_indices)
        kept = [
            (aid, mod)
            for idx, (aid, mod) in enumerate(current)
            if idx not in remove_set and 0 <= aid <= self.max_artifact_id
        ]
        added = [(int(aid), -1) for aid in add_artifact_ids]
        if len(kept) + len(added) > 64:
            return False, "Not enough space in backpack (max 64 slots)."
        if not self.set_backpack_artifacts(hero_addr, kept + added):
            return False, "Failed to write updated backpack to memory."
        return True, ""

    def assemble_combo_artifact(self, hero_addr, combo_id, component_ids):
        current_bp = self.get_backpack_artifacts(hero_addr)
        current_eq = self.get_equipped_artifacts(hero_addr)
        paperdoll_slots = list(range(13)) + ([18] if self.is_hota else [])

        used_bp = set()
        used_eq = set()
        for comp_id in component_ids:
            found = False
            for idx, (aid, _mod) in enumerate(current_bp):
                if idx not in used_bp and 0 <= aid <= self.max_artifact_id and aid == comp_id:
                    used_bp.add(idx)
                    found = True
                    break
            if found:
                continue
            for sidx in paperdoll_slots:
                if sidx < len(current_eq) and sidx not in used_eq and current_eq[sidx][0] == comp_id:
                    used_eq.add(sidx)
                    found = True
                    break
            if not found:
                return False, "Missing required component(s) to assemble combo."

        kept_bp = [
            (aid, mod)
            for idx, (aid, mod) in enumerate(current_bp)
            if idx not in used_bp and 0 <= aid <= self.max_artifact_id
        ]
        if len(kept_bp) + 1 > 64:
            return False, "Not enough space in backpack (max 64 slots)."

        for sidx in used_eq:
            self.set_equipped_artifact(hero_addr, sidx, -1, adjust_stats=True)
        if not self.set_backpack_artifacts(hero_addr, kept_bp + [(int(combo_id), -1)]):
            return False, "Failed to write assembled combo artifact to backpack."
        return True, ""

    def clean_inventory(self, hero_addr):
        # Scans backpack (64 slots * 8 bytes starting at hero_addr + 0x1B1)
        cleaned_count = 0
        empty_slot = struct.pack('<ii', -1, -1)
        for i in range(64):
            slot_addr = hero_addr + OFF_BACKPACK + i * 8
            art_id = self.read_int32(slot_addr)
            if art_id != -1 and (art_id < 0 or art_id > self.max_artifact_id):
                self.write_bytes(slot_addr, empty_slot)
                cleaned_count += 1
        return cleaned_count

    def backup_inventory(self, hero_addr):
        # Backup the full artifact block from 0x106 (equipped) through 0x3B1 (end of backpack)
        return self.read_bytes(hero_addr + INV_BLOCK_START, INV_BLOCK_SIZE)

    def restore_inventory(self, hero_addr, raw_bytes):
        if not raw_bytes or len(raw_bytes) != INV_BLOCK_SIZE:
            return False
        return self.write_bytes(hero_addr + INV_BLOCK_START, raw_bytes)

    # ---------------------------------------------------- resource operations
    RES_OFFSETS = {
        'Wood': 0x9C, 'Mercury': 0xA0, 'Ore': 0xA4, 'Sulfur': 0xA8,
        'Crystal': 0xAC, 'Gems': 0xB0, 'Gold': 0xB4
    }

    def _current_player_ptr(self):
        """Player struct of whoever's turn it is (follows hotseat turns automatically)."""
        if not self.is_connected():
            return None
        ptr = self.read_uint32(self.module_base + PTR_CUR_PLAYER)
        if ptr < 0x10000:
            return None
        color = self.read_int8(ptr)
        return ptr if 0 <= color < 8 else None

    def get_current_player_color(self):
        ptr = self._current_player_ptr()
        if ptr is None:
            return None
        return PLAYER_COLORS[self.read_int8(ptr)]

    def get_resources(self):
        ptr = self._current_player_ptr()
        if ptr is None:
            return {}
        return {name: self.read_uint32(ptr + off) for name, off in self.RES_OFFSETS.items()}

    def set_resource(self, name, amount):
        ptr = self._current_player_ptr()
        if ptr is None or name not in self.RES_OFFSETS:
            return False
        return self.write_uint32(ptr + self.RES_OFFSETS[name], max(0, int(amount)))

    def set_all_resources(self, amounts_dict):
        success = True
        for k, v in amounts_dict.items():
            if not self.set_resource(k, int(v)):
                success = False
        return success

    # ------------------------------------- Multi-Hero Independent Freeze Controls
    def set_hero_freeze_movement(self, hero_addr, enabled: bool):
        if enabled:
            self.frozen_movement_heroes.add(hero_addr)
            self.set_movement(hero_addr)
        else:
            self.frozen_movement_heroes.discard(hero_addr)

    def is_hero_frozen_movement(self, hero_addr) -> bool:
        return hero_addr in self.frozen_movement_heroes

    def set_hero_freeze_mana(self, hero_addr, enabled: bool):
        if enabled:
            self.frozen_mana_heroes.add(hero_addr)
            self.set_mana(hero_addr, 999)
        else:
            self.frozen_mana_heroes.discard(hero_addr)

    def is_hero_frozen_mana(self, hero_addr) -> bool:
        return hero_addr in self.frozen_mana_heroes

    def set_hero_freeze_skills(self, hero_addr, enabled: bool, skills_list=None):
        if enabled:
            if skills_list is None:
                details = self.get_hero_details(hero_addr)
                skills_list = details.get("secondary_skills", [0] * self.num_skills)
            self.frozen_skills_heroes[hero_addr] = list(skills_list)
            self.set_secondary_skills(hero_addr, skills_list)
        else:
            self.frozen_skills_heroes.pop(hero_addr, None)

    def is_hero_frozen_skills(self, hero_addr) -> bool:
        return hero_addr in self.frozen_skills_heroes

    def get_hero_frozen_skills(self, hero_addr):
        return self.frozen_skills_heroes.get(hero_addr)

    def clear_all_hero_freezes(self):
        self.frozen_skills_heroes.clear()
        self.frozen_movement_heroes.clear()
        self.frozen_mana_heroes.clear()

    def get_hero_freeze_tags(self, hero_addr):
        tags = []
        if hero_addr in self.frozen_skills_heroes:
            tags.append("Skills")
        if hero_addr in self.frozen_movement_heroes:
            tags.append("Move")
        if hero_addr in self.frozen_mana_heroes:
            tags.append("Mana")
        return tags

    def _start_freeze_thread(self):
        self._stop_freeze_thread()
        self._freeze_stop_event.clear()
        self._freeze_thread = threading.Thread(target=self._freeze_loop, daemon=True)
        self._freeze_thread.start()

    def _stop_freeze_thread(self):
        if self._freeze_thread:
            self._freeze_stop_event.set()
            self._freeze_thread.join(timeout=0.5)
            self._freeze_thread = None

    def _freeze_loop(self):
        while not self._freeze_stop_event.is_set():
            if self.is_connected():
                # Continuous Movement Freeze
                for addr in list(self.frozen_movement_heroes):
                    try:
                        self.set_movement(addr)
                    except Exception:
                        pass
                # Continuous Mana Freeze
                for addr in list(self.frozen_mana_heroes):
                    try:
                        self.set_mana(addr, 999)
                    except Exception:
                        pass
                # Continuous Secondary Skills Freeze
                for addr, skills in list(self.frozen_skills_heroes.items()):
                    try:
                        if skills and len(skills) == self.num_skills:
                            self.set_secondary_skills(addr, skills)
                    except Exception:
                        pass
            time.sleep(self.freeze_interval)
