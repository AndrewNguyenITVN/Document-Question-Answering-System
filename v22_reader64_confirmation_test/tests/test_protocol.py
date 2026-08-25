from __future__ import annotations
import ast,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from v22.config import *
from v22.io_utils import canonical_hash,read_jsonl,sha256
from v22.policy import action_pages,input_identity
from v22.prompt_protocol import prompt_hash,messages
from v22.prepare import verify_frozen
from v22.scoring import score_answer
from v22.analysis import bootstrap,mcnemar,decision_gate,transition_detail,retrieval_to_qa

def rank(order,field='score'): return {'ranking':[{'page_idx':p,'rank':i+1,field:1/(i+1)} for i,p in enumerate(order)]}

class FrozenProtocolTests(unittest.TestCase):
    def test_01_frozen_hashes(self): self.assertTrue(verify_frozen(config()))
    def test_02_reader_prompt_hash_and_exact_messages(self):
        self.assertEqual(prompt_hash(),config()['reader']['reader_prompt_sha256'])
        msg=messages('Q?',2)[0]['content']; self.assertEqual(msg[0]['text'],'Retrieved page rank 1:'); self.assertEqual(msg[2]['text'],'Retrieved page rank 2:'); self.assertEqual(msg[-1]['text'],'Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: Q?')
    def test_03_reader_config_exact(self):
        cfg=config()['reader']; no_hash={k:v for k,v in cfg.items() if k!='reader_config_sha256'}
        self.assertEqual(canonical_hash(no_hash),cfg['reader_config_sha256']); self.assertEqual(cfg['max_new_tokens'],64); self.assertEqual(cfg['processor']['max_pixels'],401408); self.assertEqual(cfg['visual_tokens_per_page'],512); self.assertFalse(cfg['do_sample']); self.assertFalse(cfg['cpu_parameter_offload_allowed'])
        self.assertEqual(cfg['quantization'],{'load_in_4bit':True,'bnb_4bit_quant_type':'nf4','bnb_4bit_use_double_quant':True,'bnb_4bit_compute_dtype':'bfloat16'})
    def test_04_evaluator_exact(self):
        cfg=config()['evaluator']; self.assertEqual(sha256(EXTRACTION_PROMPT),cfg['prompt_sha256']); self.assertEqual(cfg['requested_model'],'gpt-4o-2024-08-06'); self.assertEqual([cfg[k] for k in ('temperature','max_tokens','top_p','frequency_penalty','presence_penalty')],[0.0,256,1,0,0])
    def test_05_exact_actions_order_and_unique(self):
        c=rank([7,4,12,3,9,0]); b=rank([4,19,7,23,12,0],'page_score')
        self.assertEqual(action_pages(c,b,'c3',True),[7,4,12]); self.assertEqual(action_pages(c,b,'c5',True),[7,4,12,3,9]); self.assertEqual(action_pages(c,b,'p1',True),[7,4,12,19,23]); self.assertEqual(action_pages(c,b,'s3',False),[7,4,12,3,9]); self.assertEqual(action_pages(c,b,'s3',True),[7,4,12,19,23])
    def test_06_input_identity_complete(self):
        imgs=[{'page_idx':0,'image_path':'x','image_sha256':'a'}]; base=input_identity('s','q',imgs,'cfg')
        self.assertNotEqual(base,input_identity('s','changed',imgs,'cfg')); self.assertNotEqual(base,input_identity('s','q',[{**imgs[0],'image_sha256':'b'}],'cfg')); self.assertNotEqual(base,input_identity('s','q',imgs,'cfg2'))
    def test_07_official_scoring_examples(self):
        self.assertEqual(score_answer('14','14.0','Int'),1); self.assertEqual(score_answer('5.3%','0.053','Float'),1); self.assertEqual(score_answer("['a','b']","['b','a']",'List'),1); self.assertEqual(score_answer('page 5','page 6','Str'),0)
    def test_08_no_forbidden_method_imports(self):
        forbidden={'FlagEmbedding','colpali_engine'}; imports=set()
        for p in (ROOT/'src').rglob('*.py'):
            tree=ast.parse(p.read_text(encoding='utf-8'))
            for n in ast.walk(tree):
                if isinstance(n,ast.Import): imports.update(a.name.split('.')[0] for a in n.names)
                elif isinstance(n,ast.ImportFrom) and n.module: imports.add(n.module.split('.')[0])
        self.assertFalse(imports&forbidden)

