import curses
import json
import time
from datetime import datetime
from src.agregador import Agregador


class TUI:
    """Interfaz de texto interactiva para el monitor."""

    VIEWS = {
        '1': 'resumen', 'r': 'resumen',
        '2': 'memoria', 'm': 'memoria',
        '3': 'fds', 'f': 'fds',
        '4': 'threads', 't': 'threads',
        '5': 'senales', 's': 'senales',
        '6': 'scheduling', 'p': 'scheduling',
        '7': 'sistema', 'g': 'sistema',
    }

    VIEW_NAMES = {
        'resumen': 'Resumen (estado, CPU, RSS, threads)',
        'memoria': 'Memoria (VmRSS, VmSize, page faults)',
        'fds': 'File Descriptors (lista de FDs)',
        'threads': 'Threads (LWPs con estado)',
        'senales': 'Señales (bloqueadas, ignoradas, handler)',
        'scheduling': 'Scheduling (nice, priority, policy)',
        'sistema': 'Sistema (CPU, memoria, load)',
    }

    def __init__(self, shared_state, signal_manager, interval_values):
        self.shared_state = shared_state
        self.signal_manager = signal_manager
        self.interval_values = interval_values
        self.agregador = Agregador(shared_state)
        self.current_view = 'resumen'
        self.selected_pid = None
        self.user_filter = ''
        self.cmd_filter = ''
        self.sort_by = 'pid'
        self.row_index = 0
        self.pids = []

    def run(self, stdscr):
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.keypad(True)
        stdscr.timeout(100)

        while self.signal_manager.running_flag.value:
            self._render(stdscr)
            self._handle_input(stdscr)

    def _render(self, stdscr):
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        stdscr.addstr(0, 0, f" Monitor de Procesos - Vista: {self.VIEW_NAMES.get(self.current_view, '')} ", curses.A_REVERSE)

        self.pids = self.agregador.get_all_processes()
        self.pids = [pid for pid in self.pids if self._matches_filters(pid)]
        self.pids = sorted(self.pids, key=lambda pid: self._sort_key(pid))

        if self.selected_pid is None and self.pids:
            self.selected_pid = self.pids[0]
        elif self.selected_pid not in self.pids:
            self.selected_pid = self.pids[0] if self.pids else None

        row = 2
        if self.current_view == 'resumen':
            self._render_resumen(stdscr, row, w)
        elif self.current_view == 'memoria':
            self._render_memoria(stdscr, row, w)
        elif self.current_view == 'fds':
            self._render_fds(stdscr, row, w)
        elif self.current_view == 'threads':
            self._render_threads(stdscr, row, w)
        elif self.current_view == 'senales':
            self._render_senales(stdscr, row, w)
        elif self.current_view == 'scheduling':
            self._render_scheduling(stdscr, row, w)
        elif self.current_view == 'sistema':
            self._render_sistema(stdscr, row, w)

        footer = "1-7:vista | ↑↓:navegar | Enter:pin | /:filter cmd | u:filter user | c:sort | +/−:interval | q:salir | h:ayuda"
        stdscr.addstr(h - 1, 0, footer[:w - 1], curses.A_REVERSE)
        stdscr.refresh()

    def _render_resumen(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     Estado  Threads  Comando")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_resumen_data(pid)
            if not data:
                continue
            line = f"{pid:<7} {data.get('state', '?'):<7} {data.get('threads', 0):<8} {data.get('cmd', '')[:w - 30]}"
            if pid == self.selected_pid:
                stdscr.addstr(row, 0, line, curses.A_REVERSE)
            else:
                stdscr.addstr(row, 0, line)
            row += 1

    def _render_memoria(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     VmRSS       VmSize")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_memoria_data(pid)
            if not data:
                continue
            line = f"{pid:<7} {data.get('vm_rss', '0'):<11} {data.get('vm_size', '0'):<11}"
            stdscr.addstr(row, 0, line)
            row += 1

    def _render_fds(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     FD Count")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_fds_data(pid)
            if not data:
                continue
            line = f"{pid:<7} {data.get('fd_count', 0)}"
            stdscr.addstr(row, 0, line)
            row += 1

    def _render_threads(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     Threads")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_threads_data(pid)
            if not data:
                continue
            line = f"{pid:<7} {data.get('thread_count', 0)}"
            stdscr.addstr(row, 0, line)
            row += 1

    def _render_senales(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     Señales")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_senales_data(pid)
            if not data:
                continue
            blk = ', '.join(data.get('sig_blk', [])[:3])
            line = f"{pid:<7} {blk[:w - 15]}"
            stdscr.addstr(row, 0, line)
            row += 1

    def _render_scheduling(self, stdscr, row, w):
        stdscr.addstr(row, 0, "PID     Nice  Priority  Policy")
        row += 1
        for pid in self.pids[:20]:
            data = self._get_scheduling_data(pid)
            if not data:
                continue
            line = f"{pid:<7} {data.get('nice', 0):<5} {data.get('priority', 0):<9} {data.get('policy', 0)}"
            stdscr.addstr(row, 0, line)
            row += 1

    def _render_sistema(self, stdscr, row, w):
        data = self.shared_state.get('_sistema', {})
        stdscr.addstr(row, 0, "=== Estadísticas del Sistema ===")
        row += 2
        stdscr.addstr(row, 0, f"CPU User:     {data.get('cpu_user', '0')}")
        row += 1
        stdscr.addstr(row, 0, f"CPU System:   {data.get('cpu_system', '0')}")
        row += 1
        stdscr.addstr(row, 0, f"CPU Idle:     {data.get('cpu_idle', '0')}")
        row += 2
        stdscr.addstr(row, 0, f"Memoria Total:  {data.get('mem_total', '0')} KB")
        row += 1
        stdscr.addstr(row, 0, f"Memoria Libre:  {data.get('mem_free', '0')} KB")
        row += 1
        stdscr.addstr(row, 0, f"Memoria Dispo:  {data.get('mem_available', '0')} KB")
        row += 2
        stdscr.addstr(row, 0, f"Load Average:  {data.get('load_1min', '0')} {data.get('load_5min', '0')} {data.get('load_15min', '0')}")

    def _matches_filters(self, pid):
        if self.user_filter:
            data = self._get_resumen_data(pid)
            name = str(data.get('user', ''))
            if self.user_filter not in name:
                return False
        if self.cmd_filter:
            data = self._get_resumen_data(pid)
            cmd = str(data.get('cmd', ''))
            if self.cmd_filter.lower() not in cmd.lower():
                return False
        return True

    def _sort_key(self, pid):
        data = self._get_resumen_data(pid)
        if self.sort_by == 'cpu':
            return -int(data.get('cpu', 0))
        if self.sort_by == 'rss':
            return -int(data.get('rss', 0))
        return pid

    def _get_resumen_data(self, pid):
        return self.shared_state.get(f"{pid}_resumen", {})

    def _get_memoria_data(self, pid):
        return self.shared_state.get(f"{pid}_memoria", {})

    def _get_fds_data(self, pid):
        return self.shared_state.get(f"{pid}_fds", {})

    def _get_threads_data(self, pid):
        return self.shared_state.get(f"{pid}_threads", {})

    def _get_senales_data(self, pid):
        return self.shared_state.get(f"{pid}_senales", {})

    def _get_scheduling_data(self, pid):
        return self.shared_state.get(f"{pid}_scheduling", {})

    def _handle_input(self, stdscr):
        ch = stdscr.getch()
        if ch == -1:
            return

        if ch in (curses.KEY_UP, ord('k')):
            self._move_selection(-1)
        elif ch in (curses.KEY_DOWN, ord('j')):
            self._move_selection(1)
        elif ch in (10, 13):
            self._pin_selection()
        elif ch == ord('/'):
            self.cmd_filter = self._read_input(stdscr, "Filtro cmd: ")
        elif ch == ord('u'):
            self.user_filter = self._read_input(stdscr, "Filtro user: ")
        elif ch == ord('c'):
            self.sort_by = 'cpu' if self.sort_by != 'cpu' else 'rss' if self.sort_by != 'rss' else 'pid'
        elif ch in (ord('+'), ord('=')):
            self._change_interval(0.5)
        elif ch == ord('-'):
            self._change_interval(-0.5)
        elif ch in (ord('q'), 27):
            self.signal_manager.running_flag.value = False
        elif chr(ch).lower() in self.VIEWS:
            self.current_view = self.VIEWS[chr(ch).lower()]
        elif ch in (ord('h'), ord('?')):
            self._show_help(stdscr)

    def _move_selection(self, delta):
        if not self.pids:
            return
        current_pos = self.pids.index(self.selected_pid) if self.selected_pid in self.pids else 0
        current_pos = max(0, min(len(self.pids) - 1, current_pos + delta))
        self.selected_pid = self.pids[current_pos]

    def _pin_selection(self):
        if self.selected_pid is not None:
            self.row_index = self.pids.index(self.selected_pid)

    def _read_input(self, stdscr, prompt):
        curses.echo()
        curses.curs_set(1)
        stdscr.addstr(23, 0, prompt)
        stdscr.refresh()
        answer = stdscr.getstr(23, len(prompt) + 1, 32).decode('utf-8')
        curses.noecho()
        curses.curs_set(0)
        return answer

    def _change_interval(self, delta):
        view_key = self.current_view
        current = self.interval_values[view_key].value
        self.interval_values[view_key].value = max(0.5, current + delta)

    def _show_help(self, stdscr):
        stdscr.clear()
        stdscr.addstr(0, 0, " AYUDA ", curses.A_REVERSE)
        row = 2
        help_text = [
            "1-7 o r/m/f/t/s/p/g: Cambiar de vista",
            "↑ / ↓: Navegar por procesos",
            "Enter: Pin del proceso seleccionado",
            "/: Filtrar por comando",
            "u: Filtrar por usuario",
            "c: Toggle ordenamiento (CPU/RSS/PID)",
            "+ / -: Ajustar intervalo de la vista activa",
            "q: Salir",
            "h / ?: Ayuda",
        ]
        for line in help_text:
            stdscr.addstr(row, 0, line)
            row += 1
        stdscr.addstr(row + 2, 0, "Presiona una tecla para continuar...")
        stdscr.refresh()
        stdscr.getch()
