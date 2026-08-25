from __future__ import annotations
import json,math,platform,random,statistics,subprocess
from collections import Counter,defaultdict
from .config import *
from .io_utils import *
from .scoring import aggregate,score_answer,clean_string
from .prepare import verify_frozen

CATEGORIES=('single_page','cross_page','text_layout','table','chart_figure')
def category(row,name):
    src=' '.join(row['evidence_sources']).lower(); gold=row['audited_gold_pages']
    return len(gold)==1 if name=='single_page' else len(gold)>1 if name=='cross_page' else ('text' in src or 'layout' in src) if name=='text_layout' else 'table' in src if name=='table' else ('chart' in src or 'figure' in src)
def retrieval_values(pages,gold):
    p,g=set(pages),set(gold); overlap=p&g; return {'hit':float(bool(overlap)),'recall':len(overlap)/len(g),'all_evidence':float(g<=p)}
def score_rows(system,pop):
    rows=read_jsonl(extracted_artifact(system)); result=[]
    for source,meta in zip(rows,pop):
        if source['sample_id']!=meta['sample_id']: raise ValueError('Evaluation order mismatch')
        score=score_answer(meta['answer'],source['api_extracted_answer'],meta['answer_format'])
        result.append({**source,'gold_answer':meta['answer'],'answer_format':meta['answer_format'],'audited_gold_pages':meta['audited_evidence_pages'],
          'evidence_sources':meta['evidence_sources'],'official_score':score})
    return result
def metrics(rows):
    scored=[{'score':r['official_score'],'gold_answer':r['gold_answer'],'prediction':r['api_extracted_answer']} for r in rows]
    return aggregate(scored)
def system_metrics(system,rows):
    overall=metrics(rows); subs={name:metrics([r for r in rows if category(r,name)]) for name in CATEGORIES}
    retrieval=[retrieval_values(r['ordered_pages'],r['audited_gold_pages']) for r in rows]
    overall['retrieval']={k:statistics.fmean(x[k] for x in retrieval) for k in ('hit','recall','all_evidence')}; overall['pages']=statistics.fmean(len(r['ordered_pages']) for r in rows)
    return {'system':system,'overall':overall,'categories':subs,'per_sample':[{'sample_id':r['sample_id'],'official_score':r['official_score'],'extracted_answer':r['api_extracted_answer']} for r in rows]}

def bootstrap(ref,cand,scope,metric,draws,seed,cluster=False):
    indices=[i for i,r in enumerate(ref) if scope=='overall' or category(r,scope)]; rng=random.Random(seed); values=[]
    if cluster:
        grouped=defaultdict(list)
        for i in indices: grouped[ref[i]['doc_id']].append(i)
        docs=sorted(grouped)
        for _ in range(draws):
            idx=[i for _ in docs for i in grouped[rng.choice(docs)]]; values.append(_delta(ref,cand,idx,metric))
    else:
        for _ in range(draws):
            idx=[indices[rng.randrange(len(indices))] for _ in indices]; values.append(_delta(ref,cand,idx,metric))
    values.sort(); actual=_delta(ref,cand,indices,metric)
    return {'delta':actual,'ci95':[values[int(.025*draws)],values[int(.975*draws)]],'draws':draws,'seed':seed,'clusters':len({ref[i]['doc_id'] for i in indices}) if cluster else None}
def _delta(ref,cand,idx,metric):
    if metric=='acc': return statistics.fmean(cand[i]['official_score']-ref[i]['official_score'] for i in idx)
    def agg(rows): return metrics(rows)['f1']
    return agg([cand[i] for i in idx])-agg([ref[i] for i in idx])
def mcnemar(ref,cand):
    a=[r['official_score']>0 for r in ref]; b=[r['official_score']>0 for r in cand]; rescue=sum(not x and y for x,y in zip(a,b)); regress=sum(x and not y for x,y in zip(a,b)); n=rescue+regress
    p=1.0 if n==0 else min(1.0,2*sum(math.comb(n,i) for i in range(min(rescue,regress)+1))/2**n)
    return {'rescue':rescue,'regression':regress,'discordant':n,'exact_two_sided_p':p}

