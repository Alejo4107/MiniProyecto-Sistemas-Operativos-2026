# Análisis del comportamiento de un servidor de aplicaciones bajo cargas concurrentes de estrés web y entrenamiento de inteligencia artificial

> **Nota.** Los valores provienen de las capturas de `evidencias/` y de `vmstat_estres.txt`; `n/d` indica un dato que no se midió o que la captura no muestra.

**Autores:** {{INTEGRANTES}}  
**Afiliación:** Universidad del Valle, Sede Tuluá, Ingeniería de Sistemas  
**Asignatura:** Sistemas Operativos · 2026-2  
**Docente:** Julian Enrique Castro Segura

## Resumen

Este trabajo evalúa el comportamiento de un servidor de aplicaciones contenerizado cuando una aplicación generadora de carga y el entrenamiento de una red neuronal compiten por los recursos de un mismo anfitrión Linux. El entorno, ejecutado sobre WSL 2 con 4 CPU lógicas y 3.83 GiB de RAM, integra Next.js 14, PostgreSQL 16, pgAdmin y JupyterLab con PyTorch. La aplicación implementa cuatro mecanismos de estrés (HTTP, consultas, inserciones y bloqueos) controlados desde un panel web. El monitoreo se realizó con htop, vmstat, iostat, docker stats y el propio panel, comparando los estados de reposo, estrés y recuperación. Bajo estrés, los cuatro núcleos alcanzaron entre 95.1 % y 98.1 %, la carga promedio llegó a 7.60, la cola de ejecución subió hasta 51 procesos, el contenedor de Jupyter consumió 118.27 % de CPU y 2.28 GiB de RAM, se activó el swap y la latencia del panel pasó de 17 ms a 365 ms. El I/O wait se mantuvo bajo (0.4 % en promedio), por lo que la CPU fue el cuello de botella principal y la memoria el segundo recurso comprometido. En la recuperación la carga promedio bajó a 1.02 y la latencia a 39 ms, aunque el swap permaneció ocupado. Se discuten las limitaciones del experimento, entre ellas la falta de una medida de optimización medida y de capturas de PostgreSQL durante la carga.

**Palabras clave:** sistemas operativos, Docker, monitoreo, PostgreSQL, Next.js, PyTorch, gestión de recursos.

## I. Introducción

Los servidores de aplicaciones ejecutan múltiples componentes que comparten CPU, memoria, almacenamiento y red. Cuando varias cargas demandantes coinciden, la competencia por estos recursos puede aumentar la latencia y reducir la capacidad de respuesta. Por ello, la observación de métricas debe complementarse con la identificación del proceso que origina la variación y con decisiones de gestión justificadas.

El objetivo de este proyecto es analizar el comportamiento de un entorno multicapa contenerizado cuando se ejecutan una aplicación generadora de carga web/BD y un entrenamiento de inteligencia artificial. Se busca relacionar las métricas del sistema operativo con la actividad de los servicios, comparar estados de reposo, estrés y recuperación, y documentar una medida de optimización.

El artículo se organiza así: la Sección II presenta el marco teórico; la Sección III describe el entorno, los mecanismos de carga y el procedimiento; la Sección IV expone los resultados medidos; la Sección V los analiza; y la Sección VI presenta las conclusiones, las limitaciones y el trabajo futuro.

## II. Marco teórico

### A. Gestión de procesos en Linux

Linux planifica procesos que compiten por tiempo de CPU [8], [9]. La carga promedio (*load average*) representa procesos ejecutables o en espera ininterrumpible durante ventanas de 1, 5 y 15 minutos; debe interpretarse junto con el número de CPU lógicas y el porcentaje de utilización. En `vmstat`, la columna `r` indica los procesos ejecutables o en espera de CPU y `b` los procesos en suspensión ininterrumpible [3].

### B. Memoria y memoria virtual

