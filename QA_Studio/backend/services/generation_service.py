from schemas import TestSuite
from services.prompts import DEEP_TEST_CASE_PROMPT,CATEGORIES,MISSING_SCENARIO_PROMPT
from services.ai_service import create_batches
from config import GENERATION_BATCH_SIZE

def generate(p,ask,missing=False):
    out=[]; gaps=[]
    for batch in create_batches(p['analysis']['requirements'],GENERATION_BATCH_SIZE):
        ids={r['requirement_id'] for r in batch}
        current=[c for c in p.get('cases',[]) if c['requirement_id'] in ids]
        if not missing:
            for r in batch:
                if not r['confirmed']:
                    for c in p['existing']:
                        if c['source_ref']==r['source_ref']: out.append({**c,'requirement_id':r['requirement_id']})
        result=ask(MISSING_SCENARIO_PROMPT if missing else DEEP_TEST_CASE_PROMPT,{'requirements':batch,'existing_cases':current if missing else [c for c in out if c['requirement_id'] in ids],'categories':CATEGORIES,'risk':[r for r in p.get('risks',[]) if r['requirement_id'] in ids],'bug_patterns':p.get('bug_analysis',{}),'coverage':[r for r in p.get('coverage',{}).get('reviews',[]) if r['requirement_id'] in ids]},TestSuite)
        if any(c['requirement_id'] not in ids for c in result['test_cases']): raise ValueError('Invalid test requirement ID')
        out.extend({**c,'source':'AI Generated'} for c in result['test_cases']); gaps.extend(result['unresolved_coverage_gaps'])
    return out,gaps
