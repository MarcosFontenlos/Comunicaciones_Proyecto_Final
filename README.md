# Presupuesto de banda y compresión para sensores de vehículos autónomos

Este repositorio estudia el coste en ancho de banda de los sensores de un vehículo autónomo, las opciones para comprimirlo y el presupuesto de enlace necesario para transmitirlo. Se cubren tres plataformas:

- **Coche:** nuScenes `v1.0-mini` (6 cámaras, 1 LiDAR y 5 radares) sobre 5G.
- **Dron:** DJI Matrice 4E con enlace O4 Enterprise y comparación con un uplink 5G.
- **Buque:** tráfico de seguridad (AIS, DSC, Inmarsat-C/LRIT) y caso autónomo del Mayflower MAS400 con su enlace Iridium Certus 700.

El trabajo se organiza en tres bloques: inventario de tasas, compresión y reducción (ROI/eventos), y presupuesto de enlace.

## Resultados principales

| Bloque | Resultado |
|---|---|
| Línea base | **217,18 Mbps** (101,8 vídeo, 111,2 LiDAR, 4,16 radar) |
| Perfil equilibrado | **33,80 Mbps** (factor **6,43**; −84,4 %) |
| Perfiles conservador / agresivo | 61,35 Mbps (3,54×) / 18,79 Mbps (11,56×) |
| ROI + evento | **12,20 Mbps** (−94,4 %); 3,02 Mbps con umbral estricto (−98,6 %) |
| Tiempo real | `medium` 49,9 fps < 71,3; `veryfast` 113,1 fps (factor 1,59) |
| Enlace terrestre | Equilibrado **3,37 km** LOS; **0,25 km** NLOS; línea base 0,11 km; ROI+evento 4,96 km LOS |
| Saturación 5G | 1 sector de 40 MHz: **1 / 2 / 4 coches** a 1 km (conservador / equilibrado / agresivo); línea base, 0; **7** con ROI+evento (12,2 Mbps) |
| Red real | Celda de 1 km con 20 coches a 50 m: **3× / 5,5× / 10× / 35×** de sobresuscripción (agresivo → línea base); con 5 Mbps de tasa residual, 18 coches |
| Enlace aéreo (DJI) | Live 1 cámara **9,25 km**; 3 cámaras 2,81 km; 4K H.265 2,36 km; 4K 3 cám. no cabe |
| Enlace aéreo (5G) | Live 1 cámara **11,6 km**; 3 cámaras **5,1 km**; 4K H.265 **4,6 km**; 4K 3 cám. 0,79 km |
| Enlace marítimo | AIS/DSC/Inmarsat-C **≈73 bps**; AIS 45/64 km limitado por horizonte |
| Buque autónomo (Mayflower) | 6 cámaras, radar RS24, LiDAR y AIS; Iridium Certus 700 **352 kbps** de subida; bundle mínimo **17,1 Mbps** (49×); solo el procesado (0,1 Mbps) y una cámara a 256 kbps caben |
| Latencia | Coche borde **123 ms** / 5G 163 ms; dron O4 160 ms / 5G 112 ms; buque Iridium 287 ms / GEO 387 ms / Starlink 107 ms |

Las tasas son medias, no P95. La compresión se mide en diferido y en un equipo de escritorio, no en un SoC embebido. Cada notebook detalla sus supuestos y precauciones.

## Notebooks

| Notebook | Pregunta que responde | Salidas principales |
|---|---|---|
| `01_inventario.ipynb` | ¿Cuánto ocupa cada sensor? | `inventory_sample_data.csv`, `inventory_summary.png` |
| `02_compresion.ipynb` | ¿Cómo comprimir, cuánto baja y cabe en tiempo real? | `compression_*.csv`, `compression_*.png` |
| `03_reduccion_roi_evento.ipynb` | ¿Cuánto baja la tasa si se envían solo las cámaras frontales, el ROI o los eventos? | `roi_event_*.csv`, `roi_event_*.png` |
| `04a_presupuesto_enlace_terrestre.ipynb` | ¿A qué distancia cabe el coche en 5G? | `link_budget_terrestre.csv`, `link_budget_terrestre.png` |
| `04b_presupuesto_enlace_aereo.ipynb` | ¿A qué distancia cabe el dron, por DJI o por 5G? | `link_budget_aereo*.csv`, `link_budget_aereo*.png` |
| `04c_presupuesto_enlace_marino.ipynb` | ¿Qué tráfico de seguridad necesita un buque y qué puede subir el Mayflower? | `link_budget_marino*.png`, `marino_*.csv` |
| `05_saturacion_red_5g.ipynb` | ¿Cuántos coches saturan el uplink 5G? | `saturacion_5g_*.csv`, `saturacion_5g_*.png` |
| `06_latencia.ipynb` | ¿Cuánto tarda una muestra de extremo a extremo? | `latencia_*.csv`, `latencia.png` |

El orden recomendado es 01 → 02 → 03 → 04a → 05 → 06; 04b y 04c son presupuestos de enlace independientes. Los notebooks 03, 04, 05 y 06 son autocontenidos: no importan de `src/` y declaran sus parámetros en línea.

