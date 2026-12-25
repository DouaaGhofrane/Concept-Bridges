# Concept Bridges
**Cross-module concept discovery for interdisciplinary learning paths** (association rules + concept graph).
Machine Learning mini project, ESI Sidi Bel Abbes (Dr N. Dif).

Students learn concepts module by module and forget how they connect. We mine which concepts are taught together across thousands of real course descriptions (11 universities), validate the ranking against real prerequisite relations (as a weak reference, never as training labels), and deploy a web app that applies the mined associations to a **new course description** (English or French) or to the modules a student has studied: hidden cross-module links, bridge concepts, a learning path, with evidence.

## What is inside
```
docs/                  DECISIONS (frozen), DEPLOYMENT, CHECKLIST, FILE_CONTRACTS,
                       DICTIONARY_GUIDE, EXAMINER_QA, REPORT_OUTLINE, PRESENTATION, ESI_CASE_STUDY, EMAIL
data/concept_dictionary.csv   curated glossary: 185 concepts, 20 module families, English + French
src/                   config, data_loading, cleaning, concepts, transactions, mining, graph, evaluation, pipeline, plots, app_logic, esi, relations
data/relation_knowledge.json  20 documented relations between modules (expert notes: what the relation IS)
app/app.py             Streamlit web app
notebooks/             Concept_Bridges_Mini_Project (the full project in one notebook), then 01 data audit ... 06 final run
scripts/               run_pipeline, rating sheet tools, ESI scraper notebook and case study, data download instructions
artifacts/ results/ figures/   generated outputs (committed: the deployed app reads them)
tests/                 22 unit tests (12 pipeline + 10 relation explainer)
```

## Quick start
```bash
pip install -r requirements.txt
make test                 # no raw data needed
make app                  # works immediately on the committed artifacts
# with the two CSV files in data/raw/ (see scripts/00_download_instructions.md):
make run                  # regenerates results/ and artifacts/   (about 90 s)
make figures              # same + all figures
```

## Method in six lines
1. Clean catalogue boilerplate; one course = one transaction of dictionary concepts (EN/FR).
2. Frequent itemsets and association rules (Apriori, FP-Growth, H-Mine), cross-module only.
3. Pair statistics (count, confidence, lift, PMI, NPMI) and a concept graph (Adamic-Adar, PageRank, betweenness, participation).
4. Weak-supervision check: precision@k against cross-subject prerequisite-linked concept pairs, relative to random; leave-one-university-out; ablations; temporal stability.
5. Final link score = Adamic-Adar + count (best mean and best worst-case across held-out universities).
6. App: new description -> concepts -> precomputed associations -> suggestions with evidence; says "low evidence" when it cannot know.

## What is the relation between two modules? (the relation explainer)
Mining says that two concepts are linked, never *why*. The page **Explain a relation** (`src/relations.py`) answers "what is the relation?" in three labelled layers:
1. **Measured** (from the mined data): direction (nested / twins / occasional), through which shared topics they connect, real example courses.
2. **Expert notes** (`data/relation_knowledge.json`): the nature of the relation (foundation, pipeline, implementation, application, complementary) and the concrete points where the modules meet, with English and French terms.
3. **Generated** (optional, `ANTHROPIC_API_KEY`): a fuller narrative written from layers 1 and 2. It describes; it never changes a score.
Example: *Bases de données* and *Théorie des graphes* never co-occur in the corpus (1 course of 3,492), so the data alone gives nothing, yet the expert note explains graph databases, ER/dependency graphs, B-trees and query plans, and wait-for graphs. The level `expert-only` tells the reader this is domain knowledge. See docs/RELATION_EXPLAINER.md.

## Constraints of the course
Association/weakly supervised only; no clustering, no classification. See docs/DECISIONS.md #18 for the wording we use.

## Licence and data
Code: MIT (add your names). Data: Turaev, John, Aldabet, Awad, Zaki, Shuaib (2026), Mendeley Data, CC BY 4.0, https://data.mendeley.com/datasets/fs2hvkps7z . Course descriptions belong to the source universities. Raw data is not committed.