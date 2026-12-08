from schemas import Improvements
from services.ai_service import create_batches
import config

def improve(p,ask):
    notes=[]; replacements={}; req={r['requirement_id']:r for r in p['analysis']['requirements']}
    candidates=[c for c in p['cases'] if c.get('source')=='Existing' or c.get('assumptions') or not all(c.get(k) for k in ['test_steps','expected_result','test_data','preconditions'])]
    for batch in create_batches(candidates,config.IMPROVEMENT_BATCH_SIZE):
        # Existing and new cases can share a requirement ID. Match by case ID instead.
        fields=('test_case_id','requirement_id','module','feature','test_scenario','preconditions','test_steps','test_data','expected_result','priority','risk_level','test_types','automation_suitability','historical_bug_ids','assumptions')
        data=[{k:c.get(k) for k in fields} for c in batch]
        result=ask('Review each supplied case. Return exactly one item per original case_id, with an improved case or null if unchanged. Preserve test intent, requirement ID, assumptions, categories and historical references. Do not invent expected behavior. Flag uncertainty.',{'cases':data,'requirements':[req[i] for i in sorted({c['requirement_id'] for c in batch})]},Improvements)
        notes.extend(result['findings'])
        for c in batch:
            matches=[r for r in result['items'] if r['case_id']==c['test_case_id']]
            if len(matches)!=1:
                notes.append('Improvement review missing or ambiguous: '+c['test_case_id']); continue
            n=matches[0]['case']
            if n is None: continue
            if n['requirement_id']!=c['requirement_id'] or not set(c.get('test_types',[]))<=set(n['test_types']) or not set(c.get('historical_bug_ids',[]))<=set(n['historical_bug_ids']) or not set(c.get('assumptions',[]))<=set(n['assumptions']):
                notes.append('Improvement rejected: '+c['test_case_id']); continue
            replacements[c['test_case_id']]={**c,**n,'source':'AI Improved','original_design':c}
    return [replacements.get(c['test_case_id'],c) for c in p['cases']],notes
