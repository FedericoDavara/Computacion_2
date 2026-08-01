from rich.console import Console
from rich.table import Table


class Display:
    def __init__(self, shared_state, signal_manager):
        self.shared_state = shared_state
        self.signal_manager = signal_manager
        self.console = Console()

    def render(self):
        table = Table(title="Monitor de procesos")
        table.add_column("PID")
        table.add_column("Estado")
        table.add_column("Threads")
        table.add_column("RSS")
        table.add_column("Comando")

        for pid, entry in sorted(self.shared_state.items(), key=lambda item: item[0]):
            if not isinstance(entry, dict):
                continue
            table.add_row(
                str(entry.get('pid', pid)),
                entry.get('state', '-'),
                str(entry.get('threads', '0')),
                str(entry.get('rss', '0')),
                (entry.get('cmd', '') or '')[:90],
            )

        self.console.clear()
        self.console.print(table)
        self.console.print(f"Verbose: {self.signal_manager.verbose.value} | Dump count: {self.signal_manager.dump_counter.value}")
