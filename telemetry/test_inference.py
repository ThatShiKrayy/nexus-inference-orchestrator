import importlib.util, json, tempfile, unittest
from pathlib import Path
P=Path(__file__).parent
s=importlib.util.spec_from_file_location('engine', P/'inference-state.py'); e=importlib.util.module_from_spec(s); s.loader.exec_module(e)
I=json.loads((P/'infrastructure-intent.json').read_text())
def obs(primary='UP', standby='UP', resident=None):
    def ok(v): return {'ok':True,'value':v}
    d={'stats':ok({'m1max':{'status':primary,'act':'1','bck':'0'},'m4':{'status':standby,'act':'0','bck':'1'}}),'gateway_http':ok('0.40.18')}
    for n in I['nodes']:
        d[n+':installed']=ok(['qwen3.5:9b']); d[n+':resident']=ok(['qwen3.5:9b'] if n=='m1max' else resident or [])
    return d
class Tests(unittest.TestCase):
    def test_cold(self):
        a=e.evaluate(I,obs()); self.assertEqual(a['nodes']['m4']['state'],'cold_standby'); self.assertEqual(a['redundancy'],'available')
    def test_failover(self):
        a=e.evaluate(I,obs('MAINT')); self.assertEqual(a['expected_routing_target'],'standby'); self.assertEqual(a['redundancy'],'degraded')
    def test_missing(self):
        d=obs(); d['m4:installed']['value']=[]; self.assertEqual(e.evaluate(I,d)['redundancy'],'degraded')
    def test_unknown(self):
        d=obs(); d['stats']={'ok':False}; self.assertEqual(e.evaluate(I,d)['redundancy'],'unknown')
    def test_residency_unknown(self):
        d=obs(); d['m4:resident']={'ok':False}; self.assertEqual(e.evaluate(I,d)['nodes']['m4']['residency'],'unknown')
    def test_gateway_failure(self):
        d=obs(); d['gateway_http']={'ok':False}; self.assertEqual(e.evaluate(I,d)['availability'],'probe_failed')
    def test_ledger(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'db'; a=e.evaluate(I,obs()); e.ledger(p,a); e.ledger(p,a); e.ledger(p,e.evaluate(I,obs('MAINT')))
            with e.sqlite3.connect(p) as db: self.assertEqual(db.execute('select count(*) from events').fetchone()[0],2)
if __name__=='__main__': unittest.main()
