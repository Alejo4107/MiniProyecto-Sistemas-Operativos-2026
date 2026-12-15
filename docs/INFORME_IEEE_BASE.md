# Base del artículo técnico IEEE

> **Documento de trabajo.** Debe trasladarse a la plantilla IEEE exigida por el curso, completar los datos experimentales reales, incorporar figuras/tablas y verificar que alcance al menos cuatro páginas. Los campos entre corchetes son pendientes; no deben quedar en la entrega final.

## Título

**Análisis del comportamiento de un servidor de aplicaciones bajo cargas concurrentes de estrés web y entrenamiento de inteligencia artificial**

**Autores:** [Nombres completos de todos los integrantes]  
**Afiliación:** Universidad del Valle, Sede Tuluá, Ingeniería de Sistemas  
**Asignatura:** Sistemas Operativos · 2026-2  
**Docente:** Julian Enrique Castro Segura

## Resumen (150–250 palabras)

Este trabajo presenta la implementación y evaluación de un entorno de laboratorio contenerizado para analizar la competencia por recursos de un servidor de aplicaciones bajo cargas concurrentes. La arquitectura integra una aplicación desarrollada con Next.js 14 y TypeScript, una base de datos PostgreSQL 16, una interfaz de administración pgAdmin y un entorno JupyterLab para ejecutar un modelo convolucional con PyTorch. La aplicación permite activar mecanismos diferenciados de generación de carga: solicitudes HTTP concurrentes, consultas de lectura con uniones y agregaciones, inserciones por lotes y contención de bloqueos sobre una fila compartida. El segundo escenario incorpora el entrenamiento de una red neuronal, cuyo consumo de CPU y memoria se observa junto con la actividad del servidor. La evaluación se organiza en estados de reposo, carga individual, ejecución simultánea, intervención de gestión y recuperación. Para el monitoreo se emplean htop, vmstat, iostat, docker stats y vistas de actividad de PostgreSQL. Los resultados cuantitativos deben reportarse a partir de los registros obtenidos durante las pruebas, incluyendo utilización de CPU y RAM, actividad de intercambio, carga promedio, I/O, conexiones y latencia. El análisis relaciona cada variación con el proceso que la origina y documenta la medida de optimización aplicada, sus efectos y las limitaciones del entorno experimental.

**Palabras clave:** sistemas operativos, Docker, monitoreo, PostgreSQL, Next.js, PyTorch, gestión de recursos.

## I. Introducción

Los servidores de aplicaciones ejecutan múltiples componentes que comparten CPU, memoria, almacenamiento y red. Cuando varias cargas demandantes coinciden, la competencia por estos recursos puede aumentar la latencia y reducir la capacidad de respuesta. Por ello, la observación de métricas debe complementarse con la identificación del proceso que origina la variación y con decisiones de gestión justificadas.

El objetivo de este proyecto es analizar el comportamiento de un entorno multicapa contenerizado cuando se ejecutan una aplicación generadora de carga web/BD y un entrenamiento de inteligencia artificial. Se busca relacionar las métricas del sistema operativo con la actividad de los servicios, comparar estados de reposo, estrés y recuperación, y documentar una medida de optimización.

## II. Marco teórico

### A. Gestión de procesos en Linux

Linux planifica procesos que compiten por tiempo de CPU. La carga promedio representa procesos ejecutables o en espera ininterrumpible durante ventanas de tiempo; debe interpretarse junto con el número de CPU lógicas y el porcentaje de utilización.

### B. Memoria y memoria virtual

La memoria disponible, la memoria usada y la actividad de swap permiten estudiar presión de memoria. En vmstat, las columnas de intercambio indican páginas que entran o salen de swap. Un valor aislado no demuestra por sí mismo una condición crítica; debe relacionarse con la tendencia y con la actividad de los procesos.

### C. Contenedores Docker

Los contenedores aíslan procesos y dependencias, pero comparten el kernel y los recursos del anfitrión. Docker Stats permite observar el consumo por contenedor, mientras que htop permite investigar los procesos que participan en la carga.

### D. Monitoreo de PostgreSQL

