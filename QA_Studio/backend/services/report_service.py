import io,json
import pandas as pd
from fastapi.responses import StreamingResponse
from openpyxl.styles import Font,PatternFill,Alignment
MIME='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
def export(sheets,filename):
    out=io.BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        for name,rows in sheets.items():
            rows=[{k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows]
            pd.DataFrame(rows or [{'Status':'No records'}]).to_excel(w,sheet_name=name,index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value,str): c.data_type='s'
                    c.alignment=Alignment(vertical='top',wrap_text=True)
                    if c.row==1: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='17365D')
            for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(65,max(16,max(len(str(c.value or '')) for c in col)+2))
    out.seek(0)
    return StreamingResponse(out,media_type=MIME,headers={'Content-Disposition':f'attachment; filename={filename}'})
def test_rows(p):
    return [{'Test Case ID':c['test_case_id'],'Requirement ID':c['requirement_id'],'Module':c['module'],'Feature':c['feature'],'Name':c['test_scenario'],'Preconditions':c['preconditions'],'Steps':'\n'.join(f'{i}. {s}' for i,s in enumerate(c['test_steps'],1)),'Test Data':c['test_data'],'Expected Result':c['expected_result'],'Priority':c['priority'],'Risk Level':c['risk_level'],'Test Types':', '.join(c['test_types']),'Automation Suitability':c['automation_suitability'],'Source':c['source'],'Historical Bug IDs':c.get('historical_bug_ids',[]),'Assumptions':c.get('assumptions',[]),'Actual Result':'','Test Status':'Not Executed','Review Status':'Pending QA Review','Bug ID':'','Comments':''} for c in p['cases']]
def trace(p):
    return [{**r,'case_ids':[c['test_case_id'] for c in p['cases'] if c['requirement_id']==r['requirement_id']]} for r in p['analysis']['requirements']]
