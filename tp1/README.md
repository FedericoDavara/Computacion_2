# Trabajo Práctico Nº 1 — Monitor de procesos y threads

## Descripción general

Este proyecto implementa un **monitor de procesos en tiempo real** similar a `htop` pero con énfasis en la anatomía interna de procesos. Lee información directamente desde `/proc` (sin usar `psutil`) y usa **multiprocessing** para separar responsabilidades: un recolector distribuye PIDs entre 7 analizadores especializados que corren en paralelo, un agregador mantiene el snapshot global en memoria compartida, y una TUI interactiva (curses) muestra 7 vistas alternables.

## Arquitectura

```
┌──────────────┐
│  Recolector  │  Lee /proc, distribuye PIDs
└──────┬───────┘
       │
       ├──> [Resumen]  ──┐
       ├──> [Memoria]  ──┤
       ├──> [FDs]      ──┼──> Agregador  ──> Snapshot (Manager.dict)
       ├──> [Threads]  ──┤
       ├──> [Señales]  ──┤
       ├──> [Scheduling]─┤
       └──> [Sistema]  ──┘
                           │
                           v
                       TUI (curses)
                    7 vistas alternables
```

### Componentes

| Componente | Responsabilidad |
|-----------|------------|
| **Recolector** | Lista procesos en `/proc`, distribuye PIDs vía Queue a analizadores |
| **7 Analizadores** | Procesos independientes que extraen una dimensión cada uno |
| **Agregador** | Mantiene snapshot global en `Manager.dict` |
| **TUI** | Interfaz curses con 7 vistas, navegación y keybindings |
| **SignalManager** | Maneja SIGINT/SIGTERM/SIGHUP/SIGUSR1/SIGUSR2 |

---

## Datos a mostrar

### Vista 1: Resumen (tecla 1 o r)
- PID, Estado (R/S/D/T/Z), Threads, Comando

### Vista 2: Memoria (tecla 2 o m)
- VmRSS, VmSize, VmData, VmStk, VmHWM

### Vista 3: File Descriptors (tecla 3 o f)
- Cantidad de FDs abiertos y destino de cada uno

### Vista 4: Threads (tecla 4 o t)
- Lista de LWPs (threads) con estado

### Vista 5: Señales (tecla 5 o s)
- SigBlk, SigIgn, SigCgt, SigPnd (decodificadas a nombres)

### Vista 6: Scheduling (tecla 6 o p)
- Nice, Priority, Policy, CPU Affinity, Context switches

### Vista 7: Sistema (tecla 7 o g)
- CPU global (user/system/idle), Load average, Memoria, Totales

---

## Keybindings

| Tecla | Acción |
|-------|--------|
| `1`–`7` o `r/m/f/t/s/p/g` | Cambiar de vista |
| `q` | Salir limpiamente |
| `h` / `?` | Ayuda |

---

## Señales soportadas

| Señal | Acción |
|-------|--------|
| **SIGINT** (Ctrl+C) | Shutdown limpio |
| **SIGTERM** | Igual que SIGINT |
| **SIGHUP** | Recarga configuración desde `config.json` |
| **SIGUSR1** | Dump del snapshot a `dump_<timestamp>.json` |
| **SIGUSR2** | Toggle modo verbose |

---

## Decisiones de diseño

### ¿Por qué multiprocessing?
La consigna exige una arquitectura basada en **procesos independientes**, no threads. Multiprocessing permite aislar la lógica de cada analizador y aprovechar CPU en sistemas multicore.

### ¿Por qué Manager.dict?
La memoria debe ser compartida entre procesos con acceso concurrente. `Manager.dict` proporciona sincronización transparente (usa locks internos).

### ¿Por qué 7 procesos analizadores?
Cada uno se especializa en una dimensión de datos. Esto refleja el diseño mencionado en la consigna: "arquitectura mínima obligatoria con 7 analizadores en paralelo, cada uno con su propio intervalo".

### ¿Por qué parsing directo de /proc?
La consigna prohibe `psutil`. Leer `/proc` directamente permite entender el kernel Linux a fondo: formatos de archivos, sintaxis de campos, estados de proceso, etc.

---

## Conceptos del curso aplicados

