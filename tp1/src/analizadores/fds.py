import os
import time


def analizador_fds(queue, shared_state, running_flag, interval_value):
    """Analizador de file descriptors: lista y destinos."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except Exception:
            continue

        try:
            fd_dir = f"/proc/{pid}/fd"
            if not os.path.exists(fd_dir):
                continue

            fd_list = []
            for fd_name in os.listdir(fd_dir):
                try:
                    fd_num = int(fd_name)
                    link = os.readlink(f"{fd_dir}/{fd_name}")
                    fd_list.append({'fd': fd_num, 'link': link})
                except Exception:
                    pass

            data = {
                'pid': pid,
                'fd_count': len(fd_list),
                'fds': fd_list[:10],
            }

            key = f"{pid}_fds"
            shared_state[key] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 5.0)
