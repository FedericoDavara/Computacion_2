import time
from datetime import datetime


class Agregador:
    """Mantiene el snapshot global de datos de procesos."""
    
    def __init__(self, shared_state: dict):
        self.shared_state = shared_state
        self.timestamps = {}
    
    def update_view(self, view_name: str, data: dict, pid: int):
        """Actualiza una vista específica de un proceso."""
        key = f"{pid}_{view_name}"
        self.shared_state[key] = {
            'view': view_name,
            'pid': pid,
            'data': data,
            'timestamp': time.time(),
        }
        self.timestamps[key] = time.time()
    
    def get_process_summary(self, pid: int) -> dict:
        """Obtiene resumen de un proceso desde todas las vistas."""
        summary = {'pid': pid}
        for key in self.shared_state:
            if key.startswith(f"{pid}_"):
                view_data = self.shared_state[key]
                summary.update(view_data.get('data', {}))
        return summary
    
    def get_all_processes(self) -> list:
        """Obtiene lista de todos los procesos."""
        pids = set()
        for key in self.shared_state:
            if '_' in key:
                pid_str = key.split('_')[0]
                if pid_str.isdigit():
                    pids.add(int(pid_str))
        return sorted(list(pids))
