import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).with_name('.env'))
PROJECT_NAME=os.getenv('APP_NAME = "QualiForge AI"')
GEMINI_API_KEY=os.getenv('GEMINI_API_KEY')
GEMINI_MODEL=os.getenv('GEMINI_MODEL','')
FALLBACK_MODELS=[x.strip() for x in os.getenv('GEMINI_FALLBACK_MODELS','').split(',') if x.strip()]
ANALYSIS_BATCH_SIZE=max(1,int(os.getenv('ANALYSIS_BATCH_SIZE','5')))
GENERATION_BATCH_SIZE=max(1,int(os.getenv('GENERATION_BATCH_SIZE','5')))
EVALUATION_BATCH_SIZE=max(1,int(os.getenv('EVALUATION_BATCH_SIZE','5')))
MAX_RETRIES=max(0,min(5,int(os.getenv('MAX_RETRIES','2'))))
MAX_IMPROVEMENT_CYCLES=max(1,min(3,int(os.getenv('MAX_IMPROVEMENT_CYCLES','2'))))
STORAGE=Path(__file__).parent/'storage'/'v5_projects'
STORAGE.mkdir(parents=True,exist_ok=True)

# Conservative local limits for a single running backend.
MAX_REQUESTS_PER_MINUTE=max(1,int(os.getenv('MAX_REQUESTS_PER_MINUTE','10')))
MAX_REQUESTS_PER_DAY=max(1,int(os.getenv('MAX_REQUESTS_PER_DAY','40')))
REQUEST_INTERVAL_SECONDS=max(0,float(os.getenv('REQUEST_INTERVAL_SECONDS','6')))

COVERAGE_BATCH_SIZE=max(1,min(10,int(os.getenv('COVERAGE_BATCH_SIZE','5'))))
IMPROVEMENT_BATCH_SIZE=max(1,min(10,int(os.getenv('IMPROVEMENT_BATCH_SIZE','5'))))