La memoria disponible, la usada y la actividad de swap permiten estudiar presión de memoria. En `vmstat`, `swpd` es la memoria virtual usada, y `si` y `so` la memoria que entra y sale de swap por segundo [3]. El primer informe de `vmstat` presenta promedios desde el último arranque y los siguientes corresponden al intervalo de muestreo [3], por lo que la primera fila no debe leerse como una medición puntual. Un valor aislado no demuestra por sí mismo una condición crítica; debe relacionarse con la tendencia y con la actividad de los procesos.

### C. Contenedores Docker

Los contenedores aíslan procesos y dependencias, pero comparten el kernel y los recursos del anfitrión [2]. `docker stats` muestra por contenedor el porcentaje de CPU y memoria, la memoria usada frente al límite, el tráfico de red, el *Block I/O* y el número de PIDs [1]. Un contenedor sin límite de memoria configurado ve como tope la memoria del anfitrión (en este caso, la de la instancia de WSL 2). htop [5] complementa esta vista al mostrar procesos individuales, CPU por núcleo y load average.

### D. Monitoreo de PostgreSQL

Las vistas `pg_stat_activity` y `pg_locks` permiten observar sesiones, consultas activas y esperas por bloqueos [4]. Estas métricas ayudan a diferenciar la carga de consultas de la contención transaccional.

## III. Metodología

### A. Entorno experimental

| Elemento | Configuración |
|---|---|
| Anfitrión | Windows con WSL 2 (equipo `DESKTOP-36132IS`) |
| Distribución Linux | WSL 2 (la distribución no aparece en las capturas; `scripts/capturar_escenario.py` la registra en `entorno.txt`) |
| CPU lógicas | 4 |
| RAM | 3.83 GiB |
| Swap | 1.0 GiB (`free -h`) y 2.00 GiB (htop); la configuración cambió entre sesiones |
| Almacenamiento | `/dev/sdd`, 1007 GB, 1 % usado |
| Docker / Compose | Docker Engine con Compose v2 (`docker compose ps`); número de versión no visible en las capturas |
| Fecha de las pruebas | 14 de diciembre de 2026 |

La RAM disponible está por debajo de los 8 GB que el enunciado recomienda como mínimo para el notebook con su configuración por defecto; por ello se usó `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`.

### B. Arquitectura

El entorno integra cuatro servicios en una red Docker propia, con `docker compose` [2]: `estres_app` (Next.js 14 con App Router y TypeScript [7], puerto 3001), `estres_postgres` (PostgreSQL 16.16 sobre Alpine, puerto 5433, con volumen persistente), `estres_pgadmin` (puerto 5050) y `estres_jupyter` (JupyterLab con PyTorch y `psutil`, puerto 8888). La aplicación se conecta a PostgreSQL mediante el controlador `pg` y se opera desde un panel web que permite iniciar y detener cada mecanismo, configurar conexiones, duración y parámetros específicos, y ver CPU, RAM, load average, conexiones activas, sesiones en espera de bloqueo y latencia.

### C. Mecanismos de estrés

| Mecanismo | Implementación | Recurso que se estudia |
|---|---|---|
| HTTP Flood | Peticiones concurrentes a `/api/ping`, cuyo manejador calcula hashes SHA-256 de forma síncrona (50 000 iteraciones por defecto) | CPU y *event loop* de Node.js |
| Query Flood | `SELECT` con JOIN triple, *self-join*, agregación y `percentile_cont` sobre 500 000 órdenes y 5 000 productos | CPU de PostgreSQL |
| Insert Flood | Inserción por lotes (5 000 filas por defecto) con `unnest` | Escritura al WAL y E/S de disco |
| Lock Contention | Transacciones que actualizan la misma fila y la retienen (500 ms por defecto) | Esperas por bloqueos |

En la versión 1 del motor, utilizada en las pruebas del 14 de diciembre, el generador de carga se ejecutaba en el mismo proceso y *event loop* de Node.js que el servidor bajo prueba. La versión 2 (commit posterior a esas pruebas) ejecuta cada mecanismo en un `worker_thread` propio con su pool de conexiones y contadores compartidos (`SharedArrayBuffer`), de modo que la saturación del HTTP Flood recae sobre el servidor objetivo y no sobre el cliente que mide. Además se añadió `/api/diagnostics`, que expone en el panel `pg_stat_activity` y `pg_locks`. Cada mecanismo corre con un máximo de 90 conexiones y una duración de 5 a 900 s. La base se prepara con 5 000 productos y 500 000 órdenes (verificado con `psql`).

