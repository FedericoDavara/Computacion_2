import time
from src.procfs import read_status


def analizador_memoria(queue, shared_state, running_flag, interval_value):
    """Analizador de memoria: VmRSS, VmSize, page faults."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except Exception:
            continue

        try:
            status = read_status(pid)

            data = {
                'pid': pid,
                'vm_rss': status.get('VmRSS', '0'),
                'vm_size': status.get('VmSize', '0'),
                'vm_data': status.get('VmData', '0'),
                'vm_stk': status.get('VmStk', '0'),
                'vm_hwm': status.get('VmHWM', '0'),
            }

            key = f"{pid}_memoria"
            shared_state[key] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 3.0)
