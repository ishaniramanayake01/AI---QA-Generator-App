import tempfile, unittest, uuid
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
import main, studio, config
from schemas import ProjectRequest

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=config.STORAGE; config.STORAGE=Path(self.tmp.name)
        self.id=str(uuid.uuid4()); main.folder(self.id).mkdir()
        self.p=dict(id=self.id,filename='sample.xlsx',analysis={'requirements':[],'unclear_requirements':[]},cases=[{'test_case_id':'TC_00001'}],existing=[],gaps=[],risks=[],bug_analysis={})
        main.save(self.p); self.req=ProjectRequest(project_id=self.id)
    def tearDown(self):
        config.STORAGE=self.old; self.tmp.cleanup()
    def test_routes(self):
        paths=studio.app.openapi()['paths']; self.assertEqual(len(paths),19)
        for route in ['/analyse-project-context','/discover-hidden-scenarios','/apply-discovery']: self.assertNotIn(route,paths)
        self.assertIn('/identify-missing',paths)
    def test_resume(self):
        with patch.object(main,'stage_coverage',side_effect=HTTPException(429,'quota')):
            r=main.generate_complete(self.req); self.assertEqual(r['failed_stage'],'coverage')
        self.assertEqual(main.load(self.id)['cases'],self.p['cases'])
        calls=[]
        def coverage(p,a): calls.append('coverage'); p['coverage']={}
        def evaluation(p,a): calls.append('evaluation'); p['evaluation']={}
        def missing(p,a): calls.append('missing'); p['missing']=[]
        def improve(p,a): calls.append('improve'); p['improved']=True; p.pop('coverage'); p.pop('evaluation'); p.pop('missing')
        with patch.object(main,'stage_coverage',coverage),patch.object(main,'stage_evaluation',evaluation),patch.object(main,'stage_missing',missing),patch.object(main,'stage_improve',improve):
            r=main.generate_complete(self.req)
        self.assertEqual(r['status'],'completed'); self.assertEqual(calls,['coverage','evaluation','missing','improve','coverage','evaluation'])
    def test_saved_project(self):
        self.p.update(project_context={},discovery={},discovery_applied=True)
        main.save(self.p); result=studio.project(self.id)
        self.assertEqual(result['cases'],self.p['cases']); self.assertNotIn('discovery',result); self.assertNotIn('project_context',result['stages'])
if __name__=='__main__': unittest.main()