def transition_detail(c5,s3):
    buckets=defaultdict(list)
    for a,b in zip(c5,s3):
        x,y=a['official_score'],b['official_score']
        kind='qa_rescue' if x==0 and y>0 else 'qa_regression' if x>0 and y==0 else 'partial_improvement' if x>0 and y>x else 'partial_regression' if y>0 and y<x else 'unchanged'
        if kind!='unchanged':
            ra,rb=retrieval_values(a['ordered_pages'],a['audited_gold_pages']),retrieval_values(b['ordered_pages'],b['audited_gold_pages'])
            buckets[kind].append({'sample_id':a['sample_id'],'doc_id':a['doc_id'],'question':a['question'],'gold_answer':a['gold_answer'],'audited_gold_pages':a['audited_gold_pages'],
             'c5_pages':a['ordered_pages'],'s3_pages':b['ordered_pages'],'c5_retrieval':ra,'s3_retrieval':rb,'c5_raw_answer':a['prediction'],'s3_raw_answer':b['prediction'],
             'c5_extracted_answer':a['api_extracted_answer'],'s3_extracted_answer':b['api_extracted_answer'],'c5_score':x,'s3_score':y})
        else: buckets[kind].append(a['sample_id'])
    return {k:{'count':len(buckets[k]),'records' if k!='unchanged' else 'sample_ids':buckets[k]} for k in ('qa_rescue','qa_regression','partial_improvement','partial_regression','unchanged')}

def retrieval_to_qa(c5,s3):
    groups=defaultdict(list); distractions=[]
    for a,b in zip(c5,s3):
        ra,rb=retrieval_values(a['ordered_pages'],a['audited_gold_pages']),retrieval_values(b['ordered_pages'],b['audited_gold_pages']); qa=b['official_score']-a['official_score']
        ua=(ra['all_evidence'],ra['recall'],ra['hit']); ub=(rb['all_evidence'],rb['recall'],rb['hit'])
        if ub>ua: key='retrieval_rescue_qa_rescue' if qa>0 else 'retrieval_rescue_qa_unchanged_or_worse'
        elif ub<ua: key='retrieval_regression_qa_regression' if qa<0 else 'retrieval_regression_qa_unchanged_or_better'
        elif ra['all_evidence']==rb['all_evidence']==1 and qa!=0: key='both_sufficient_qa_changed'
        elif ra['all_evidence']==rb['all_evidence']==1 and a['official_score']==b['official_score']==0: key='both_sufficient_both_wrong'
        elif qa!=0: key='retrieval_unchanged_qa_changed'
        else: key='unchanged'
        rec={'sample_id':a['sample_id'],'doc_id':a['doc_id'],'gold_pages':a['audited_gold_pages'],'c5_pages':a['ordered_pages'],'s3_pages':b['ordered_pages'],
             'c5_retrieval':ra,'s3_retrieval':rb,'c5_score':a['official_score'],'s3_score':b['official_score'],'qa_delta':qa}
        groups[key].append(rec)
        added=set(b['ordered_pages'])-set(a['ordered_pages']); removed=set(a['ordered_pages'])-set(b['ordered_pages']); gold=set(a['audited_gold_pages'])
        if qa<0 and added&gold and removed-gold: distractions.append({**rec,'gold_pages_added':sorted(added&gold),'non_gold_colpali_pages_removed':sorted(removed-gold)})
    return {'classes':{k:{'count':len(v),'records':v} for k,v in groups.items()},'reader_distraction_candidates':distractions,
            'interpretation':'diagnostic associations; no causal claim'}

def evaluator_sensitivity(c5,s3):
    flagged=[]
    for a,b in zip(c5,s3):
        if a['official_score']==b['official_score']: continue
        raw_a=' '.join(a['prediction'].lower().split()); raw_b=' '.join(b['prediction'].lower().split()); ea=clean_string(a['api_extracted_answer']); eb=clean_string(b['api_extracted_answer'])
        reason='identical_normalized_raw' if raw_a==raw_b else 'both_extracted_answers_present_in_both_raws' if ea and eb and ea in raw_a and ea in raw_b and eb in raw_a and eb in raw_b else None
        if reason: flagged.append({'sample_id':a['sample_id'],'reason':reason,'c5_raw':a['prediction'],'s3_raw':b['prediction'],'c5_extracted':a['api_extracted_answer'],'s3_extracted':b['api_extracted_answer'],'c5_score':a['official_score'],'s3_score':b['official_score']})
    return {'definition':'conservative automatic flag; official scores unchanged','count':len(flagged),'cases':flagged}

