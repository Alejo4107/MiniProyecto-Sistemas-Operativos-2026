# Análisis del comportamiento de un servidor de aplicaciones bajo cargas concurrentes de estrés web y entrenamiento de inteligencia artificial

> **Nota.** Los valores provienen de las capturas de `evidencias/` y de los registros de `evidencias/registros/` (pruebas del 14 y del 17 de diciembre de 2026); `n/d` indica un dato que no se midió o que la captura no muestra.

**Autores:** Jose Emanuel Cuervo Buitrago, Jhon David Ceballos, Yate Alejandro Marin Paez
**Afiliación:** Universidad del Valle, Sede Tuluá, Ingeniería de Sistemas  
**Asignatura:** Sistemas Operativos · 2026-2  
**Docente:** Julian Enrique Castro Segura

## Resumen

Este trabajo evalúa el comportamiento de un servidor de aplicaciones contenerizado cuando una aplicación generadora de carga y el entrenamiento de una red neuronal utilizan los recursos de un mismo anfitrión Linux. El intento de captura sincronizada de ambas cargas no pudo completarse debido a un crasheo severo del equipo; por ello, los resultados simultáneos se tratan como observaciones parciales y no como una serie de mediciones sincronizadas. El entorno, ejecutado sobre WSL 2 con 4 CPU lógicas y 3.83 GiB de RAM, integra Next.js 14, PostgreSQL 16, pgAdmin y JupyterLab con PyTorch. La aplicación implementa cuatro mecanismos de estrés (HTTP, consultas, inserciones y bloqueos) controlados desde un panel web. El monitoreo usó htop, vmstat, iostat, docker stats, pg_stat_activity y el propio panel. En la ejecución combinada, los cuatro núcleos alcanzaron entre 95.1 % y 98.1 %, la carga promedio llegó a 7.60, la cola de ejecución subió hasta 51 procesos, el contenedor de Jupyter consumió 118.27 % de CPU y 2.28 GiB de RAM, y la latencia del panel pasó de 17 ms a 365 ms. En corridas aisladas de cada mecanismo, el Query Flood mantuvo 20 consultas activas en PostgreSQL con una carga promedio de 18.71, el Lock Contention dejó 19 sesiones en espera de bloqueos de fila y el Insert Flood mostró esperas de extensión de relación con I/O wait inferior a 0.2 %, por lo que la CPU, y no el disco, fue el cuello de botella. Una medida de gestión (`docker update --cpus 0.5`) no pudo evaluarse de forma concluyente. Se discuten las limitaciones, entre ellas la falta de una captura simultánea sincronizada con pg_stat_activity, debido al crasheo severo del equipo durante el intento de ese escenario.

**Palabras clave:** sistemas operativos, Docker, monitoreo, PostgreSQL, Next.js, PyTorch, gestión de recursos.

## Nota de alcance experimental

La ejecución simultánea de la aplicación web y el notebook se intentó durante el desarrollo. Un crasheo/bloqueo severo del equipo impidió conservar una captura completa y sincronizada de todas las métricas, por lo que el escenario no se repitió. Las evidencias del 14 de diciembre se describen según lo que efectivamente muestran y no se presentan como una medición simultánea sincronizada. Esta decisión y sus implicaciones se registran también en [CIERRE_FINAL.md](CIERRE_FINAL.md).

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
| Fecha de las pruebas | 14 de diciembre de 2026 (reposo, estrés combinado, recuperación) y 17 de diciembre de 2026 (mecanismos aislados, recuperación y medida de gestión) |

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

En las pruebas del 14 de diciembre, el generador de carga se ejecutaba en el mismo proceso de Node.js. La versión actual mantiene tareas asíncronas independientes por mecanismo y añade `/api/diagnostics`, que consulta `pg_stat_activity` y `pg_locks`. Cada mecanismo corre con un máximo de 90 conexiones y una duración de 5 a 900 s. La base se prepara con 5 000 productos y 500 000 órdenes (verificado con `psql`).

