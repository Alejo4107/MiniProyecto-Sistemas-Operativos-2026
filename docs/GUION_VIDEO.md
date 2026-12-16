# Guion para el video de ejecución

**Duración mínima solicitada: 10 minutos.** El video debe incluir la presentación personal de todos los integrantes, mostrar la ejecución de los escenarios y mantener una narración técnica vinculada con lo que aparece en pantalla.

Este guion organiza la grabación; no reemplaza la ejecución real. No afirme que se observó una métrica o una optimización si no aparece en la demostración.

## Preparación de la grabación

- Inicie Docker y compruebe los servicios antes de grabar.
- Organice las ventanas: dashboard, JupyterLab y terminales de monitoreo.
- Tenga abiertas las capturas de reposo, estrés y recuperación como respaldo visual, pero priorice mostrar la ejecución real.
- Compruebe que no aparezcan contraseñas, tokens ni el contenido de `.env`.
- Todos los integrantes deben participar y presentarse.

## Secuencia sugerida (12 a 14 minutos)

| Tiempo aproximado | Escena | Qué mostrar y explicar |
|---|---|---|
| 00:00–01:15 | Presentación | Cada integrante dice su nombre y explica brevemente el objetivo del laboratorio. |
| 01:15–02:15 | Arquitectura y estado inicial | Mostrar `docker ps`, los servicios, puertos y estado de reposo en `htop` y `docker stats`. |
| 02:15–04:15 | Actividad 1: aplicación | Mostrar el dashboard y explicar HTTP Flood, Query Flood, Insert Flood y Lock Contention. Activar mecanismos de forma individual con parámetros controlados y mostrar sus indicadores. |
| 04:15–05:15 | Análisis de procesos | En `htop` y Docker Stats identificar qué proceso/contendor cambia y qué recurso se afecta. Si está disponible, mostrar `pg_stat_activity` o `pg_locks`. |
| 05:15–06:30 | Actividad 2: notebook | Mostrar el notebook, la configuración efectiva del entrenamiento y la salida de batches con CPU y RAM. |
| 06:30–08:30 | Ejecución simultánea | Mantener activas la carga web y el entrenamiento. Mostrar CPU, RAM, load average, swap, I/O y actividad de PostgreSQL. Explicar la competencia por recursos con valores observados. |
| 08:30–10:15 | Gestión/optimización | Explicar el cuello de botella identificado, aplicar una decisión de gestión realmente ejecutada y comparar las mediciones antes/después. |
| 10:15–11:15 | Recuperación | Detener los mecanismos desde el dashboard, interrumpir el kernel y mostrar la estabilización del sistema. |
| 11:15–12:00 | Cierre | Resumir hallazgos, limitaciones y aprendizajes. |

## Texto orientador para la narración

### Presentación

“Este proyecto estudia el comportamiento de un servidor multicapa bajo cargas de trabajo concurrentes. Integra una aplicación web que genera actividad sobre Next.js y PostgreSQL con un proceso de entrenamiento de un modelo de aprendizaje automático. El propósito es observar los recursos del sistema operativo, identificar los procesos responsables de la carga y justificar decisiones de gestión.”

### Aplicación web

“El dashboard permite iniciar y detener mecanismos independientes. HTTP Flood genera peticiones al servidor; Query Flood ejecuta consultas de lectura con operaciones de unión y agregación; Insert Flood realiza inserciones por lotes; y Lock Contention permite observar esperas por bloqueos. Cada mecanismo tiene un efecto distinto y por eso se contrasta con herramientas de monitoreo diferentes.”

### Entrenamiento y simultaneidad

“El notebook ejecuta un modelo convolucional y muestra información de CPU y memoria durante los batches. Al ejecutar el entrenamiento mientras la aplicación web genera carga, los procesos compiten por los recursos del anfitrión. En esta parte se deben mencionar los valores que realmente aparecen en pantalla y relacionarlos con los procesos observados.”

### Optimización

“Se identificó el recurso más comprometido con las métricas de htop, vmstat, iostat y Docker Stats. La medida aplicada fue registrada junto con su captura antes y después. Al comparar ambas ventanas se indicaron los valores reales observados.”

### Recuperación

“Finalmente se detuvieron las cargas y se dejó estabilizar el sistema. Se compara el estado de recuperación con la línea base y se comenta qué métricas regresaron a valores similares y cuáles conservaron alguna diferencia.”

## Lista de control antes de publicar

- [ ] Duración igual o superior a 10 minutos.
- [ ] Todos los integrantes se presentan y participan.
- [ ] Se muestran ambos escenarios y su ejecución simultánea.
- [ ] Se muestra monitoreo en reposo, estrés y recuperación.
- [ ] Se identifica proceso causante, recurso afectado y evidencia.
- [ ] La optimización mostrada fue realmente aplicada y medida.
- [ ] Narración audible y pantalla legible.
- [ ] No aparecen credenciales ni tokens.
- [ ] Video publicado en YouTube y enlace agregado al README o a la entrega.
