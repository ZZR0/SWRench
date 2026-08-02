# SWRBench

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**SWRBench** (Software Review Benchmark) es un benchmark para evaluar sistemas de IA en **revisión automatizada de código en pull requests (PR)**.

Repositorio: [https://github.com/ZZR0/SWRench](https://github.com/ZZR0/SWRench) Proporciona un conjunto de datos curado de PR reales de GitHub, múltiples líneas base de revisión y un pipeline de evaluación LLM como juez.

A diferencia de los benchmarks que se centran en la corrección de errores (por ejemplo, SWE-bench), SWRBench mide si un modelo puede **revisar el código antes de fusionarlo**: detectar problemas reales introducidos por una PR, aprobar correctamente las PR limpias y proporcionar comentarios accionables.

## Aspectos destacados

- **1,000 instancias reales de PR** de 12 proyectos populares de código abierto en Python
- **Etiquetas equilibradas**: 500 PR con cambios introducidos confirmados por revisores, 500 PR limpias
- **Verdad fundamental estructurada** con categorías de cambios, commits de introducción, comentarios de revisores y commits de corrección
- **Múltiples líneas base de revisión**: enfoques basados en prompts, iterativos, estilo PR-Agent y basados en agentes
- **Evaluación automatizada** mediante juicio estructurado de LLM con métricas a nivel de PR y a nivel de punto

## Conjunto de datos

El archivo principal del benchmark es `data/swr_datasets_d5c5.jsonl` (formato JSONL, una instancia por línea).

| Estadística | Valor |
|------|-------|
| Total de instancias | 1,000 |
| PR con cambios introducidos | 500 |
| PR limpias | 500 |
| Repositorios fuente | 12 (por ejemplo, scikit-learn, sympy, matplotlib, astropy) |

### Campos de instancia

Cada instancia contiene los siguientes campos de nivel superior:

| Campo | Descripción |
|-------|-------------|
| `repo` | Repositorio de GitHub (por ejemplo, `astropy/astropy`) |
| `instance_id` | Identificador único (por ejemplo, `astropy__astropy-187`) |
| `pr_title` | Título de la PR |
| `pr_statement` | Descripción de la PR |
| `change_introduced` | Etiqueta principal: `true` si la PR introdujo problemas confirmados por el revisor; `false` para PR limpias |
| `base_commit` | SHA del commit base antes de la fusión |
| `created_at` | Marca temporal de creación de la PR |
| `changes` | Lista de cambios de verdad fundamental (vacía para PR limpias) |
| `pr_commits` | Commits en la PR con diffs estructurados (entrada principal para modelos de revisión) |
| `pr_timeline` | Cronología completa de la PR (commits, revisiones, comentarios, comentarios de revisión) |
| `all_commits` | Conjunto extendido de commits que incluye commits relacionados fuera de la ventana de la PR |

### Cambios de verdad fundamental

Para instancias con `change_introduced=true`, cada entrada en `changes` incluye:

- **`change_type`**: Categoría como `F.2 Logic` (funcional) o `E.3.2 Solution Approach` (evolución)
- **`change_introducing`**: SHA del commit y fragmento de código que introdujo el problema
- **`change_discussion`**: Comentario del revisor, resumen de la discusión y marca temporal del primer mencionado
- **`change_resolve_info`**: Commit de corrección, fragmento de código y explicación de la resolución (puede estar ausente para `F.6 Larger Defects`)

Las categorías de cambios siguen dos grupos principales:

- **E (Evolución)**: Documentación, formato, estructura, sugerencias de refactorización
- **F (Funcional)**: Lógica, interfaz, recursos, validación, integración y defectos mayores

## Estructura del proyecto

```
SWRBench-org/
├── data/                    # Conjunto de datos del benchmark
├── swrbench/                # Biblioteca principal
│   ├── generation.py        # Revisión por prompt base/refinamiento
│   ├── npr_review.py        # Revisión Nativa de PR Iterativa
│   ├── pr_agent.py          # Revisión estilo PR-Agent
│   ├── hybrid_review.py     # Estrategia de revisión híbrida
│   ├── evaluation_struct.py # Evaluación LLM como juez (oficial)
│   ├── collect_repo_pr.py   # Recopilación de datos de PR de GitHub
│   ├── collect_pr_review.py # Pipeline de anotación de verdad fundamental
│   └── build_dataset.py     # Utilidades de construcción del conjunto de datos
├── scripts/                 # Scripts de punto de entrada
│   └── run.sh               # Ejecutor unificado para generación y evaluación
├── baselines/               # Herramientas de terceros (PR-Agent, SWE-agent, etc.)
├── logs/                    # Salidas de experimentos
└── pyszz_v2/                # Algoritmo SZZ para detección de commits que introducen errores (construcción del conjunto de datos)
```

## Instalación

### Requisitos

- Python 3.8+
- Un punto final de API compatible con OpenAI (para generación de revisiones y evaluación)
- Docker (opcional, requerido para la línea base `swr_agent`)

### Dependencias de Python

Instale las dependencias principales:

```bash
pip install -r requirements.txt
```

Para la construcción del conjunto de datos y el análisis basado en SZZ, consulte `pyszz_v2/requirements.txt`.

### Configuración de la API

Establezca las variables de entorno antes de ejecutar:

```bash
export OPENAI_API_BASE="https://your-api-endpoint/v1"
export OPENAI_API_KEY="your-api-key"
```

Se pueden proporcionar varios puntos finales/claves como listas separadas por comas para equilibrar la carga.

## Inicio rápido

### 1. Actualice la ruta del conjunto de datos en `scripts/run.sh`

De forma predeterminada, `run.sh` apunta a una ruta absoluta. Actualícela a su conjunto de datos local:

```bash
dataset=$workdir/data/swr_datasets_d5c5.jsonl
dataset_name=swr_datasets_d5c5
```

### 2. Generar revisiones

```bash
bash scripts/run.sh gen <baseline> <model> <run_id>
```

**Ejemplo** — ejecutar revisión estilo PR-Agent con Gemini:

```bash
bash scripts/run.sh gen pr_agent gemini-2.5-flash-preview PR-Agent/gemini-2.5-flash-preview
```

La salida se escribe en `logs/<dataset_name>/<run_id>/generation.jsonl`.

### 3. Evaluar predicciones

```bash
bash scripts/run.sh eval <judge_model> <run_id>
```

**Ejemplo**:

```bash
bash scripts/run.sh eval gemini-2.5-flash-preview-04-17 PR-Agent/gemini-2.5-flash-preview
```

Los resultados se guardan en `logs/<dataset_name>/<run_id>/evaluation__<judge_model>.json`.

## Líneas base de revisión

| Línea base | Script | Descripción |
|----------|--------|-------------|
| `base_review` | `generation.py` | Revisión por prompt de LLM de un solo turno |
| `pr_agent` | `pr_agent.py` | Revisión a nivel de diff estilo PR-Agent |
| `hybrid_review` | `hybrid_review.py` | Estrategia híbrida que combina extracción de diff y lógica de agente |
| `npr_review` | `npr_review.py` | Revisión Nativa de PR Iterativa con gestión de presupuesto de tokens |
| `npr_refine_review` | `npr_review.py --refine` | NPR con refinamiento sobre revisiones previas |
| `cr_agent` | `scripts/run_cr_agent.py` | Línea base CodeReviewAgent |
| `swr_agent` | `scripts/run_swr_agent.py` | SWE-agent adaptado para revisión de código (requiere Docker) |

### Uso directo de Python

También puede llamar a los scripts directamente:

```bash
python swrbench/generation.py \
    --dataset-file data/swr_datasets_d5c5.jsonl \
    --model gemini-2.5-flash-preview \
    --output-file logs/my_run/generation.jsonl \
    --num-threads 32 \
    --temperature 0.2

python swrbench/evaluation_struct.py \
    --dataset-file data/swr_datasets_d5c5.jsonl \
    --pred-file logs/my_run/generation.jsonl \
    --output-file logs/my_run/evaluation.json \
    --model gemini-2.5-flash-preview-04-17 \
    --num-threads 32
```

Banderas útiles:

- `--instance-ids`: evaluar/generar solo instancias específicas
- `--ignore-ids`: omitir instancias específicas
- `--overwrite`: volver a ejecutar la evaluación desde cero (ignorar caché)

## Evaluación

La evaluación la realiza `swrbench/evaluation_struct.py`, que utiliza un juez LLM con **salida JSON estructurada** (JSON Schema mediante `response_format`).

### Métricas

**Clasificación a nivel de PR** (cambio vs. limpio):

- Precisión, Exhaustividad, F1, Exactitud

**Coincidencia a nivel de punto** (puntos de revisión predichos vs. cambios de verdad fundamental):

- TP / FP / FN a nivel de punto de revisión
- Precisión, Exhaustividad, F1 (`precision_point`, `recall_point`, `f1_point`)

**Análisis de PR limpias**:

- Si el modelo identifica correctamente la PR como buena
- Gravedad de los puntos de revisión de falso positivo

**Desglose por tipo de cambio**:

- Estadísticas separadas para categorías E.* (evolución) y F.* (funcional)

El JSON de salida de la evaluación contiene:

- `analysis_results`: métricas agregadas
- `details`: resultados del juez por instancia

## Construcción del conjunto de datos (Opcional)

El repositorio incluye herramientas para reproducir o extender el conjunto de datos:

1. **`collect_repo_pr.py`**: Recopilar metadatos de PR, cronologías y diffs de GitHub (requiere tokens de GitHub)
2. **`collect_pr_review.py`**: Anotación asistida por LLM de cambios descubiertos por revisores
3. **`build_dataset.py`**: Convertir anotaciones verificadas en instancias del benchmark
4. **`pyszz_v2/`**: Detección de commits que introducen errores basada en SZZ para minería de commits de corrección

Estos pasos requieren directorios de datos adicionales y credenciales de API más allá del benchmark publicado.

## Líneas base de terceros

El directorio `baselines/` está destinado a herramientas externas:

- [PR-Agent](https://github.com/Codium-ai/pr-agent)
- [SWE-agent](https://github.com/SWE-agent/SWE-agent)
- CodeReviewAgent

Algunos directorios de líneas base están excluidos de git (ver `.gitignore`) y deben clonarse/configurarse por separado antes de ejecutar `cr_agent`, `swr_agent` o el wrapper independiente de PR-Agent en `scripts/run_pr_agent.py`.

## Cita

Si utiliza SWRBench en su investigación, por favor cite el proyecto (bibtex se añadirá).

## Licencia

Este proyecto está licenciado bajo la [Licencia MIT](LICENSE).