### D. Entrenamiento de IA

El notebook genera un conjunto de 200 imágenes sintéticas aleatorias de 750 × 750 píxeles y 3 canales (unos 6.75 MB por imagen en `float32`) y entrena durante 3 épocas con lote de 1 y `num_workers = 0`, usando PyTorch [6] con una red convolucional (tres capas de convolución de 32, 64 y 128 filtros con *pooling* adaptativo a 16 × 16), `CrossEntropyLoss` y Adam. Cada batch ejecuta propagación hacia adelante, retropropagación y actualización de parámetros, y un monitor registra CPU y RAM con `psutil`.

### E. Escenarios y herramientas

1. **Reposo:** servicios activos sin cargas.
2. **Aplicación web:** mecanismos evaluados de forma controlada.
3. **Notebook:** entrenamiento sin la carga web.
4. **Estrés:** aplicación y entrenamiento en ejecución.
5. **Optimización:** aplicación de una medida de gestión y nueva observación.
6. **Recuperación:** cargas detenidas.

Se usaron htop [5], `vmstat` [3], `iostat`, `docker stats` [1] y el panel de la aplicación. Las variables registradas son CPU (%), RAM, swap `si`/`so`, load average, I/O wait, conexiones activas y latencia del panel. Se guardó una salida de `vmstat 2 60` en `vmstat_estres.txt` (60 muestras, cada 2 s) y, en la tanda del 17 de diciembre, las salidas de `iostat`, `docker stats`, `pg_stat_activity` y `pg_locks` en archivos `.txt` de `evidencias/registros/`, algunas con `scripts/captura_paralela.sh`.

## IV. Resultados

Las cifras provienen de las capturas y los registros del repositorio. Hay dos tandas de pruebas. La del 14 de diciembre cubre reposo, estrés combinado y recuperación; sus capturas pertenecen a sesiones distintas (uptime de 15 min en reposo, 38 min en estrés y 2 h 12 min en recuperación). La del 17 de diciembre cubre un reposo registrado con `captura_paralela.sh` (22:25:31, uptime de 1 h 15 min), cada mecanismo web por separado, la recuperación y una medida de gestión.

**Tabla I.** Resultados por escenario.

| Escenario | CPU (%) | RAM (%) | Load average (1/5/15) | Swap | I/O wait (%) | Conexiones activas | Latencia (ms) |
|---|---|---|---|---|---|---:|---:|
| Reposo (14 dic) | 3.8 (htop, promedio de núcleos) | 20.3 (777 MB / 3.83 GB) | 0.38 / 0.54 / 0.64 | 0 K; `si` = `so` = 0 | 0.00 (iostat) | 0 | 17 |
| Reposo (17 dic) | 35.2 (100 − `id` promedio de `vmstat`) | n/d | 0.96 / 1.08 / 1.35 | `swpd` 748 KB constante; `si` = `so` = 0 | 3.2 promedio, 37 máx. (vmstat) | 0 (`pg_stat_activity`) | 51.6 promedio (14.0–201.8) |
| Aplicación web (mecanismos aislados, 17 dic) | 29.6–99.2 (panel) | 32.3–37.5 (panel) | 1.71–18.71 (panel) | n/d | 0.02 promedio, 0.16 máx. (iostat durante Insert Flood) | 0–20 (panel) | 562–10 190 (panel) |
| Notebook | 0–100 (`psutil`, muestras puntuales) | 43.1–50.3 (sistema, `psutil`); proceso 1.01–1.09 GB | n/d | n/d | n/d | n/d | n/d |
| Estrés combinado (14 dic) | 96.5 (htop, núcleos de 95.1 a 98.1); 99.3 (panel) | 42.0 (htop, 1.61 GB / 3.83 GB); 93.2 (panel) | 7.60 / 3.15 / 2.48; 9.46 (panel) | `swpd` hasta 6 876 KB; `so` máx. 1 292; `si` 0 | 0.4 promedio, 5 máx. (vmstat) | 0 (panel) | 365 |
| Optimizado (17 dic) | `estres_app` 106.94 → 1.24 (docker stats; no atribuible, ver Tabla VI) | n/d | n/d | n/d | n/d | n/d | n/d |
| Recuperación (14 dic) | 7.3 (htop, promedio de núcleos); 10.7 (panel) | 40.7 (1.56 GB / 3.83 GB); 45.4 (panel) | 1.02 / 0.89 / 0.83 | 300 MB usados (htop); `swpd` 391 456 KB | 3, 0, 0, 0 y 8 (vmstat) | 0 | 39 |
| Recuperación (17 dic) | `%idle` 40.56–86.12, promedio 64.95 (iostat) | n/d | n/d | n/d | 0.00 en los 7 intervalos (iostat) | n/d | n/d |