## Qué se envía en tiempo real y qué se guarda a bordo

| Dominio | Tiempo real (enlace) | A bordo / diferido |
|---|---|---|
| **Coche (5G)** | Bundle comprimido: vídeo H.264 CRF 28, LiDAR 5 cm + zlib y radar zlib; telemetría. 33,8 Mbps (equilibrado) o 12,2 Mbps con ROI/evento. | JPEG original, LiDAR y radar crudos, vídeo full-res y logs; descarga en parada o por WiFi. |
| **Dron (O4/5G)** | Control y telemetría + *live view* 1080p por O4; 4K por 5G solo a corta distancia. | 4K H.264/H.265 full-res, fotos RAW y LiDAR; descarga al aterrizar. |
| **Buque (satélite)** | AIS/DSC/Inmarsat-C/LRIT, alarmas, telemetría y detecciones procesadas; enlace Iridium Certus 700 de 352 kbps en el Mayflower. | Cámaras, radar y LiDAR crudos, vídeo full-res y caja negra; descarga en puerto. |

## Estructura del repositorio

```
notebooks/   notebooks ejecutados y autocontenidos
results/     CSV y figuras ligeras generadas por los notebooks
src/         CLI e implementación reutilizable del inventario
tests/       pruebas del inventario
config/      project.example.yaml; la copia local no se sube
docs/        documentación de referencia
```

## Requisitos

- **Python 3.11** (probado con 3.11.9).
- `ffmpeg` en el `PATH` (probado con 9.0.2).
- Dependencias de `requirements.txt`: `pyyaml`, `jupyterlab`, `nbconvert`, `ipykernel`, `pandas`, `scipy`, `matplotlib`, `opencv-python`, `open3d` y `tqdm`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> **Nota sobre Python 3.14:** con Smart App Control activo, `open3d` 0.20 no puede cargar su extensión compilada (`pybind.cp314-win_amd64.pyd`). Por eso los resultados se generaron con Python 3.11.9. El cambio de versión también cambia `zlib` (1.3.1 en lugar de zlib-ng): el LiDAR pasa de 16,898 a 16,633 Mbps y el total de 34,07 a 33,80 Mbps.

## Configuración

Las rutas locales no se versionan. Copia `config/project.example.yaml` a `config/project.yaml` y ajusta `dataroot`. La copia local está en `.gitignore`; el dataset `v1.0-mini` y los datos pesados (`work/`, vídeos, PCD) viven fuera del repositorio, en `D:`.

## Ejecución

Inventario desde la CLI:

```bash
python -m src.cli inventory
```

Notebooks:

```bash
jupyter lab
```

o, para ejecutar sin abrir la interfaz:

```bash
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=python311 notebooks/02_compresion.ipynb
```

## Alcance y limitaciones

- `v1.0-mini` es una muestra de 10 escenas; las tasas son una referencia, no una media de toda la flota.
- La compresión se evalúa como transmisión a un servidor, pero el dataset es un proxy offline: no se mide la latencia de extremo a extremo.
- El presupuesto de enlace usa modelos de planificación (3GPP UMa, FSPL, two-ray sobre mar, Shannon con eficiencia), no una campaña de medidas. El 5G se contrasta con 3GPP, no con medidas publicadas; queda pendiente una comparación con campañas de campo.
- La saturación 5G se calcula por sector y portador, con reparto ortogonal y densidad espectral constante; no modela *handover*, interferencia intercelular, control de admisión ni red de transporte. La longitud de celda (0,5–3 km) es un rango de sensibilidad, no una ISD calculada; el ciclo de trabajo y la tasa residual del procesado en el borde son escenarios de planificación, no medidas.
- La comparación 5G del dron usa la misma pérdida de espacio libre que el O4 para que sea homogénea; no modela el diagrama de la antena del gNB ni UMa-AV, así que su alcance es una cota superior. No modela compartición de celda ni restricciones de UE aéreo.
- El filtrado por ROI/evento se mide sobre `v1.0-mini` y usa las anotaciones como verdad de referencia; no es un detector en línea y la fracción de evento depende del escenario.
- El caso autónomo se basa en el Mayflower MAS400: 6 cámaras y radar RS24 documentados, pero IBM no publica el bitrate de las cámaras ni el modelo de LiDAR; se usan escenarios de hoja de características. El enlace Iridium Certus 700 (352 kbps de subida) es el dato documentado; los enlaces VSAT/Starlink son escenarios de mejora.
- Los parámetros de 5G (40 MHz de uplink), el bitrate de live view del dron y los parámetros de VSAT/Starlink son supuestos o valores declarados por el operador; el presupuesto del buque autónomo es una cota de planificación.
- El uso de IA y las herramientas empleadas se documentan en `Bitacora_IA.txt`.

Nota: los commits de la memoria y de la presentación no estarán presentes hasta la versión final pues se usa Overleaf y PowerPoint de forma paralela.
