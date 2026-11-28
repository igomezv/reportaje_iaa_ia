# IA_IAA_reportaje

Exploración bibliométrica del uso de inteligencia artificial y aprendizaje automático (IA/ML) en el Instituto de Astrofísica de Andalucía (IAA-CSIC), usando la API de NASA ADS. El script descarga publicaciones candidatas, las clasifica por área temática y por métodos de IA/ML, y genera tablas y figuras.

## Índice

- [Requisitos y ejecución](#requisitos-y-ejecución)
- [Criterios de búsqueda](#criterios-de-búsqueda)
- [Criterios de selección (cribado)](#criterios-de-selección-cribado)
- [Asignación del área principal](#asignación-del-área-principal)
- [Categorías de áreas temáticas](#categorías-de-áreas-temáticas)
- [Categorías de métodos de IA/ML](#categorías-de-métodos-de-iaml)
- [Salidas](#salidas)
- [Limitaciones](#limitaciones)
- [Referencias del reportaje](#referencias-del-reportaje)

## Requisitos y ejecución

Dependencias: `requests`, `pandas` y `matplotlib`.

El token de ADS se toma de la variable de entorno `ADS_API_TOKEN` o, si no existe, del archivo `token.txt`.

```bash
python iaa_ads_ml.py
```

Para regenerar las figuras a partir de un CSV ya revisado, sin volver a consultar ADS:

```bash
python iaa_ads_ml.py --reviewed-csv iaa_ads_results_v3/publications.csv
```

El análisis general de astrofísica se ejecuta con:

```bash
python astro_ads_ml.py
```

y guarda sus resultados en `astro_results_v3/`. Usa los mismos criterios de búsqueda y cribado, salvo el filtro de afiliación.

## Criterios de búsqueda

La consulta combina los siguientes filtros:

- **Afiliación**: cualquiera de estas variantes del nombre del centro:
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

Los resultados se paginan de 200 en 200, se ordenan por `bibcode` y se deduplican por `bibcode`. Las consultas exactas enviadas a ADS se guardan en `iaa_ads_results_v3/query.txt`.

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

Todo se guarda en `iaa_ads_results_v3/`:

- `query.txt`: consultas enviadas a ADS.
- `publications.csv`: publicaciones con metadatos, áreas, métodos, `core_ml`, `include`, `screening_reason` y URL de ADS.
- `01_publications.csv`, `01_publications.png`, `01_publications.pdf`: publicaciones candidatas por año.
- `02_areas.csv`, `02_areas.png`, `02_areas.pdf`: distribución por área principal.
- `03_algorithms.csv`, `03_algorithms.png`, `03_algorithms.pdf`: distribución por métodos.
- `04_combined.png`, `04_combined.pdf`: figura combinada con los tres paneles.

El análisis general usa la misma estructura en `astro_results_v3/` y además genera `top5_citations.csv` con el ranking de las cinco publicaciones incluidas más citadas.

Los porcentajes de las figuras se calculan sobre las publicaciones incluidas (`include = 1`). En los métodos, cada publicación puede contribuir a varias categorías, por lo que el total de asignaciones puede superar el número de publicaciones.

## Limitaciones

- La clasificación se basa en expresiones regulares y no en lectura semántica; los términos pueden aparecer en contextos no relacionados con IA/ML.
- Algunos términos son amplios y requieren revisión manual.
- La búsqueda por afiliación puede omitir variantes del nombre del instituto no incluidas.
- La ventana temporal cubre solo los últimos cinco años naturales.
- Los conteos de métodos reflejan menciones por publicación, no el número de veces que aparece cada término.
## Referencias del reportaje

Reportaje: **¿Qué puede hacer la inteligencia artificial por la astrofísica?**

### Introducción

- Albrecht, R. (1989). Artificial Intelligence: What Can It Do for Astronomy? In *Data Analysis in Astronomy III*, pp. 191–204. Plenum Press.
- Cheeseman, P., et al. (1988). AutoClass: A Bayesian classification system. *Proceedings of the Fifth International Conference on Machine Learning*.
- Cheeseman, P., et al. (1989). Automatic classification of spectra from the Infrared Astronomical Satellite (IRAS). NASA Reference Publication 1217. [NTRS](https://ntrs.nasa.gov/citations/19900001491)
- Goebel, J., et al. (1989). A Bayesian classification of the IRAS LRS Atlas. *Astronomy & Astrophysics*, 222. [NTRS](https://ntrs.nasa.gov/citations/19900025897)
- Jumper, J., et al. (2021). Highly accurate protein structure prediction with AlphaFold. *Nature*, 596, 583–589. [DOI](https://doi.org/10.1038/s41586-021-03819-2)
- Lahav, O. (1994). Artificial Neural Networks as Non-Linear Extensions of Statistical Methods in Astronomy. *Vistas in Astronomy*. [arXiv](https://arxiv.org/abs/astro-ph/9411071)
- Lahav, O., et al. (1995). Galaxies, Human Eyes, and Artificial Neural Networks. *Science*, 267, 859–862. [DOI](https://doi.org/10.1126/science.267.5199.859) — [arXiv](https://arxiv.org/abs/astro-ph/9412027)
- Lahav, O., et al. (1996). Neural computation as a tool for galaxy classification: methods and examples. *Monthly Notices of the Royal Astronomical Society*, 283, 207. [DOI](https://doi.org/10.1093/mnras/283.1.207)
- Odewahn, S. C., et al. (1992). Automated star/galaxy discrimination with neural networks. *The Astronomical Journal*, 103, 318. [DOI](https://doi.org/10.1086/116063)
- Rash, J., & Hughes, P. (Eds.). (1988). *1988 Goddard Conference on Space Applications of Artificial Intelligence*. NASA Conference Publication 3009. [NTRS](https://ntrs.nasa.gov/citations/19880020946)
- Rosenthal, D. A. (1988). Applying artificial intelligence to astronomical databases – a survey of applicable technology. In F. Murtagh, A. Heck, & P. Benvenuti (Eds.), *European Southern Observatory Conference and Workshop Proceedings* (Vol. 28, pp. 245–259). [ADS](https://ui.adsabs.harvard.edu/abs/1988ESOC...28..245R/abstract)
- Smith, M. J., & Geach, J. E. (2023). Astronomia ex machina: a history, primer and outlook on neural networks in astronomy. *Royal Society Open Science*, 10, 221454. [DOI](https://doi.org/10.1098/rsos.221454)
- Storrie-Lombardi, M. C., Lahav, O., Sodré, L., & Storrie-Lombardi, L. J. (1992). Morphological classification of galaxies by artificial neural networks. *Monthly Notices of the Royal Astronomical Society*, 259, 8P–12P. [DOI](https://doi.org/10.1093/mnras/259.1.8P)
- Weir, N., Fayyad, U. M., & Djorgovski, S. G. (1995). Initial galaxy counts from digitized POSS-II. Star/galaxy classification. [DOI](https://doi.org/10.1086/117459)

### Antes de ChatGPT

- IBM. [Deep Blue](https://www.ibm.com/history/deep-blue).
- McCarthy, J., Minsky, M. L., Rochester, N., & Shannon, C. E. (1955). [A Proposal for the Dartmouth Summer Research Project on Artificial Intelligence](http://www-formal.stanford.edu/jmc/history/dartmouth/dartmouth.html).
- McCulloch, W. S., & Pitts, W. (1943). A logical calculus of the ideas immanent in nervous activity. *Bulletin of Mathematical Biophysics*, 5, 115–133. [DOI](https://doi.org/10.1007/BF02478259)
- NASA. Informe histórico sobre costes de computación, registro NTRS 20000053471. [PDF](https://ntrs.nasa.gov/api/citations/20000053471/downloads/20000053471.pdf) — página 5 impresa (9 del PDF).
- Rosenblatt, F. (1958). The perceptron: A probabilistic model for information storage and organization in the brain. *Psychological Review*, 65, 386–408. [DOI](https://doi.org/10.1037/h0042519)
- Rumelhart, D. E., Hinton, G. E., & Williams, R. J. (1986). Learning representations by back-propagating errors. *Nature*, 323, 533–536. [DOI](https://doi.org/10.1038/323533a0)

### ¿Modelar o explicar los datos?

- Brown, T. B., et al. (2020). Language Models are Few-Shot Learners. *Advances in Neural Information Processing Systems*, 33, 1877–1901. [arXiv](https://arxiv.org/abs/2005.14165)
- Hogg, D. W., & Villar, S. (2024). Position: Is machine learning good or bad for the natural sciences? *Proceedings of the 41st International Conference on Machine Learning*, PMLR 235, 18439–18453. [PMLR](https://proceedings.mlr.press/v235/hogg24a.html) — [arXiv](https://arxiv.org/abs/2405.18095)

Los 76 parámetros de la red neuronal de Lahav et al. (1995) se calculan a partir de la arquitectura 13–5–1 descrita en el preprint, incluyendo los sesgos: (13 + 1) × 5 + (5 + 1) × 1 = 76.

### Tendencias actuales

- [NASA Astrophysics Data System (ADS)](https://ui.adsabs.harvard.edu/)

Bibliometría (figuras 1 y 2): consultas en ADS y elaboración propia (2022–2026). Los resultados no constituyen necesariamente un censo exhaustivo de las publicaciones.

### La IA en el IAA

- del Pino, A. (2026). *And the IA from IAA?* Presentación en IAA Severo Ochoa Meeting: The Universe Across All Scales, 3 de noviembre de 2026.

### Recursos institucionales

- [AIHUB-CSIC](https://aihub.csic.es/)
- Grupo de discusión IA-IAA: [ai-iaa@iaa.es](mailto:ai-iaa@iaa.es)
- [CientIA.CSIC](https://www.cib.csic.es/es/news/investigacion/jesus-cerquides-nuevo-vocal-asesor-de-la-presidencia-del-csic-en-materia-de). Centro de Investigaciones Biológicas Margarita Salas (CSIC).