Los porcentajes de RAM de htop y del panel difieren porque se calculan con criterios distintos; en cada celda se indica la fuente. La latencia de reposo del 14 de diciembre (17 ms) proviene de la captura inicial del panel. El reposo del 17 de diciembre no es un reposo limpio: se tomó mientras corrían `vmstat`, `iostat`, `docker stats` y consultas a PostgreSQL cada 2 s, y `estres_postgres` llegó a 31.76 % de CPU en `docker stats`. Los 7 intervalos de iostat en recuperación son los que quedan tras excluir el primer bloque (promedio desde el arranque).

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

![Figura 1. htop durante el estrés](../evidencias/03_estres/01_htop.png)

**Fig. 1.** htop durante el estrés (`03_estres/01_htop.png`): núcleos entre 95.1 % y 98.1 %, load average 7.60 / 3.15 / 2.48.

![Figura 2. docker stats durante el estrés](../evidencias/03_estres/02_docker_stats.png)

**Fig. 2.** `docker stats` durante el estrés (`03_estres/02_docker_stats.png`): `estres_jupyter` con 118.27 % de CPU y 2.28 GiB.

![Figura 3. vmstat durante el estrés](../evidencias/03_estres/03_vmstat.png)

**Fig. 3.** `vmstat` durante el estrés (`03_estres/03_vmstat.png`), segunda mitad de `vmstat_estres.txt`: cola `r` de 22 a 51 y `so` > 0.

![Figura 4. Panel Stress Lab durante el estrés](../evidencias/03_estres/04_dashboard.png)

**Fig. 4.** Panel durante el estrés (`03_estres/04_dashboard.png`): CPU 99.3 %, RAM 93.2 %, load 9.46 y latencia de 365 ms.

**Tabla IV.** Mecanismos web ejecutados por separado (17 dic): panel y observaciones en el sistema operativo y en PostgreSQL.

| Mecanismo (20 conexiones, 60 s) | Panel en la captura | Observación en el SO / PostgreSQL | Captura |
|---|---|---|---|
| HTTP Flood (50 000 iteraciones) | CPU 29.6 %, RAM 32.3 %, load 1.71, 0 conexiones activas, latencia 917 ms; a los 2 s de iniciar | `estres_app` 106.94 % de CPU y `estres_postgres` 10.09 % en `docker stats` (`optim_antes_docker_stats.txt`; el archivo no registra qué mecanismo estaba activo) | `06_solo_web/01_http.png` |
| Query Flood | CPU 99.2 %, RAM 37.5 %, load 18.71, 20 conexiones activas, latencia 3 414 ms; quedaban 47 s | 20 sesiones `active` con la consulta de JOIN y agregación, de 39.18 a 39.86 s de duración, sin evento de espera | `06_solo_web/02_query.png`, `03_query_pg_activity.png` |
| Insert Flood (lote de 5 000) | CPU 97.5 %, RAM 33.8 %, load 3.77, latencia 10 190 ms; quedaban 48 s | 10 `INSERT` activos: 5 con `Lock/extend`, 4 con `IO/DataFileWrite` y 1 con `IO/DataFileExtend`. iostat (7 intervalos): `%system` 49.38 % promedio, `%iowait` 0.02 % promedio y 0.16 % máx., `%idle` 6.69 % promedio | `04_insert.png`, `05_insert_iostat.png`, `insert_iostat.txt` |
| Lock Contention (retención 500 ms) | CPU 95.6 %, RAM 33.8 %, load 3.67, 20 conexiones activas, 19 en lock wait, latencia 562 ms; quedaban 53 s | 19 sesiones con `wait_event_type = Lock` (18 `tuple`, 1 `transactionid`); `pg_locks`: 16 `ShareLock` de tipo `transactionid` no concedidos | `06_lock.png`, `07_lock_pg.png` |

