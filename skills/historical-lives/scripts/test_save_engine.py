import copy, json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import save_engine as e

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.p=self.root/'campaign'
        self.canon=self.root/'canon.md'; self.canon.write_text('Alternate 1964. A city. A mentor.'); self.draft=self.root/'draft.json'
        s={k:{} for k in e.MAPS}; s.update(campaign_id='hl-test',revision=0,date='1964-01-01T09:00:00',status='active',player_id='p',characters={'p':{'name':'Emil','born':'1934-01-01','died':None},'n':{'name':'Heinrich','born':'1933-01-01','died':None}},established={'a':'Father died in 1960'},opportunities={'job':{'status':'active'}},decision={'id':'d0','options':[{'id':'a','action':'Accept'},{'id':'b','action':'Decline'}]})
        self.draft.write_text(json.dumps(s)); e.init(self.p,self.canon,self.draft)
    def state(self): return e.load(self.p)['state']
    def next(self,**changes):
        s=self.state(); s['revision']+=1; s['decision']=None; s.update(changes); return s
    def event(self,**changes):
        v={'action_id':'a1','action':'Decline','causes':['job offer'],'outcome':'Offer declined','perceived':'You declined the offer'}; v.update(changes); return v
    def commit(self,s=None,event=None):
        s=self.next() if s is None else s; return e.commit(self.p,s['revision']-1,s,event or self.event())
    def plan(self): return {'basis':'Exposed to winter journey','interval':'1964-01-02 travel','weights':{'none':980,'jackpot':10,'disaster':10},'outcomes':{'none':'No unusual event','jackpot':'Meet a recruiter','disaster':'Road accident'}}
    def action(self,**changes):
        a={'campaign_id':'hl-test','revision':0,'decision_id':'d0','option_id':'b','action':'Decline'}; a.update(changes); return a
    def reject(self,fn,*args):
        with self.assertRaises((e.SaveError,ValueError,FileExistsError)): fn(*args)
    def roll(self, path, rev, event_id, plan):
        intent = {'campaign_id':'hl-test', 'revision':rev, 'action_id':'a1', 'action':'Decline'}
        return e.roll(path, rev, event_id, plan, intent)
    def test_init(self): self.assertEqual(self.state()['revision'],0); self.assertEqual(e.audit(self.p)['status'],'ok')
    def test_seed_generated(self): self.assertEqual(len(e.read_json(self.p/'STATE.json')['seed']),64); self.assertNotIn('seed',self.state())
    def test_init_no_overwrite(self): self.reject(e.init,self.p,self.canon,self.draft)
    def test_seed_not_supplied(self):
        s=self.state(); s['seed']='0'*64; self.draft.write_text(json.dumps(s)); self.reject(e.init,self.root/'other',self.canon,self.draft)
    def test_commit(self): self.commit(); self.assertEqual(self.state()['revision'],1)
    def test_stale(self): self.commit(); self.reject(e.commit,self.p,0,self.next(),self.event(action_id='new'))
    def test_duplicate_action(self): self.commit(); self.reject(self.commit,self.next(),self.event())
    def test_wrong_campaign_state(self): self.reject(self.commit,self.next(campaign_id='other'))
    def test_wrong_player(self): self.reject(self.commit,self.next(player_id='n'))
    def test_seed_immutable(self): self.reject(self.commit,self.next(seed='0'*64))
    def test_time_backward(self): self.reject(self.commit,self.next(date='1963-01-01T00:00:00'))
    def test_wrong_revision_increment(self): self.reject(e.commit,self.p,0,self.next(revision=2),self.event())
    def test_date_invalid(self): self.reject(self.commit,self.next(date='1964-02-30T09:00:00'))
    def test_same_time_dialogue(self): self.commit(); self.assertEqual(self.state()['date'],'1964-01-01T09:00:00')
    def test_long_skip(self): self.commit(self.next(date='1994-01-01T09:00:00')); self.assertEqual(self.state()['date'][:4],'1994')
    def test_age_validation(self):
        s=self.next(); s['characters']['p']['age']=29; self.reject(self.commit,s)
    def test_birth_immutable(self):
        s=self.next(); s['characters']['n']['born']='1930-01-01'; self.reject(self.commit,s)
    def test_future_birth(self):
        s=self.next(); s['characters']['n']['born']='1999-01-01'; self.reject(self.commit,s)
    def test_character_not_deleted(self):
        s=self.next(); del s['characters']['n']; self.reject(self.commit,s)
    def test_death_valid(self):
        s=self.next(date='1964-02-01T00:00:00'); s['characters']['n']['died']='1964-01-30'; self.commit(s); self.assertEqual(self.state()['characters']['n']['died'],'1964-01-30')
    def test_no_resurrection(self):
        s=self.next(); s['characters']['n']['died']='1964-01-01'; self.commit(s); s=self.next(); s['characters']['n']['died']=None; self.reject(self.commit,s,self.event(action_id='a2'))
    def test_no_retroactive_death(self):
        s=self.next(); s['characters']['n']['died']='1963-12-31'; self.reject(self.commit,s)
    def test_player_death_requires_end(self):
        s=self.next(); s['characters']['p']['died']='1964-01-01'; self.reject(self.commit,s)
    def test_permadeath(self):
        s=self.next(status='ended'); s['characters']['p']['died']='1964-01-01'; self.commit(s); self.reject(self.commit,self.next(status='active'),self.event(action_id='a2'))
    def test_ended_no_decision(self): self.reject(self.commit,self.next(status='ended',decision=self.state()['decision']))
    def test_fact_immutable(self): self.reject(self.commit,self.next(established={'a':'Father alive'}))
    def test_fact_no_delete(self): self.reject(self.commit,self.next(established={}))
    def test_fact_add(self): self.commit(self.next(established={'a':'Father died in 1960','b':'Correction: address corrected'}))
    def test_expired_no_reopen(self):
        self.commit(self.next(opportunities={'job':{'status':'expired'}})); self.reject(self.commit,self.next(opportunities={'job':{'status':'active'}}),self.event(action_id='a2'))
    def test_ui_valid(self): self.assertEqual(e.check_action(self.p,self.action())['option']['id'],'b')
    def test_ui_wrong_campaign(self): self.reject(e.check_action,self.p,self.action(campaign_id='wrong'))
    def test_ui_wrong_revision(self): self.reject(e.check_action,self.p,self.action(revision=99))
    def test_ui_wrong_decision(self): self.reject(e.check_action,self.p,self.action(decision_id='fake'))
    def test_ui_wrong_option(self): self.reject(e.check_action,self.p,self.action(option_id='fake'))
    def test_ui_changed_literal(self): self.reject(e.check_action,self.p,self.action(action='Become president'))
    def test_ui_commit(self): self.commit(event=self.event(ui_action=self.action())); self.reject(e.check_action,self.p,self.action())
    def test_ui_mismatch_commit(self): self.reject(self.commit,self.next(),self.event(action='Accept',ui_action=self.action()))
    def test_ui_decision_reuse(self): self.reject(self.commit,self.next(decision=self.state()['decision']))
    def test_ui_duplicate_option(self):
        self.reject(self.commit,self.next(decision={'id':'new','options':[{'id':'a','action':'Yes'},{'id':'a','action':'No'}]}))
    def test_roll_persists(self):
        r=self.roll(self.p,0,'journey',self.plan()); self.assertEqual(e.load(self.p)['pending_rolls'],[r]); self.assertEqual(self.state()['revision'],0)
    def test_roll_idempotent(self): self.assertEqual(self.roll(self.p,0,'journey',self.plan()),self.roll(self.p,0,'journey',self.plan()))
    def test_roll_no_changed_plan(self):
        self.roll(self.p,0,'journey',self.plan()); q=self.plan(); q['weights']['jackpot']=1000; self.reject(self.roll,self.p,0,'journey',q)
    def test_roll_no_reuse_across_revs(self):
        self.roll(self.p,0,'journey',self.plan()); self.commit(); self.reject(self.roll,self.p,1,'journey',self.plan())
    def test_roll_invalid(self):
        for w in ({'x':-1,'y':2},{'x':0,'y':0},{'x':1,'y':0},{'x':1.5,'y':1},{'x':True,'y':1}):
            q=self.plan(); q['weights']=w; self.reject(self.roll,self.p,0,'journey',q)
    def test_roll_committed_auto(self):
        r=self.roll(self.p,0,'journey',self.plan()); self.commit(); self.assertEqual(e.history(self.p,'journey',8)['events'][0]['rolls'],[r]); self.assertEqual(e.load(self.p)['pending_rolls'],[])
    def test_roll_outcome_lock(self):
        self.roll(self.p,0,'journey',self.plan()); q=self.plan(); q['outcomes']['disaster']='Nothing bad'; self.reject(self.roll,self.p,0,'journey',q)
    def test_roll_missing_outcome(self):
        q=self.plan(); del q['outcomes']['disaster']; self.reject(self.roll,self.p,0,'journey',q)
    def test_ui_changed_parameters(self): self.reject(e.check_action,self.p,self.action(parameters={'amount':999}))
    def test_roll_stale(self): self.commit(); self.reject(self.roll,self.p,0,'journey',self.plan())
    def test_roll_lock_before_draw(self):
        real=e.draw
        def guarded(*args):
            self.assertIn('roll_plan',(self.p/'EVENTS.jsonl').read_text()); return real(*args)
        with patch.object(e,'draw',guarded): self.roll(self.p,0,'journey',self.plan())
    def test_controlled_rare_draws(self):
        # Deterministic fixed fixture seeds; test reachability, not empirical rarity.
        results={e.draw(f'{i:064x}',0,'journey',self.plan()) for i in range(2048)}; self.assertEqual(results,{'none','jackpot','disaster'})
    def test_roll_distinct_intervals(self):
        a=self.roll(self.p,0,'journey-1',self.plan()); q=self.plan(); q['interval']='1965-02-01 travel'; b=self.roll(self.p,0,'journey-2',q); self.assertEqual(e.load(self.p)['pending_rolls'],[a,b])
    def test_cache_recovery(self):
        self.commit(); (self.p/'STATE.json').write_text('broken'); self.assertFalse(e.load(self.p)['cache_ok']); self.assertEqual(e.audit(self.p,True)['status'],'ok'); self.assertEqual(self.state()['revision'],1)
    def test_missing_cache(self):
        (self.p/'STATE.json').unlink(); self.assertEqual(e.audit(self.p)['status'],'cache_recovery_needed'); e.audit(self.p,True); self.assertTrue((self.p/'STATE.json').exists())
    def test_canon_tamper(self):
        (self.p/'CANON.md').write_text('rewritten'); self.reject(e.audit,self.p)
    def test_ledger_tamper(self):
        l=self.p/'EVENTS.jsonl'; l.write_bytes(l.read_bytes().replace(b'Emil',b'Hans')); self.reject(e.audit,self.p)
    def test_truncated_ledger(self):
        l=self.p/'EVENTS.jsonl'; l.write_bytes(l.read_bytes()[:-1]); self.reject(e.audit,self.p)
    def test_export_import(self):
        self.commit(); z=self.root/'backup.zip'; e.export(self.p,z); d=self.root/'restored'; e.import_save(z,d); self.assertEqual(e.load(d)['state'],self.state())
    def test_export_pending_roll(self):
        r=self.roll(self.p,0,'journey',self.plan()); z=self.root/'b.zip'; e.export(self.p,z); d=self.root/'restored'; e.import_save(z,d); self.assertEqual(self.roll(d,0,'journey',self.plan()),r)
    def test_export_no_overwrite(self):
        z=self.root/'b.zip'; z.write_text('keep'); self.reject(e.export,self.p,z); self.assertEqual(z.read_text(),'keep')
    def test_import_path_traversal(self):
        z=self.root/'b.zip';
        with zipfile.ZipFile(z,'w') as f: f.writestr('../escape','bad')
        self.reject(e.import_save,z,self.root/'new'); self.assertFalse((self.root/'escape').exists())
    def test_import_no_overwrite(self):
        z=self.root/'b.zip'; e.export(self.p,z); self.reject(e.import_save,z,self.p)
    def test_history_filtered(self):
        self.commit(); self.assertEqual(len(e.history(self.p,'declined',1)['events']),1); self.assertEqual(e.history(self.p,'unrelated',8)['events'],[])
    def test_failed_commit_unchanged(self):
        before=(self.p/'EVENTS.jsonl').read_bytes(); self.reject(self.commit,self.next(revision=9)); self.assertEqual((self.p/'EVENTS.jsonl').read_bytes(),before)
    def test_failed_cache_write_is_committed(self):
        real=e.atomic; s=self.next()
        def failure(path,data):
            if path.name=='STATE.json': raise OSError('simulated disk error')
            return real(path,data)
        with patch.object(e,'atomic',failure): self.assertIn('warning',self.commit(s))
        self.assertEqual(self.state()['revision'],1); self.assertEqual(e.audit(self.p,True)['status'],'ok')
    def test_cli_load(self):
        p=subprocess.run([sys.executable,str(Path(e.__file__)),'load',str(self.p)],capture_output=True,text=True); self.assertEqual(p.returncode,0); self.assertEqual(json.loads(p.stdout)['state']['revision'],0)
    def test_cli_invalid(self):
        p=subprocess.run([sys.executable,str(Path(e.__file__)),'load',str(self.root/'missing')],capture_output=True,text=True); self.assertEqual(p.returncode,1); self.assertEqual(json.loads(p.stdout)['status'],'error')
    def test_campaign_50_turns(self):
        for i in range(50):
            s=self.next(date=f'{1964+i:04d}-01-01T09:00:00'); s['decision']={'id':f'd{i+1}','options':[{'id':'a','action':'Continue'}]}; self.commit(s,self.event(action_id=f'turn-{i}',action='Continue'))
        self.assertEqual(self.state()['revision'],50); self.assertEqual(e.audit(self.p)['status'],'ok')

if __name__=='__main__': unittest.main()
