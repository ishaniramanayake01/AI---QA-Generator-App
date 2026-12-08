import json, hashlib, time, os, threading
from fastapi import HTTPException
import config
from services.prompts import BASE

_quota_lock=threading.Lock()

def reserve_request():
    # Count attempted outbound calls, including failures, across all local projects.
    # Rolling 24 hours is deliberately conservative; this is not Google's live quota.
    path=config.STORAGE/'request_budget.json'
    with _quota_lock:
        while True:
            now=time.time()
            try:
                history=json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
                history=[float(t) for t in history if float(t)>now-86400]
            except (OSError,ValueError,TypeError):
                raise HTTPException(503,'Cannot read local request budget; check storage') from None
            if len(history)>=config.MAX_REQUESTS_PER_DAY:
                raise HTTPException(429,{'message':'Local rolling 24-hour request budget reached','retry_after_seconds':max(1,int(min(history)+86400-now)+1)})
            recent=sorted(t for t in history if t>now-60)
            delay=max(0,config.REQUEST_INTERVAL_SECONDS-(now-max(history))) if history else 0
            if len(recent)>=config.MAX_REQUESTS_PER_MINUTE:
                delay=max(delay,recent[-config.MAX_REQUESTS_PER_MINUTE]+60-now+0.1)
            if delay>0:
                print(f'Local rate limiter: waiting {delay:.1f}s',flush=True)
                time.sleep(delay); continue
            history.append(now)
            tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(history),encoding='utf-8'); os.replace(tmp,path)
            print(f'Local request budget: {len(history)}/{config.MAX_REQUESTS_PER_DAY} in rolling 24h',flush=True)
            return

def create_batches(items,batch_size=5):
    for i in range(0,len(items),max(1,batch_size)): yield items[i:i+batch_size]

def ai(task,data,schema,cache):
    key=hashlib.sha256(json.dumps([task,data,schema.model_json_schema(),config.GEMINI_MODEL,config.FALLBACK_MODELS],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    target=cache/key
    if target.exists(): return schema.model_validate_json(target.read_text(encoding='utf-8')).model_dump()
    if not config.GEMINI_API_KEY or not config.GEMINI_MODEL: raise HTTPException(503,'Configure GEMINI_API_KEY and GEMINI_MODEL in .env')
    from google import genai
    from google.genai import types
    client=genai.Client(api_key=config.GEMINI_API_KEY)
    failures=[]
    payload=json.dumps(data,ensure_ascii=False)
    for model in dict.fromkeys([config.GEMINI_MODEL]+config.FALLBACK_MODELS):
        for attempt in range(config.MAX_RETRIES+1):
            reserve_request()
            try:
                print(f'AI {model} {schema.__name__} chars={len(payload)} attempt={attempt+1}',flush=True)
                response=client.models.generate_content(model=model,contents=payload,config=types.GenerateContentConfig(system_instruction=BASE+' '+task,response_mime_type='application/json',response_schema=schema))
                result=schema.model_validate_json(response.text)
                tmp=target.with_suffix('.tmp'); tmp.write_text(result.model_dump_json(),encoding='utf-8'); os.replace(tmp,target)
                return result.model_dump()
            except Exception as exc:
                code=getattr(exc,'code',None); failures.append({'model':model,'code':code,'type':type(exc).__name__})
                print(f'AI rejected: {model} code={code} type={type(exc).__name__}',flush=True)
                if code==429:
                    raise HTTPException(429,{'message':'Gemini quota/rate limit reached; check AI Studio before resuming same project','failures':failures}) from None
                if code in (401,403): raise HTTPException(502,{'message':'Check API access','failures':failures}) from None
                if code not in (429,500,502,503,504) or attempt==config.MAX_RETRIES: break
                time.sleep(min(16,2**(attempt+1)))
    raise HTTPException(502,{'message':'AI stage incomplete; retry same project to reuse cached responses','failures':failures})
