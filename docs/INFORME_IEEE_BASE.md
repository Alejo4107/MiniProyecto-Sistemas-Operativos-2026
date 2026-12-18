alejomarin4107@DESKTOP-36132IS:/mnt/a/servidor-bajo-estres$ cat docs/INFORME_IEEE_BASE.md
# Análisis del comportamiento de un servidor de aplicaciones bajo cargas concurrentes de estrés web y entrenamiento de inteligencia artificial

> **Nota.** Los valores provienen de las capturas de `evidencias/` y de `vmstat_estres.txt`; `n/d` indica un dato que no se midió o que la captura no muestra.

**Autores:** Jose Emanuel Cuervo Buitrago, Jhon David Ceballos, Yate Alejandro Marin Paez  
**Afiliación:** Universidad del Valle, Sede Tuluá, Ingeniería de Sistemas  
**Asignatura:** Sistemas Operativos · 2026-2  
**Docente:** Julian Enrique Castro Segura

## Resumen

Este trabajo evalúa un servidor de aplicaciones contenerizado sobre WSL 2, con 4 CPU lógicas y 3.83 GiB de RAM, integrado por Next.js 14, PostgreSQL 16, pgAdmin y JupyterLab con PyTorch. Se estudiaron cuatro mecanismos de estrés web y de base de datos (HTTP, consultas, inserciones y bloqueos), además del entrenamiento de una red neuronal. En las pruebas iniciales del 14 de diciembre, la CPU alcanzó entre 95.1 % y 98.1 %, el *load average* llegó a 7.60 y la latencia del panel aumentó de 17 ms a 365 ms. En pruebas individuales posteriores, HTTP completó 419 operaciones sin errores; Insert Flood, 844; y Lock Contention, 33. Query Flood registró una operación correcta y 24 errores, aunque se observó actividad y espera en PostgreSQL. Se analizaron registros de `pg_stat_activity` y `pg_locks`. La prueba simultánea no pudo documentarse con capturas sincronizadas válidas: durante los intentos posteriores el equipo sufrió un bloqueo severo y no se conservaron evidencias utilizables, por lo que no se repitió. La prueba de `renice` permitió corregir la selección del proceso objetivo, pero no demostró una mejora de rendimiento. Los resultados muestran la importancia de distinguir las pruebas individuales de las concurrentes y de reconocer las limitaciones de recursos y de evidencia.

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
| Fecha de las pruebas | 14 y 17 de diciembre de 2026 |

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

Se usaron htop [5], `vmstat` [3], `iostat`, `docker stats` [1], el panel de la aplicación y consultas directas a PostgreSQL. Las variables registradas incluyen CPU, RAM, swap, *load average*, I/O wait, actividad de sesiones, bloqueos y latencia. Las pruebas iniciales de carga concurrente corresponden al 14 de diciembre; las pruebas individuales HTTP, Query, Insert y Lock, junto con registros de PostgreSQL, se realizaron posteriormente, el 17 de diciembre. Los resultados de sesiones diferentes se presentan por separado y no se interpretan como una única corrida.

## IV. Resultados

Las Tablas I–III y las Figuras 1–4 documentan las mediciones iniciales del 14 de diciembre de 2026. Sus capturas pertenecen a sesiones distintas (uptime de 15 min en reposo, 38 min en estrés y 2 h 12 min en recuperación). Los resultados de mecanismos individuales obtenidos el 17 de diciembre se presentan por separado en la Tabla VI; no deben combinarse con las mediciones iniciales como si fueran simultáneas.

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

![Figura 1. htop durante el estrés](../evidencias/03_estres/01_htop.png)

**Fig. 1.** htop durante el estrés (`03_estres/01_htop.png`): núcleos entre 95.1 % y 98.1 %, load average 7.60 / 3.15 / 2.48.

![Figura 2. docker stats durante el estrés](../evidencias/03_estres/02_docker_stats.png)

**Fig. 2.** `docker stats` durante el estrés (`03_estres/02_docker_stats.png`): `estres_jupyter` con 118.27 % de CPU y 2.28 GiB.

![Figura 3. vmstat durante el estrés](../evidencias/03_estres/03_vmstat.png)