### Clase 3: Procesos - Fundamentos
- Lectura de `/proc/<pid>/stat` y `/proc/<pid>/status` para entender la anatomía de un proceso
- Estados: R (running), S (sleeping), D (disk), T (stopped), Z (zombie)
- Campos como PPID, UID/GID para jerarquía de procesos

### Clase 4: fork, exec, wait
- Detección de zombies (estado Z)
- PPID para entender jerarquía padre-hijo
- Concepto de estado Z cuando el padre no ha llamado wait()

### Clase 5: Pipes (IPC básico)
- El concepto de comunicación entre procesos se refleja en el uso de Queue (que internamente usa pipes en Linux)

### Clase 6: Señales
- Handlers para SIGINT, SIGTERM, SIGHUP, SIGUSR1, SIGUSR2
- Decodificación de máscaras de señal (SigBlk, SigIgn, SigCgt)
- Concepto de async-signal-safe

### Clase 8-9: Multiprocessing
- `Process` para analizadores independientes
- `Manager` para estado compartido
- `Queue` para distribución de trabajo

### Clase 10: Threading
- Los threads en `/proc/<pid>/task` son LWPs (lightweight processes)
- El GIL no aplica aquí porque usamos multiprocessing, no threading

### Clase 11: Sincronización
- El uso de `Manager.dict` proporciona sincronización de acceso concurrente

---

## Limitaciones conocidas

1. **TUI simple**: Usa curses básico sin algunas características avanzadas (scrolling, búsqueda inline, sorting flexible)
2. **Intervalos fijos**: Los 7 analizadores corren con intervalos predefinidos, no son ajustables en tiempo real (V1)
3. **No hay histórico**: No mantiene series temporales de datos para gráficos
4. **Linux only**: Depende de `/proc` que es específico de Linux
5. **Overhead de IPC**: 7 procesos comunicándose puede tener latencia en sistemas muy cargados

---

## Cómo correr

### Con Docker (recomendado)
```bash
docker compose up --build
```

### Localmente (requiere Python 3.11+)
```bash
python3 -m src.main
```

---

## Cómo testear

```bash
python3 -m unittest discover -s tests
```

Espera: 3 tests (parse_status_text, parse_stat_line, parse_signal_mask)

---

## Estructura del repo

```
.
├── README.md                 ← Este archivo
├── dudas.md                  ← Reflexiones sobre el TP
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── config.json
├── src/
│   ├── main.py               ← entry point
│   ├── monitor.py            ← orquestador principal
│   ├── recolector.py         ← lee /proc, distribuye PIDs
│   ├── agregador.py          ← mantiene snapshot global
│   ├── procfs.py             ← parsers de /proc
│   ├── senales.py            ← handlers de señales
│   ├── tui.py                ← interfaz curses
│   └── analizadores/
│       ├── resumen.py
│       ├── memoria.py
│       ├── fds.py
│       ├── threads.py
│       ├── senales.py
│       ├── scheduling.py
│       └── sistema.py
└── tests/
    └── test_procfs.py
```

---

## Extensiones futuras (bonus)

1. **Histórico y gráficos**: Mini-gráficos ASCII de CPU/MEM por proceso
2. **Alertas**: Detectar spikes, zombies, memory leaks
3. **Daemon mode**: Correr sin TUI, solo loggeando
4. **Búsqueda en vivo**: Filtros por nombre/usuario en la TUI
5. **Jerarquía de procesos**: Vista tipo `pstree`
6. **Intervalo ajustable**: +/- en tiempo real para cambiar refresh rate

---

## Lo que aprendimos

Este TP fue un viaje profundo por:
- **Internals de Linux**: Cómo el kernel expone información de procesos vía `/proc`
- **Multiprocessing en Python**: Diseño de sistemas con múltiples procesos comunicándose
- **IPC (Interprocess Communication)**: Queues, memoria compartida, sincronización
- **Signals en Unix**: Cómo interrumpir y controlar procesos limpiamente
- **Programación de sistemas**: Trade-offs entre simplicidad, eficiencia y claridad arquitectónica

El resultado es un monitor que no solo funciona, sino que **enseña**: cada línea de código refleja un concepto de la materia.

---

*TP1 - Computación II - 2026*
*Universidad de Mendoza - Ingeniería en Informática*
