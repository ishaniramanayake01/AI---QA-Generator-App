import json,uuid,os,threading
from fastapi import FastAPI,File,UploadFile,HTTPException,Form
from schemas import ProjectRequest,Risks
import config
from services.ai_service import ai,create_batches
from services.input_service import parse,read_document
from services.requirement_service import analyse as analyse_service
from services.bug_service import analyse_bugs
from services.risk_service import level, preliminary_risks
from services.generation_service import generate as generate_service
from services.duplicate_service import unique
from services.coverage_service import coverage
from services.evaluation_service import evaluate as evaluate_service
from services.improvement_service import improve as improve_service
from services.report_service import export,test_rows,trace
app=FastAPI(title="QualiForge AI",
    description="AI-Powered Quality Engineering Platform",version='5.2.1')
lock=threading.RLock()

def folder(id):
    try: return config.STORAGE/str(uuid.UUID(id))
    except ValueError: raise HTTPException(404,'Invalid project ID') from None

def load(id,*required):
    f=folder(id)/'project.json'
    if not f.exists(): raise HTTPException(404,'Project not found')
    p=json.loads(f.read_text(encoding='utf-8'))
    for k in required:
        if k not in p: raise HTTPException(409,'Complete '+k+' first')
    return p

def save(p):
    f=folder(p['id'])/'project.json'; tmp=f.with_suffix('.tmp'); tmp.write_text(json.dumps(p,ensure_ascii=False),encoding='utf-8'); os.replace(tmp,f)

def ask_for(p):
    cache=folder(p['id'])/'cache'; cache.mkdir(exist_ok=True)
    return lambda task,data,schema: ai(task,data,schema,cache)

def invalidate(p,*keys):
    for k in keys: p.pop(k,None)
    p.pop('complete',None)

def set_cases(p,cases):
    p['cases']=unique(cases)
    for i,c in enumerate(p['cases'],1): c['test_case_id']=f'TC_{i:05d}'
    invalidate(p,'coverage','evaluation','missing')

def run(req,fn,*required):
    with lock:
        p=load(req.project_id,*required)
        try: result=fn(p,ask_for(p)); save(p); return result
        except ValueError as exc: raise HTTPException(502,str(exc)) from None

@app.get('/health',tags=['System'])
def health(): return {'status':'running','version':'5.2.1','api_key_configured':bool(config.GEMINI_API_KEY),'model':config.GEMINI_MODEL}

@app.post('/upload',tags=['Input'])
def upload(file:UploadFile=File(...)):
    requirements,existing,raw=parse(file); id=str(uuid.uuid4()); d=folder(id); d.mkdir(); (d/'original_upload').write_bytes(raw)
    p={'id':id,'filename':file.filename,'requirements_input':requirements,'existing':existing,'bugs':[],'gaps':[]}; save(p)
    return {'project_id':id,'requirement_rows':len(requirements),'existing_cases':len(existing),'status':'uploaded'}

@app.post('/upload-requirements',tags=['Input'])
def upload_requirements(project_id:str=Form(...),file:UploadFile=File(...)):
    with lock:
        p=load(project_id); requirements,existing,raw=parse(file)
        if not requirements or existing: raise HTTPException(400,'Upload a requirements document, not test cases')
        (folder(project_id)/'requirements_upload').write_bytes(raw); p['requirements_input']=requirements
        invalidate(p,'analysis','cases','risks','coverage','evaluation','missing','initial_evaluation','improved'); save(p)
        return {'status':'attached','requirement_rows':len(requirements)}

@app.post('/upload-bugs',tags=['Input'])
def upload_bugs(project_id:str=Form(...),file:UploadFile=File(...)):
    with lock:
        p=load(project_id); raw=file.file.read(5*1024*1024+1)
        if len(raw)>5*1024*1024: raise HTTPException(413,'Maximum 5 MB')
        try: p['bugs']=read_document(file.filename or '',raw)
        except Exception: raise HTTPException(400,'Invalid bug document') from None
        (folder(project_id)/'bugs_upload').write_bytes(raw); invalidate(p,'bug_analysis','cases','coverage','evaluation','missing','initial_evaluation','improved'); save(p); return {'status':'attached'}

def stage_analysis(p,ask):
    p['analysis']=analyse_service(p,ask); invalidate(p,'cases','risks','coverage','evaluation','missing','initial_evaluation','improved'); return p['analysis']
@app.post('/analyse-requirements',tags=['Analysis'])
def analyse(req:ProjectRequest): return run(req,stage_analysis)

def stage_bugs(p,ask):
    p['bug_analysis']=analyse_bugs(p,ask); return p['bug_analysis']
@app.post('/analyse-bug-patterns',tags=['Analysis'])
def bugs(req:ProjectRequest): return run(req,stage_bugs)

def stage_risks(p,ask):
    risks=preliminary_risks(p['analysis']['requirements'])
    p['risks']=risks; invalidate(p,'evaluation'); return {'risks':risks}
@app.post('/analyse-risks',tags=['Analysis'])
def risks(req:ProjectRequest): return run(req,stage_risks,'analysis')

def stage_generate(p,ask):
    cases,gaps=generate_service(p,ask)
    if not cases: raise ValueError('No test cases generated')
    set_cases(p,cases); p['gaps']=gaps; invalidate(p,'initial_evaluation','improved'); return {'total':len(p['cases']),'test_cases':p['cases'],'gaps':gaps}
@app.post('/generate-testcases',tags=['Generation'])
def generate(req:ProjectRequest): return run(req,stage_generate,'analysis')