### D. Entrenamiento de IA

El notebook genera un conjunto de 200 imágenes sintéticas aleatorias de 750 × 750 píxeles y 3 canales (unos 6.75 MB por imagen en `float32`) y entrena durante 3 épocas con lote de 1 y `num_workers = 0`, usando PyTorch [6] con una red convolucional (tres capas de convolución de 32, 64 y 128 filtros con *pooling* adaptativo a 16 × 16), `CrossEntropyLoss` y Adam. Cada batch ejecuta propagación hacia adelante, retropropagación y actualización de parámetros, y un monitor registra CPU y RAM con `psutil`.

### E. Escenarios y herramientas

1. **Reposo:** servicios activos sin cargas.
2. **Aplicación web:** mecanismos evaluados de forma controlada.
3. **Notebook:** entrenamiento sin la carga web.
4. **Estrés:** aplicación y entrenamiento en ejecución.
5. **Optimización:** aplicación de una medida de gestión y nueva observación.
6. **Recuperación:** cargas detenidas.

Se usaron htop [5], `vmstat` [3], `iostat`, `docker stats` [1] y el panel de la aplicación. Las variables registradas son CPU (%), RAM, swap `si`/`so`, load average, I/O wait, conexiones activas y latencia del panel. Además se guardó una salida de `vmstat 2 60` en `vmstat_estres.txt` (60 muestras, cada 2 s).

## IV. Resultados

Todas las cifras provienen de las capturas del repositorio (14 de diciembre de 2026). Las capturas pertenecen a sesiones distintas (uptime de 15 min en reposo, 38 min en estrés y 2 h 12 min en recuperación).

**Tabla I.** Resultados por escenario.

| Escenario | CPU (%) | RAM (%) | Load average (1/5/15) | Swap | I/O wait (%) | Conexiones activas | Latencia (ms) |
|---|---|---|---|---|---|---:|---:|
| Reposo | 3.8 (htop, promedio de núcleos) | 20.3 (777 MB / 3.83 GB) | 0.38 / 0.54 / 0.64 | 0 K; `si` = `so` = 0 | 0.00 (iostat) | 0 | 17 |
| Aplicación web (corrida aislada) | n/d | n/d | n/d | n/d | n/d | n/d | n/d |
| Notebook | 0–100 (`psutil`, muestras puntuales) | 43.1–50.3 (sistema, `psutil`); proceso 1.01–1.09 GB | n/d | n/d | n/d | n/d | n/d |
| Estrés | 96.5 (htop, núcleos de 95.1 a 98.1); 99.3 (panel) | 42.0 (htop, 1.61 GB / 3.83 GB); 93.2 (panel) | 7.60 / 3.15 / 2.48; 9.46 (panel) | `swpd` hasta 6 876 KB; `so` máx. 1 292; `si` 0 | 0.4 promedio, 5 máx. (vmstat) | 0 (panel) | 365 |
| Optimizado | n/d | n/d | n/d | n/d | n/d | n/d | n/d |
| Recuperación | 7.3 (htop, promedio de núcleos); 10.7 (panel) | 40.7 (1.56 GB / 3.83 GB); 45.4 (panel) | 1.02 / 0.89 / 0.83 | 300 MB usados (htop); `swpd` 391 456 KB | 3, 0, 0, 0 y 8 (vmstat) | 0 | 39 |

Los porcentajes de RAM de htop y del panel difieren porque se calculan con criterios distintos; en cada celda se indica la fuente. La latencia de reposo (17 ms) proviene de la captura inicial del panel.

**Tabla II.** Consumo por contenedor (`docker stats --no-stream`).

