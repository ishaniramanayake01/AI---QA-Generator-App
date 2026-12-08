import json

def unique(cases):
    seen=set(); out=[]
    for c in cases:
        key=json.dumps([c.get(k) for k in ['requirement_id','module','feature','test_scenario','preconditions','test_steps','test_data','expected_result','test_types','assumptions','historical_bug_ids']],ensure_ascii=False,sort_keys=True)
        if key not in seen: seen.add(key); out.append(c)
    return out