**Fig. 3.** `vmstat` durante el estrés (`03_estres/03_vmstat.png`), segunda mitad de `vmstat_estres.txt`: cola `r` de 22 a 51 y `so` > 0.

![Figura 4. Panel Stress Lab durante el estrés](../evidencias/03_estres/04_dashboard.png)

**Fig. 4.** Panel durante el estrés (`03_estres/04_dashboard.png`): CPU 99.3 %, RAM 93.2 %, load 9.46 y latencia de 365 ms.

**Tabla IV.** Resultados de los mecanismos (contadores del panel).

| Captura | Mecanismo | Parámetros | Correctas | Errores | Promedio (ms) |
|---|---|---|---:|---:|---:|
| Estrés | HTTP Flood | 20 conexiones, 300 s, 50 000 iteraciones | 153 | 32 | 36 117 |
| Estrés | Query Flood | 20 conexiones, 300 s | 0 | 40 | 175 387 |
| Recuperación | HTTP Flood | 20 conexiones, 60 s, 50 000 iteraciones | 86 | 11 | 15 273 |
| Recuperación | Query Flood | 20 conexiones, 60 s | 2 | 38 | 53 648 |

Insert Flood y Lock Contention no se ejecutaron en las capturas iniciales del 14 de diciembre. Los contadores de esta tabla corresponden al motor v1 y a esas corridas iniciales; la captura de recuperación corresponde a otra corrida de 60 s, distinta de la de estrés de 300 s. Las pruebas individuales posteriores se resumen por separado en la Tabla VI.

**Tabla VI.** Resultados de las pruebas individuales posteriores (17 de diciembre de 2026).

| Mecanismo | Parámetros registrados | Correctas | Errores | Promedio (ms) | Evidencia complementaria |
|---|---|---:|---:|---:|---|
| HTTP Flood | 10 conexiones, 60 s, 10 000 iteraciones | 419 | 0 | 1 439 | CPU 74.5 %; *load average* 2.76 |
| Query Flood | 10 conexiones, 60 s | 1 | 24 | 32 547 | `pg_stat_activity` mostró consultas activas y esperas |
| Insert Flood | 10 conexiones, 60 s, lotes de 1 000 | 844 | 0 | 714 | Se observaron sentencias INSERT activas y esperas `Lock/extend` |
| Lock Contention | 10 conexiones, 60 s, retención de 2 000 ms | 33 | 0 | 21 388 | `pg_locks` mostró 9 solicitudes no concedidas |

Los parámetros corresponden a los comandos registrados para cada prueba individual. Los promedios y contadores son los reportados por el panel al finalizar cada ejecución. La actividad de PostgreSQL se observó mediante consultas independientes guardadas en `evidencias/registros/postgres_query/`.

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

| Acción | Proceso afectado | Recurso observado | Evidencia | Interpretación |
|---|---|---|---|---|
| Entrenamiento PyTorch | `python3` en `estres_jupyter` | CPU y memoria | 118.27 % de CPU y 2.28 GiB en `docker stats`; *load average* 7.60 | Principal consumidor en la prueba inicial del 14 de diciembre |
| HTTP Flood inicial | Proceso Node de `estres_app` | CPU / *event loop* | Latencia del panel de 17 a 365 ms; 36 117 ms promedio por petición | Resultado de la corrida inicial; no se mezcla con la prueba individual posterior |
| Query Flood inicial | Cliente `pg` de Node y PostgreSQL | Procesamiento de consultas | 0 consultas correctas y 40 errores | Resultado de la corrida inicial; la prueba posterior tuvo resultados distintos |
| Prueba de `renice` | Proceso `jupyter-lab` | Prioridad del proceso | El script corregido identificó el PID de `jupyter-lab`; la prioridad ya era 10 | Se validó el proceso objetivo, pero no se demostró una mejora de rendimiento |

### A. ¿Qué proceso produjo el incremento y qué recurso fue el más comprometido?