| Contenedor | CPU reposo | CPU estrés | CPU recup. | RAM reposo | RAM estrés | RAM recup. |
|---|---:|---:|---:|---:|---:|---:|
| `estres_jupyter` | 0.01 % | **118.27 %** | 27.39 % | 142.9 MiB | **2.28 GiB** | 1.098 GiB |
| `estres_app` | 0.13 % | 0.00 % | 1.74 % | 56.32 MiB | 172.2 MiB | 75.14 MiB |
| `estres_postgres` | 0.00 % | 0.00 % | 0.47 % | 36.43 MiB | 131.7 MiB | 41.32 MiB |
| `estres_pgadmin` | 0.05 % | 0.11 % | 0.06 % | 283.2 MiB | 224 MiB | 99.3 MiB |

En estrés, Jupyter usó el 59.58 % del límite de 3.827 GiB y escribió 326 MB en disco (531 MB leídos). Las capturas son de 10:11:03 (reposo) y 14:53:45 (estrés); la de recuperación no muestra hora.

**Tabla III.** Resumen de `vmstat_estres.txt` (60 muestras de 2 s; 59 útiles al excluir la primera fila, que es el promedio desde el arranque).

| Variable | Mínimo | Máximo | Promedio |
|---|---:|---:|---:|
| `r` (procesos en cola) | 2 | 51 | 29.4 |
| `us` (usuario, %) | 26 | 72 | 48.9 |
| `sy` (sistema, %) | 9 | 72 | 44.5 |
| `id` (inactivo, %) | 0 | 45 | 6.2 |
| `wa` (I/O wait, %) | 0 | 5 | 0.4 |
| `swpd` (KB) | 0 | 6 876 | 1 744.8 |
| `so` (KB/s) | 0 | 1 292 | 49.0 |
| `free` (KB) | 57 604 | 668 496 | 136 566.8 |

La memoria libre cayó de unos 665 MB (segunda muestra) a unos 58 MB en las primeras 15 muestras (≈ 30 s), el swap empezó a usarse hacia la muestra 18 y `so` fue mayor que 0 en 13 de las 59 muestras útiles. `si` fue 0 en todas.

![Figura 1. htop durante el estrés](../evidencias/A2_00_HTOP-estres.png)

**Fig. 1.** htop durante el estrés (`A2_00_HTOP-estres.png`): núcleos entre 95.1 % y 98.1 %, load average 7.60 / 3.15 / 2.48.

![Figura 2. docker stats durante el estrés](../evidencias/A2_01_DOCKER_STATS-estres.png)

**Fig. 2.** `docker stats` durante el estrés (`A2_01_DOCKER_STATS-estres.png`): `estres_jupyter` con 118.27 % de CPU y 2.28 GiB.

![Figura 3. vmstat durante el estrés](../evidencias/A2_02_VMSTAT-estres.png)

**Fig. 3.** `vmstat` durante el estrés (`A2_02_VMSTAT-estres.png`), segunda mitad de `vmstat_estres.txt`: cola `r` de 22 a 51 y `so` > 0.

![Figura 4. Panel Stress Lab durante el estrés](../evidencias/A2_03_STRESS_LAB.png)

**Fig. 4.** Panel durante el estrés (`A2_03_STRESS_LAB.png`): CPU 99.3 %, RAM 93.2 %, load 9.46 y latencia de 365 ms.

**Tabla IV.** Resultados de los mecanismos (contadores del panel).

| Captura | Mecanismo | Parámetros | Correctas | Errores | Promedio (ms) |
|---|---|---|---:|---:|---:|
| Estrés | HTTP Flood | 20 conexiones, 300 s, 50 000 iteraciones | 153 | 32 | 36 117 |
| Estrés | Query Flood | 20 conexiones, 300 s | 0 | 40 | 175 387 |
| Recuperación | HTTP Flood | 20 conexiones, 60 s, 50 000 iteraciones | 86 | 11 | 15 273 |
| Recuperación | Query Flood | 20 conexiones, 60 s | 2 | 38 | 53 648 |

