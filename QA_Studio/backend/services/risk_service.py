def level(score):
    return 'Critical' if score>=20 else 'High' if score>=12 else 'Medium' if score>=6 else 'Low'

def preliminary_risks(requirements):
    result=[]
    for r in requirements:
        text=' '.join(str(r.get(k,'')) for k in ('module','feature','requirement')).lower()
        high=any(x in text for x in ('login','password','permission','authentication','assessment','score','marks','submission','result','progress','security','payment','delete','ai question'))
        impact=5 if high else 3
        likelihood=3 # placeholder, not observed defect frequency
        result.append({'requirement_id':r['requirement_id'],'impact':impact,'likelihood':likelihood,'risk_level':level(impact*likelihood),'reason':'Keyword-based preliminary impact; likelihood is an unverified default of 3. QA must confirm.','status':'Estimated / local heuristic'})
    return result
