from typing import List, Dict, Any
import os, json
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential
from openai import OpenAI

SYSTEM_PROMPT = """
You extract **knowledge graph triplets** from text.
Return STRICT JSON with this schema:
{{
  "triplets": [{{"head": str, "relation": str, "tail": str, "evidence": str, "confidence": float}}],
  "entities": [{{"name": str, "type": str}}]
}}
- Keep relation labels short (USES, PART_OF, CITES, IMPROVES, CAUSES, TREATS, LOCATED_IN, BELONGS_TO).
- Evidence must be an exact span from the input text (<= 300 chars).
- Confidence in [0,1].
- Deduplicate within the response.
- If nothing is found, return empty arrays.
"""

class Triplet(BaseModel):
    head: str
    relation: str
    tail: str
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)

class Entity(BaseModel):
    name: str
    type: str

class IEOutput(BaseModel):
    triplets: List[Triplet] = []
    entities: List[Entity] = []

def _client():
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    return OpenAI(api_key=api_key)

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def extract_triplets(text: str) -> Dict[str, Any]:
    client = _client()
    prompt = f"Input Text:\n\n{text[:8000]}\n\nReturn ONLY the JSON object."
    # Using responses API with JSON response format if available
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {{"role": "system", "content": SYSTEM_PROMPT}},
                {{"role": "user", "content": prompt}},
            ],
            temperature=0.2
        )
        content = resp.choices[0].message.content
        data = json.loads(content)
    except Exception as e:
        # Fallback: try responses API with response_format if supported
        raise
    # Validate with Pydantic (also normalizes types)
    out = IEOutput(**data)
    return out.model_dump()
