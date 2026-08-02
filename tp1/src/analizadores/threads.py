import os
import time
from src.procfs import read_stat


def analizador_threads(queue, shared_state, running_flag, interval_value):
    """Analizador de threads: lista de LWPs con estado."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except Exception:
            continue

        try:
            task_dir = f"/proc/{pid}/task"
            if not os.path.exists(task_dir):
                continue

            tids = []
            for tid_name in os.listdir(task_dir):
                try:
                    tid = int(tid_name)
                    stat = read_stat(tid, is_thread=True)
                    tids.append({
                        'tid': tid,
                        'state': stat.get('state', '?'),
                    })
                except Exception:
                    pass

            data = {
                'pid': pid,
                'thread_count': len(tids),
                'threads': tids,
            }

            key = f"{pid}_threads"
            shared_state[key] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 2.0)
