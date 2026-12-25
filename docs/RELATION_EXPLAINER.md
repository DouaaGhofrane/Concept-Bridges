# Relation explainer: what IS the relation between two modules?

## Why it exists
The mined model answers *"are these concepts linked and how strongly?"*. A student (and an examiner) also asks *"what is the relation?"*.
Co-occurrence statistics cannot answer that: they never see why concepts are taught together, and some real relations are invisible in
short course descriptions (graph theory and databases appear together in 1 course of 3,492).

## Three layers (always labelled)
| Layer | Source | Always there? | Says |
|---|---|---|---|
| Measured | `artifacts/` (mined pairs, graph, courses) | yes | strength, direction, shared topics, real courses |
| Expert notes | `data/relation_knowledge.json` | yes | nature of the relation + concrete meeting points (EN terms with FR terms) |
| Generated | Anthropic API, only on request | no | fuller narrative built from the two layers above |

### Evidence levels
`expert+data` (both agree), `expert-only` (documented, but not visible in the corpus), `data-only` (measured, no note: nature inferred from numbers),
`indirect` (only a path through other concepts: NOT an explanation), `none`, `unrecognised` (module name not understood).

### Shape of a measured relation (descriptive, not a classifier)
With P(B|A) and P(A|B): **nested** if the larger is >= 0.5 and the smaller <= half of it (the concept usually accompanied by the other is more specialised
or a tool of it); **twins** if both >= 0.25; otherwise **occasional**. Thresholds are in `src/relations.py` (NESTED_MIN, NESTED_RATIO, TWIN_MIN).

## Use it
```python
from src.app_logic import Engine
from src.relations import RelationExplainer
R = RelationExplainer(Engine())
rel = R.module_relation("Bases de données", "Théorie des graphes")   # names or descriptions, English or French, or lists of concepts
print(R.to_markdown(rel))
```
In the app: menu **Explain a relation**. Also an expander inside **Analyze a course**.

Optional generated text: set `ANTHROPIC_API_KEY` (environment variable or Streamlit secret) and tick the box on the page.
The prompt contains only the evidence, forbids invented URLs/references/statistics, and asks to say when the data show no co-occurrence.

## Add or correct an expert note
Open `data/relation_knowledge.json` and add an entry: `id`, `a` and `b` (lists of dictionary concepts, any order), `relation`
(foundation / pipeline / implementation / application / complementary), `provider` (concepts that give to the other side, or null),
`headline`, `summary`, 3 to 4 `connections` (`title`, `title_fr`, `text`, `terms`), `in_practice`, `study_tip`. `python -m pytest -q` checks that every concept exists
in the dictionary, that there are at least 3 connections, and that no URL is present.

## Limits to state in the report
- The 20 notes are drafts written from standard CS knowledge. Read and correct them; cite your course material where you rely on it.
- A measured link means "taught together", not "prerequisite of"; prerequisite direction is not stored in the artifacts.
- The generated layer is not validated by the mined data and was not part of the evaluation.
- The dictionary does not know every module name (for example "Théorie des langages" is not recognised): add synonyms in `data/concept_dictionary.csv`.
