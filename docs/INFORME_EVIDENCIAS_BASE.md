# Base del informe de evidencias de monitoreo (E5)

> Este archivo es una guía de organización. Para cumplir E5, debe exportarse un informe detallado a PDF, insertar las capturas originales y adjuntar los archivos TXT de monitoreo que realmente se hayan generado. No se deben inventar registros ni reconstruirlos a partir de capturas.

## Portada

**Servidor de Aplicaciones Bajo Estrés**  
Universidad del Valle · Sede Tuluá · Ingeniería de Sistemas  
Asignatura: Sistemas Operativos · 2026-2  
Integrantes: [nombres completos]  
Docente: Julian Enrique Castro Segura  
Fecha: [fecha de entrega]

## 1. Objetivo

Documentar visualmente el comportamiento del sistema en reposo, durante la generación de carga, en ejecución simultánea, después de una decisión de gestión y durante la recuperación.

## 2. Entorno de prueba

| Elemento | Configuración observada |
|---|---|
| Sistema anfitrión / distribución | [completar] |
| CPU lógica | [completar] |
| RAM total | [completar] |
| Docker / Compose | [completar] |
| Servicios | Next.js, PostgreSQL, pgAdmin y JupyterLab |
| Fecha y duración de las pruebas | [completar] |

## 3. Inventario de capturas existentes

El repositorio incluye capturas con los siguientes grupos de nombres. Inserte cada imagen en el informe, con un pie que indique escenario y herramienta.

### 3.1 Entorno y aplicación

- `A1_00_entorno.png`
- `A1_00_entorno_actualizado.png`
- `A1_02_aplicacion.png`
- `A1_03_postgresql.png`
- `A1_04_jupyterlab.png`
- `A1_06_datos_prueba.png`

### 3.2 Reposo

- `A2_00_htop_reposo.png`
- `A2_01_docker_stats_reposo.png`
- `A2_02_vmstat_reposo.png`
- `A2_03_iostat_reposo.png`

### 3.3 Estrés

- `A2_00_HTOP-estres.png`
- `A2_01_DOCKER_STATS-estres.png`
- `A2_02_VMSTAT-estres.png`
- `A2_03_STRESS_LAB.png`
- `A2_04_iostat_estres.png`

### 3.4 Entrenamiento IA

- `entrenamiento_ia.png`
- `entrenamiento_ia(2).png`
- `entrenamiento_ia(3).png`
- `entrenamiento_ia(4).png`

Describa qué celda/etapa del notebook se ve en cada imagen y qué información verificable aporta.

### 3.5 Recuperación

- `A2_00_htop_recuperacion.png`
- `A2_01_docker_stats_recuperacion.png`
- `A2_02_vmstat_recuperacion.png`
- `A2_03_STRESS_LAB_Recuperacion.png`
- `A2_04_iostat_recuperacion.png`

## 4. Análisis por herramienta

Para cada herramienta, compare reposo, estrés y recuperación:

- **htop:** procesos que aumentan su consumo, CPU por núcleo, memoria y load average.
- **docker stats:** contenedores que consumen más CPU/RAM y cambios de I/O.
- **vmstat:** procesos en ejecución/espera, memoria, swap y CPU.
- **iostat:** utilización del dispositivo, operaciones de lectura/escritura y tiempo de espera.
- **Dashboard / PostgreSQL:** mecanismos activos, conexiones, lock wait y latencia observada.

No deduzca una cifra que no sea legible en la captura o en el registro original. Indique cuando una métrica no esté disponible.

## 5. Archivos TXT

En el repositorio actual se encuentra `vmstat_estres.txt`. El archivo contiene una captura de texto de vmstat. Si se generaron otros archivos TXT durante las pruebas, inclúyalos en esta sección y en la carpeta de anexos.

Las capturas PNG no son archivos TXT. Si no se guardó la salida de iostat o docker stats como texto, no afirme que esos registros existen. Puede generarlos en una nueva ejecución, pero identifique la fecha y no los presente como registros históricos.

## 6. Tabla comparativa de resultados

| Estado | CPU (%) | RAM (%) | Load average | Swap | I/O wait | Conexiones activas | Evidencia |
|---|---:|---:|---:|---|---:|---:|---|
| Reposo | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [archivos] |
| Estrés | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [archivos] |
| Recuperación | [dato] | [dato] | [dato] | [dato] | [dato] | [dato] | [archivos] |

## 7. Conclusión de monitoreo

Explique qué recurso presentó mayor presión, qué proceso o contenedor se relacionó con esa presión, cómo se identificó y qué se observó tras detener las cargas. Incluya limitaciones de las capturas y de los registros disponibles.

## 8. Anexos

Adjunte los archivos TXT originales que correspondan. Mantenga sus nombres y no modifique sus valores. Exporte el documento final a PDF y compruebe que todas las imágenes y pies de figura sean legibles.
