import ast,inspect,json,random,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from f10.audit import neighborhood
from f10.config import SELECTION_CONFIG
from f10.dataset import tags
from f10.selection import _round_robin

class Dummy:
    def __init__(self,sid,doc): self.sample_id=sid; self.doc_id=doc

class ToolingTests(unittest.TestCase):
    def test_22_seed_frozen(self): self.assertEqual(json.loads(SELECTION_CONFIG.read_text())["seed"],20260829)
    def test_23_answerable_only(self): self.assertTrue(json.loads(SELECTION_CONFIG.read_text())["answerable_only"])
    def test_24_document_first(self): self.assertTrue(json.loads(SELECTION_CONFIG.read_text())["document_first"])
    def test_25_cap_frozen(self): self.assertEqual(json.loads(SELECTION_CONFIG.read_text())["qa_per_document_cap"],10)
    def test_26_no_text_available_sampling(self):
        cfg=json.loads(SELECTION_CONFIG.read_text()); self.assertFalse(cfg["text_available_used"]); self.assertIn("text_available",cfg["prohibited_selection_features"])
    def test_27_no_retrieval_sampling(self): self.assertFalse(json.loads(SELECTION_CONFIG.read_text())["retrieval_outputs_used"])
    def test_28_round_robin_cap(self):
        q={"a":[Dummy(str(i),"a") for i in range(5)],"b":[Dummy(str(i),"b") for i in range(5)]}; out=_round_robin(q,["a","b"],6,3); self.assertEqual([x.doc_id for x in out],["a","b","a","b","a","b"])
    def test_29_neighborhood_not_global_offset(self): self.assertEqual(neighborhood([5],10),[3,4,5,6])
    def test_30_forbidden_model_imports_absent(self):
        forbidden={"torch","transformers","openai","colpali_engine","FlagEmbedding","sentence_transformers","pytesseract"}
        for path in (ROOT/"src").rglob("*.py"):
            tree=ast.parse(path.read_text(encoding="utf-8")); names=set()
            for n in ast.walk(tree):
                if isinstance(n,ast.Import): names.update(a.name.split('.')[0] for a in n.names)
                elif isinstance(n,ast.ImportFrom) and n.module: names.add(n.module.split('.')[0])
            self.assertFalse(names&forbidden,f"{path}: {names&forbidden}")
    def test_31_category_not_optimized(self): self.assertFalse(json.loads(SELECTION_CONFIG.read_text())["category_optimization"])

if __name__=="__main__": unittest.main()
