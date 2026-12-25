"""Relation explainer: tells WHAT the relation between two modules (or concepts) is, not only that a link exists.

Three layers, always labelled so the reader knows how much to trust each one:
  1. MEASURED  (artifacts/, always available): how often and in which direction the concepts are taught together,
     through which other concepts they connect, which real courses show it. This comes from the mined associations.
  2. EXPERT NOTES (data/relation_knowledge.json): a short written explanation of the nature of the relation
     (foundation, implementation, application, complementary) with the concrete points where the two modules meet.
  3. GENERATED (optional, needs an API key): a fuller narrative written by a language model from layers 1 and 2.
     It is never used to rank or evaluate anything; it only describes.

The mined data can say that two concepts are linked; only layers 2 and 3 can say why. A pair that never appears together in
the course descriptions (for example graph theory and databases) gets no measured link, but can still have an expert note."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from src import config as C

KNOWLEDGE_PATH = C.ROOT / "data" / "relation_knowledge.json"
NESTED_MIN, NESTED_RATIO, TWIN_MIN = 0.50, 0.50, 0.25     # thresholds of the measured relation shape
API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-5-5"

LEVELS = {
    "expert+data": "Expert note and measured co-occurrence agree that the two modules are related.",
    "expert-only": "Documented relation (expert note), but the course descriptions of the corpus rarely or never mention both: "
                   "this is domain knowledge, not something the mined data can confirm.",
    "data-only": "Measured link only: the data show that the concepts are taught together, but no expert note describes the relation, "
                 "so its nature is inferred from the numbers.",
    "indirect": "No direct link. Only an indirect path through other concepts exists; it is NOT an explanation of a relation.",
    "none": "No evidence of a relation in the data and no expert note.",
    "unrecognised": "At least one module was not recognised (no concept of the dictionary found). Write the module name or content with more detail.",
}


class RelationLLMError(RuntimeError):
    pass


def _short(s, n=48):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


class RelationExplainer:
    def __init__(self, engine, knowledge_path=KNOWLEDGE_PATH):
        self.E = engine
        kp = Path(knowledge_path)
        data = json.loads(kp.read_text(encoding="utf-8")) if kp.exists() else {"entries": [], "relation_types": {}}
        self.entries = data["entries"]
        self.types = data.get("relation_types", {})

    # ------------------------------------------------------------------ layer 1: measured
    def measured_pair(self, a, b):
        """Numbers and the SHAPE of the relation between two concepts, or None if the pair is not in the mined table."""
        r = self.E.pair(a, b)
        if r is None:
            return None
        if r.a == a:
            p_b_a, p_a_b, n_a, n_b = float(r.conf_a_to_b), float(r.conf_b_to_a), int(r.count_a), int(r.count_b)
        else:
            p_b_a, p_a_b, n_a, n_b = float(r.conf_b_to_a), float(r.conf_a_to_b), int(r.count_b), int(r.count_a)
        hi, lo = max(p_b_a, p_a_b), min(p_b_a, p_a_b)
        if hi >= NESTED_MIN and lo <= NESTED_RATIO * hi:
            shape = "nested"
        elif lo >= TWIN_MIN:
            shape = "twins"
        else:
            shape = "occasional"
        inner, outer = (a, b) if p_b_a >= p_a_b else (b, a)      # inner = the concept that is usually accompanied by the other
        n = int(r.count)
        n_pre = int(0 if pd.isna(r.n_pre) else r.n_pre)
        strength = "strong" if r.link_score >= 0.8 else "moderate" if r.link_score >= 0.5 else "weak"
        d = dict(a=a, b=b, fam_a=self.E.fam_name(a), fam_b=self.E.fam_name(b), count=n, count_a=n_a, count_b=n_b,
                 p_b_given_a=round(p_b_a, 3), p_a_given_b=round(p_a_b, 3), lift=round(float(r.lift), 2),
                 npmi=round(float(r.npmi), 3), link_score=round(float(r.link_score), 3), prerequisite_edges=n_pre,
                 shape=shape, inner=inner, outer=outer, strength=strength, thin=n < C.APP_MIN_COUNT,
                 cross_module=bool(r.cross))
        d["sentence"] = self._sentence(d)
        return d

    @staticmethod
    def _sentence(d):
        a, b = d["a"], d["b"]
        pa, pb = d["p_b_given_a"], d["p_a_given_b"]
        s = (f"**{a}** and **{b}** appear together in {d['count']} courses, {d['lift']:.1f} times more often than if they were "
             f"independent (lift). ")
        if d["shape"] == "nested":
            inner, outer = d["inner"], d["outer"]
            p_in = pa if inner == a else pb
            p_out = pb if inner == a else pa
            n_in = d["count_a"] if inner == a else d["count_b"]
            n_out = d["count_b"] if inner == a else d["count_a"]
            s += (f"The link is one-sided: {p_in:.0%} of the {n_in} courses that mention {inner} also mention {outer}, "
                  f"but only {p_out:.0%} of the {n_out} courses on {outer} mention {inner}. "
                  f"So {inner} is usually taught together with {outer}, as a more specialised topic or a tool used in it.")
        elif d["shape"] == "twins":
            s += (f"The link is two-sided: {pa:.0%} of the courses on {a} also mention {b}, and {pb:.0%} of the courses on {b} also mention {a}. "
                  f"They are twin topics, usually taught side by side.")
        else:
            s += (f"The link is occasional: {pa:.0%} of the courses on {a} mention {b} and {pb:.0%} of the courses on {b} mention {a}; "
                  f"neither implies the other.")
        if d["prerequisite_edges"]:
            s += f" {d['prerequisite_edges']} real cross-subject prerequisite edges also connect courses teaching them (the direction is not recorded)."
        if d["thin"]:
            s += f" Caution: only {d['count']} courses, so the evidence is thin."
        return s

    def shared_neighbours(self, a, b, top=6):
        """Concepts that link to BOTH a and b in the concept graph: the 'through which topics do they connect' answer."""
        G = self.E.G
        if a not in G or b not in G:
            return []
        rows = []
        for z in set(G[a]) & set(G[b]):
            rows.append(dict(concept=z, family=self.E.fam_name(z), weight=round(min(G[a][z]["weight"], G[b][z]["weight"]), 3),
                             courses_with_a=int(G[a][z]["count"]), courses_with_b=int(G[b][z]["count"])))
        return sorted(rows, key=lambda r: -r["weight"])[:top]

    def evidence(self, a, b, n=3):
        ev = self.E.evidence_courses(a, b, n=n)
        out = []
        for r in ev.itertuples():
            found = sorted({c for c, _ in self.E.extractor.matches(str(r.snippet))})
            out.append(dict(institution=r.institution, code=r.code, title=r.title, excerpt=str(r.snippet), concepts_in_excerpt=found))
        return out

    # ------------------------------------------------------------------ layer 2: expert notes
    def find_notes(self, concepts_a, concepts_b):
        A, B = set(concepts_a), set(concepts_b)
        hits = []
        for e in self.entries:
            ea, eb = set(e["a"]), set(e["b"])
            if ea & A and eb & B:
                hits.append((len(ea & A) + len(eb & B), e, False))
            elif ea & B and eb & A:
                hits.append((len(ea & B) + len(eb & A), e, True))     # reversed orientation
        hits.sort(key=lambda t: -t[0])
        return [dict(entry=e, reversed=rev) for _, e, rev in hits]

    def _relation_sentence(self, entry, label_a, label_b, concepts_a):
        """Say who gives what to whom, in the order of the user's two modules."""
        tpl = self.types.get(entry["relation"], "{a} and {b} are related")
        provider = user = None
        if entry.get("provider"):
            a_is_provider = bool(set(entry["provider"]) & set(concepts_a))
            provider, user = (label_a, label_b) if a_is_provider else (label_b, label_a)
        return tpl.format(provider=provider, user=user, a=label_a, b=label_b)

    # ------------------------------------------------------------------ the main entry points
    def _resolve(self, m):
        if isinstance(m, (list, tuple, set)):
            concepts = [c for c in m]
            return ", ".join(concepts), concepts
        res = self.E.analyze_text(str(m))
        return _short(m), res["concepts"]

    def concept_relation(self, a, b):
        return self.module_relation([a], [b])

    def module_relation(self, module_a, module_b):
        """module_a / module_b: a module name or description (English or French), or a list of dictionary concepts."""
        la, A = self._resolve(module_a)
        lb, B = self._resolve(module_b)
        rel = dict(module_a=la, module_b=lb, concepts_a=A, concepts_b=B, notes=[], measured=[], shared=[], evidence=[],
                   path=None, level="unrecognised", level_text="")
        if not A or not B:
            rel["level_text"] = LEVELS["unrecognised"]
            return rel
        for n in self.find_notes(A, B):
            e = n["entry"]
            rel["notes"].append(dict(entry=e, reversed=n["reversed"],
                                     relation_sentence=self._relation_sentence(e, la, lb, A)))
        seen = set()
        for a in A:
            for b in B:
                if a == b or frozenset((a, b)) in seen:
                    continue
                seen.add(frozenset((a, b)))
                m = self.measured_pair(a, b)
                if m is not None:
                    rel["measured"].append(m)
        rel["measured"].sort(key=lambda m: -m["link_score"])
        top = rel["measured"][0] if rel["measured"] else None
        a0, b0 = (top["a"], top["b"]) if top else (A[0], B[0])
        rel["shared"] = self.shared_neighbours(a0, b0)
        if top:
            rel["evidence"] = self.evidence(top["a"], top["b"])
        if rel["notes"] and rel["measured"]:
            rel["level"] = "expert+data"
        elif rel["notes"]:
            rel["level"] = "expert-only"
        elif rel["measured"]:
            rel["level"] = "data-only"
        else:
            p, steps = self.E.path(a0, b0) if (a0 in self.E.G and b0 in self.E.G) else ([], pd.DataFrame())
            if p and len(p) > 2:
                rel["level"], rel["path"] = "indirect", p
            else:
                rel["level"] = "none"
        rel["level_text"] = LEVELS[rel["level"]]
        return rel

    # ------------------------------------------------------------------ rendering
    def to_markdown(self, rel, max_notes=1):
        la, lb = rel["module_a"], rel["module_b"]
        out = [f"## {la}  ↔  {lb}", f"**Evidence level:** `{rel['level']}`. {rel['level_text']}", ""]
        for n in rel["notes"][:max_notes]:
            e = n["entry"]
            out += [f"**In one sentence:** {e['headline']}", "", f"**Nature of the relation:** {n['relation_sentence']}.", "", e["summary"], "",
                    "### Where the two modules meet"]
            for i, c in enumerate(e["connections"], 1):
                out += [f"{i}. **{c['title']}** ({c['title_fr']}). {c['text']}",
                        "   *Key terms:* " + "; ".join(c["terms"])]
            out += ["", f"**In practice:** {e['in_practice']}", "", f"**How to study them together:** {e['study_tip']}", ""]
        if rel["measured"]:
            out.append("### What the course data say (measured)")
            for m in rel["measured"][:3]:
                out.append("- " + m["sentence"])
        elif rel["notes"]:
            out.append("### What the course data say (measured)")
            out.append("- No pair of concepts from these modules appears together often enough in the mined course descriptions "
                       "(fewer than 6 courses). The expert note above therefore rests on domain knowledge.")
        if rel["shared"]:
            out.append("- They connect through these shared topics: " + ", ".join(f"{s['concept']} ({s['family']})" for s in rel["shared"]) + ".")
        if rel["path"]:
            out.append("- Indirect path in the data (low trust, not an explanation): " + " → ".join(rel["path"]) + ".")
        return "\n".join(out)

    # ------------------------------------------------------------------ layer 3: optional language-model narrative
    @staticmethod
    def llm_payload(rel):
        notes = [dict(headline=n["entry"]["headline"], relation=n["relation_sentence"], summary=n["entry"]["summary"],
                      connections=[dict(title=c["title"], title_fr=c["title_fr"], text=c["text"], terms=c["terms"])
                                   for c in n["entry"]["connections"]]) for n in rel["notes"][:1]]
        meas = [{k: m[k] for k in ("a", "b", "count", "p_b_given_a", "p_a_given_b", "lift", "shape", "prerequisite_edges", "strength", "thin")}
                for m in rel["measured"][:3]]
        return dict(module_a=rel["module_a"], module_b=rel["module_b"], concepts_a=rel["concepts_a"], concepts_b=rel["concepts_b"],
                    evidence_level=rel["level"], expert_notes=notes, measured=meas,
                    shared_topics=[s["concept"] for s in rel["shared"]], indirect_path=rel["path"])

    @staticmethod
    def llm_prompt(rel, language="en"):
        lang = {"en": "English, with the French term in parentheses after each key English term",
                "fr": "French, with the English term in parentheses after each key French term"}[language]
        system = (
            "You are a computer-science teacher writing for engineering students. Explain WHAT the relation between two university "
            "modules is, not only that a relation exists. Write in " + lang + ". Structure: (1) one sentence that states the relation "
            "(which module provides what to the other); (2) three to five numbered sections, each with a bold title and short bullets "
            "that name concrete mechanisms, algorithms, data structures or tools; (3) 'In practice' with one small exercise; "
            "(4) 'How to study them together'. At most 450 words. Rely first on the expert notes and measured evidence in the JSON. "
            "You may add standard textbook knowledge, but say so when the measured data show no direct co-occurrence. "
            "Never invent URLs, references, statistics or quotations. If evidence_level is 'none' or 'unrecognised', say plainly that no "
            "relation is documented and suggest what to check, instead of inventing one. A statistical link only means 'taught together', "
            "not 'prerequisite of'.")
        user = "Evidence for the two modules (JSON):\n" + json.dumps(RelationExplainer.llm_payload(rel), ensure_ascii=False, indent=1)
        return system, user

    def llm_explain(self, rel, language="en", api_key=None, model=None, timeout=60, post=None):
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise RelationLLMError("No API key: set the ANTHROPIC_API_KEY environment variable (or Streamlit secret).")
        system, user = self.llm_prompt(rel, language)
        body = dict(model=model or os.getenv("CB_LLM_MODEL", DEFAULT_MODEL), max_tokens=1200, system=system,
                    messages=[dict(role="user", content=user)])
        headers = {"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"}
        try:
            data = (post or _http_post)(API_URL, headers, body, timeout)
        except urllib.error.HTTPError as ex:
            raise RelationLLMError(f"API error {ex.code}: {ex.reason}") from ex
        except Exception as ex:
            raise RelationLLMError(f"Could not reach the API: {ex}") from ex
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
        if not text:
            raise RelationLLMError("The API returned no text.")
        return text


def _http_post(url, headers, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))
