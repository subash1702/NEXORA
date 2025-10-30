from typing import Dict, Any, List, Tuple
from neo4j import GraphDatabase

class Neo4jWriter:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self.driver:
            self.driver.close()

    def init_schema(self):
        schema = open("src/graph/schema.cypher").read()
        with self.driver.session() as session:
            for stmt in [s.strip() for s in schema.split(";") if s.strip()]:
                session.run(stmt)

    def upsert_document(self, doc: Dict[str, Any]):
        q = """
        MERGE (d:Document {id:$id})
        SET d.title=$title, d.source=$source
        RETURN d
        """
        with self.driver.session() as s:
            s.run(q, id=doc["id"], title=doc.get("title",""), source=doc.get("source","file"))

    def upsert_entity(self, name: str, etype: str):
        q = """
        MERGE (e:Entity {name:$name})
        ON CREATE SET e.type=$etype, e.freq=1
        ON MATCH SET e.type=coalesce(e.type,$etype), e.freq=coalesce(e.freq,0)+1
        """
        with self.driver.session() as s:
            s.run(q, name=name, etype=etype or "UNKNOWN")

    def create_mention(self, entity_name: str, doc_id: str):
        q = """
        MATCH (e:Entity {{name:$name}}), (d:Document {{id:$doc_id}})
        MERGE (e)-[:MENTIONED_IN]->(d)
        """
        with self.driver.session() as s:
            s.run(q, name=entity_name, doc_id=doc_id)

    def create_relation(self, head: str, relation: str, tail: str, conf: float, evidence: str, doc_id: str):
        q = """
        MATCH (h:Entity {{name:$head}}), (t:Entity {{name:$tail}})
        MERGE (h)-[r:RELATED_TO {{relation:$rel, doc_id:$doc_id}}]->(t)
        ON CREATE SET r.confidence=$conf, r.evidence=$evidence
        ON MATCH SET r.confidence = CASE WHEN r.confidence < $conf THEN $conf ELSE r.confidence END
        """
        with self.driver.session() as s:
            s.run(q, head=head, tail=tail, rel=relation, conf=conf, evidence=evidence[:1000], doc_id=doc_id)

    def top_entities(self, limit: int = 20) -> List[Tuple[str,int]]:
        q = """
        MATCH (e:Entity)
        RETURN e.name as name, coalesce(e.freq,0) as freq
        ORDER BY freq DESC LIMIT $limit
        """
        with self.driver.session() as s:
            res = s.run(q, limit=limit)
            return [(r["name"], r["freq"]) for r in res]
