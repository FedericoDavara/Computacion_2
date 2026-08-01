# Dudas y Reflexiones del TP1

## Conceptos que merecen profundización adicional

### 1. Race conditions en Manager.dict
**Duda**: ¿Qué garantías tiene Manager.dict en cuanto a atomicidad de operaciones?

Cuando múltiples procesos escriben simultáneamente en la misma clave, ¿hay posibilidad de corrupción de datos?

**Reflexión**: Probablemente Manager usa locks internos para sincronización, pero sería bueno verificar con `multiprocessing` source code.

### 2. Overhead de IPC con multiprocessing
**Duda**: ¿Es eficiente tener 7 procesos analizadores leyendo /proc constantemente?

¿Qué impacto tiene en CPU el overhead de comunicación entre procesos vía Queue vs compartir memoria directamente?

**Reflexión**: Podría haber trade-off entre claridad arquitectónica (procesos separados) y eficiencia (menos overhead). Para un monitor real, probablemente habría que medir y optimizar.

### 3. Campos de /proc/<pid>/stat
**Duda**: El formato de /proc/<pid>/stat es complejo porque el comando puede tener espacios. 

¿Hay una forma más robusta de parsearlo sin regex? La documentación de proc(5) menciona que algunos campos son opcionales en ciertas kernels.

**Reflexión**: Debería testear en diferentes versiones de kernel para asegurar compatibilidad.

### 4. Señales y async-signal-safe
**Duda**: El handler de señales en `senales.py` usa un Value compartido para cambiar flags.

¿Es completamente async-signal-safe escribir en un Value de multiprocessing desde un handler de señal?

**Reflexión**: La documentación sugiere usar `signal.set_wakeup_fd` para un patrón más seguro (self-pipe trick), pero el approach actual probablemente funciona para la mayoría de casos.

### 5. Interfaz TUI con curses
**Duda**: ¿Cómo mantener la TUI responsiva mientras se actualizan datos en background?

El current design tiene un thread/proceso principal haciendo render cada 100ms, pero si los datos tardan mucho, podría haber lag.

**Reflexión**: Probablemente conviene separar la lógica de input/output de la lógica de actualización de datos.

### 6. Escalabilidad con muchos procesos
**Duda**: Si hay 1000 procesos corriendo, ¿qué tan escalable es este monitor?

¿Cada analizador va a poder procesar todos los PIDs dentro de su intervalo de refresco?

**Reflexión**: Habría que profiling del código para identificar cuellos de botella. Pool de workers en lugar de 7 procesos fijos podría ser mejor.

### 7. Dump a JSON con SIGUSR1
**Duda**: El dump solo ocurre cuando se termina el monitor.

¿Debería hacerse periódicamente en background, o solo al recibir SIGUSR1?

**Reflexión**: El current approach es simple pero menos flexible. Un logger continuo en background sería más robusto.

### 8. Diferencia PID/TID en /proc
**Duda**: En `/proc/<pid>/task/<tid>/`, los TIDs son distintos de PIDs, pero ¿cómo se relacionan realmente?

¿Todos los threads comparten el mismo PID o cada uno tiene su propio?

**Reflexión**: Según man pages, todos comparten PID en el grupo de procesos, pero tienen TID único. El kernel maneja esto a nivel de task_struct.

---

## Preguntas para profundizar en clase

1. ¿Cuál es el costo real de usar multiprocessing vs threading para este caso?
2. ¿Cómo se garantiza consistencia si dos procesos leen /proc/<pid>/stat simultáneamente?
3. ¿Qué diferencia hay entre fork(), spawn() y forkserver() en el contexto de este TP?
4. ¿El GIL afectaría si hubiéramos usado threads en lugar de procesos?
5. ¿Cómo se podría implementar un modo daemon que loguee sin TUI?

---

*TP1 - Computación II - 2026*