**Tabla V.** Contadores finales de los mecanismos (panel).

| Mecanismo | Parámetros | Correctas | Errores | Promedio (ms) | Fuente |
|---|---|---:|---:|---:|---|
| HTTP Flood (14 dic, estrés combinado) | 20 conexiones, 300 s, 50 000 iteraciones | 153 | 32 | 36 117 | `03_estres/04_dashboard.png` |
| Query Flood (14 dic, estrés combinado) | 20 conexiones, 300 s | 0 | 40 | 175 387 | `03_estres/04_dashboard.png` |
| HTTP Flood (17 dic, aislado) | 20 conexiones, 60 s, 50 000 iteraciones | 80 | 11 | 16 297 | `06_solo_web/02_query.png` |
| Query Flood (17 dic, aislado) | 20 conexiones, 60 s | 0 | 20 | 73 474 | `06_solo_web/04_insert.png` |
| Insert Flood (17 dic, aislado) | 20 conexiones, 60 s, lote de 5 000 | 21 | 0 | 66 018 | `06_solo_web/06_lock.png` |
| Lock Contention (17 dic, aislado) | 20 conexiones, 60 s, retención 500 ms | 10 (en curso, quedaban 53 s) | 0 | 3 429 | `06_solo_web/06_lock.png` |

Los contadores se reinician con cada corrida y cada captura muestra la corrida en curso o la última terminada de cada tarjeta. Los valores finales de HTTP, Query e Insert se leen de capturas posteriores a su fin; el de Lock Contention corresponde a una corrida todavía en ejecución. Los contadores de la tanda del 14 de diciembre corresponden al motor v1 y la corrida de recuperación del 14 de diciembre (60 s) no se repite aquí; sus valores (86 correctas y 11 errores en HTTP; 2 y 38 en Query) están en la Figura 23 del informe E5.

![Figura 5. Query Flood en el panel](../evidencias/06_solo_web/02_query.png)

**Fig. 5.** Panel durante el Query Flood aislado (`06_solo_web/02_query.png`): CPU 99.2 %, load average 18.71, 20 conexiones activas y latencia de 3 414 ms.

![Figura 6. pg_stat_activity durante el Query Flood](../evidencias/06_solo_web/03_query_pg_activity.png)

**Fig. 6.** `pg_stat_activity` durante el Query Flood (`06_solo_web/03_query_pg_activity.png`): sesiones `active` con unos 39.8 s de duración y sin evento de espera.

![Figura 7. pg_stat_activity y pg_locks durante Lock Contention](../evidencias/06_solo_web/07_lock_pg.png)

**Fig. 7.** Sesiones y bloqueos durante Lock Contention (`06_solo_web/07_lock_pg.png`): 19 sesiones en `Lock` y 16 `ShareLock` no concedidos.

![Figura 8. iostat durante el Insert Flood](../evidencias/06_solo_web/05_insert_iostat.png)

**Fig. 8.** `iostat -xz 2` durante el Insert Flood (`06_solo_web/05_insert_iostat.png`): `%iowait` en 0.00 % en casi todos los bloques; según `insert_iostat.txt`, `%system` entre 40.90 % y 62.39 % en los 7 intervalos.

**Tabla VI.** Intentos de medida de gestión (17 dic).