def resource(rows_by_system):
    def summary(rows,system):
        calls=[r for r in rows if not r['prediction_reused'] and r['original_generation_system']==system]; lat=[r['generation_ms'] for r in calls]
        return {'logical_rows':len(rows),'unique_model_calls':len(calls),'prediction_reuse_count':sum(r['prediction_reused'] for r in rows),
          'average_generation_ms':statistics.fmean(lat) if lat else 0,'median_generation_ms':statistics.median(lat) if lat else 0,
          'p95_generation_ms':sorted(lat)[min(len(lat)-1,math.ceil(.95*len(lat))-1)] if lat else 0,'max_generation_ms':max(lat,default=0),
          'peak_cuda_allocated_mb':max((r['max_cuda_memory_allocated_mb'] for r in calls),default=0),'peak_cuda_reserved_mb':max((r['max_cuda_memory_reserved_mb'] for r in calls),default=0),
          'oom':sum(r.get('oom',False) for r in rows),'failures':sum(bool(r.get('error')) for r in rows)}
    out={s:summary(rows_by_system[s],s) for s in ('c3','c5','p1')}; s3=rows_by_system['s3']; logical=[r['generation_ms'] for r in s3]
    b0,b1=read_json(B0_TEL),read_json(B1_TEL); text_rate=sum(r['prediction_reuse_source']=='p1' for r in s3)/len(s3)
    out['s3']={'logical_rows':150,'actual_generation_calls':0,'cache_reuse_count':150,'logical_average_generation_ms':statistics.fmean(logical),
      'text_bearing_rate':text_rate,'no_text_rate':1-text_rate,'frozen_colpali_ms':b1['average_retrieval_ms'],'frozen_bge_ms_when_invoked':b0['average_retrieval_ms'],
      'estimated_retrieval_ms':b1['average_retrieval_ms']+text_rate*b0['average_retrieval_ms'],'retrieval_and_reader_latency_kept_separate':True}
    out['environment']={'python':platform.python_version(),'gpu':'NVIDIA GeForce RTX 3060','driver':'560.94','torch':'2.6.0+cu126','cuda':'12.6','transformers':'4.49.0','bitsandbytes':'0.45.3','accelerate':'1.4.0','model_device_placement':sorted({d for rows in rows_by_system.values() for r in rows for d in r['model_parameter_devices']}),
      'wddm_note':'CUDA allocator allocated/reserved telemetry; not a claim of physical dedicated VRAM under Windows WDDM.'}
    return out

def decision_gate(c5m,s3m,sig,s3_runtime_failure=False):
    mc=sig['mcnemar_positive_vs_zero']
    supported=sig['overall_acc']['ci95'][1]<0 or (mc['exact_two_sided_p']<.05 and mc['regression']>mc['rescue'])
    checks={'acc_tolerance':s3m['overall']['acc']>=c5m['overall']['acc']-.02,
      'f1_tolerance':s3m['overall']['f1']>=c5m['overall']['f1']-.02,
      'cross_page_not_worse':s3m['categories']['cross_page']['acc']>=c5m['categories']['cross_page']['acc'] or s3m['categories']['cross_page']['f1']>=c5m['categories']['cross_page']['f1'],
      'no_supported_acc_degradation':not supported,'no_s3_specific_runtime_failure':not s3_runtime_failure}
    return ('SELECT_S3_FOR_FINAL' if all(checks.values()) else 'SELECT_C5_FOR_FINAL'),checks,supported

