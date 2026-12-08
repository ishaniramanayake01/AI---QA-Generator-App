from pydantic import BaseModel, Field
class ProjectRequest(BaseModel):
    project_id:str
class Requirement(BaseModel):
    module:str
    feature:str
    requirement:str
    source_ref:str
    confirmed:bool
class Analysis(BaseModel):
    requirements:list[Requirement]
    unclear_requirements:list[str]
class TestCase(BaseModel):
    requirement_id:str
    module:str
    feature:str
    test_scenario:str
    preconditions:str
    test_steps:list[str]
    test_data:str
    expected_result:str
    priority:str
    risk_level:str
    test_types:list[str]
    automation_suitability:str
    historical_bug_ids:list[str]=Field(default_factory=list)
    assumptions:list[str]=Field(default_factory=list)
class TestSuite(BaseModel):
    test_cases:list[TestCase]
    unresolved_coverage_gaps:list[str]
class Findings(BaseModel):
    findings:list[str]
class Risk(BaseModel):
    requirement_id:str
    impact:int=Field(ge=1,le=5)
    likelihood:int=Field(ge=1,le=5)
    reason:str
class Risks(BaseModel):
    risks:list[Risk]
class Review(BaseModel):
    functional_accuracy:int=Field(ge=0,le=100)
    expected_result_quality:int=Field(ge=0,le=100)
    step_clarity:int=Field(ge=0,le=100)
    test_data_quality:int=Field(ge=0,le=100)
    maintainability:int=Field(ge=0,le=100)
    findings:list[str]
class CategoryReview(BaseModel):
    requirement_id:str
    category:str
    status:str
    reason:str
    case_ids:list[str]
class Coverage(BaseModel):
    reviews:list[CategoryReview]
    findings:list[str]

class ImprovementItem(BaseModel):
    case_id:str
    case:TestCase | None
class Improvements(BaseModel):
    items:list[ImprovementItem]
    findings:list[str]