| Intento | Medida | Estado de la carga antes | Resultado | Evidencia |
|---|---|---|---|---|
| 1 (18:35) | `renice -n 10` sobre el PID 1578 (prioridad 0 → 10) | `estres_app` 0.00 %, `estres_jupyter` 0.01 % y `estres_postgres` 9.89 % en `antes/docker_stats.txt` | Sin carga que priorizar; no mide efecto | `optimizado_20261217_183546/` |
| 2 (22:12) | `renice -n 10` sobre el PID 1687 (prioridad 10 → 10) | `estres_app` 0.00 %, `estres_jupyter` 0.01 % | El proceso ya tenía esa prioridad; sin cambio | `optimizado_20261217_221227/` |
| 3 | `docker update --cpus 0.5 estres_app`, revertido luego con `--cpus 4` | `estres_app` 106.94 %, `estres_postgres` 10.09 % | 15 s después: 1.24 % y 0.31 % | `07_optimizacion/antes_comando_despues.png`, `optim_*.txt` |

![Figura 9. Medida de gestión sobre estres_app](../evidencias/07_optimizacion/antes_comando_despues.png)

**Fig. 9.** Medida de gestión (`07_optimizacion/antes_comando_despues.png`): `docker stats` antes, `docker update --cpus 0.5 estres_app` y `docker stats` 15 s después.

**Tabla VII.** Entrenamiento del modelo (salida del notebook).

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
| Entrenamiento PyTorch | `python3` en `estres_jupyter` | CPU y memoria | 118.27 % de CPU y 2.28 GiB en docker stats; load average 7.60 | Recomendada, no medida: `renice -n 10` sobre el proceso de entrenamiento y `docker update --cpus 1.0 --memory 3g estres_jupyter`, con la carga activa |
| HTTP Flood | Proceso Node de `estres_app` | CPU / *event loop* | `estres_app` 106.94 % (mecanismo activo no registrado en el archivo); latencia del panel de 17 a 917 ms a los 2 s de iniciar; 16 297 ms promedio por petición | `docker update --cpus 0.5 estres_app` (efecto no concluyente, Tabla VI) |
| Query Flood | `postgres` | CPU de BD | 20 sesiones `active` de unos 39 s sin evento de espera; load 18.71; CPU 99.2 % | Pendiente de decisión; reducir conexiones o la complejidad de la consulta |
| Insert Flood | `postgres` (procesos de cada sesión) | CPU del sistema y extensión de la tabla | 5 de 10 `INSERT` en `Lock/extend`; `%system` 49.38 %; `%iowait` 0.02 % | Pendiente; menos conexiones concurrentes sobre la misma tabla o lotes distintos |
| Lock Contention | `postgres` | Bloqueos de fila | 19 sesiones en `Lock` (18 `tuple`); 16 `ShareLock` no concedidos; 19 en lock wait en el panel | Pendiente; reducir la retención de la transacción o las conexiones |
| Ambas cargas (14 dic) | Todo el sistema | CPU, luego RAM | `r` hasta 51; `id` de 0–4 % en casi todas las muestras; `so` hasta 1 292 | Recomendada, no medida: limitar CPU y memoria de Jupyter (`--cpus 1.0`, `--memory 3g`) |

### A. ¿Qué proceso produjo el incremento y qué recurso fue el más comprometido?

El contenedor `estres_jupyter` (entrenamiento de PyTorch) fue el mayor consumidor, con 118.27 % de CPU y 2.28 GiB de RAM. El recurso más comprometido fue la CPU: los cuatro núcleos llegaron a 95–98 %, el load average (7.60) casi duplicó los 4 núcleos lógicos y `vmstat` registró hasta 51 procesos en cola. El tiempo de CPU en modo sistema (`sy`, 44.5 % en promedio) fue casi tan alto como el de usuario (`us`, 48.9 %), lo que es coherente con una fuerte competencia entre procesos por el planificador, aunque con estas mediciones no puede atribuirse con certeza a una causa concreta.