Insert Flood y Lock Contention figuran sin ejecuciones en ambas capturas. Todos los contadores de esta tabla corresponden al motor v1. Los contadores de la captura de recuperación corresponden a otra corrida (60 s), distinta de la del estrés (300 s).

**Tabla V.** Entrenamiento del modelo (salida del notebook).

| Dato | Valor |
|---|---|
| Épocas y batches | 3 épocas de 200 batches |
| Tiempo total | 1963.57 s (≈ 32.7 min) |
| Pérdida promedio por época | 2.3123, 2.3136 y 2.3106 |
| RAM del proceso | 1.012–1.093 GB |
| RAM del sistema (`psutil`) | 43.1–50.3 % |
| CPU (`psutil`, muestras) | 0–100 % |

## V. Análisis

**Cadena causal.**

| Acción | Proceso afectado | Recurso saturado | Métrica que lo evidencia | Decisión |
|---|---|---|---|---|
| Entrenamiento PyTorch | `python3` en `estres_jupyter` | CPU y memoria | 118.27 % de CPU y 2.28 GiB en docker stats; load average 7.60 | Recomendada, no aplicada: `renice -n 10` y `docker update --cpus 1.0` sobre `estres_jupyter` |
| HTTP Flood | Proceso Node de `estres_app` | CPU / *event loop* | Latencia del panel de 17 a 365 ms; 36 117 ms promedio por petición | Recomendada, no aplicada: reducir `iters` y conexiones, o mover el hashing fuera del hilo principal |
| Query Flood | Cliente `pg` de Node y `postgres` | CPU de BD | 0 consultas correctas y 40 errores; CPU de `postgres` en 0.00 % en la captura | Corregida en el código (generador en `worker_thread`); falta repetir la medición |
| Ambas cargas | Todo el sistema | CPU, luego RAM | `r` hasta 51; `id` de 0–4 % en casi todas las muestras; `so` hasta 1 292 | Recomendada, no aplicada: limitar CPU y memoria de Jupyter (`--cpus 1.0`, `--memory 3g`) |

### A. ¿Qué proceso produjo el incremento y qué recurso fue el más comprometido?

El contenedor `estres_jupyter` (entrenamiento de PyTorch) fue el mayor consumidor, con 118.27 % de CPU y 2.28 GiB de RAM. El recurso más comprometido fue la CPU: los cuatro núcleos llegaron a 95–98 %, el load average (7.60) casi duplicó los 4 núcleos lógicos y `vmstat` registró hasta 51 procesos en cola. El tiempo de CPU en modo sistema (`sy`, 44.5 % en promedio) fue casi tan alto como el de usuario (`us`, 48.9 %), lo que es coherente con una fuerte competencia entre procesos por el planificador, aunque con estas mediciones no puede atribuirse con certeza a una causa concreta.

La memoria fue el segundo recurso comprometido: la memoria libre cayó a unos 58 MB y se activó el swap (`so` hasta 1 292). El disco no fue limitante: el I/O wait promedió 0.4 % y `iostat` mostró 0.00–0.13 % en los intervalos medidos. El 7.79 % de I/O wait del primer bloque de `iostat` es un promedio acumulado desde el arranque y no corresponde al intervalo de la prueba.

### B. ¿Qué métrica permitió identificarlo y qué cambió frente al reposo?

En reposo la CPU promedio era 3.8 %, el load average 0.38 y la latencia del panel 17 ms. En estrés, la CPU subió a 96.5 %, el load average a 7.60 y la latencia a 365 ms (unas 21 veces la de reposo). La vista de árbol de htop capturada no deja ver al proceso Python; el causante se identificó con `docker stats`, que mostró a `estres_jupyter` muy por encima de los demás contenedores.

### C. Comportamiento de la carga web

El HTTP Flood completó 153 peticiones con 32 errores y 36 117 ms de promedio por petición. Su diseño explica parte de este resultado: cada petición calcula hashes de forma síncrona y bloquea el *event loop* de Node.js, y como el generador de carga se ejecuta en el mismo proceso que atiende las peticiones, ambos compiten por el mismo hilo.

