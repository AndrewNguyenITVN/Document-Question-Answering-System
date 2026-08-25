from __future__ import annotations
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from v22.config import *
from v22.io_utils import read_jsonl,sha256
from v22.scoring import score_answer
from v22.analysis import decision_gate

@unittest.skipUnless((OUTPUTS/'v22_experiment_manifest.json').exists(),'final outputs absent')
class GeneratedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={s:read_jsonl(raw_artifact(s)) for s in SYSTEMS}; cls.ext={s:read_jsonl(extracted_artifact(s)) for s in SYSTEMS}; cls.metrics={s:json.loads(metrics_artifact(s).read_text()) for s in SYSTEMS}
    def test_19_required_artifacts(self):
        required=[*(f'v22_{s}_pages.jsonl' for s in SYSTEMS),*(f'v22_{s}_raw_predictions.jsonl' for s in SYSTEMS),*(f'v22_{s}_openai_extracted.jsonl' for s in SYSTEMS),*(f'v22_{s}_metrics.json' for s in SYSTEMS),'v22_page_set_equivalence.json','v22_primary_s3_vs_c5.json','v22_qa_transitions.json','v22_retrieval_to_qa_analysis.json','v22_cross_page_conversion.json','v22_evaluator_sensitivity.json','v22_significance.json','v22_resource_telemetry.json','FINAL_PROTOCOL_FREEZE_DRAFT.json','v22_experiment_manifest.json','v22_acceptance_verification.json']
        self.assertTrue(all((OUTPUTS/x).exists() for x in required)); self.assertTrue((ROOT/'V22_READER64_CONFIRMATION_REPORT.md').exists())
    def test_20_generation_evaluation_complete_unique(self):
        expected=[x['sample_id'] for x in json.loads(POP.read_text())]
        for s in SYSTEMS:
            self.assertEqual([x['sample_id'] for x in self.raw[s]],expected); self.assertEqual([x['sample_id'] for x in self.ext[s]],expected); self.assertEqual(len(set(expected)),150)
    def test_21_raw_fields_byte_content_preserved(self):
        for s in SYSTEMS:
            for a,b in zip(self.raw[s],self.ext[s]):
                for k,v in a.items(): self.assertEqual(b[k],v)
    def test_22_reader_and_evaluator_identity(self):
        cfg=config()
        for s in SYSTEMS:
            for r in self.raw[s]:
                self.assertEqual(r['reader_config_sha256'],cfg['reader']['reader_config_sha256']); self.assertEqual(r['reader_revision'],cfg['reader']['revision']); self.assertEqual(r['max_new_tokens'],64); self.assertFalse(r['do_sample']); self.assertTrue(all(d.startswith('cuda') for d in r['model_parameter_devices']))
            for r in self.ext[s]:
                self.assertEqual(r['api_extraction_requested_model'],'gpt-4o-2024-08-06'); self.assertEqual(r['api_extraction_model'],'gpt-4o-2024-08-06'); self.assertEqual(r['api_extraction_prompt_sha256'],config()['evaluator']['prompt_sha256'])
    def test_23_s3_exact_reuse_no_calls(self):
        c5={x['sample_id']:x for x in self.raw['c5']}; p1={x['sample_id']:x for x in self.raw['p1']}
        for r in self.raw['s3']:
            source=(p1 if r['prediction_reuse_source']=='p1' else c5)[r['sample_id']]; self.assertEqual(r['reader_input_identity'],source['reader_input_identity']); self.assertEqual(r['prediction'],source['prediction'])
        tel=json.loads((OUTPUTS/'v22_resource_telemetry.json').read_text()); self.assertEqual(tel['s3']['actual_generation_calls'],0)
    def test_24_scores_recompute(self):
        pop={x['sample_id']:x for x in json.loads(POP.read_text())}
        for s in SYSTEMS:
            scores=[score_answer(pop[x['sample_id']]['answer'],x['api_extracted_answer'],pop[x['sample_id']]['answer_format']) for x in self.ext[s]]
            stored={x['sample_id']:x['official_score'] for x in self.metrics[s]['per_sample']}; self.assertTrue(all(stored[r['sample_id']]==v for r,v in zip(self.ext[s],scores)))
    def test_25_analysis_counts_and_statistics(self):
        trans=json.loads((OUTPUTS/'v22_qa_transitions.json').read_text()); self.assertEqual(sum(x['count'] for x in trans.values()),150)
        sig=json.loads((OUTPUTS/'v22_significance.json').read_text()); self.assertEqual(sig['overall_acc']['draws'],10000); self.assertIn('exact_two_sided_p',sig['mcnemar_positive_vs_zero']); self.assertEqual(sig['document_cluster_overall_acc']['clusters'],29)
    def test_26_decision_reproducible(self):
        p=json.loads((OUTPUTS/'v22_primary_s3_vs_c5.json').read_text()); sig=json.loads((OUTPUTS/'v22_significance.json').read_text()); d,checks,_=decision_gate(self.metrics['c5'],self.metrics['s3'],sig,False); self.assertEqual(d,p['decision']); self.assertEqual(checks,p['decision_checks'])
    def test_27_no_oracle_or_final_population(self):
        names={p.name.lower() for p in OUTPUTS.iterdir()}; self.assertFalse(any('oracle' in n for n in names)); self.assertFalse(any('heldout' in n or 'held_out' in n for n in names))
    def test_28_acceptance_and_freeze_draft(self):
        a=json.loads((OUTPUTS/'v22_acceptance_verification.json').read_text()); self.assertTrue(a['all_pass']); self.assertTrue(all(a['checks'].values()))
        f=json.loads((OUTPUTS/'FINAL_PROTOCOL_FREEZE_DRAFT.json').read_text()); self.assertEqual(f['status'],'DRAFT_NOT_FINAL_TAG'); self.assertIn(f['selected_retrieval_policy'],('S3','C5'))

if __name__=='__main__': unittest.main()
