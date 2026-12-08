from schemas import Findings

def analyse_bugs(p,ask):
    if not p.get('bugs'): return {'status':'skipped','findings':[]}
    return {'status':'completed',**ask('Identify transferable defect patterns and preventive tests; distinguish unknown root causes.',p['bugs'],Findings)}