La memoria fue el segundo recurso comprometido: la memoria libre cayó a unos 58 MB y se activó el swap (`so` hasta 1 292). El disco no fue limitante: el I/O wait promedió 0.4 % y `iostat` mostró 0.00–0.13 % en los intervalos medidos. El 7.79 % de I/O wait del primer bloque de `iostat` es un promedio acumulado desde el arranque y no corresponde al intervalo de la prueba.

### B. ¿Qué métrica permitió identificarlo y qué cambió frente al reposo?

En reposo la CPU promedio era 3.8 %, el load average 0.38 y la latencia del panel 17 ms. En estrés, la CPU subió a 96.5 %, el load average a 7.60 y la latencia a 365 ms (unas 21 veces la de reposo). La vista de árbol de htop capturada no deja ver al proceso Python; el causante se identificó con `docker stats`, que mostró a `estres_jupyter` muy por encima de los demás contenedores.

### C. Comportamiento de los mecanismos web

**HTTP Flood.** Cada petición calcula hashes de forma síncrona y bloquea el *event loop* de Node.js; como el generador de carga se ejecuta en el mismo proceso que atiende las peticiones, ambos compiten por el mismo hilo. En la corrida aislada, el panel ya marcaba 917 ms de latencia dos segundos después de iniciar, y la corrida terminó con 80 respuestas correctas, 11 errores y 16 297 ms promedio por petición. En `docker stats`, `estres_app` llegó a 106.94 % de CPU, más de un núcleo, coherente con ese diseño.

**Query Flood.** Con 20 conexiones, `pg_stat_activity` mostró 20 sesiones `active` ejecutando la consulta de JOIN y agregación, con 39.18 a 39.86 s de duración y sin evento de espera; es decir, las consultas llegaron a PostgreSQL y se ejecutaron en CPU. El panel marcó 20 conexiones activas, CPU 99.2 % y load average 18.71, casi cinco veces los 4 núcleos lógicos, la mayor carga promedio observada en el proyecto. El contador final fue de 0 correctas y 20 errores, con 73 474 ms promedio, un valor superior a la duración configurada (60 s). **Causa más coherente con las mediciones:** los recursos del equipo no alcanzan para esta carga. Veinte consultas simultáneas con JOIN, agregación y percentil sobre 500 000 órdenes saturan los 4 núcleos lógicos (CPU 99.2 %, load average 18.71) y, con solo 3.83 GiB de RAM compartidos entre cuatro contenedores y WSL 2, cada consulta tarda más que la ventana de 60 s; las que siguen en curso cuando termina el temporizador se cuentan como errores. El cuello de botella medido fue la CPU y no la RAM (37.5 % de uso en el panel), aunque la poca memoria limita la caché de PostgreSQL y agrava el problema. Esta explicación se apoya en las capturas; no se confirmó con `docker logs estres_app`. La explicación planteada con los datos del 14 de diciembre (el *event loop* saturado retrasaba las respuestas de PostgreSQL) deja de ser necesaria, porque ahora se observa que las consultas sí se ejecutan en la base de datos.

**Insert Flood.** Los 10 `INSERT` activos esperaban en `Lock/extend` (5), `IO/DataFileWrite` (4) y `IO/DataFileExtend` (1). El evento `extend` indica que varias sesiones compiten por ampliar la misma tabla (`stress_events`). Aun así, `iostat` mostró `%iowait` de 0.02 % en promedio (0.16 % máximo) y `%system` de 49.38 %, con la CPU del panel en 97.5 % y 10 190 ms de latencia. A diferencia de lo que anticipa el enunciado, la escritura no produjo I/O wait medible. **Hipótesis (no verificada):** en WSL 2 las escrituras pasan por la caché de página y por un disco virtualizado, por lo que `iostat` dentro de la distribución puede subestimar la actividad de disco del anfitrión; el tiempo del kernel (`%system`) sí fue alto. El contador final fue de 21 correctas, 0 errores y 66 018 ms promedio.

