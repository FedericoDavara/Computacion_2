import os
import time


def analizador_fds(queue, shared_state, running_flag):
    """Analizador de file descriptors: lista y destinos."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except:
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
                except:
                    pass
            
            data = {
                'pid': pid,
                'fd_count': len(fd_list),
                'fds': fd_list[:10],  # primeros 10
            }
            
            key = f"{pid}_fds"
            shared_state[key] = data
        except:
            pass
