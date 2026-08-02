import time
from src.procfs import read_status, parse_signal_mask


def analizador_senales(queue, shared_state, running_flag, interval_value):
    """Analizador de señales: bloqueadas, ignoradas, con handler."""
    while running_flag.value:
        try:
            pid = queue.get(timeout=1)
        except Exception:
            continue

        try:
            status = read_status(pid)

            sig_blk = parse_signal_mask(status.get('SigBlk', '0'))
            sig_ign = parse_signal_mask(status.get('SigIgn', '0'))
            sig_cgt = parse_signal_mask(status.get('SigCgt', '0'))
            sig_pnd = parse_signal_mask(status.get('SigPnd', '0'))

            data = {
                'pid': pid,
                'sig_blk': sig_blk,
                'sig_ign': sig_ign,
                'sig_cgt': sig_cgt,
                'sig_pnd': sig_pnd,
            }

            key = f"{pid}_senales"
            shared_state[key] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 10.0)