**Lock Contention.** Es el único mecanismo que produjo el estado de espera por bloqueos que pide el enunciado: 19 de 20 sesiones en `Lock` (18 `tuple` y 1 `transactionid`), 16 `ShareLock` de tipo `transactionid` no concedidos en `pg_locks` y 19 conexiones en lock wait en el panel. La CPU y la carga fueron menores que en Query Flood (95.6 % y load 3.67) y la latencia del panel fue de 562 ms. Una captura anterior (`postgres_query/pg_locks_query.txt`) muestra 9 `ShareLock` no concedidos de otra corrida.

### D. Medida de gestión aplicada

**No se logró una medición concluyente del efecto de una medida de gestión.** Se hicieron tres intentos (Tabla VI). Los dos primeros usaron `renice -n 10` mientras el sistema estaba sin carga (`estres_app` en 0.00 %) y, en el segundo, sobre un proceso que ya tenía prioridad 10, de modo que el planificador no tenía nada que arbitrar. Además, `scripts/optimizar.py` aplica `renice` al proceso `jupyter-lab` (el servidor) y no al proceso del kernel que ejecuta el entrenamiento, que es el que compite por CPU.

El tercer intento sí partió de carga (`estres_app` en 106.94 % y `estres_postgres` en 10.09 %). Tras `docker update --cpus 0.5 estres_app`, 15 s después `estres_app` marcó 1.24 % y `estres_postgres` 0.31 %. Esta caída **no puede atribuirse al límite**: un tope de 0.5 CPU permitiría hasta unos 50 % y no 1.24 %, y que `postgres` también cayera indica que la carga había terminado o disminuido por su propia duración (60 s). La medida se revirtió con `docker update --cpus 4 estres_app`.

Con los resultados del 14 de diciembre, la medida mejor fundamentada sigue siendo doble: (i) bajar la prioridad del proceso de entrenamiento con `renice -n 10 -p <PID>` para que el planificador favorezca a `node` y `postgres` frente a `python3`, y (ii) limitar el contenedor con `docker update --cpus 1.0 --memory 3g estres_jupyter`, que acota a un núcleo la competencia por CPU (el 118.27 % observado equivale a más de un núcleo) y evita que la memoria de Jupyter (2.28 GiB de 3.83 GiB) empuje al sistema al swap. Se espera que el *load average* baje de 7.60 hacia el número de núcleos y que la latencia del panel disminuya a costa de un entrenamiento más lento; esto es una expectativa, no un resultado. El notebook ya usa `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`, pero son ajustes previos a la prueba (la nota del notebook indica que se redujeron por falta de memoria), no una optimización medida. La medición antes/después con la carga activa queda automatizada en `scripts/optimizar.py` y debe ejecutarse mientras ambas cargas estén en marcha.

### E. Recuperación

Tras detener las cargas el 14 de diciembre, el load average bajó a 1.02, la CPU promedio a 7.3 % y la latencia a 39 ms. El sistema no volvió exactamente a la línea base: el swap seguía en uso (300 MB en htop y unos 382 MB en `vmstat`), y `estres_jupyter` mantenía 27.39 % de CPU y 1.098 GiB de RAM. Que el swap siga ocupado es normal si el kernel no necesita recuperar esas páginas, pero impide hablar de recuperación total. En la tanda del 17 de diciembre, `docker stats` mostró a `estres_app` en 0.00 %, `estres_postgres` en 0.16 % y `estres_jupyter` en 0.01 %, el panel marcó CPU 8.7 % y load 1.52, e `iostat` registró `%iowait` en 0.00 % y `%idle` de 40.56 % a 86.12 % (promedio de 64.95 %), es decir, una recuperación en curso más que completa.

### F. Limitaciones

