from schemas import Review
from services.ai_service import create_batches
from config import EVALUATION_BATCH_SIZE
WEIGHTS={'requirement_coverage':15,'functional_accuracy':10,'negative_testing_coverage':10,'boundary_edge_coverage':10,'historical_defect_coverage':10,'expected_result_quality':10,'end_to_end_coverage':10,'step_clarity':5,'test_data_quality':5,'cross_module_coverage':5,'risk_based_coverage':5,'maintainability':5}

def evaluate(p,ask):
    cases=p['cases']; req={r['requirement_id']:r for r in p['analysis']['requirements']}; scores={k:None for k in WEIGHTS}; findings=[]
    fields=['functional_accuracy','expected_result_quality','step_clarity','test_data_quality','maintainability']; sums={k:0 for k in fields}
    for batch in create_batches(cases,EVALUATION_BATCH_SIZE):
        r=ask('Evaluate five design quality criteria 0-100 with specific findings. Do not infer actual execution or verified business accuracy.',{'cases':[{k:v for k,v in c.items() if k not in ('original','original_design')} for c in batch],'requirements':[req[i] for i in sorted({c['requirement_id'] for c in batch})]},Review)
        for k in fields: sums[k]+=r[k]*len(batch)
        findings.extend(r['findings'])
    for k in fields: scores[k]=round(sums[k]/len(cases),2)
    confirmed={k for k,r in req.items() if r['confirmed']}; referenced={c['requirement_id'] for c in cases}
    if confirmed: scores['requirement_coverage']=round(100*len(confirmed&referenced)/len(confirmed),2)
    if not confirmed: scores['functional_accuracy']=None
    reviews=p.get('coverage',{}).get('reviews',[])
    def category_score(cats):
        rows=[r for r in reviews if r['category'] in cats and r['status']!='Not Applicable']
        if not rows or any(r['status']=='Unknown' for r in rows): return None
        return round(100*sum(1 if r['status']=='Covered' else .5 if r['status']=='Partial' else 0 for r in rows)/len(rows),2)
    for k,cats in [('negative_testing_coverage',['Negative']),('boundary_edge_coverage',['Boundary','Edge']),('end_to_end_coverage',['End-to-end']),('cross_module_coverage',['Integration'])]: scores[k]=category_score(cats)
    high={r['requirement_id'] for r in p.get('risks',[]) if r.get('risk_level') in ['High','Critical']}
    if high: scores['risk_based_coverage']=round(100*len(high&referenced)/len(high),2)
    # Historical coverage is unassessed until bug IDs and mapping have been verified.
    weight=sum(WEIGHTS[k] for k,v in scores.items() if v is not None)
    return {'scores':scores,'overall_score':round(sum(WEIGHTS[k]*v for k,v in scores.items() if v is not None)/weight,2) if weight else None,'assessed_weight':weight,'not_assessed':[k for k,v in scores.items() if v is None],'findings':findings,'local_checks':{'total_cases':len(cases),'missing_steps':sum(not any(s.strip() for s in c['test_steps']) for c in cases),'missing_expected':sum(not c['expected_result'].strip() for c in cases),'missing_data':sum(not c['test_data'].strip() for c in cases)},'scope':'Estimated design quality; requirement reference coverage is not full behavioral coverage'}