El Query Flood no completó ninguna consulta durante el estrés (40 errores, 175 387 ms promedio). El pool de conexiones está configurado con un `statement_timeout` de 120 s, de modo que ese límite por sí solo no explica un promedio de 175 s por intento. **Acción correctiva aplicada al código (sin medición posterior todavía):** el motor v2 aísla el generador en *worker threads*. **Hipótesis (no verificada con v1):** como las consultas se lanzan desde el mismo proceso de Node que ejecuta el HTTP Flood, el *event loop* saturado retrasó el procesamiento de las respuestas de PostgreSQL. Para confirmarlo hay que repetir el Query Flood con el motor v2 y comparar con la Tabla IV (resultados de v1), y revisar `docker logs estres_app`. El panel marcó 0 conexiones activas y 0 en espera de bloqueo durante el estrés, un dato que no es concluyente porque ese mismo panel se sirve desde el proceso saturado, y no existen capturas de `pg_stat_activity` ni de `pg_locks`.

### D. Medida de gestión aplicada

**No se aplicó una medida durante las pruebas del 14 de diciembre**, por lo que el artículo no reporta una mejora medida. Con los resultados disponibles, la medida mejor fundamentada es doble: (i) bajar la prioridad del proceso de entrenamiento con `renice -n 10 -p <PID>` para que el planificador favorezca a `node` y `postgres` frente a `python3`, y (ii) limitar el contenedor con `docker update --cpus 1.0 --memory 3g estres_jupyter`, que acota a un núcleo la competencia por CPU (el 118.27 % observado equivale a más de un núcleo) y evita que la memoria de Jupyter (2.28 GiB de 3.83 GiB) empuje al sistema al swap. Se espera que el *load average* baje de 7.60 hacia el número de núcleos y que la latencia del panel disminuya a costa de un entrenamiento más lento; esto es una expectativa, no un resultado. Las opciones restantes del enunciado son reducir `num_workers` o `IMG_SIZE`. El notebook ya usa `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`, pero son ajustes previos a la prueba (la nota del notebook indica que se redujeron por falta de memoria), no una optimización medida. La medición antes/después queda automatizada en `scripts/optimizar.py`.

### E. Recuperación

Tras detener las cargas, el load average bajó a 1.02, la CPU promedio a 7.3 % y la latencia a 39 ms. El sistema no volvió exactamente a la línea base: el swap seguía en uso (300 MB en htop y unos 382 MB en `vmstat`), y `estres_jupyter` mantenía 27.39 % de CPU y 1.098 GiB de RAM. Que el swap siga ocupado es normal si el kernel no necesita recuperar esas páginas, pero impide hablar de recuperación total.

### F. Limitaciones

- La captura de `docker stats` del estrés muestra a `estres_app` y `estres_postgres` en 0.00 %: solo Jupyter tiene carga en ese instante. Los contadores del panel indican que la carga web se ejecutó en la misma prueba, pero no hay una captura que muestre ambas activas a la vez.
- Las capturas proceden de sesiones distintas, y la configuración de swap cambió (1.0 y 2.00 GiB), por lo que la línea base no es de la misma sesión.
- No hay captura real de `iostat` en recuperación (el archivo con ese nombre es un duplicado de `vmstat`), ni de `pg_stat_activity` o `pg_locks`; Insert Flood y Lock Contention no se ejecutaron.
- No se realizaron corridas aisladas de solo aplicación web, ni se midió una optimización. Para cerrar estas brechas el repositorio incluye `scripts/capturar_escenario.py` (vmstat, iostat, docker stats, `pg_stat_activity`, `pg_locks` y latencia, todos en `.txt`/`.csv`), `scripts/optimizar.py` (medida de gestión con ventana antes/después) y `scripts/resumen_metricas.py` (tablas min/máx/promedio a partir de los archivos reales).
- La Tabla III excluye la primera fila de `vmstat` (promedio desde el arranque); las versiones previas de este documento la incluían.
- La CPU del notebook proviene de `psutil.cpu_percent()`, una muestra puntual sin intervalo fijo.
- La RAM de 3.83 GiB es inferior a la recomendada en el enunciado.

