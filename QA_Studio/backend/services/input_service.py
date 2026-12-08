import io
from pathlib import Path
import pandas as pd
from pypdf import PdfReader
from docx import Document
from fastapi import HTTPException

def read_document(filename,content):
    ext=Path(filename).suffix.lower()
    if ext=='.xlsx': return {n:f.to_dict('records') for n,f in pd.read_excel(io.BytesIO(content),sheet_name=None,dtype=str,keep_default_na=False).items()}
    if ext=='.csv': return {'CSV':pd.read_csv(io.BytesIO(content),dtype=str,keep_default_na=False).to_dict('records')}
    if ext=='.pdf': return '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(content)).pages)
    if ext=='.docx':
        d=Document(io.BytesIO(content)); return '\n'.join([p.text for p in d.paragraphs]+[' | '.join(c.text for c in r.cells) for t in d.tables for r in t.rows])
    if ext=='.txt': return content.decode('utf-8-sig')
    raise ValueError('Unsupported format')

def parse(file):
    raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,'Maximum 5 MB')
    try: data=read_document(file.filename or '',raw)
    except Exception: raise HTTPException(400,'Invalid document or unsupported format') from None
    req=[]; cases=[]
    if isinstance(data,str):
        if not data.strip(): raise HTTPException(400,'No extractable text')
        req=[{'source_ref':f'TEXT-{i//2500+1}','text':data[i:i+2500]} for i in range(0,len(data),2500)]
    else:
        for sheet,rows in data.items():
            if 'execution report' in sheet.lower(): continue
            for i,row in enumerate(rows,2):
                r={str(k).strip().lower():str(v) for k,v in row.items()}
                if not any(v.strip() for v in r.values()): continue
                ref=f'{sheet}:{i}'
                name=r.get('name') or r.get('test scenario') or r.get('test_scenario')
                if name and ('expected result' in r or 'expected_result' in r):
                    cases.append({'source_ref':ref,'original':row,'module':r.get('module',sheet),'feature':r.get('feature',name),'test_scenario':name,'preconditions':r.get('preconditions',r.get('description','')),'test_steps':(r.get('steps') or r.get('test steps') or '').splitlines(),'test_data':r.get('test data',''),'expected_result':r.get('expected result',r.get('expected_result','')),'priority':r.get('priority','Unreviewed'),'risk_level':'Unknown','test_types':['Unclassified'],'automation_suitability':'Unassessed','historical_bug_ids':[],'assumptions':[],'source':'Existing'})
                else: req.append({'source_ref':ref,'fields':row})
    if not req and not cases: raise HTTPException(400,'No usable rows')
    return req,cases,raw
