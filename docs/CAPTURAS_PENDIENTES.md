# Cierre del inventario de evidencias

**Revisión final:** 18 de diciembre de 2026.  
**Estado:** cerrado. Las limitaciones descritas a continuación forman parte del alcance declarado de la entrega; no son tareas pendientes de repetición.

## Evidencias disponibles

| Carpeta | Contenido | Estado final |
|---|---|---|
| 01_entorno/ | Docker, Compose, dashboard inicial, PostgreSQL, JupyterLab y datos semilla | Disponible |
| 02_reposo/ | htop, Docker stats, vmstat e iostat | Disponible |
| 03_estres/ | htop, Docker stats, vmstat, dashboard e iostat | Disponible; interpretar según el informe |
| 04_entrenamiento/ | Salida de épocas y gráficas del notebook | Disponible |
| 05_recuperacion/ | htop, Docker stats, vmstat, dashboard e iostat | Disponible |
| 06_solo_web/ | HTTP, Query, Insert y Lock; observaciones de PostgreSQL | Disponible |
| 07_optimizacion/ | Evidencia de la acción de gestión sobre CPU de contenedor | Disponible; efecto no concluyente |
| registros/ | vmstat, iostat, Docker stats, pg_stat_activity, pg_locks, latencia y comparaciones | Disponible |

## Limitaciones declaradas

### Escenario simultáneo
La ejecución simultánea de la aplicación web y el entrenamiento de IA se intentó durante el desarrollo. El equipo sufrió un crasheo/bloqueo severo y no se logró conservar una captura completa, sincronizada y verificable de todas las métricas en el mismo intervalo. Se decidió no repetir el escenario para evitar otro bloqueo. Las capturas disponibles no se presentan como evidencia sincronizada de ambas cargas activas.

### Entrenamiento aislado
Se conserva la salida del notebook y sus gráficas. No se conserva una corrida independiente con el conjunto completo de métricas del sistema capturadas simultáneamente.

### Optimización
El script scripts/optimizar.py fue corregido para localizar jupyter-lab. La ejecución registrada confirma que el proceso fue identificado, pero ya tenía prioridad NI 10. Las mediciones antes/después se realizaron con baja carga y no demuestran una mejora atribuible a renice. Se reporta como acción aplicada y verificada, no como mejora de rendimiento comprobada.

### Query Flood
Las observaciones de PostgreSQL muestran consultas activas y esperas. En la corrida individual instrumentada final del 17 de diciembre se registró 1 operación correcta y 24 errores; las corridas iniciales con 0 operaciones correctas se describen por separado en el informe E5.

### Comparación entre sesiones
Las capturas del 14 y 17 de diciembre pertenecen a sesiones distintas y no deben interpretarse como si todas las herramientas hubieran medido el mismo instante.

## Cierre
No quedan capturas adicionales planificadas para esta versión. Las limitaciones anteriores son parte del alcance declarado de la entrega. Consultar [CIERRE_FINAL.md](CIERRE_FINAL.md) y los informes E4/E5.
