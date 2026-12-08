"""Read-only dashboard extensions; core V5 routes are retained."""
from main import app, load
import config

@app.get('/studio/projects')
def projects():
    result=[]
    for file in config.STORAGE.glob('*/project.json'):
        try:
            p=load(file.parent.name)
            result.append({'id':p['id'],'filename':p.get('filename','Untitled'),'complete':bool(p.get('complete')),'modified':file.stat().st_mtime})
        except (ValueError, KeyError, OSError): continue
    return sorted(result,key=lambda p:p['modified'],reverse=True)

@app.get('/studio/projects/{id}')
def project(id:str):
    p=load(id)
    keys=['analysis','bug_analysis','risks','cases','coverage','evaluation','missing','improved','complete']
    return {'id':p['id'],'filename':p.get('filename'),'stages':{k: k in p and (bool(p[k]) if k in ['complete','improved'] else True) for k in keys},'cases':p.get('cases',[]),'requirements':p.get('analysis',{}).get('requirements',[]),'evaluation':p.get('evaluation'),'coverage':p.get('coverage'),'gaps':p.get('gaps',[]),'has_bugs':bool(p.get('bugs'))}

