# Cierre y alcance final del proyecto

**Proyecto:** Servidor de Aplicaciones Bajo Estrés  
**Asignatura:** Sistemas Operativos · Universidad del Valle, Sede Tuluá · 2026-2  
**Fecha de cierre:** 18 de diciembre de 2026

## Estado de entrega

El repositorio contiene la aplicación contenerizada, el notebook de entrenamiento, los mecanismos HTTP, Query, Insert y Lock, los registros de monitoreo, las capturas disponibles, los scripts auxiliares y los documentos E4 y E5.

## Aclaración sobre la ejecución simultánea

La ejecución simultánea de la aplicación web y el entrenamiento de IA **se intentó durante el desarrollo**, pero no se logró conservar una serie completa y sincronizada de capturas que demostrara ambas cargas con todas las métricas requeridas en el mismo intervalo.

Durante ese intento, el equipo presentó un crasheo/bloqueo severo. Debido a la inestabilidad del equipo y a que no se conservaron evidencias sincronizadas y verificables, se decidió no repetir el escenario. Por tanto, el repositorio no presenta la ejecución simultánea como una prueba completamente evidenciada ni atribuye resultados que no puedan respaldarse con las capturas disponibles.

Las capturas existentes del 14 de diciembre documentan lo que efectivamente se observó en esa sesión, pero no constituyen una captura sincronizada de la aplicación web y el notebook activos simultáneamente con htop, docker stats, vmstat, iostat, dashboard y vistas de PostgreSQL.

## Pruebas y evidencias disponibles

- Entorno Docker, PostgreSQL, pgAdmin y JupyterLab verificados.
- Notebook de entrenamiento ejecutado; se conservan salidas de épocas y gráficas.
- Pruebas HTTP, Query, Insert y Lock ejecutadas individualmente, con capturas y registros disponibles.
- Observaciones de pg_stat_activity y pg_locks durante pruebas de carga.
- Métricas de recuperación después de detener las cargas.
- Script renice corregido para identificar directamente jupyter-lab. La acción quedó aplicada, pero las mediciones antes/después disponibles no demuestran una mejora atribuible bajo carga. Se reporta como acción aplicada y verificada, no como optimización de rendimiento demostrada.

## Limitaciones declaradas

1. No existe una captura sincronizada completa del escenario simultáneo, debido al crasheo severo del equipo y a la decisión de no repetirlo.
2. Se conserva la salida del notebook, pero no una corrida aislada acompañada de todas las métricas del sistema capturadas en la misma sesión.
3. Query Flood mostró actividad y esperas en PostgreSQL. En la corrida individual instrumentada del 17 de diciembre terminó con 1 operación correcta y 24 errores; las corridas iniciales tuvieron resultados distintos y se mantienen diferenciadas en el informe E5.
4. Las mediciones de renice no permiten atribuir una mejora de rendimiento a la modificación de prioridad.
5. Las capturas de distintas fechas o sesiones no deben interpretarse como mediciones simultáneas ni como una comparación controlada.

## Criterio de cierre

Estas limitaciones forman parte del alcance real de la entrega y no se consideran tareas que deban repetirse para cerrar esta versión. El proyecto se entrega con las evidencias disponibles, los resultados verificables y las restricciones documentadas, sin fabricar capturas ni afirmar resultados no medidos.

Consultar también [el informe E5](INFORME_EVIDENCIAS_BASE.md), [el artículo E4](INFORME_IEEE_BASE.md) y el inventario final [CAPTURAS_PENDIENTES.md](CAPTURAS_PENDIENTES.md).