El contenedor `estres_jupyter` (entrenamiento de PyTorch) fue el mayor consumidor, con 118.27 % de CPU y 2.28 GiB de RAM. El recurso más comprometido fue la CPU: los cuatro núcleos llegaron a 95–98 %, el load average (7.60) casi duplicó los 4 núcleos lógicos y `vmstat` registró hasta 51 procesos en cola. El tiempo de CPU en modo sistema (`sy`, 44.5 % en promedio) fue casi tan alto como el de usuario (`us`, 48.9 %), lo que es coherente con una fuerte competencia entre procesos por el planificador, aunque con estas mediciones no puede atribuirse con certeza a una causa concreta.

La memoria fue el segundo recurso comprometido: la memoria libre cayó a unos 58 MB y se activó el swap (`so` hasta 1 292). El disco no fue limitante: el I/O wait promedió 0.4 % y `iostat` mostró 0.00–0.13 % en los intervalos medidos. El 7.79 % de I/O wait del primer bloque de `iostat` es un promedio acumulado desde el arranque y no corresponde al intervalo de la prueba.

### B. ¿Qué métrica permitió identificarlo y qué cambió frente al reposo?

En reposo la CPU promedio era 3.8 %, el load average 0.38 y la latencia del panel 17 ms. En estrés, la CPU subió a 96.5 %, el load average a 7.60 y la latencia a 365 ms (unas 21 veces la de reposo). La vista de árbol de htop capturada no deja ver al proceso Python; el causante se identificó con `docker stats`, que mostró a `estres_jupyter` muy por encima de los demás contenedores.

### C. Comportamiento de la carga web y de PostgreSQL

Las pruebas individuales posteriores permitieron evaluar los cuatro mecanismos de estrés sin depender exclusivamente de las mediciones iniciales.

El **HTTP Flood** completó 419 operaciones correctas, sin errores, con un promedio de 1 439 ms por operación. Durante la ejecución se registró un uso de CPU del 74.5 % y un load average de 2.76 en un entorno de cuatro núcleos.

El **Query Flood** produjo 1 operación correcta y 24 errores, con un promedio de 32 547 ms. Durante la prueba, `pg_stat_activity` permitió observar consultas activas y esperas de PostgreSQL. Por tanto, aunque el mecanismo generó actividad en la base de datos, su tasa de operaciones correctas fue baja.

El **Insert Flood** completó 844 operaciones sin errores. Durante su ejecución se observaron varias sentencias INSERT activas y esperas de tipo `Lock/extend`, evidenciando competencia por los recursos de PostgreSQL.

El **Lock Contention** completó 33 operaciones sin errores. La consulta sobre `pg_locks` registró nueve solicitudes de bloqueo no concedidas, lo que permitió comprobar la contención transaccional.

Estos resultados corresponden a pruebas individuales y no deben confundirse con la prueba simultánea de entrenamiento y carga web. Tampoco deben mezclarse directamente con los resultados iniciales, pues se obtuvieron en sesiones diferentes.

### D. Medida de gestión aplicada

Se realizó una prueba de gestión de prioridad mediante `renice` sobre el proceso `jupyter-lab` del contenedor `estres_jupyter`. En la primera ejecución, el script modificó el proceso de inicialización `tini` y no el proceso de Jupyter. Posteriormente, se corrigió `scripts/optimizar.py` para identificar el PID correspondiente a `jupyter-lab`. La segunda ejecución confirmó que el proceso objetivo era el correcto; sin embargo, su prioridad ya tenía valor 10 antes de la ejecución. Por ello, no se observó una transición efectiva de prioridad ni se demostró una mejora de rendimiento. La comparación de `docker stats` tampoco evidenció una reducción significativa del consumo. La prueba se considera una validación técnica del script y de la selección del proceso, no una optimización exitosa. No se dispone de una comparación controlada bajo carga equivalente antes y después. El notebook ya utilizaba `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0` por las limitaciones de memoria; estos parámetros no constituyen una optimización medida durante esta etapa.

### E. Recuperación

Tras detener las cargas, el load average bajó a 1.02, la CPU promedio a 7.3 % y la latencia a 39 ms. El sistema no volvió exactamente a la línea base: el swap seguía en uso (300 MB en htop y unos 382 MB en `vmstat`), y `estres_jupyter` mantenía 27.39 % de CPU y 1.098 GiB de RAM. Que el swap siga ocupado es normal si el kernel no necesita recuperar esas páginas, pero impide hablar de recuperación total.

