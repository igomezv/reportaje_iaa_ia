Reportaje: [**¿Qué puede hacer la inteligencia artificial por la astrofísica?**](https://www.iaa.csic.es/reportajes/que-puede-hacer-la-inteligencia-artificial-por-la-astrofisica/)

Las referencias históricas y de investigación están en [REFERENCIAS.md](REFERENCIAS.md).

El resto del repositorio incluye la exploración bibliométrica de las estadísticas que muestra el reportaje.

La exploración bibliométrica se ha basado en el uso de inteligencia artificial y aprendizaje automático (IA/ML) en publicaciones de astrofísica de los últimos cinco años, tanto en general como en el caso particular del Instituto de Astrofísica de Andalucía (IAA-CSIC). Las consultas se han realizado mediante la API de [NASA ADS / SciX](https://ui.adsabs.harvard.edu/). Los scripts consultan publicaciones candidatas, aplican un cribado automático, las clasifican por área temática y por métodos de IA/ML, y generan tablas y figuras.

## Scripts

- [`iaa_ads_ml.py`](iaa_ads_ml.py): análisis de publicaciones con afiliación del Instituto de Astrofísica de Andalucía (IAA-CSIC). Guarda los resultados en `iaa_ads_results_v3/`.
- [`astro_ads_ml.py`](astro_ads_ml.py): análisis global de astrofísica, sin filtro de afiliación. Guarda los resultados en `astro_results_v3/`.

Ambos scripts comparten los mismos criterios de búsqueda y cribado; la única diferencia es el filtro de afiliación del IAA.


## Requisitos y ejecución

Dependencias: `requests`, `pandas` y `matplotlib`.

El token de ADS se toma de la variable de entorno `ADS_API_TOKEN` o, si no existe, del archivo `token.txt`. El usuario debe proporcionar su propio TOKEN para que funcionen los scripts.

```bash
python iaa_ads_ml.py
```

Para regenerar las figuras a partir de un CSV ya revisado, sin volver a consultar ADS:

```bash
python iaa_ads_ml.py --reviewed-csv iaa_ads_results_v3/publications.csv
```

El análisis global de astrofísica se ejecuta con:

```bash
python astro_ads_ml.py
```

Para regenerar sus figuras desde un CSV revisado:

```bash
python astro_ads_ml.py --reviewed-csv astro_results_v3/publications.csv
```

## Criterios de búsqueda

La consulta combina los siguientes filtros:

- **Afiliación** (solo en [`iaa_ads_ml.py`](iaa_ads_ml.py)): cualquiera de estas variantes del nombre del centro:
  - `Instituto de Astrofísica de Andalucía`
  - `Instituto de Astrofisica de Andalucia`
  - `Institute of Astrophysics of Andalusia`
  - `IAA-CSIC`
- **Ventana temporal**: el año actual y los cuatro anteriores (5 años naturales). Se define como `START = END - 4`, con `END = date.today().year`.
- **Base de datos**: `database:astronomy`.
- **Arbitraje**: solo publicaciones arbitradas cuando `REFEREED = True` (`property:refereed`), que es el valor por defecto.
- **Tipo de documento y exclusiones de revisiones**: se añade `doctype:article` y se excluyen las revistas de revisión habituales (`RPPh`, `RvMP`, `ARAA`, `AREPS`, `A&ARv`, `PhR`, `LRR`, `NewAR`) y los títulos que contienen `review` o `review article`. ADS no dispone de un indicador general de artículo de revisión, por lo que esta exclusión es conservadora.
- **Términos de IA/ML**: se buscan en título, resumen y palabras clave (`title`, `abs`, `keyword`). Los términos se agrupan en lotes de 5 y se combinan con `OR` dentro de cada lote.

Términos usados (definidos en `TERMS`):

```text
machine learning, deep learning, artificial intelligence, neural network,
neural networks, clustering algorithm, cluster analysis, hierarchical
clustering, spectral clustering, density-based clustering, unsupervised
clustering, symbolic regression, random forest, random forests, support
vector machine, Gaussian process, Gaussian processes, gradient boosting,
XGBoost, autoencoder, autoencoders, transformer architecture, vision
transformer, transformer model, diffusion model, generative adversarial
network, reinforcement learning, unsupervised learning, supervised learning,
anomaly detection, DBSCAN, HDBSCAN, k-means, self-organizing map,
convolutional neural network, principal component analysis, decision tree,
multilayer perceptron, PySR, symbolicregression
```

Los resultados se paginan de 200 en 200, se ordenan por `bibcode` y se deduplican por `bibcode`. Las consultas exactas enviadas a ADS se guardan en `iaa_ads_results_v3/query.txt` o `astro_results_v3/query.txt`, según el script ejecutado.

## Criterios de selección (cribado)

Cada publicación se analiza con expresiones regulares sobre la unión de título, resumen y palabras clave.

1. **Detección de métodos**: se asignan todas las categorías de método cuyo patrón aparezca en el texto.
2. **Eliminación de categorías genéricas**:
   - Si se detecta `K-means` o `DBSCAN / HDBSCAN`, se elimina `Clustering (unspecified)`.
   - Si se detecta `CNN`, `RNN / LSTM / GRU`, `Transformers`, `Autoencoders`, `GAN`, `Diffusion models` o `MLP / dense networks`, se elimina `Neural networks (unspecified)`.
3. **Evidencia fuerte**: se considera evidencia fuerte cualquier método detectado salvo `Gaussian processes` y `PCA`, que por sí solos no se consideran prueba suficiente de uso de IA/ML.
4. **Evidencia central de IA/ML** (`core_ml = 1`): IA/ML aparece en el título o en la sección `Methods:` de un resumen estructurado. Se registra como indicador informativo; no es requisito obligatorio de inclusión.
5. **Publicación incluida** (`include = 1`) si se cumple alguna de estas condiciones:
   - existe al menos un método de evidencia fuerte;
   - el texto contiene terminología general de IA/ML: `machine learning`, `deep learning`, `artificial intelligence`, `supervised/unsupervised/semi-supervised learning`, `foundation models` o `anomaly detection`;
   - `INCLUDE_STATISTICAL = True` y se detecta algún método (por defecto está desactivado).

Las publicaciones no incluidas se conservan en el CSV con `include = 0` y un motivo en `screening_reason`. El cribado es automático y puede contener falsos positivos o negativos; se recomienda revisión manual.

## Asignación del área principal

Para cada publicación se calcula una puntuación por área:

```text
puntuación = 5 × coincidencias en título
           + 3 × coincidencias en palabras clave
           + min(3, coincidencias en resumen)
```

Se elige el área con mayor puntuación. Si ninguna coincide, el área principal es `Unclassified`. En la columna `areas` se conservan todas las áreas detectadas, mientras que `primary_area` contiene solo la principal.

## Categorías de áreas temáticas

| Categoría interna | Etiqueta en figuras | Criterio (resumen) |
| --- | --- | --- |
| Asteroseismology | Asterosismología | Asterosismología, oscilaciones estelares, estrellas pulsantes. |
| Exoplanets | Exoplanetas | Exoplanetas, planetas extrasolares, tránsitos planetarios, detección de planetas, jupíteres calientes. |
| Stellar astrophysics | Astrofísica estelar | Actividad, oscilaciones, evolución, espectros, parámetros, rotación, variabilidad, atmósferas, binarias y masas estelares; estrellas, enanas blancas y marrones, supernovas. |
| Galaxies and AGN | Galaxias y AGN | Galaxias, AGN, cuásares y núcleos galácticos activos. |
| Cosmology | Cosmología | Cosmología, energía oscura, materia oscura, fondo cósmico de microondas y estructura a gran escala. |
| Solar physics | Física solar | Heliosismología, actividad/física solar, corona, viento solar, fulguraciones, campo magnético, fotosfera y oscilaciones solares; Sol y manchas solares. |
| Solar system | Sistema solar | Asteroides, cometas, sistema solar, objetos transneptunianos, atmósferas planetarias y meteoros. |
| Interstellar medium | Medio interestelar | Medio interestelar, nubes moleculares, ISM y emisión de polvo. |
| High-energy astrophysics | Astrofísica de altas energías | Rayos gamma y X, agujeros negros, estrellas de neutrones y ondas gravitacionales. |
| Instrumentation and surveys | Instrumentación y sondeos | Instrumentación, óptica adaptativa, extracción de fuentes, calibración de telescopios y pipelines de sondeos. |

En la figura de áreas se muestran las cinco áreas principales y una categoría **Otros** que agrupa el resto de áreas y las publicaciones sin clasificar.

## Categorías de métodos de IA/ML

| Categoría interna | Etiqueta en figuras | Criterio (resumen) |
| --- | --- | --- |
| Random forest | Bosques aleatorios | Random forest / random forests. |
| Symbolic regression | Regresión simbólica | Regresión simbólica y PySR. |
| Clustering (unspecified) | Agrupamiento | Algoritmos de clustering, análisis de clusters, clustering jerárquico, espectral, basado en densidad y no supervisado (sin especificar el algoritmo). |
| K-means | K-means | K-means y variantes de escritura. |
| DBSCAN / HDBSCAN | DBSCAN / HDBSCAN | DBSCAN y HDBSCAN. |
| Gaussian processes | Procesos gaussianos | Procesos gaussianos. |
| Support vector machines | Máquinas de vectores soporte | Support vector machines y SVM. |
| Gradient boosting | Gradient boosting | Gradient boosting, XGBoost, LightGBM y CatBoost. |
| CNN | CNN | Redes neuronales convolucionales. |
| RNN / LSTM / GRU | RNN / LSTM / GRU | Redes neuronales recurrentes, RNN, LSTM y GRU. |
| Transformers | Transformers | Modelos, arquitecturas, redes, codificadores y decodificadores transformer; vision transformers y mecanismos de atención. |
| Autoencoders | Autoencoders | Autoencoders y VAE. |
| GAN | GAN | Redes generativas adversarias. |
| Diffusion models | Modelos de difusión | Modelos de difusión y denoising diffusion. |
| MLP / dense networks | MLP / redes densas | Perceptrones multicapa, MLP y redes totalmente conectadas. |
| Neural networks (unspecified) | Redes neuronales | Redes neuronales y deep learning sin especificar arquitectura. |
| PCA | PCA | Análisis de componentes principales. |
| Self-organizing maps | Mapas autoorganizados | Mapas autoorganizados (SOM). |
| Reinforcement learning | Aprendizaje por refuerzo | Aprendizaje por refuerzo. |
| Decision trees | Árboles de decisión | Árboles de decisión. |

En las figuras, algunas categorías se agrupan para facilitar la lectura (`METHOD_MERGE`):

- `MLP / dense networks`, `CNN` y `RNN / LSTM / GRU` se agrupan en **Redes neuronales**.
- `DBSCAN / HDBSCAN` y `K-means` se agrupan en **Agrupamiento**.
- `GAN` y `Diffusion models` se agrupan en **Modelos generativos**.
- `Autoencoders` se mantiene como categoría independiente, ya que no se puede determinar si son variacionales o no.

Las publicaciones sin métodos detectados se muestran como **Sin especificar**.

## Salidas

[`iaa_ads_ml.py`](iaa_ads_ml.py) guarda sus resultados en `iaa_ads_results_v3/`; [`astro_ads_ml.py`](astro_ads_ml.py), en `astro_results_v3/`. Ambos generan:

- `query.txt`: consultas exactas enviadas a ADS.
- `publications.csv`: publicaciones con metadatos, áreas, métodos, `core_ml`, `include`, `screening_reason` y URL en ADS.
- `01_publications.csv/.png/.pdf`: publicaciones incluidas por año.
- `02_areas.csv/.png/.pdf`: distribución por área principal.
- `03_algorithms.csv/.png/.pdf`: distribución por métodos.
- `04_combined.png/.pdf`: figura combinada con los tres paneles. Las versiones guardadas en el repositorio se llaman `ia_combined.png/.pdf` para el análisis global e `iaa_ia_combined.png/.pdf` para el IAA-CSIC.

Además, [`astro_ads_ml.py`](astro_ads_ml.py) genera `top5_citations.csv` con el ranking de las cinco publicaciones incluidas más citadas.

La figura anual cuenta las publicaciones incluidas tras el cribado (`include = 1`).

Los porcentajes por área se calculan sobre el total de publicaciones incluidas. Los porcentajes por método se calculan sobre el total de asignaciones de método de esas publicaciones, incluida la categoría **Sin especificar**. Cada publicación puede contribuir una vez a cada categoría de método, por lo que el total de asignaciones puede superar el número de publicaciones.

## Limitaciones

- La clasificación se basa en expresiones regulares y no en lectura semántica; los términos pueden aparecer en contextos no relacionados con IA/ML.
- Algunos términos son amplios y requieren revisión manual.
- La búsqueda por afiliación puede omitir variantes del nombre del instituto no incluidas.
- La ventana temporal cubre solo los últimos cinco años naturales.
- Los conteos de métodos reflejan menciones por publicación, no el número de veces que aparece cada término.

## Referencias

Las referencias del reportaje se encuentran en [REFERENCIAS.md](REFERENCIAS.md).