## VI. Conclusiones

1. En el entorno medido (4 CPU lógicas y 3.83 GiB de RAM), la CPU fue el principal cuello de botella: los cuatro núcleos llegaron a 95–98 %, el load average a 7.60 y la cola de ejecución a 51 procesos. La memoria fue el segundo recurso comprometido (RAM libre de unos 58 MB y actividad de swap), mientras que el disco no limitó el rendimiento.
2. La combinación de `docker stats` y htop permitió identificar a `estres_jupyter` como el mayor consumidor (118.27 % de CPU y 2.28 GiB). Cada herramienta aportó una vista distinta: htop, la saturación global y por núcleo; `vmstat`, la cola de ejecución y el swap; `docker stats`, el proceso causante.
3. El efecto sobre el servicio fue medible: la latencia del panel pasó de 17 a 365 ms durante el estrés y volvió a 39 ms al detener las cargas. La recuperación fue parcial, porque el swap quedó ocupado y Jupyter retuvo CPU y memoria.
4. El Query Flood no logró completar consultas durante el estrés. Se plantea como hipótesis que el *event loop* saturado de Node.js retrasó las respuestas de PostgreSQL; queda por confirmar.
5. **Limitaciones:** falta una captura de ambas cargas activas simultáneamente en `docker stats`, una corrida aislada de la aplicación web, mediciones de `pg_stat_activity` y `pg_locks`, la ejecución de Insert Flood y Lock Contention, y una medida de optimización con comparación antes y después. La RAM disponible fue menor que la recomendada.
6. **Trabajo futuro:** repetir la prueba con una medida de gestión (`renice` y `docker update --cpus`) midiendo antes y después; ejecutar el generador de carga en un proceso o contenedor separado de la aplicación bajo prueba; capturar `pg_stat_activity` y `pg_locks` durante cada mecanismo; guardar siempre las salidas de `iostat` y `docker stats` en archivos de texto; y repetir el experimento con más memoria.

## Referencias

[1] Docker Inc., “docker container stats,” *Docker Docs*. [En línea]. Disponible: https://docs.docker.com/reference/cli/docker/container/stats/ (consultado el 14 dic. 2026).  
[2] Docker Inc., “Docker Compose documentation,” *Docker Docs*. [En línea]. Disponible: https://docs.docker.com/compose/ (consultado el 15 dic. 2026).  
[3] procps-ng project, “vmstat(8) — Linux manual page,” *man7.org*. [En línea]. Disponible: https://man7.org/linux/man-pages/man8/vmstat.8.html (consultado el 14 dic. 2026).  
[4] The PostgreSQL Global Development Group, “Monitoring Database Activity,” *PostgreSQL Documentation*. [En línea]. Disponible: https://www.postgresql.org/docs/current/monitoring-stats.html (consultado el 15 dic. 2026).  
[5] htop project, “htop — an interactive process viewer.” [En línea]. Disponible: https://htop.dev/ (consultado el 15 dic. 2026).  
[6] PyTorch, “PyTorch documentation.” [En línea]. Disponible: https://pytorch.org/docs/stable/index.html (consultado el 15 dic. 2026).  
[7] Vercel, “Next.js documentation.” [En línea]. Disponible: https://nextjs.org/docs (consultado el 15 dic. 2026).  
[8] A. Silberschatz, P. B. Galvin y G. Gagne, *Operating System Concepts*, 10.ª ed. Hoboken, NJ, EE. UU.: Wiley, 2018.  
[9] A. S. Tanenbaum y H. Bos, *Modern Operating Systems*, 4.ª ed. Boston, MA, EE. UU.: Pearson, 2015.


**Control final:** el artículo debe usar la plantilla IEEE, tener al menos cuatro páginas, incluir abstract de 150–250 palabras (el actual tiene 225), resultados cuantitativos, análisis, conclusiones y al menos cinco referencias citadas en el texto.