### F. Limitaciones

- La prueba simultánea de entrenamiento y carga web no cuenta con capturas sincronizadas válidas. Durante los intentos posteriores el equipo sufrió un bloqueo severo y no se conservaron evidencias utilizables. Por esta razón no se repitió la prueba y no se presentan conclusiones cuantitativas nuevas sobre la concurrencia de ambas cargas.
- Las capturas iniciales del 14 de diciembre proceden de sesiones distintas, y la configuración de swap cambió (1.0 y 2.00 GiB); por ello, no constituyen una comparación perfectamente controlada.
- Las pruebas individuales posteriores sí incluyen HTTP, Query, Insert y Lock, además de registros de `pg_stat_activity` y `pg_locks`. Estos resultados no sustituyen la evidencia simultánea.
- La prueba de `renice` corrigió la selección del proceso, pero no demostró una mejora de rendimiento: el proceso ya tenía prioridad 10 y las mediciones de `docker stats` no mostraron un cambio significativo.
- La RAM disponible en WSL (3.83 GiB) fue inferior a los 8 GB recomendados en el enunciado. El notebook se ejecutó con `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`.
- La Tabla III excluye la primera fila de `vmstat`, que representa el promedio desde el arranque.
- La CPU del notebook proviene de `psutil.cpu_percent()`, una muestra puntual sin intervalo fijo.
- Las cifras de sesiones distintas no deben compararse como si provinieran de una misma ejecución.

## VI. Conclusiones

1. En el entorno medido (4 CPU lógicas y 3.83 GiB de RAM), la CPU fue el principal cuello de botella: los cuatro núcleos llegaron a 95–98 %, el load average a 7.60 y la cola de ejecución a 51 procesos. La memoria fue el segundo recurso comprometido (RAM libre de unos 58 MB y actividad de swap), mientras que el disco no limitó el rendimiento.
2. La combinación de `docker stats` y htop permitió identificar a `estres_jupyter` como el mayor consumidor (118.27 % de CPU y 2.28 GiB). Cada herramienta aportó una vista distinta: htop, la saturación global y por núcleo; `vmstat`, la cola de ejecución y el swap; `docker stats`, el proceso causante.
3. El efecto sobre el servicio fue medible: la latencia del panel pasó de 17 a 365 ms durante el estrés y volvió a 39 ms al detener las cargas. La recuperación fue parcial, porque el swap quedó ocupado y Jupyter retuvo CPU y memoria.
4. Las pruebas individuales posteriores permitieron caracterizar los cuatro mecanismos: HTTP Flood completó 419 operaciones, Insert Flood 844 y Lock Contention 33, todas sin errores; Query Flood registró una operación correcta y 24 errores. Los registros de PostgreSQL aportaron evidencia directa de consultas activas y esperas por bloqueos.
5. La prueba de `renice` permitió corregir el script para seleccionar `jupyter-lab`, pero no demostró una mejora de rendimiento porque el proceso ya tenía prioridad 10 y no se contó con una comparación controlada bajo carga equivalente.
6. **Limitaciones:** no se obtuvieron capturas sincronizadas válidas de la prueba simultánea. Los intentos posteriores terminaron con un bloqueo severo del equipo y no se conservaron evidencias utilizables; por ello, esa prueba no se repitió. Además, la RAM de WSL fue inferior a la recomendada y las mediciones iniciales proceden de sesiones distintas.
7. **Trabajo futuro:** si se dispone de un equipo con mayor capacidad, repetir la prueba simultánea con captura sincronizada de métricas del anfitrión, contenedores y PostgreSQL; realizar una comparación controlada de optimización antes y después; y separar el generador de carga del proceso que atiende la aplicación.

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


**Control final:** el artículo debe usar la plantilla IEEE, tener al menos cuatro páginas, incluir abstract de 150–250 palabras (el resumen actualizado debe verificarse en el rango de 150–250 palabras), resultados cuantitativos, análisis, conclusiones y al menos cinco referencias citadas en el texto.