@unittest.skipUnless((OUTPUTS/'v22_page_set_equivalence.json').exists(),'prepare not run')
class PreparedArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows={s:read_jsonl(pages_artifact(s)) for s in SYSTEMS}
    def test_09_same_ids_order_150(self):
        expected=[x['sample_id'] for x in json.loads(POP.read_text(encoding='utf-8'))]; self.assertEqual(len(expected),150)
        for s in SYSTEMS: self.assertEqual([x['sample_id'] for x in self.rows[s]],expected)
    def test_10_pages_valid_hashes_ordered_no_duplicates(self):
        for s,rows in self.rows.items():
            for row in rows:
                self.assertEqual(len(row['ordered_pages']),len(set(row['ordered_pages']))); self.assertEqual(row['ordered_pages'],[x['page_idx'] for x in row['page_images']])
                for image in row['page_images']: self.assertTrue(Path(image['image_path']).is_file()); self.assertEqual(sha256(Path(image['image_path'])),image['image_sha256'])
    def test_11_exact_s3_equivalence(self):
        eq=json.loads((OUTPUTS/'v22_page_set_equivalence.json').read_text()); self.assertTrue(eq['all_s3_equivalent']); self.assertEqual(eq['s3_reuse_counts'],{'c5_no_text':55,'p1_text_bearing':95})
        for i,s3 in enumerate(self.rows['s3']): self.assertEqual(s3['reader_input_identity'],self.rows['p1' if s3['text_available'] else 'c5'][i]['reader_input_identity'])
    def test_12_p1_equals_frozen_v20(self):
        old=read_jsonl(V20)
        for a,b in zip(self.rows['p1'],old): self.assertEqual(a['ordered_pages'],b['p1_top5'])
    def test_13_p2_excluded_and_no_gold_selection(self):
        audit=json.loads((OUTPUTS/'v22_protocol_audit.json').read_text()); self.assertTrue(audit['p2_excluded']); self.assertTrue(audit['oracle_excluded']); self.assertFalse(audit['gold_used_for_page_selection']); self.assertFalse(audit['generation_started'])

class SyntheticAnalysisTests(unittest.TestCase):
    def row(self,score=0,doc='d',gold=(1,),pages=(0,1,2),pred='x'):
        return {'sample_id':str(score)+doc+pred,'doc_id':doc,'official_score':score,'gold_answer':'a','api_extracted_answer':pred,'prediction':pred,'answer_format':'Str','audited_gold_pages':list(gold),'ordered_pages':list(pages),'evidence_sources':['Text'],'question':'q'}
    def test_14_bootstrap_deterministic(self):
        a=[self.row(0,'a'),self.row(1,'b')]; b=[self.row(1,'a'),self.row(1,'b')]; self.assertEqual(bootstrap(a,b,'overall','acc',100,7),bootstrap(a,b,'overall','acc',100,7))
    def test_15_mcnemar(self): self.assertEqual(mcnemar([self.row(0),self.row(1)],[self.row(1),self.row(0)])['discordant'],2)
    def test_16_transitions(self):
        x=transition_detail([self.row(0,'a')],[self.row(1,'a')]); self.assertEqual(x['qa_rescue']['count'],1)
    def test_17_retrieval_to_qa(self):
        a=self.row(0,'a',(1,2),(0,1,3)); b=self.row(1,'a',(1,2),(0,1,2)); x=retrieval_to_qa([a],[b]); self.assertEqual(x['classes']['retrieval_rescue_qa_rescue']['count'],1)
    def test_18_decision_rule(self):
        c={'overall':{'acc':.2,'f1':.2},'categories':{'cross_page':{'acc':.2,'f1':.2}}}; s={'overall':{'acc':.19,'f1':.19},'categories':{'cross_page':{'acc':.2,'f1':.19}}}; sig={'overall_acc':{'ci95':[-.02,.01]},'mcnemar_positive_vs_zero':{'exact_two_sided_p':1,'regression':1,'rescue':1}}
        self.assertEqual(decision_gate(c,s,sig)[0],'SELECT_S3_FOR_FINAL'); self.assertEqual(decision_gate(c,{**s,'overall':{'acc':.17,'f1':.19}},sig)[0],'SELECT_C5_FOR_FINAL')

if __name__=='__main__': unittest.main()
