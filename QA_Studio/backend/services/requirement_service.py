from schemas import Analysis
from services.ai_service import create_batches
from services.prompts import REQUIREMENT_ANALYSIS_PROMPT
from config import ANALYSIS_BATCH_SIZE

def analyse(p,ask):
    req=[]; unclear=[]
    for batch in create_batches(p['requirements_input'],ANALYSIS_BATCH_SIZE):
        a=ask(REQUIREMENT_ANALYSIS_PROMPT,batch,Analysis)
        refs={r['source_ref'] for r in batch}
        if any(r['source_ref'] not in refs for r in a['requirements']): raise ValueError('Invalid extracted source reference')
        req.extend(a['requirements']); unclear.extend(a['unclear_requirements'])
        missing=refs-{r['source_ref'] for r in a['requirements']}
        unclear.extend('No requirement extracted from '+r for r in sorted(missing))
    # Preserve existing test intents separately; never claim these are confirmed requirements.
    for c in p['existing']:
        req.append({'module':c['module'],'feature':c['feature'],'requirement':c['test_scenario']+' Expected: '+c['expected_result'],'source_ref':c['source_ref'],'confirmed':False})
    for i,r in enumerate(req,1): r['requirement_id']=f'REQ_{i:05d}'
    if not req: raise ValueError('No testable requirements extracted')
    return {'requirements':req,'unclear_requirements':unclear}