def run_analysis():
    cfg=config(); before=verify_frozen(cfg); pop=read_json(POP); rows={s:score_rows(s,pop) for s in SYSTEMS}
    for s in SYSTEMS:
        m=system_metrics(s,rows[s]); write_json(metrics_artifact(s),m)
    c5,s3=rows['c5'],rows['s3']; transitions=transition_detail(c5,s3); write_json(OUTPUTS/'v22_qa_transitions.json',transitions)
    rtq=retrieval_to_qa(c5,s3); write_json(OUTPUTS/'v22_retrieval_to_qa_analysis.json',rtq)
    cross=[(a,b) for a,b in zip(c5,s3) if category(a,'cross_page') and retrieval_values(a['ordered_pages'],a['audited_gold_pages'])['all_evidence']==0 and retrieval_values(b['ordered_pages'],b['audited_gold_pages'])['all_evidence']==1]
    cross_records=[{'sample_id':a['sample_id'],'gold_pages':a['audited_gold_pages'],'c5_pages':a['ordered_pages'],'s3_pages':b['ordered_pages'],'c5_raw':a['prediction'],'s3_raw':b['prediction'],'c5_extracted':a['api_extracted_answer'],'s3_extracted':b['api_extracted_answer'],'c5_score':a['official_score'],'s3_score':b['official_score'],'qa_improved':b['official_score']>a['official_score']} for a,b in cross]
    cross_conv={'complete_evidence_rescues':len(cross_records),'qa_improvements':sum(x['qa_improved'] for x in cross_records),'retrieval_to_qa_conversion_rate':sum(x['qa_improved'] for x in cross_records)/len(cross_records) if cross_records else 0,'records':cross_records}
    write_json(OUTPUTS/'v22_cross_page_conversion.json',cross_conv)
    sensitivity=evaluator_sensitivity(c5,s3); write_json(OUTPUTS/'v22_evaluator_sensitivity.json',sensitivity)
    st=cfg['statistics']; sig={
      'overall_acc':bootstrap(c5,s3,'overall','acc',st['draws'],st['paired_seed']),
      'overall_f1':bootstrap(c5,s3,'overall','f1',st['draws'],st['paired_seed']+1),
      'cross_page_acc':bootstrap(c5,s3,'cross_page','acc',st['draws'],st['paired_seed']+2),
      'cross_page_f1':bootstrap(c5,s3,'cross_page','f1',st['draws'],st['paired_seed']+3),
      'mcnemar_positive_vs_zero':mcnemar(c5,s3),
      'document_cluster_overall_acc':bootstrap(c5,s3,'overall','acc',st['draws'],st['cluster_seed'],True),
      'document_cluster_overall_f1':bootstrap(c5,s3,'overall','f1',st['draws'],st['cluster_seed']+1,True)}
    write_json(OUTPUTS/'v22_significance.json',sig)
    ms={s:read_json(metrics_artifact(s)) for s in SYSTEMS}; c5m,s3m=ms['c5'],ms['s3']
    decision,checks,supported=decision_gate(c5m,s3m,sig,any(r.get('error') for r in s3))
    primary={'comparison':'S3 vs C5 on exposed validation150','metrics':{'c5':c5m,'s3':s3m},'decision_checks':checks,'supported_acc_degradation':supported,'decision':decision}
    write_json(OUTPUTS/'v22_primary_s3_vs_c5.json',primary)
    tel=resource({s:read_jsonl(raw_artifact(s)) for s in SYSTEMS}); write_json(OUTPUTS/'v22_resource_telemetry.json',tel)
    selected='S3' if decision=='SELECT_S3_FOR_FINAL' else 'C5'; freeze={'status':'DRAFT_NOT_FINAL_TAG','selected_retrieval_policy':selected,
      'selection_decision':decision,'retrieval_policy_definition':cfg['systems'][selected.lower()],'text_available_definition':'frozen B0 PyMuPDF extraction generated at least one chunk' if selected=='S3' else None,
      'colpali':{'ranking_sha256':cfg['frozen_inputs']['colpali_full_ranking_sha256'],'model_identity':'vidore/colpali-v1.2 adapter over vidore/colpaligemma-3b-mix-448-base'},
      'bge':{'ranking_sha256':cfg['frozen_inputs']['bge_full_ranking_sha256'],'model_identity':'BAAI/bge-m3'} if selected=='S3' else None,
      'ranking_rules':cfg['systems'],'page_order_rule':'retrieval-policy order; never sort by page_idx','page_budget':5,'reader':cfg['reader'],'evaluator':cfg['evaluator'],
      'scoring':{'implementation':'frozen MMLongBench answer_eval.score_answer','primary':['overall ACC','overall F1'],'secondary':['cross-page ACC','cross-page F1']},
      'failures':{'oom':'persist error and fail closed; no silent filtering','generation':'persist and fail closed','gpt_extraction':'retry max 5 then fail closed','missing_page':'fail before generation'},
      'statistics':cfg['statistics'],'primary_final_comparison':f'{selected} vs C5' if selected!='C5' else 'C5 against preregistered baselines','no_oracle_before_final_main':True}
    write_json(OUTPUTS/'FINAL_PROTOCOL_FREEZE_DRAFT.json',freeze)
    after=verify_frozen(cfg)
    return {'decision':decision,'decision_checks':checks,'metrics':{s:{'acc':ms[s]['overall']['acc'],'f1':ms[s]['overall']['f1']} for s in SYSTEMS},'cross_conversion':cross_conv,'frozen_unchanged':before==after}
