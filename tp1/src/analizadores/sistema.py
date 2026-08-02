import time


def analizador_sistema(queue, shared_state, running_flag, interval_value):
    """Analizador de estadísticas globales del sistema."""
    while running_flag.value:
        try:
            with open('/proc/stat', 'r') as f:
                lines = f.readlines()
                cpu_line = lines[0].split()

            with open('/proc/meminfo', 'r') as f:
                meminfo = {}
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        meminfo[parts[0][:-1]] = parts[1]

            with open('/proc/loadavg', 'r') as f:
                load = f.read().split()[:3]

            data = {
                'cpu_user': cpu_line[1] if len(cpu_line) > 1 else '0',
                'cpu_system': cpu_line[3] if len(cpu_line) > 3 else '0',
                'cpu_idle': cpu_line[4] if len(cpu_line) > 4 else '0',
                'mem_total': meminfo.get('MemTotal', '0'),
                'mem_free': meminfo.get('MemFree', '0'),
                'mem_available': meminfo.get('MemAvailable', '0'),
                'load_1min': load[0] if len(load) > 0 else '0',
                'load_5min': load[1] if len(load) > 1 else '0',
                'load_15min': load[2] if len(load) > 2 else '0',
            }

            shared_state['_sistema'] = data
        except Exception:
            pass
        finally:
            time.sleep(interval_value.value if hasattr(interval_value, 'value') else 2.0)
