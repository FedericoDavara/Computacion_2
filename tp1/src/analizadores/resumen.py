import time
from src.procfs import read_status, read_stat, read_cmdline


def analizador_resumen(queue, shared_state, running_flag, interval_value):
    """Analizador de resumen: estado, CPU, RSS, threads."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except Exception:
            continue

        try:
            status = read_status(pid)
            stat = read_stat(pid)
            cmd = read_cmdline(pid)

            data = {
                'pid': pid,
                'state': stat.get('state', '?'),
                'threads': int(status.get('Threads', '1')),
                'cmd': cmd[:100] if cmd else '?',
                'ppid': stat.get('ppid', 0),
            }

            key = f"{pid}_resumen"
            shared_state[key] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 2.0)
