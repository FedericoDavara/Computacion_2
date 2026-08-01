import time
from src.procfs import read_status, read_stat


def analizador_scheduling(queue, shared_state, running_flag):
    """Analizador de scheduling: nice, priority, policy, affinity."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except:
            continue
        
        try:
            status = read_status(pid)
            stat = read_stat(pid)
            
            data = {
                'pid': pid,
                'nice': stat.get('nice', 0),
                'priority': stat.get('priority', 0),
                'policy': stat.get('policy', 0),
                'cpus_allowed': status.get('Cpus_allowed_list', ''),
                'vol_ctxt': int(status.get('voluntary_ctxt_switches', '0')),
                'inv_ctxt': int(status.get('nonvoluntary_ctxt_switches', '0')),
            }
            
            key = f"{pid}_scheduling"
            shared_state[key] = data
        except:
            pass
