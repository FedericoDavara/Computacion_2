import os
import time
import json
import curses
from datetime import datetime
from multiprocessing import Manager, Process, Queue, Value

from src.recolector import Recolector
from src.agregador import Agregador
from src.analizadores.resumen import analizador_resumen
from src.analizadores.memoria import analizador_memoria
from src.analizadores.fds import analizador_fds
from src.analizadores.threads import analizador_threads
from src.analizadores.senales import analizador_senales
from src.analizadores.scheduling import analizador_scheduling
from src.analizadores.sistema import analizador_sistema
from src.senales import SignalManager
from src.tui import TUI


class ProcessMonitor:
    def __init__(self):
        self.manager = Manager()
        self.shared_state = self.manager.dict()
        self.processes = []
        self.running_flag = Value('b', True)
        self.signal_manager = SignalManager(self.running_flag)
        
        # Queues para cada analizador
        self.queues = {
            'resumen': Queue(),
            'memoria': Queue(),
            'fds': Queue(),
            'threads': Queue(),
            'senales': Queue(),
            'scheduling': Queue(),
        }

    def start(self):
        self.signal_manager.register()
        self._spawn_workers()
        self._run_tui()
        self._cleanup()

    def _spawn_workers(self):
        """Inicia recolector y 7 analizadores."""
        # Recolector
        recolector = Recolector(self.queues)
        p = Process(target=recolector.run, args=(self.running_flag,), daemon=True)
        p.start()
        self.processes.append(p)
        
        # Analizadores
        analyzers = [
            ('resumen', analizador_resumen),
            ('memoria', analizador_memoria),
            ('fds', analizador_fds),
            ('threads', analizador_threads),
            ('senales', analizador_senales),
            ('scheduling', analizador_scheduling),
        ]
        
        for name, analyzer_func in analyzers:
            p = Process(
                target=analyzer_func,
                args=(self.queues[name], self.shared_state, self.running_flag),
                daemon=True
            )
            p.start()
            self.processes.append(p)
        
        # Analizador de sistema (sin queue)
        p = Process(
            target=analizador_sistema,
            args=(None, self.shared_state, self.running_flag),
            daemon=True
        )
        p.start()
        self.processes.append(p)

    def _run_tui(self):
        """Ejecuta la interfaz de texto."""
        tui = TUI(self.shared_state, self.signal_manager)
        try:
            curses.wrapper(tui.run)
        except:
            pass

    def _cleanup(self):
        """Limpia procesos al salir."""
        self.running_flag.value = False
        time.sleep(0.5)
        
        # Guardar dump si se pidió
        if self.signal_manager.dump_counter.value > 0:
            self._dump_snapshot()
        
        # Terminar procesos
        for p in self.processes:
            if p.is_alive():
                p.terminate()
        
        for p in self.processes:
            p.join(timeout=1)

    def _dump_snapshot(self):
        """Guarda snapshot a JSON."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"dump_{timestamp}.json"
        
        dump_data = dict(self.shared_state)
        with open(filename, 'w') as f:
            json.dump(dump_data, f, indent=2, default=str)


if __name__ == '__main__':
    monitor = ProcessMonitor()
    monitor.start()
