# Nexora — Streamlit + LLM Triplets + Neo4j

**Nexora** turns unstructured documents (PDF/TXT/HTML) into a **knowledge graph** you can explore.  
This scaffold uses **Streamlit** for the UI, an **LLM** for relation triplet extraction, and **Neo4j** for storage & analytics.

---

## ✨ Features
- Upload PDFs or text documents
- Extract **entities and relations** via LLM (JSON triplets)
- Persist nodes/edges in **Neo4j**
- Explore a mini-graph preview inside Streamlit (pyvis)
- Run simple Cypher queries and view results
- Config via `.env` or `configs/neo4j.yaml`

> This is a **starter** repo you can extend with: embeddings, RAG-over-graph, GDS algorithms, and community detection.

---

## ⚙️ Quickstart

### 1) Python env
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Configure keys
Create `.env` at the project root (or edit `configs/neo4j.yaml`):

```
OPENAI_API_KEY=sk-...
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
```

> You can use **Neo4j Desktop** locally or **Neo4j Aura Free** in the cloud.

### 3) (Optional) Install spaCy model
```bash
python -m spacy download en_core_web_sm
```

### 4) Run the app
```bash
streamlit run src/app/streamlit_app.py
```

Open the link Streamlit prints (usually http://localhost:8501). Upload a file, click **Extract**, then **Write to Neo4j**.

---

## 🧠 LLM Triplets (JSON)
We ask the LLM to output constrained JSON like:
```json
{
  "triplets": [
    {"head": "Transformer", "relation": "USES", "tail": "Self-Attention", "evidence": "…", "confidence": 0.86}
  ],
  "entities": [
    {"name": "Transformer", "type": "METHOD"},
    {"name": "Self-Attention", "type": "METHOD"}
  ]
}
```

You can tweak the system prompt and schema in `src/nlp/llm_triplets.py`.

---

## 🗃️ Graph Model
- `(:Entity {name, type, freq})`
- `(:Document {id, title, source})`
- `(:Entity)-[:MENTIONED_IN]->(:Document)`
- `(:Entity)-[:RELATED_TO {relation, confidence, evidence, doc_id}]->(:Entity)`

See `src/graph/schema.cypher` for the initial schema (indexes, constraints).

---

## 🧪 Testing
Basic placeholder tests live in `tests/`. Extend with your own fixtures and sample docs.

---

## 📌 Roadmap Ideas
- Embeddings + FAISS for semantic search
- Neo4j GDS (PageRank, Communities) and Streamlit charts
- RAG-over-graph Q&A with citation spans
- Doc-level topic modeling + timelines

---

## 📝 License
MIT


## 🌌 Visual Design
- Uses `747.jpg` and `5063184.jpg` as full-page backgrounds.
- Glassmorphism upload card and hero section on the landing page.

## 🧮 New Tabs
- **Graph Insights (GDS PageRank)**
- **Ask the Graph (Shortest Path + LLM Summary)**


## 🌌 Visual Design
- Uses `747.jpg` and `5063184.jpg` as full-page backgrounds.
- Glassmorphism upload card and hero section on the landing page.

## 🧮 New Tabs
- **Graph Insights (GDS PageRank)**
- **Ask the Graph (Shortest Path + LLM Summary)**