Las vistas pg_stat_activity y pg_locks permiten observar sesiones, consultas activas y esperas por bloqueos. Estas métricas ayudan a diferenciar la carga de consultas de la contención transaccional.

## III. Metodología

### A. Entorno experimental

Describir el equipo anfitrión, distribución Linux/WSL, número de CPU lógicas, memoria RAM, almacenamiento, versiones de Docker y Compose, y configuración de los contenedores. No asumir valores: registrar los datos reales del equipo usado.

### B. Arquitectura

El entorno integra cuatro servicios: Next.js 14/TypeScript, PostgreSQL 16, pgAdmin y JupyterLab. La aplicación web se conecta a PostgreSQL mediante el driver `pg`. El notebook utiliza PyTorch y psutil para entrenar el modelo y observar recursos.

### C. Escenarios

1. Reposo: servicios activos sin cargas de prueba.
2. Aplicación web: mecanismos HTTP, consultas, inserciones y bloqueos evaluados de forma controlada.
3. Notebook: entrenamiento del modelo sin la carga web.
4. Simultáneo: aplicación y entrenamiento activos al mismo tiempo.
5. Optimización: aplicación de una medida de gestión y nueva observación.
6. Recuperación: cargas detenidas y sistema estabilizado.

### D. Herramientas y variables

Se utilizaron htop, vmstat, iostat, docker stats y vistas de PostgreSQL. Las variables a registrar incluyen CPU (%), RAM (% o GB), swap in/out, load average, I/O wait, conexiones activas y latencia del dashboard.

## IV. Resultados

**Complete esta sección exclusivamente con mediciones reales.** Incluya una tabla con los valores obtenidos en cada escenario y especifique fecha, duración y parámetros de cada prueba.

| Escenario | CPU (%) | RAM (%) | Load average | Swap (si/so) | I/O wait (%) | Conexiones activas | Latencia (ms) |
|---|---:|---:|---:|---|---:|---:|---:|
| Reposo | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |
| Aplicación web | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |
| Notebook | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |
| Simultáneo | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |
| Optimizado | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |
| Recuperación | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] |

Inserte figuras de htop, docker stats, vmstat e iostat y describa qué escenario representa cada una. Los nombres de archivo y el pie de figura deben coincidir con las evidencias del repositorio.

## V. Análisis

Para cada escenario responda:

- ¿Qué proceso o servicio produjo el incremento observado?
- ¿Qué recurso fue el más comprometido?
- ¿Qué métrica permitió identificarlo?
- ¿Qué diferencia se observó frente al estado de reposo?
- ¿Qué medida de gestión se aplicó y por qué?
- ¿Qué cambió después de la intervención?
- ¿Qué limitaciones del equipo o del experimento afectan la interpretación?

Compare los valores anteriores y posteriores a la optimización. No atribuya causalidad a una medida si no se realizó una comparación controlada.

## VI. Conclusiones

Redacte conclusiones vinculadas con los objetivos y los resultados medidos. Incluya aprendizajes sobre competencia por CPU, memoria, disco y conexiones; efectividad de las herramientas de monitoreo; efecto de la medida aplicada; y limitaciones del laboratorio. Proponga mejoras futuras concretas.

## Referencias

Incluya al menos cinco fuentes verificables y cítelas en el texto con numeración IEEE. Referencias iniciales que se deben verificar y completar con fecha de consulta:

[1] Docker, “Docker Compose documentation,” https://docs.docker.com/compose/.  
[2] PostgreSQL Global Development Group, “The Statistics Collector / Monitoring Database Activity,” https://www.postgresql.org/docs/current/monitoring-stats.html.  
[3] Linux man-pages project, “vmstat(8),” https://man7.org/linux/man-pages/man8/vmstat.8.html.  
[4] Linux man-pages project, “procps / htop documentation,” https://htop.dev/.  
[5] PyTorch, “PyTorch documentation,” https://pytorch.org/docs/stable/index.html.  
[6] Vercel, “Next.js documentation,” https://nextjs.org/docs.

**Control final:** el artículo debe usar la plantilla IEEE, tener al menos cuatro páginas, incluir abstract de 150–250 palabras, resultados cuantitativos, análisis, conclusiones y al menos cinco referencias citadas.
