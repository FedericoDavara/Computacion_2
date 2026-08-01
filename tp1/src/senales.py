import json
import os
import signal
import sys
import time
from multiprocessing import Value


class SignalManager:
    def __init__(self, running_flag, config_path="config.json"):
        self.running_flag = running_flag
        self.config_path = config_path
        self.verbose = Value('b', False)
        self.dump_counter = Value('i', 0)
        self.config = self._load_config()

    def _load_config(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return {"views": {}, "filters": {"user": "", "command": ""}}

    def handle(self, signum, _frame):
        if signum in (signal.SIGINT, signal.SIGTERM):
            self.running_flag.value = False
        elif signum == signal.SIGHUP:
            self.config = self._load_config()
        elif signum == signal.SIGUSR1:
            self.dump_counter.value += 1
        elif signum == signal.SIGUSR2:
            self.verbose.value = not self.verbose.value

    def register(self):
        signal.signal(signal.SIGINT, self.handle)
        signal.signal(signal.SIGTERM, self.handle)
        signal.signal(signal.SIGHUP, self.handle)
        signal.signal(signal.SIGUSR1, self.handle)
        signal.signal(signal.SIGUSR2, self.handle)
