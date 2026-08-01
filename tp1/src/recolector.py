import json
import os
import time
from datetime import datetime
from multiprocessing import Queue


class Recolector:
    """Lee /proc y distribuye trabajo a los analizadores."""
    
    def __init__(self, queues: dict):
        self.queues = queues  # dict con una Queue por cada analizador
        self.last_pids = set()
    
    def run(self, running_flag):
        """Loop principal de recolección."""
        while running_flag.value:
            try:
                pids = set(int(name) for name in os.listdir('/proc') if name.isdigit())
                
                # Distribuir cada PID a todos los analizadores
                for pid in pids:
                    for queue in self.queues.values():
                        try:
                            queue.put(pid, block=False)
                        except:
                            pass
                
                self.last_pids = pids
                time.sleep(0.5)
            except Exception as e:
                pass
