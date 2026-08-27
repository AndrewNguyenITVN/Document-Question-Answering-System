import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from f10.config import EXPOSURE_REGISTRY,WORKSPACE
from f10.dataset import load_samples,verify_dataset
from f10.io_utils import canonical_json_sha

class ExposureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.registry=json.loads(EXPOSURE_REGISTRY.read_text(encoding="utf-8")); cls.records=cls.registry["records"]
    def test_15_registry_sources_enumerated(self): self.assertTrue(self.registry["sources_used"])
    def test_16_canonical_deduplication(self): self.assertEqual(len({r["doc_id"].lower() for r in self.records}),len(self.records))
    def test_17_prior_selected_docs_included(self):
        required={"e79deb02a0c0e87511080836c5d4347b.pdf","afe620b9beac86c1027b96d31d396407.pdf","BESTBUY_2023_10K.pdf"}
        self.assertTrue(required <= {r["doc_id"] for r in self.records})
    def test_18_manual_audit_docs_included(self):
        audit=json.loads((WORKSPACE/"validation_population_test/audit/validation150_page_corrections.json").read_text(encoding="utf-8")); required={r["doc_id"] for r in audit["records"]}
        self.assertTrue(required <= {r["doc_id"] for r in self.records})
    def test_19_conservative_uncertain_policy(self): self.assertIn("uncertain exposure",self.registry["construction_policy"])
    def test_20_registry_hash(self):
        body={k:v for k,v in self.registry.items() if k!="registry_canonical_sha256"}; self.assertEqual(canonical_json_sha(body),self.registry["registry_canonical_sha256"])
    def test_21_dataset_identity(self): self.assertTrue(all(verify_dataset()["checks"].values()))

if __name__=="__main__": unittest.main()
