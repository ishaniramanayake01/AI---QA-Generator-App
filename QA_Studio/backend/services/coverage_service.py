from schemas import Coverage
from services.prompts import CATEGORIES
from services.ai_service import create_batches
import config

def coverage(p,ask):
    reviews=[]; findings=[]
    for batch in create_batches(p['analysis']['requirements'],config.COVERAGE_BATCH_SIZE):
        ids={r['requirement_id'] for r in batch}
        cases=[c for c in p['cases'] if c['requirement_id'] in ids]
        # Do not send original execution records or nested previous designs.
        fields=('test_case_id','requirement_id','test_scenario','preconditions','test_steps','test_data','expected_result','test_types','assumptions')
        evidence=[{k:c.get(k) for k in fields} for c in cases]
        result=ask('Review every supplied requirement against all 22 categories. Return one review per requirement/category, exact IDs, short reason and supporting case IDs. Covered is estimated design evidence only. Use Unknown for insufficient evidence; justify Not Applicable.',{'requirements':batch,'cases':evidence,'categories':CATEGORIES},Coverage)
        findings.extend(result['findings'])
        for rid in sorted(ids):
            allowed={c['test_case_id'] for c in cases if c['requirement_id']==rid}
            for cat in CATEGORIES:
                matches=[r for r in result['reviews'] if r['requirement_id']==rid and r['category']==cat]
                r=matches[0] if len(matches)==1 else None
                if not r or r['status'] not in ['Covered','Partial','Missing','Unknown','Not Applicable'] or not set(r['case_ids'])<=allowed or (r['status'] in ['Covered','Partial'] and not r['case_ids']) or not r['reason'].strip():
                    r={'requirement_id':rid,'category':cat,'status':'Unknown','reason':'No valid AI assessment; QA review required','case_ids':[]}
                reviews.append(r)
    return {'reviews':reviews,'findings':findings,'scope':'Batched AI-estimated design coverage; Unknown is not covered'}
