"""Regressions for the player-facing turn protocol and genuine v1 ledger shape."""
import concurrent.futures
import copy
import json
import unittest
from unittest.mock import patch

import save_engine as engine
import test_save_engine as baseline


class TurnTests(unittest.TestCase):
    def setUp(self):
        self.fixture = baseline.EngineTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.path = self.fixture.p
        self.choice = engine.select(self.path, 0, 'd0', 'B')
        self.details = {'causes': ['offer'], 'outcome': 'GM_ONLY', 'perceived': 'Kau melipat surat.'}

    def finish(self, changes=None):
        return engine.finish(self.path, self.choice, changes or {}, self.details)

    def roll(self):
        return engine.roll(self.path, 0, 'journey', self.fixture.plan(), self.choice)

    def test_letter_button_same_intent(self):
        self.assertEqual(engine.view(self.path, 'scene')['options'][1], self.choice)
        self.assertEqual(engine.begin(self.path, self.choice)['status'], 'ready')

    def test_resume_after_response_lost(self):
        self.roll()
        first = self.finish()
        self.assertEqual(engine.begin(self.path, self.choice)['scene'], first['scene'])
        self.assertEqual(self.finish()['scene'], first['scene'])
        self.assertEqual(engine.audit(self.path)['revision'], 1)

    def test_duplicate_concurrent_click(self):
        with concurrent.futures.ThreadPoolExecutor(2) as workers:
            results = list(workers.map(lambda _: self.finish(), range(2)))
        self.assertEqual({r['status'] for r in results}, {'committed', 'already_committed'})
        self.assertEqual(results[0]['scene'], results[1]['scene'])

    def test_receipt_keeps_original_scene(self):
        original = self.finish({'decision': {'id':'d1', 'options':[{'id':'wait','action':'Tunggu.'}]}})
        second = engine.select(self.path, 1, 'd1', 'a')
        engine.finish(self.path, second, {}, {**self.details, 'perceived': 'Hari berganti.'})
        self.assertEqual(engine.begin(self.path, self.choice)['scene'], original['scene'])
        self.assertEqual(engine.view(self.path, 'scene')['text'], 'Hari berganti.')

    def test_different_draft_cannot_replace_receipt(self):
        self.finish()
        with self.assertRaises(engine.SaveError):
            self.finish({'status': 'ended'})
        with self.assertRaises(engine.SaveError):
            engine.begin(self.path, {**self.choice, 'action': 'A different choice'})

    def test_invalid_ui_cannot_roll(self):
        wrong = copy.deepcopy(self.choice)
        wrong['ui_action']['option_id'] = 'no'
        with self.assertRaises(engine.SaveError):
            engine.roll(self.path, 0, 'journey', self.fixture.plan(), wrong)
        self.assertEqual(engine.audit(self.path)['pending_roll_count'], 0)

    def test_unrelated_action_cannot_consume_draw_even_via_old_commit(self):
        self.roll()
        other = engine.select(self.path, 0, 'd0', 'a')
        with self.assertRaises(engine.SaveError):
            engine.begin(self.path, other)
        with self.assertRaises(engine.SaveError):
            engine.finish(self.path, other, {}, self.details)
        with self.assertRaises(engine.SaveError):
            self.fixture.commit()
        self.assertEqual(engine.context(self.path)['pending_intent'], self.choice)

    def test_admin_preserves_decision_draw_and_time(self):
        first = self.roll()
        scene = engine.view(self.path, 'scene')
        engine.settings(self.path, {'density': 'compact'})
        engine.view(self.path, 'journal')
        self.assertEqual(scene, engine.view(self.path, 'scene'))
        self.assertEqual(first, self.roll())
        self.finish()
        self.assertEqual(engine.context(self.path)['preferences']['density'], 'compact')

    def test_backup_carries_pending_intent_and_settings(self):
        self.roll()
        engine.settings(self.path, {'pace': 'cepat'})
        archive = self.fixture.root / 'backup.zip'
        restored = self.fixture.root / 'restored'
        engine.export(self.path, archive)
        engine.import_save(archive, restored)
        self.assertEqual(engine.context(self.path), engine.context(restored))
        engine.finish(restored, self.choice, {}, self.details)
        self.assertEqual(engine.audit(restored)['revision'], 1)

    def test_real_legacy_record_needs_explicit_adoption(self):
        # v1.0 wrote a roll_plan without a turn owner.
        with engine.locked(self.path) as p:
            info = engine.inspect(p)
            engine.append(p, info, {'type': 'roll_plan', 'revision': 0,
                                    'event_id': 'journey', 'plan': self.fixture.plan()})
        locked = engine.context(self.path)['pending_rolls']
        archive = self.fixture.root / 'old.zip'
        restored = self.fixture.root / 'old'
        engine.export(self.path, archive)
        engine.import_save(archive, restored)
        with self.assertRaises(engine.SaveError):
            engine.finish(restored, self.choice, {}, self.details)
        engine.adopt(restored, self.choice)
        self.assertEqual(engine.begin(restored, self.choice)['pending_rolls'], locked)
        engine.finish(restored, self.choice, {}, self.details)
        self.assertEqual(engine.audit(restored)['pending_roll_count'], 0)

    def test_public_views_exclude_objective_facts_and_unopened_content(self):
        document = {'title': 'Surat', 'exterior': 'Cap pos Tegal', 'text': 'INK_SECRET',
                    'read': False, 'motive': 'GM_ONLY'}
        new = self.finish({'knowledge': {'documents': {'letter': document},
                                         'people': {'n': {'name': 'Heinrich', 'motive': 'GM_ONLY'}}},
                           'established': {'letter': 'GM_ONLY'}})
        for section in ('scene', 'journal', 'people', 'documents', 'world'):
            encoded = json.dumps(engine.view(self.path, section))
            self.assertNotIn('GM_ONLY', encoded)
            self.assertNotIn('INK_SECRET', encoded)
        self.assertNotIn('GM_ONLY', json.dumps(new))
        other = {'action_id':'open', 'action':'Buka surat.', 'revision':1, 'campaign_id':'hl-test'}
        engine.finish(self.path, other, {'knowledge': {'documents': {'letter': {**document, 'read': True}}}},
                      {**self.details, 'perceived':'Kau membuka amplop.'})
        self.assertIn('INK_SECRET', str(engine.view(self.path, 'documents', 'letter')))

    def test_uncast_archive_does_not_expand_context(self):
        archive = {f'person-{i}': {'name': 'Lama', 'known': 'x' * 128} for i in range(100)}
        self.finish({'knowledge': {'people': archive}, 'focus': {'people': ['n']}})
        packet = engine.context(self.path)
        self.assertLess(len(engine.packed(packet)), 2000)
        self.assertEqual(set(packet['characters']), {'n', 'p'})
        self.assertNotIn('person-99', str(packet))

    def test_skip_includes_upcoming_deadline(self):
        self.finish({'opportunities':{'job':{'status':'active','due':'1964-06-01'}}})
        self.assertNotIn('job', engine.context(self.path)['opportunities'])
        self.assertIn('job', engine.context(self.path, until='1964-06-01')['opportunities'])

    def test_patch_preserves_other_archive_entries(self):
        self.finish({'knowledge': {'world': {'a': {'title': 'Pasar'}}}})
        engine.finish(self.path, {'action_id':'walk','action':'Lanjut','revision':1,'campaign_id':'hl-test'},
                      {'knowledge': {'world': {'b': {'title': 'Pelabuhan'}}}}, self.details)
        self.assertEqual({r['title'] for r in engine.view(self.path, 'world')['entries']}, {'Pasar', 'Pelabuhan'})

    def test_render_uses_only_current_public_choices(self):
        output = self.fixture.root / 'choices.html'
        engine.render(self.path, 0, output)
        self.assertIn('HL_ACTION', output.read_text())
        self.assertNotIn('Father died', output.read_text())
        self.finish()
        with self.assertRaises(engine.SaveError):
            engine.render(self.path, 0, self.fixture.root / 'stale.html')
        with self.assertRaises(engine.SaveError):
            engine.select(self.path, 0, 'd0', 'a')

    def test_begin_with_context_reads_once_and_replays_receipt(self):
        expected = engine.context(self.path, ['n'], '1964-05-01')
        with patch.object(engine, 'inspect', wraps=engine.inspect) as inspect:
            result = engine.begin(self.path, self.choice, True, ['n'], '1964-05-01')
            inspect.assert_called_once()
        self.assertEqual(result['context'], expected)
        self.assertNotIn('context', engine.begin(self.path, self.choice))
        self.roll()
        self.assertEqual(engine.begin(self.path, self.choice, True)['context']['pending_intent'], self.choice)
        saved = self.finish()
        replay = engine.begin(self.path, self.choice, True)
        self.assertEqual(replay, {'status': 'already_committed', 'scene': saved['scene']})

    def test_decision_notes_cards_and_density_preserve_intent(self):
        decision = {'id': 'pay', 'options': [{'id': 'check', 'action': 'Periksa salinan.',
                    'public_note': 'Tutup <tengah hari>.'}],
                    'public_refs': [{'section': 'documents', 'id': 'list'},
                                    {'section': 'people', 'id': 'missing'}]}
        document = {'title': 'Daftar', 'exterior': 'Cap biru', 'text': 'HIDDEN', 'read': False}
        saved = self.finish({'decision': decision, 'knowledge': {'documents': {'list': document}}})
        public = saved['scene']
        self.assertEqual(public['cards'], [{'section': 'documents', 'title': 'Daftar', 'exterior': 'Cap biru'}])
        self.assertEqual(engine.select(self.path, 1, 'pay', 'a'), public['options'][0])
        self.assertNotIn('public_note', str(public['options']))
        for density, expanded in [('normal', True), ('ringkas', False)]:
            engine.settings(self.path, {'density': density})
            output = self.fixture.root / (density + '.html')
            engine.render(self.path, 1, output)
            markup = output.read_text()
            self.assertEqual('<details open>' in markup, expanded)
            self.assertIn('Tutup &lt;tengah hari&gt;', markup)
            self.assertNotIn('HIDDEN', markup)
            self.assertEqual(engine.view(self.path, 'scene'), public)
        self.assertEqual(engine.begin(self.path, self.choice)['scene'], public)

    def test_letter_retry_only_recovers_the_committed_option(self):
        original = self.finish()['scene']
        recovered = engine.select(self.path, 0, 'd0', 'b', replay=True)
        self.assertEqual(engine.begin(self.path, recovered)['scene'], original)
        for decision, letter in [('d0', 'a'), ('unknown', 'b')]:
            with self.assertRaises(engine.SaveError):
                engine.select(self.path, 0, decision, letter, replay=True)
        with self.assertRaises(engine.SaveError):
            engine.select(self.path, 0, 'd0', 'b')
