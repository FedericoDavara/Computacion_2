import curses
import json
import time
from datetime import datetime
from src.agregador import Agregador


class TUI:
    """Interfaz de texto interactiva para el monitor."""
    
    VIEWS = {
        '1': 'resumen',
        'r': 'resumen',
        '2': 'memoria',
        'm': 'memoria',
        '3': 'fds',
        'f': 'fds',
        '4': 'threads',
        't': 'threads',
        '5': 'senales',
        's': 'senales',
        '6': 'scheduling',
        'p': 'scheduling',
        '7': 'sistema',
        'g': 'sistema',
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
    
    def __init__(self, shared_state, signal_manager):
        self.shared_state = shared_state
        self.signal_manager = signal_manager
        self.agregador = Agregador(shared_state)
        self.current_view = 'resumen'
        self.selected_pid = None
        self.user_filter = ''
        self.cmd_filter = ''
        self.sort_by = 'pid'
        self.verbose = False
    
    def run(self, stdscr):
        """Ejecuta la TUI."""
        curses.curs_set(0)  # Ocultar cursor
        stdscr.nodelay(1)   # Non-blocking input
        stdscr.timeout(100)
        
        while self.signal_manager.running_flag.value:
            try:
                self._render(stdscr)
                self._handle_input(stdscr)
            except:
                pass
    
    def _render(self, stdscr):
        """Renderiza la pantalla completa."""
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        
        # Header
        header = f" Monitor de Procesos - Vista: {self.VIEW_NAMES.get(self.current_view, '')} "
        stdscr.addstr(0, 0, header, curses.A_REVERSE)
        
        # Lista de procesos
        pids = self.agregador.get_all_processes()
        row = 2
        
        if self.current_view == 'resumen':
            self._render_resumen(stdscr, pids, row, w)
        elif self.current_view == 'memoria':
            self._render_memoria(stdscr, pids, row, w)
        elif self.current_view == 'fds':
            self._render_fds(stdscr, pids, row, w)
        elif self.current_view == 'threads':
            self._render_threads(stdscr, pids, row, w)
        elif self.current_view == 'senales':
            self._render_senales(stdscr, pids, row, w)
        elif self.current_view == 'scheduling':
            self._render_scheduling(stdscr, pids, row, w)
        elif self.current_view == 'sistema':
            self._render_sistema(stdscr, row, w)
        
        # Footer
        footer = " 1-7:vista | r/m/f/t/s/p/g:vista | q:salir | h:ayuda "
        stdscr.addstr(h - 1, 0, footer, curses.A_REVERSE)
        
        stdscr.refresh()
    
    def _render_resumen(self, stdscr, pids, row, w):
        """Vista resumen."""
        stdscr.addstr(row, 0, "PID     Estado  Threads  Comando")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_resumen_data(pid)
            if data:
                line = f"{pid:<7} {data.get('state', '?'):<7} {data.get('threads', 0):<8} {data.get('cmd', '')[:w-30]}"
                if pid == self.selected_pid:
                    stdscr.addstr(row, 0, line, curses.A_REVERSE)
                else:
                    stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_memoria(self, stdscr, pids, row, w):
        """Vista memoria."""
        stdscr.addstr(row, 0, "PID     VmRSS       VmSize")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_memoria_data(pid)
            if data:
                rss = data.get('vm_rss', '0')
                size = data.get('vm_size', '0')
                line = f"{pid:<7} {rss:<11} {size:<11}"
                stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_fds(self, stdscr, pids, row, w):
        """Vista file descriptors."""
        stdscr.addstr(row, 0, "PID     FD Count")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_fds_data(pid)
            if data:
                line = f"{pid:<7} {data.get('fd_count', 0)}"
                stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_threads(self, stdscr, pids, row, w):
        """Vista threads."""
        stdscr.addstr(row, 0, "PID     Threads")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_threads_data(pid)
            if data:
                line = f"{pid:<7} {data.get('thread_count', 0)}"
                stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_senales(self, stdscr, pids, row, w):
        """Vista señales."""
        stdscr.addstr(row, 0, "PID     Bloqueadas")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_senales_data(pid)
            if data:
                blk = ', '.join(data.get('sig_blk', [])[:3])
                line = f"{pid:<7} {blk[:w-15]}"
                stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_scheduling(self, stdscr, pids, row, w):
        """Vista scheduling."""
        stdscr.addstr(row, 0, "PID     Nice  Priority")
        row += 1
        
        for pid in pids[:20]:
            data = self._get_scheduling_data(pid)
            if data:
                line = f"{pid:<7} {data.get('nice', 0):<5} {data.get('priority', 0)}"
                stdscr.addstr(row, 0, line)
                row += 1
    
    def _render_sistema(self, stdscr, row, w):
        """Vista sistema global."""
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
    
    def _get_resumen_data(self, pid):
        """Obtiene datos de resumen de un proceso."""
        key = f"{pid}_resumen"
        return self.shared_state.get(key, {})
    
    def _get_memoria_data(self, pid):
        """Obtiene datos de memoria de un proceso."""
        key = f"{pid}_memoria"
        return self.shared_state.get(key, {})
    
    def _get_fds_data(self, pid):
        """Obtiene datos de FDs de un proceso."""
        key = f"{pid}_fds"
        return self.shared_state.get(key, {})
    
    def _get_threads_data(self, pid):
        """Obtiene datos de threads de un proceso."""
        key = f"{pid}_threads"
        return self.shared_state.get(key, {})
    
    def _get_senales_data(self, pid):
        """Obtiene datos de señales de un proceso."""
        key = f"{pid}_senales"
        return self.shared_state.get(key, {})
    
    def _get_scheduling_data(self, pid):
        """Obtiene datos de scheduling de un proceso."""
        key = f"{pid}_scheduling"
        return self.shared_state.get(key, {})
    
    def _handle_input(self, stdscr):
        """Maneja entrada del usuario."""
        try:
            ch = stdscr.getch()
            if ch == -1:
                return
            
            char = chr(ch).lower()
            
            if char == 'q':
                self.signal_manager.running_flag.value = False
            elif char in self.VIEWS:
                self.current_view = self.VIEWS[char]
            elif char == 'h':
                self._show_help(stdscr)
        except:
            pass
    
    def _show_help(self, stdscr):
        """Muestra pantalla de ayuda."""
        stdscr.clear()
        stdscr.addstr(0, 0, " AYUDA ", curses.A_REVERSE)
        row = 2
        
        help_text = [
            "1-7 o r/m/f/t/s/p/g: Cambiar de vista",
            "q: Salir",
            "h: Esta ayuda",
            "",
            "Vistas disponibles:",
            "1/r: Resumen (estado, threads, comando)",
            "2/m: Memoria (VmRSS, VmSize, etc)",
            "3/f: File Descriptors",
            "4/t: Threads (LWPs)",
            "5/s: Señales",
            "6/p: Scheduling",
            "7/g: Sistema (global)",
        ]
        
        for line in help_text:
            stdscr.addstr(row, 0, line)
            row += 1
        
        stdscr.addstr(row + 2, 0, "Presiona una tecla para continuar...")
        stdscr.refresh()
        stdscr.getch()
