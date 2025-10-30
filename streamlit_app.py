
import os, io, json, tempfile, base64, re
import streamlit as st
from dotenv import load_dotenv
from typing import Dict, Any
from pyvis.network import Network

load_dotenv()

st.set_page_config(page_title="Nexora", layout="wide")

from src.ingestion.pdf_loader import read_pdf
from src.nlp.llm_triplets import extract_triplets
from src.graph.writer import Neo4jWriter

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "changeme")

# ---------------- UI helpers -----------------
def _img_to_b64(path: str) -> str:
    with open(path, "rb") as img:
        return base64.b64encode(img.read()).decode()

def set_background(image_path: str):
    encoded = _img_to_b64(image_path)
    css = f"""
    <style>
    [data-testid="stAppViewContainer"] > .main {{
        background-image: url("data:image/jpg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    [data-testid="stHeader"] {{background: rgba(0,0,0,0);}}
    [data-testid="stToolbar"] {{visibility: hidden;}}
    .glass {{
        background: rgba(20, 20, 40, 0.60);
        backdrop-filter: blur(6px);
        -webkit-backdrop-filter: blur(6px);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    }}
    .center {{ text-align: center; color: #e8e8f8; }}
    .hero h1 {{ font-size: 3em; margin-bottom: 0.2em; }}
    .hero p {{ font-size: 1.1em; color: #c9c9e8; }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

def hero_section():
    st.markdown(
        """
        <div class="center hero" style="padding-top:3rem; padding-bottom: 1rem;">
            <h1>🧠 Nexora</h1>
            <p>Where your data meets intelligence.<br/>
            Powered by <b>LLMs</b>, <b>Neo4j</b>, and <b>Streamlit</b>.</p>
            <p style="font-style:italic; color:#bdbddf;">Upload a document — watch your ideas connect.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

def build_preview_graph(triplet_json: Dict[str, Any]) -> str:
    net = Network(height="520px", width="100%", directed=True, notebook=False, bgcolor="#000000", font_color="#FFFFFF")
    seen = set()
    for ent in triplet_json.get("entities", []):
        name = ent["name"]
        if name not in seen:
            net.add_node(name, label=name, title=ent.get("type",""), shape="dot")
            seen.add(name)
    for t in triplet_json.get("triplets", []):
        head, rel, tail = t["head"], t["relation"], t["tail"]
        if head not in seen:
            net.add_node(head, label=head)
            seen.add(head)
        if tail not in seen:
            net.add_node(tail, label=tail)
            seen.add(tail)
        net.add_edge(head, tail, label=rel)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".html")
    net.show(tmp.name)
    return tmp.name

@st.cache_resource
def get_writer():
    w = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    try:
        w.init_schema()
    except Exception as e:
        st.warning(f"Schema init warning: {e}")
    return w

# -------------- App --------------
set_background("nexora_bg.png")
st.markdown('<div class="center">', unsafe_allow_html=True)
hero_section()
st.markdown('</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Settings")
    st.write("Configure `.env` with your keys.")
    st.code("OPENAI_API_KEY=sk-...\nNEO4J_URI=bolt://localhost:7687\nNEO4J_USER=neo4j\nNEO4J_PASSWORD=changeme")

tabs = st.tabs(["🏠 Home", "🧩 Preview Graph", "🗃 Write to Neo4j", "📈 Graph Insights (GDS)", "❓ Ask the Graph"])

# --------- Home Tab ---------
with tabs[0]:
    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.subheader("📤 Upload or Paste")
    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    raw_text = st.text_area("...or paste text here", height=200, placeholder="Paste content if you don't have a PDF")
    run_btn = st.button("🔎 Extract Triplets via LLM", key="extract_btn")
    if run_btn:
        if not uploaded and not raw_text.strip():
            st.warning("Upload a PDF or paste text first.")
        else:
            if uploaded:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded.read())
                    doc = read_pdf(tmp.name)
                    text = doc["text"]
                    doc_meta = {"id": doc["id"], "title": uploaded.name, "source": "file"}
            else:
                text = raw_text
                doc_meta = {"id": "pasted_text", "title": "Pasted text", "source": "text"}
            with st.spinner("Calling LLM..."):
                try:
                    out = extract_triplets(text)
                    st.session_state["triplets"] = out
                    st.session_state["doc_meta"] = doc_meta
                    st.success("Extraction complete ✔")
                    st.json(out)
                except Exception as e:
                    st.error(f"Extraction failed: {e}")
    st.markdown('</div>', unsafe_allow_html=True)

# --------- Preview Graph Tab ---------
with tabs[1]:
    set_background("nexora_bg2.png")
    st.subheader("🧩 Mini Graph Preview")
    if "triplets" in st.session_state:
        html_path = build_preview_graph(st.session_state["triplets"])
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
        st.components.v1.html(html, height=540, scrolling=True)
    else:
        st.info("Run extraction on the Home tab first.")