- La captura de `docker stats` del estrés del 14 de diciembre muestra a `estres_app` y `estres_postgres` en 0.00 %: solo Jupyter tiene carga en ese instante. Los contadores del panel indican que la carga web se ejecutó en la misma prueba, pero no hay una captura que muestre ambas cargas activas a la vez, ni `pg_stat_activity` durante la ejecución combinada. `scripts/captura_paralela.sh` existe para esa captura, pero solo hay una corrida de reposo registrada con él.
- Las capturas del 14 de diciembre proceden de sesiones distintas, y la configuración de swap cambió (1.0 y 2.00 GiB), por lo que esa línea base no es de la misma sesión. El reposo del 17 de diciembre tampoco es limpio (CPU inactiva de 64.8 % en promedio por las herramientas de monitoreo).
- No hay una corrida aislada de solo el notebook con monitoreo del sistema; solo la salida del notebook.
- Las capturas del panel de la tanda del 17 de diciembre no tienen hora visible y los contadores de cada tarjeta pueden provenir de corridas distintas; los datos del panel y de PostgreSQL se tomaron en momentos diferentes de cada corrida.
- No se midió una optimización con efecto atribuible (Tabla VI). El Query Flood no completó consultas en ninguna de las pruebas aisladas ni combinadas.
- En WSL 2, `iostat` puede no reflejar la actividad del disco virtual del anfitrión.
- La Tabla III excluye la primera fila de `vmstat` (promedio desde el arranque).
- La CPU del notebook proviene de `psutil.cpu_percent()`, una muestra puntual sin intervalo fijo.
- La RAM de 3.83 GiB es inferior a la recomendada en el enunciado.

## VI. Conclusiones

1. En el entorno medido (4 CPU lógicas y 3.83 GiB de RAM), la CPU fue el principal cuello de botella: en el estrés combinado los cuatro núcleos llegaron a 95–98 %, el load average a 7.60 y la cola de ejecución a 51 procesos, y en el Query Flood aislado el load average llegó a 18.71. La memoria fue el segundo recurso comprometido en la ejecución combinada (RAM libre de unos 58 MB y actividad de swap), mientras que el disco no limitó el rendimiento: el I/O wait fue inferior a 0.2 % incluso durante el Insert Flood.
2. La combinación de `docker stats` y htop permitió identificar a `estres_jupyter` como el mayor consumidor del estrés combinado (118.27 % de CPU y 2.28 GiB), y `pg_stat_activity` y `pg_locks` permitieron distinguir lo que ocurre dentro de PostgreSQL en cada mecanismo: 20 consultas activas sin espera (Query Flood), esperas `Lock/extend` y `IO` (Insert Flood) y 19 sesiones bloqueadas (Lock Contention).
3. El efecto sobre el servicio fue medible: la latencia del panel pasó de 17 a 365 ms en el estrés combinado y alcanzó 3 414 ms con el Query Flood y 10 190 ms con el Insert Flood; volvió a 39 ms al detener las cargas. La recuperación fue parcial, porque el swap quedó ocupado y Jupyter retuvo CPU y memoria.
4. El Query Flood no logró completar consultas (0 correctas en las dos tandas), aunque las consultas sí se ejecutaron en PostgreSQL. La explicación más coherente con las mediciones es que el equipo (4 núcleos y 3.83 GiB de RAM) no tiene capacidad para terminar 20 consultas pesadas simultáneas dentro de la ventana de 60 s, con la CPU como cuello de botella; no se confirmó con los registros de la aplicación.
5. **Limitaciones:** no hay una captura de ambas cargas activas con `pg_stat_activity`, ni una corrida aislada del notebook con monitoreo, ni una medida de optimización con efecto atribuible; las capturas del 14 y del 17 de diciembre pertenecen a sesiones distintas y la RAM disponible fue menor que la recomendada.
6. **Trabajo futuro:** repetir la ejecución combinada con `scripts/captura_paralela.sh` y las cuatro cargas activas; aplicar `renice` al proceso de entrenamiento y `docker update --cpus` a `estres_jupyter` mientras la carga está activa, midiendo antes y después; ejecutar el generador de carga en un proceso o contenedor separado de la aplicación bajo prueba; alargar la duración del Query Flood y revisar `docker logs estres_app`; y repetir el experimento con más memoria.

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