def stage_dedup(p,ask):
    before=len(p['cases']); after=unique(p['cases'])
    if len(after)!=before: set_cases(p,after)
    return {'before':before,'after':len(after),'removed':before-len(after)}
@app.post('/remove-duplicates',tags=['Quality'])
def remove_duplicates(req:ProjectRequest): return run(req,stage_dedup,'cases')

def stage_coverage(p,ask):
    p['coverage']=coverage(p,ask); invalidate(p,'evaluation'); return p['coverage']
@app.post('/check-coverage',tags=['Quality'])
def check_coverage(req:ProjectRequest): return run(req,stage_coverage,'analysis','cases')

def stage_evaluation(p,ask):
    p['evaluation']=evaluate_service(p,ask); p.setdefault('initial_evaluation',p['evaluation']); return p['evaluation']
@app.post('/evaluate-testcases',tags=['Quality'])
def evaluate(req:ProjectRequest): return run(req,stage_evaluation,'analysis','cases')

def stage_missing(p,ask):
    extra,gaps=generate_service(p,ask,True); p['missing']=unique(p['cases']+extra)[len(unique(p['cases'])):]; p['gaps']=list(dict.fromkeys(p.get('gaps',[])+gaps))
    return {'missing_count':len(p['missing']),'missing_cases':p['missing'],'gaps':gaps}
@app.post('/identify-missing',tags=['Quality'])
def identify_missing(req:ProjectRequest): return run(req,stage_missing,'analysis','cases')

def stage_improve(p,ask):
    # Stage changes committed only when the entire improvement succeeds.
    p['cases']=unique(p['cases']+p['missing']);
    for i,c in enumerate(p['cases'],1): c['test_case_id']=f'TC_{i:05d}'
    cases,notes=improve_service(p,ask); set_cases(p,cases); p['gaps'].extend(notes); p['improved']=True
    return {'total':len(p['cases']),'notes':notes,'next_step':'Recheck coverage and evaluation'}
@app.post('/improve-testcases',tags=['Generation'])
def improve(req:ProjectRequest): return run(req,stage_improve,'analysis','cases','evaluation','missing')

@app.post('/generate-complete',tags=['Generation'])
def generate_complete(req:ProjectRequest):
    with lock:
        p=load(req.project_id); ask=ask_for(p)
        if p.get('complete'):
            return {'status':'completed','project_id':p['id'],'total':len(p['cases']),'evaluation':p['evaluation']}
        stages=[('analysis',stage_analysis),('bug_analysis',stage_bugs),('risks',stage_risks),('cases',stage_generate),('coverage',stage_coverage),('evaluation',stage_evaluation),('missing',stage_missing),('improved',stage_improve),('coverage',stage_coverage),('evaluation',stage_evaluation)]
        if p.get('improved'): stages=[('coverage',stage_coverage),('evaluation',stage_evaluation)]
        for key,fn in stages:
            if key in p: continue
            print(f'Workflow stage: {key}',flush=True)
            try: fn(p,ask); save(p); print(f'Stage completed: {key}',flush=True)
            except (HTTPException,ValueError) as exc:
                return {'status':'incomplete','failed_stage':key,'project_id':p['id'],'error':exc.detail if isinstance(exc,HTTPException) else str(exc),'next_step':'Retry generate-complete with same project ID'}
        p['complete']=True; save(p)
        return {'status':'completed','project_id':p['id'],'total':len(p['cases']),'evaluation':p['evaluation'],'downloads':[f'/download/{p["id"]}',f'/report/{p["id"]}',f'/coverage-report/{p["id"]}'],'release_status':'Not assessed; execute tests and obtain QA approval'}

@app.get('/download/{id}',tags=['Reports'])
def download(id:str):
    p=load(id,'cases'); return export({'Test Cases':test_rows(p),'Original Cases':[c['original'] for c in p['existing']],'Original Designs':[{'case_id':c['test_case_id'],'design':c['original_design']} for c in p['cases'] if 'original_design' in c]},'Final_Test_Cases.xlsx')
@app.get('/report/{id}',tags=['Reports'])
def report(id:str):
    p=load(id,'evaluation','cases','analysis'); e=p['evaluation']; initial=p.get('initial_evaluation',{})
    return export({'Summary':[{'Metric':k,'Value':v} for k,v in {'Project ID':id,'Cases':len(p['cases']),'Initial score':initial.get('overall_score'),'Final score':e['overall_score'],'Assessed weight':e['assessed_weight'],'Scope':e['scope'],'Execution':'Not executed','Not assessed':e['not_assessed']}.items()],'Quality Scores':[{'Criterion':k,'Initial':initial.get('scores',{}).get(k),'Final':v,'Status':'Not assessed' if v is None else 'Estimated'} for k,v in e['scores'].items()],'Requirement Coverage':trace(p),'Findings':[{'Finding':x} for x in e['findings']+p['analysis']['unclear_requirements']+p['gaps']],'Local Checks':[e['local_checks']]},'Final_QA_Evaluation_Report.xlsx')
@app.get('/coverage-report/{id}',tags=['Reports'])
def coverage_report(id:str):
    p=load(id,'coverage','cases','analysis'); return export({'Category Coverage':p['coverage']['reviews'],'Traceability':trace(p),'Risks':p.get('risks',[]),'Historical Patterns':[{'Finding':x} for x in p.get('bug_analysis',{}).get('findings',[])],'Remaining Gaps':[{'Finding':x} for x in p['gaps']+p['analysis']['unclear_requirements']+p['coverage']['findings']]},'Test_Coverage_Report.xlsx')