# --------- Write to Neo4j Tab ---------
with tabs[2]:
    st.subheader("🗃 Persist to Neo4j")
    if "triplets" in st.session_state and "doc_meta" in st.session_state:
        w = get_writer()
        if st.button("📝 Write Document + Entities + Relations", key="write_btn"):
            try:
                doc = st.session_state["doc_meta"]
                w.upsert_document(doc)
                seen = set()
                for ent in st.session_state["triplets"].get("entities", []):
                    name = ent["name"]
                    etype = ent.get("type", "UNKNOWN")
                    if name not in seen:
                        w.upsert_entity(name, etype)
                        w.create_mention(name, doc["id"])
                        seen.add(name)
                for t in st.session_state["triplets"].get("triplets", []):
                    w.upsert_entity(t["head"], "UNKNOWN")
                    w.upsert_entity(t["tail"], "UNKNOWN")
                    w.create_relation(
                        t["head"], t["relation"], t["tail"],
                        float(t.get("confidence", 0.5)),
                        t.get("evidence", "")[:300],
                        doc["id"]
                    )
                st.success("Written to Neo4j ✔")
            except Exception as e:
                st.error(f"Neo4j write failed: {e}")
        if st.button("📊 Show Top Entities", key="top_entities_btn"):
            try:
                tops = get_writer().top_entities(20)
                st.table({"Entity": [t[0] for t in tops], "Freq": [t[1] for t in tops]})
            except Exception as e:
                st.error(e)
    else:
        st.info("Run extraction first.")

# --------- Graph Insights (GDS) Tab ---------
with tabs[3]:
    st.subheader("📈 Graph Insights via Neo4j GDS")
    st.write("Run PageRank on the projected graph `kg` (Entities + RELATED_TO).")
    colA, colB = st.columns(2)
    with colA:
        if st.button("🧱 Project Graph (kg)", key="project_graph"):
            try:
                w = get_writer()
                with w.driver.session() as s:
                    s.run("CALL gds.graph.drop('kg', false) YIELD graphName")
                with w.driver.session() as s:
                    s.run("CALL gds.graph.project('kg','Entity','RELATED_TO')")
                st.success("Graph projected as 'kg'.")
            except Exception as e:
                st.info(f"(If already exists, ignore) Detail: {e}")
    with colB:
        if st.button("🏁 Run PageRank", key="run_pagerank"):
            try:
                w = get_writer()
                with w.driver.session() as s:
                    res = s.run("""
                        CALL gds.pageRank.stream('kg')
                        YIELD nodeId, score
                        RETURN gds.util.asNode(nodeId).name AS entity, score
                        ORDER BY score DESC LIMIT 15
                    """)
                    rows = [(r["entity"], r["score"]) for r in res]
                if rows:
                    st.bar_chart({ "PageRank": [r[1] for r in rows] })
                    st.table({ "Entity": [r[0] for r in rows], "Score": [round(r[1],6) for r in rows] })
                else:
                    st.warning("No results — ensure entities/relations exist and graph is projected.")
            except Exception as e:
                st.error(f"GDS error: {e}")

# --------- Ask the Graph Tab ---------
with tabs[4]:
    st.subheader("❓ Ask the Graph (Shortest Path + LLM Summary)")
    st.caption("Provide two entity names to compute the shortest path. We'll summarize with citations from stored evidence.")
    entA = st.text_input("Entity A", value="Transformer")
    entB = st.text_input("Entity B", value="Translation")
    ask = st.text_area("Optional: Add context/question")
    if st.button("🔍 Find Path & Summarize", key="ask_btn"):
        try:
            w = get_writer()
            with w.driver.session() as s:
                cypher = """
                MATCH (a:Entity {name:$a}), (b:Entity {name:$b}),
                p = shortestPath((a)-[:RELATED_TO*1..4]-(b))
                RETURN p LIMIT 1
                """
                res = s.run(cypher, a=entA, b=entB)
                rec = res.single()
                if not rec:
                    st.warning("No path found within 4 hops. Try different entities or write more to the graph.")
                else:
                    edges = []
                    with w.driver.session() as s2:
                        res2 = s2.run("""
                        MATCH p = shortestPath((a:Entity {name:$a})-[:RELATED_TO*1..4]-(b:Entity {name:$b}))
                        UNWIND relationships(p) AS r
                        RETURN startNode(r).name AS head, r.relation AS relation, endNode(r).name AS tail, r.evidence AS evidence
                        """, a=entA, b=entB)
                        for r in res2:
                            edges.append(dict(head=r["head"], relation=r["relation"], tail=r["tail"], evidence=r["evidence"] or ""))
                    st.write("**Path edges:**")
                    st.json(edges)

                    from src.nlp.llm_triplets import _client
                    client = _client()
                    context = json.dumps(edges)[:8000]
                    prompt = f"Edges with evidence (JSON): {context}\n\nUser question: {ask or 'Explain how Entity A connects to Entity B.'}\nWrite a 3-5 sentence explanation. Include inline citations like [1], [2] referencing the edge index."
                    resp = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role":"system","content":"You are a concise analyst. Explain paths in graphs with references to given edge indices."},
                            {"role":"user","content":prompt}
                        ],
                        temperature=0.2
                    )
                    st.markdown(resp.choices[0].message.content)
        except Exception as e:
            st.error(f"Ask failed: {e}")
