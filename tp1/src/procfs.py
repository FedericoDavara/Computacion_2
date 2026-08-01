import os
import re
from typing import Dict, List


SIGNAL_NAMES = {
    1: "SIGHUP",
    2: "SIGINT",
    3: "SIGQUIT",
    4: "SIGILL",
    5: "SIGTRAP",
    6: "SIGABRT",
    7: "SIGBUS",
    8: "SIGFPE",
    9: "SIGKILL",
    10: "SIGUSR1",
    11: "SIGSEGV",
    12: "SIGUSR2",
    13: "SIGPIPE",
    14: "SIGALRM",
    15: "SIGTERM",
    16: "SIGSTKFLT",
    17: "SIGCHLD",
    18: "SIGCONT",
    19: "SIGSTOP",
    20: "SIGTSTP",
    21: "SIGTTIN",
    22: "SIGTTOU",
    23: "SIGURG",
    24: "SIGXCPU",
    25: "SIGXFSZ",
    26: "SIGVTALRM",
    27: "SIGPROF",
    28: "SIGWINCH",
    29: "SIGIO",
    30: "SIGPWR",
    31: "SIGSYS",
}


def parse_status_text(text: str) -> Dict[str, str]:
    parsed: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        value = value.strip()
        if value:
            if key in {"Uid", "Gid"}:
                parts = value.split()
                parsed[key] = parts[0] if parts else ""
            else:
                parsed[key] = value.split()[0] if value.split() else ""
        else:
            parsed[key] = ""
    return parsed


def parse_stat_line(line: str) -> Dict[str, object]:
    match = re.match(r"^\s*(\d+)\s+\((.*)\)\s+([A-Z])\s+", line)
    if not match:
        raise ValueError("stat line does not match the expected format")

    pid = int(match.group(1))
    comm = match.group(2)
    state = match.group(3)

    remainder = line[match.end():].strip()
    parts = remainder.split()

    # Campos relevantes para el TP (siguiendo la semántica de /proc/<pid>/stat)
    ppid = int(parts[0]) if len(parts) > 0 else 0
    utime = int(parts[10]) if len(parts) > 10 else 0
    stime = int(parts[11]) if len(parts) > 11 else 0
    priority = int(parts[14]) if len(parts) > 14 else 0
    nice = int(parts[15]) if len(parts) > 15 else 0
    policy = int(parts[37]) if len(parts) > 37 else 0

    return {
        "pid": pid,
        "comm": comm,
        "state": state,
        "ppid": ppid,
        "utime": utime,
        "stime": stime,
        "nice": nice,
        "priority": priority,
        "policy": policy,
    }


def read_status(pid: int) -> Dict[str, str]:
    with open(f"/proc/{pid}/status", "r", encoding="utf-8") as fh:
        return parse_status_text(fh.read())


def read_stat(pid: int, is_thread: bool = False) -> Dict[str, object]:
    path = f"/proc/{pid}/stat" if not is_thread else f"/proc/{pid}/stat"
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return parse_stat_line(fh.read().strip())
    except FileNotFoundError:
        return {}


def read_cmdline(pid: int) -> str:
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as fh:
            data = fh.read().replace(b"\x00", b" ").strip()
            return data.decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def read_task_ids(pid: int) -> List[int]:
    task_dir = f"/proc/{pid}/task"
    return [int(name) for name in os.listdir(task_dir) if name.isdigit()]


def parse_signal_mask(mask: str) -> List[str]:
    try:
        value = int(mask, 16)
    except ValueError:
        return []
    names = []
    for signum, name in SIGNAL_NAMES.items():
        if value & (1 << (signum - 1)):
            names.append(name)
    return names
