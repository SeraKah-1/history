#!/usr/bin/env python3
"""Historical Lives local save ledger. Standard library only; one writer per directory."""
import argparse, html, contextlib, datetime as dt, fcntl, hashlib, hmac, json, os, re, secrets, sys, tempfile, zipfile
from pathlib import Path

FILES = ('CANON.md','STATE.json','EVENTS.jsonl')
MAX_ARCHIVE = 128 * 1024 * 1024
MAPS = ('characters','established','developments','arcs','commitments','opportunities','knowledge','preferences','presentation')
FINAL = {'resolved','closed','cancelled','expired'}
ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$')

class SaveError(Exception): pass

def require(ok, msg):
    if not ok: raise SaveError(msg)

def identifier(x): return isinstance(x,str) and bool(ID.fullmatch(x))
def obj(x): return isinstance(x,dict)
def integer(x): return type(x) is int
def nonblank(x): return isinstance(x,str) and bool(x.strip())
def packed(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def digest(x): return hashlib.sha256(x).hexdigest()
def reject_duplicates(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate JSON key: '+k); d[k]=v
    return d

def loads(x): return json.loads(x,object_pairs_hook=reject_duplicates,parse_constant=lambda v: (_ for _ in ()).throw(SaveError('invalid JSON constant')))
def read_json(p): return loads(Path(p).read_bytes())
def date(x):
    require(isinstance(x,str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',x)),'invalid date format')
    return dt.date.fromisoformat(x)
def timestamp(x):
    require(isinstance(x,str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',x)),'invalid fictional timestamp')
    return dt.datetime.fromisoformat(x)

def atomic(path,data):
    path=Path(path); fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
        dfd=os.open(path.parent,os.O_RDONLY)
        try: os.fsync(dfd)
        finally: os.close(dfd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

@contextlib.contextmanager
def locked(path):
    path=Path(path); require(path.is_dir(),'campaign directory unavailable')
    with open(path/'.lock','a+b') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        yield path


def validate_state(s,old=None):
    require(obj(s),'state must be object')
    require(identifier(s.get('campaign_id')),'invalid campaign ID')
    require(integer(s.get('revision')) and s['revision']>=0,'invalid revision')
    require(isinstance(s.get('seed'),str) and bool(re.fullmatch('[0-9a-f]{64}',s['seed'])),'invalid seed')
    now=timestamp(s.get('date'))
    require(s.get('status') in ('active','ended'),'invalid campaign status')
    for field in MAPS: require(obj(s.get(field)),field+' must be object')
    focus = s.get('focus', {})
    require(obj(focus) and set(focus) <= {'people','established','developments','arcs','commitments','opportunities'},
            'invalid scene focus')
    require(all(isinstance(ids, list) and all(identifier(k) for k in ids) for ids in focus.values()),
            'focus must list record IDs')
    chars=s['characters']; pid=s.get('player_id')
    require(identifier(pid) and pid in chars,'player missing')
    for cid,c in chars.items():
        require(identifier(cid) and obj(c) and nonblank(c.get('name')),'invalid character')
        born=date(c.get('born')); require(born<=now.date(),'character not yet born')
        require('died' in c,'character missing died field')
        if c['died'] is not None: require(born<=date(c['died'])<=now.date(),'invalid death date')
        if 'age' in c:
            endpoint=date(c['died']) if c['died'] else now.date()
            age=endpoint.year-born.year-((endpoint.month,endpoint.day)<(born.month,born.day))
            require(integer(c['age']) and c['age']==age,'inconsistent character age')
    if chars[pid]['died'] is not None: require(s['status']=='ended','dead player requires ended campaign')
    require('decision' in s,'missing decision')
    d=s['decision']
    if d is not None:
        require(s['status']=='active' and obj(d) and identifier(d.get('id')),'invalid active decision')
        opts=d.get('options'); require(isinstance(opts,list) and 1<=len(opts)<=20,'invalid option list')
        seen=set()
        for o in opts:
            require(obj(o) and identifier(o.get('id')) and nonblank(o.get('action')),'invalid option')
            require(o['id'] not in seen,'duplicate option ID'); seen.add(o['id'])
            require(obj(o.get('parameters',{})),'invalid option parameters')
    if old is None: require(s['revision']==0,'initial revision must be zero'); return
    require(old['status']=='active','campaign ended')
    for k in ('campaign_id','seed','player_id'): require(s[k]==old[k],k+' cannot change')
    require(s['revision']==old['revision']+1,'next revision must increment once')
    require(now>=timestamp(old['date']),'fictional time cannot go backward')
    for cid,c in old['characters'].items():
        require(cid in chars,'cannot delete character')
        require(chars[cid]['born']==c['born'],'birth date cannot change')
        if c['died'] is not None: require(chars[cid]['died']==c['died'],'cannot revive or change death date')
        elif chars[cid]['died'] is not None:
            require(date(chars[cid]['died'])>=timestamp(old['date']).date(),'retroactive death of known living character')
    for k,v in old['established'].items(): require(k in s['established'] and s['established'][k]==v,'established fact changed: '+k)
    for field in ('developments','arcs','opportunities','commitments'):
        for k,v in old[field].items():
            if obj(v) and v.get('status') in FINAL:
                n=s[field].get(k); require(obj(n) and n.get('status')==v['status'],'final record reopened/deleted: '+k)


def validate_plan(plan):
    require(obj(plan) and set(plan)=={'basis','interval','weights','outcomes'},'plan needs basis, interval, weights, outcomes')
    require(nonblank(plan['basis']) and nonblank(plan['interval']),'plan basis/interval missing')
    w=plan['weights']; require(obj(w) and 2<=len(w)<=20,'need 2–20 outcomes')
    require(all(identifier(k) and integer(v) and 0<=v<=10**9 for k,v in w.items()),'weights must be nonnegative integers')
    require(0<sum(w.values())<=10**10 and sum(v>0 for v in w.values())>=2,'invalid distribution')
    outcomes=plan['outcomes']; require(obj(outcomes) and set(outcomes)==set(w) and all(nonblank(v) for v in outcomes.values()),'each weight needs a precommitted outcome description')

def draw(seed, rev, event_id, plan):
    # Rejection sampling avoids modulo bias; no random state to reset.
    total=sum(plan['weights'].values()); limit=(1<<256)//total*total; i=0
    while True:
        msg=packed([rev,event_id,plan,i]); n=int.from_bytes(hmac.digest(bytes.fromhex(seed),msg,'sha256'),'big')
        if n<limit: break
        i+=1
    ticket=n%total; cursor=0
    for key,w in sorted(plan['weights'].items()):
        cursor+=w
        if ticket<cursor: return key
    raise AssertionError('unreachable')


def record(body,prev):
    r={'prev':prev,**body}; return {**r,'hash':digest(packed(r))}

def ledger_bytes(records): return b''.join(packed(r)+b'\n' for r in records)

def verify_action(s,a):
    require(obj(a),'action must be object')
    require(a.get('campaign_id')==s['campaign_id'],'wrong campaign')
    require(integer(a.get('revision')) and a['revision']==s['revision'],'stale revision')
    d=s['decision']; require(s['status']=='active' and d is not None,'no active decision')
    require(a.get('decision_id')==d['id'],'wrong decision')
    matches=[o for o in d['options'] if o['id']==a.get('option_id')]
    require(len(matches)==1 and a.get('action')==matches[0]['action'],'option missing or action changed')
    require(packed(a.get('parameters',{}))==packed(matches[0].get('parameters',{})),'option parameters changed')
    return matches[0]

def validate_event(event):
    require(obj(event) and identifier(event.get('action_id')) and nonblank(event.get('action')),'invalid action event')
    require(isinstance(event.get('causes'),list) and all(nonblank(c) for c in event['causes']),'causes must be string list')
    for k in ('outcome','perceived'): require(nonblank(event.get(k)) or obj(event.get(k)),k+' missing')

def event_intent(state, event):
    intent = {key: event[key] for key in ('action_id', 'action')}
    intent.update(campaign_id=state['campaign_id'], revision=state['revision'])
    if 'ui_action' in event:
        intent['ui_action'] = event['ui_action']
    return intent


def validate_intent(state, intent):
    require(obj(intent) and set(intent) in (
        {'campaign_id', 'revision', 'action_id', 'action'},
        {'campaign_id', 'revision', 'action_id', 'action', 'ui_action'}
    ), 'invalid turn intent')
    require(state['status'] == 'active', 'campaign ended')
    require(intent['campaign_id'] == state['campaign_id'], 'wrong campaign')
    require(integer(intent['revision']) and intent['revision'] == state['revision'], 'stale revision')
    require(identifier(intent['action_id']) and nonblank(intent['action']), 'missing action')
    if 'ui_action' in intent:
        choice = verify_action(state, intent['ui_action'])
        require(intent['action'] == choice['action'], 'event action mismatch')
    return intent


def validate_settings(values):
    require(obj(values) and values and set(values) <= {'density', 'pace', 'themes', 'language'},
            'unknown or empty settings')
    require(all(nonblank(v) for v in values.values()), 'settings must be text')


def settings(path, values):
    validate_settings(values)
    with locked(path) as p:
        info = inspect(p)
        state = info['state']
        updated = {**state['preferences'], **values}
        if updated != state['preferences']:
            result = append(p, info, {'type': 'settings', 'revision': state['revision'], 'values': values},
                            {**state, 'preferences': updated})
            if 'warning' in result:
                return result
        return {'preferences': updated, 'revision': state['revision']}


def adopt(path, intent):
    """Bind an interrupted v1.0 draw after recovering its original action."""
    with locked(path) as p:
        info = inspect(p)
        validate_intent(info['state'], intent)
        require(intent['action_id'] not in info['actions'], 'action already committed')
        require(info['pending'], 'no pending fate')
        if info['owner'] is None:
            append(p, info, {'type': 'adopt', 'revision': intent['revision'], 'intent': intent})
        else:
            require(info['owner'] == intent, 'another action owns pending fate')
        return {'status': 'bound', 'pending_rolls': list(info['pending'].values())}


def text_fields(record, keys):
    if not obj(record):
        return {}
    return {key: record[key] for key in keys if nonblank(record.get(key))}


def choice_intent(state, option):
    ui = {'campaign_id': state['campaign_id'], 'revision': state['revision'],
          'decision_id': state['decision']['id'], 'option_id': option['id'], 'action': option['action']}
    if option.get('parameters'):
        ui['parameters'] = option['parameters']
    return {**{k: ui[k] for k in ('campaign_id', 'revision', 'action')},
            'action_id': 'choice-' + digest(packed(ui))[:32], 'ui_action': ui}


def select(path, revision, decision, letter, replay=False):
    with locked(path) as p:
        info = inspect(p)
        state = info['state']
        historical = revision != state['revision']
        if historical and replay:
            state = next((record['state'] for record in reversed(info['records'])
                          if record['type'] in ('init', 'commit') and record['revision'] == revision), state)
        require(state['revision'] == revision and state['decision'] and
                state['decision']['id'] == decision, 'stale choice')
        require(isinstance(letter, str) and re.fullmatch('[A-Ta-t]', letter), 'invalid letter')
        index = ord(letter.upper()) - ord('A')
        options = state['decision']['options']
        require(index < len(options), 'option unavailable')
        intent = choice_intent(state, options[index])
        if historical:
            receipt = info['receipts'].get(intent['action_id'])
            require(receipt and receipt[0] == intent, 'stale choice')
        return intent


def scene_text(state, event):
    presentation = state['presentation']
    perceived = (event or {}).get('perceived')
    if obj(perceived):
        perceived = perceived.get('text')
    return perceived if nonblank(perceived) else next(
        (presentation[k] for k in ('scene', 'recap') if nonblank(presentation.get(k))), '')


PUBLIC_FIELDS = {'people': ('name', 'relationship', 'last_seen', 'known'),
                 'world': ('title', 'text'), 'documents': ('title', 'exterior')}


def archive_fields(section, value):
    public = text_fields(value, PUBLIC_FIELDS[section])
    if section == 'documents' and obj(value) and value.get('read') is True:
        public.update(text_fields(value, ('text',)))
    return public


def scene(state, event=None):
    visible = text_fields(state['presentation'], ('chapter', 'location'))
    visible['text'] = scene_text(state, event)
    decision = state['decision']
    if decision:
        notes = {o['id']: o['public_note'] for o in decision['options'] if nonblank(o.get('public_note'))}
        if notes:
            visible['choice_notes'] = notes
        refs = decision.get('public_refs')
        cards = []
        references = refs[:3] if isinstance(refs, list) else []
        for ref in references:
            if not obj(ref) or not identifier(ref.get('id')) or not identifier(ref.get('section')):
                continue
            if ref['section'] not in PUBLIC_FIELDS:
                continue
            section = ref['section']
            archive = state['knowledge'].get(section)
            fields = archive_fields(section, archive.get(ref['id'])) if obj(archive) else {}
            if fields:
                cards.append({'section': section, **fields})
        if cards:
            visible['cards'] = cards
    return {**visible, 'campaign_id': state['campaign_id'], 'revision': state['revision'],
            'date': state['date'], 'status': state['status'],
            'decision_id': decision['id'] if decision else None,
            'options': [choice_intent(state, o) for o in decision['options']] if decision else []}


def latest_event(info):
    return next((record['event'] for record in reversed(info['records'])
                  if record['type'] == 'commit'), None)


def current_scene(info):
    return scene(info['state'], latest_event(info))


def view(path, section, item_id=None, limit=12):
    require(1 <= limit <= 100, 'limit must be 1–100')
    with locked(path) as p:
        info = inspect(p)
        state = info['state']
        if section == 'scene':
            return current_scene(info)
        if section == 'journal':
            entries = []
            for r in reversed(info['records']):
                if r['type'] != 'commit':
                    continue
                perceived = r['event']['perceived']
                summary = perceived if isinstance(perceived, str) else perceived.get('text')
                if nonblank(summary):
                    entries.append({'date': r['state']['date'], 'text': summary})
                if len(entries) == limit:
                    break
            return {'entries': entries[::-1]}
        require(section in PUBLIC_FIELDS, 'unknown player view')
        known = state['knowledge'].get(section, {})
        require(obj(known), 'invalid player archive')
        # Old campaigns may only have a player-facing "known" string on each person.
        if section == 'people':
            known = {**{k: text_fields(v, ('name', 'known')) for k, v in state['characters'].items()
                        if nonblank(v.get('known'))}, **known}
        if item_id:
            require(item_id in known, 'entry unavailable')
        entries = []
        for key, value in ([(item_id, known[item_id])] if item_id else list(known.items())[-limit:]):
            public = archive_fields(section, value)
            if public:
                entries.append({'id': key, **public})
        return {'entries': entries}


def context(path, people=(), until=None):
    with locked(path) as p:
        info = inspect(p)
        return context_packet(info, people, until)


def context_packet(info, people, until):
    s = info['state']
    end = date(until) if until else timestamp(s['date']).date()
    require(not until or end >= timestamp(s['date']).date(), 'horizon before current date')
    focus = s.get('focus', {})
    ids = set(focus.get('people', [])) | set(people) | {s['player_id']}
    packet = {k: s[k] for k in ('campaign_id', 'revision', 'date', 'player_id', 'decision', 'status', 'preferences')}
    packet['scene'] = scene_text(s, latest_event(info))
    packet['characters'] = {k: s['characters'][k] for k in sorted(ids) if k in s['characters']}
    packet['location'] = s['presentation'].get('location')
    for field in ('established', 'developments', 'arcs', 'commitments', 'opportunities'):
        visible = {}
        for key, value in s[field].items():
            due = value.get('due') if obj(value) else None
            if key in focus.get(field, []) or (nonblank(due) and due <= end.isoformat()
                                               and value.get('status') not in FINAL):
                visible[key] = value
        packet[field] = visible
    packet['pending_intent'] = info['owner']
    packet['pending_rolls'] = list(info['pending'].values())
    return packet


def turn_status(info, intent):
    require(obj(intent) and identifier(intent.get('action_id')), 'invalid action ID')
    receipt = info['receipts'].get(intent['action_id'])
    if receipt:
        saved_intent, record = receipt
        require(packed(saved_intent) == packed(intent), 'action ID reused with different input')
        return {'status': 'already_committed', 'scene': scene(record['state'], record['event'])}
    validate_intent(info['state'], intent)
    require(not info['pending'] or info['owner'] == intent, 'pending fate belongs to another turn or needs adoption')
    return {'status': 'ready', 'pending_rolls': list(info['pending'].values())}


def begin(path, intent, with_context=False, people=(), until=None):
    with locked(path) as p:
        info = inspect(p)
        result = turn_status(info, intent)
        if with_context and result['status'] == 'ready':
            result['context'] = context_packet(info, people, until)
        return result


def apply_changes(state, changes):
    require(obj(changes) and set(changes) <= (set(MAPS) - {'preferences'}) | {'status', 'date', 'decision', 'focus'},
            'unsupported state change')
    updated = dict(state, revision=state['revision'] + 1, decision=None)
    for key, value in changes.items():
        if key in MAPS:
            require(obj(value), 'map edits require entries')
            entries = {**state[key], **value}
            if key == 'knowledge':
                for section in ('people', 'world', 'documents'):
                    if section in value:
                        require(obj(value[section]), 'archive changes must contain entries')
                        previous = state[key].get(section, {})
                        require(obj(previous), 'legacy archive requires explicit conversion')
                        entries[section] = {**previous, **value[section]}
            updated[key] = entries
        else:
            updated[key] = value
    return updated


def finish(path, intent, changes, details):
    require(obj(details) and set(details) == {'causes', 'outcome', 'perceived'} and nonblank(details['perceived']),
            'finish requires causes, outcome and player-facing scene text')
    with locked(path) as p:
        info = inspect(p)
        status = turn_status(info, intent)
        fingerprint = digest(packed([changes, details]))
        if status['status'] == 'already_committed':
            saved_event = info['receipts'][intent['action_id']][1]['event']
            require(saved_event.get('draft_hash') == fingerprint, 'different draft for committed action')
            return status
        event = {k: v for k, v in intent.items() if k not in ('campaign_id', 'revision')}
        event.update(details, draft_hash=fingerprint)
        validate_event(event)
        updated = apply_changes(info['state'], changes)
        updated['presentation'] = {**updated['presentation'], 'scene': details['perceived']}
        result = commit_locked(p, info, updated, event)
        return {**result, 'scene': scene(updated, event)}


def render(path, revision, output):
    """Write a standalone ChatGPT inline fragment using only the player projection."""
    with locked(path) as p:
        info = inspect(p)
        public = current_scene(info)
        density = info['state']['preferences'].get('density')
    compact = density in ('compact', 'ringkas', 'padat')
    require(public['revision'] == revision, 'scene changed before rendering')
    destination = Path(output)
    require(destination.suffix == '.html' and not destination.resolve().is_relative_to(Path(path).resolve()),
            'write a new HTML fragment outside the save')
    root_id = 'hl-' + secrets.token_hex(10)
    parts = [f'<section lang="id" aria-label="Pilihan tindakan" id="{root_id}">']
    parts.append(f"""<style>
#{root_id} .hl-row {{margin-block:.4em}}
#{root_id} button {{font:inherit;text-align:start;min-height:44px;max-width:100%;
  padding:.45em .8em;border:1px solid currentColor;border-radius:.4em;color:inherit;
  background:transparent;cursor:pointer;overflow-wrap:anywhere}}
#{root_id} button:focus-visible {{outline:3px solid currentColor;outline-offset:2px}}
#{root_id} details {{margin-inline-start:.8em}}
</style>""")
    for card in public.get('cards', []):
        section = card['section']
        fallback = {'people': 'Tokoh', 'world': 'Kabar', 'documents': 'Dokumen'}[section]
        heading = card.get('name') or card.get('title') or fallback
        parts.append(f'<details><summary>{html.escape(heading)}</summary>')
        for key, value in card.items():
            if key not in ('section', 'name', 'title'):
                parts.append(f'<p>{html.escape(value)}</p>')
        parts.append('</details>')
    for index, intent in enumerate(public['options']):
        label = html.escape(f"{chr(65 + index)}. {intent['action']}")
        payload = html.escape(packed(intent).decode(), quote=True)
        parts.append(f'<div class="hl-row"><button type="button" hidden data-turn="{payload}">{label}</button>')
        parts.append(f'<span class="hl-text">{label}</span>')
        note = public.get('choice_notes', {}).get(intent['ui_action']['option_id'])
        if note:
            expanded = '' if compact else ' open'
            parts.append(f'<details{expanded}><summary>Pertimbangan {chr(65 + index)}</summary><p>{html.escape(note)}</p></details>')
        parts.append('</div>')
    if public['status'] == 'active':
        hint = 'Balas dengan huruf atau tulis tindakan sendiri.' if public['options'] else 'Tulis tindakanmu di chat.'
        parts.append(f'<p>{hint}</p>')
    parts.append(f'<p aria-live="polite"></p><script>(() => {{ const panel = document.getElementById("{root_id}");')
    parts.append("""
  const choices = [...panel.querySelectorAll('button')];
  const status = panel.querySelector('[aria-live]');
  if (typeof window.openai?.sendFollowUpMessage !== 'function') return;
  panel.querySelectorAll('.hl-text').forEach(text => { text.hidden = true; });
  for (const button of choices) {
    button.hidden = false;
    button.addEventListener('click', async () => {
      if (button.disabled) return;
      choices.forEach(choice => { choice.disabled = true; });
      status.textContent = 'Mengirim pilihan…';
      try {
        await window.openai.sendFollowUpMessage({
          prompt: 'HL_ACTION ' + button.dataset.turn,
          title: button.textContent.slice(0, 250)
        });
        status.textContent = 'Pilihan terkirim. Jika adegan belum muncul, balas dengan huruf yang sama.';
      } catch {
        status.textContent = 'Pilihan belum terkirim. Balas dengan huruf pilihan.';
        choices.forEach(choice => { choice.disabled = false; });
      }
    });
  }
})();
</script></section>""")
    fragment = '\n'.join(parts)
    with destination.open('x', encoding='utf-8') as f:
        f.write(fragment)
    return {'path': str(destination), 'revision': public['revision']}


def inspect(p):
    canon=(p/'CANON.md').read_bytes(); require(bool(canon.strip()),'empty canon'); canon.decode('utf-8')
    data=(p/'EVENTS.jsonl').read_bytes(); require(data.endswith(b'\n'),'truncated ledger')
    records=[]; prev='0'*64; state=None; pending={}; rolls_seen=set(); actions=set(); decisions=set()
    owner = None
    receipts = {}
    canon_hash = digest(canon)
    for raw in data.splitlines():
        r=loads(raw); require(obj(r),'invalid journal record')
        unsigned={k:v for k,v in r.items() if k!='hash'}
        require(r.get('prev')==prev and r.get('hash')==digest(packed(unsigned)),'ledger hash mismatch')
        require(r.get('canon_hash')==canon_hash,'canon changed')
        kind=r.get('type')
        if state is None:
            require(kind=='init' and r.get('revision')==0,'missing initial record')
            state=r['state']; validate_state(state)
            if state['decision']: decisions.add(state['decision']['id'])
        elif kind == 'settings':
            require(r['revision'] == state['revision'], 'settings revision mismatch')
            validate_settings(r['values'])
            state = {**state, 'preferences': {**state['preferences'], **r['values']}}
        elif kind == 'adopt':
            require(pending and owner is None, 'no unbound legacy roll')
            owner = validate_intent(state, r['intent'])
            require(r['revision'] == state['revision'], 'adoption revision mismatch')
        elif kind=='roll_plan':
            if 'intent' in r:
                intent = validate_intent(state, r['intent'])
                require(not pending or intent == owner, 'another action owns pending fate')
                owner = intent
            else:
                require(owner is None, 'unbound roll in an active turn')
            require(state['status']=='active' and r['revision']==state['revision'],'roll revision invalid')
            key=r['event_id']; require(identifier(key) and key not in rolls_seen,'roll ID already used')
            validate_plan(r['plan']); rolls_seen.add(key)
            pending[key]={'event_id':key,'plan':r['plan'],'result':draw(state['seed'],state['revision'],key,r['plan'])}
        elif kind=='commit':
            n=r['state']; event=r['event']; validate_event(event)
            require(r['revision']==n['revision'],'record revision mismatch')
            validate_state(n,state)
            require(event['action_id'] not in actions,'duplicate action ID'); actions.add(event['action_id'])
            if 'ui_action' in event:
                verify_action(state,event['ui_action']); require(event['action']==event['ui_action']['action'],'event action mismatch')
            require(r['rolls']==list(pending.values()),'pending roll mismatch')
            if owner is not None:
                require(event_intent(state, event) == owner, 'action does not own pending fate')
            receipts[event['action_id']] = (event_intent(state, event), r)
            owner = None
            pending={}
            if n['decision']:
                did=n['decision']['id']; require(did not in decisions,'decision ID reused'); decisions.add(did)
            state=n
        else: raise SaveError('unexpected record type')
        prev=r['hash']; records.append(r)
    require(state is not None,'empty ledger')
    return {'canon':canon,'records':records,'state':state,'pending':pending,'owner':owner,'receipts':receipts,'rolls_seen':rolls_seen,'actions':actions,'decisions':decisions,'head':prev}


def append(p, info, body, state=None):
    r=record({'canon_hash':digest(info['canon']),**body},info['head'])
    atomic(p/'EVENTS.jsonl',ledger_bytes(info['records']+[r]))
    if state is not None:
        try: atomic(p/'STATE.json',packed(state)+b'\n')
        except OSError: return {'status':'committed','warning':'cache write failed; recover from journal','revision':state['revision']}
    return {'status':'committed','revision':body['revision']}

def cache_matches(p,info):
    try: return read_json(p/'STATE.json')==info['state']
    except (OSError,ValueError,SaveError): return False


def init(path,canon_path,state_path):
    p=Path(path); canon=Path(canon_path).read_bytes(); require(bool(canon.strip()),'empty canon'); canon.decode('utf-8')
    s=read_json(state_path); require(obj(s),'state must be object'); require('seed' not in s,'initial seed is generated by engine'); s['seed']=secrets.token_hex(32); validate_state(s)
    p.mkdir(parents=True,exist_ok=False)
    atomic(p/'CANON.md',canon)
    r=record({'type':'init','revision':0,'canon_hash':digest(canon),'state':s},'0'*64)
    atomic(p/'EVENTS.jsonl',ledger_bytes([r])); atomic(p/'STATE.json',packed(s)+b'\n')
    return {'status':'initialized','campaign_id':s['campaign_id'],'revision':0}

def load(path):
    with locked(path) as p:
        info=inspect(p); visible={k:v for k,v in info['state'].items() if k!='seed'}; return {'state':visible,'canon':info['canon'].decode(),'pending_rolls':list(info['pending'].values()),'cache_ok':cache_matches(p,info)}

def check_action(path,a):
    with locked(path) as p:
        i=inspect(p); option=verify_action(i['state'],a); return {'status':'valid','option':option}

def roll(path,rev,event_id,plan,intent):
    require(identifier(event_id),'invalid event ID'); validate_plan(plan)
    with locked(path) as p:
        i=inspect(p); s=i['state']; require(s['status']=='active' and s['revision']==rev,'stale revision or ended')
        validate_intent(s, intent)
        require(intent['action_id'] not in i['actions'], 'action ID already committed')
        require(not i['pending'] or i['owner'] == intent, 'another action owns pending fate; use context to resume')
        if event_id in i['pending']:
            r=i['pending'][event_id]; require(r['plan']==plan,'roll plan already locked'); return r
        require(event_id not in i['rolls_seen'],'event already rolled')
        # Lock plan durably before computing/revealing outcome.
        append(p,i,{'type':'roll_plan','revision':rev,'event_id':event_id,'plan':plan,'intent':intent})
        return {'event_id':event_id,'plan':plan,'result':draw(s['seed'],rev,event_id,plan)}

def commit(path,rev,next_state,event):
    validate_event(event)
    with locked(path) as p:
        i=inspect(p); s=i['state']; require(s['revision']==rev,'stale revision')
        return commit_locked(p, i, next_state, event)

def commit_locked(p, i, next_state, event):
    s = i['state']
    intent = event_intent(s, event)
    validate_intent(s, intent)
    require(not i['pending'] or intent == i['owner'], 'action does not own pending fate')
    require(event['action_id'] not in i['actions'],'duplicate action ID')
    require(obj(next_state),'next state must be object')
    next_state=dict(next_state); next_state.setdefault('seed',s['seed'])
    require(next_state.get('preferences') == s['preferences'], 'use settings for preference changes')
    validate_state(next_state,s)
    if 'ui_action' in event:
        verify_action(s,event['ui_action']); require(event['action']==event['ui_action']['action'],'event action mismatch')
    if next_state['decision']: require(next_state['decision']['id'] not in i['decisions'],'decision ID reused')
    return append(p,i,{'type':'commit','revision':next_state['revision'],'state':next_state,'event':event,'rolls':list(i['pending'].values())},next_state)

def history(path,query,limit):
    require(1<=limit<=30,'history limit must be 1–30')
    with locked(path) as p:
        i=inspect(p); hits=[]
        for r in reversed(i['records']):
            if r['type']!='commit': continue
            item={'revision':r['revision'],'date':r['state']['date'],'event':r['event'],'rolls':r['rolls']}
            if not query or query.casefold() in packed(item).decode().casefold(): hits.append(item)
            if len(hits)>=limit: break
        return {'events':list(reversed(hits))}

def audit(path,recover=False):
    with locked(path) as p:
        i=inspect(p); ok=cache_matches(p,i)
        if recover and not ok: atomic(p/'STATE.json',packed(i['state'])+b'\n'); ok=True
        return {'status':'ok' if ok else 'cache_recovery_needed','revision':i['state']['revision'],'records':len(i['records']),'pending_roll_count':len(i['pending']),'cache_ok':ok}

def export(path,destination):
    dest=Path(destination); require(not dest.exists(),'backup already exists')
    with locked(path) as p:
        require(dest.resolve().parent!=p.resolve(),'backup must be outside save directory')
        i=inspect(p); fd,tmp=tempfile.mkstemp(prefix='.hl-export-',dir=dest.parent); os.close(fd)
        try:
            with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
                z.writestr('CANON.md',i['canon']); z.writestr('STATE.json',packed(i['state'])+b'\n'); z.writestr('EVENTS.jsonl',ledger_bytes(i['records']))
            # Hard link fails rather than overwriting a concurrently created destination.
            os.link(tmp,dest)
        finally: os.unlink(tmp)
        return {'status':'exported','revision':i['state']['revision'],'path':str(dest)}

def import_save(archive,new_dir):
    dest=Path(new_dir); require(not dest.exists(),'destination already exists'); dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.hl-import-',dir=dest.parent) as tmp:
        stage=Path(tmp)/'save'; stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            entries=z.infolist(); require(len(entries)==3 and set(x.filename for x in entries)==set(FILES),'unexpected/duplicate backup files')
            require(sum(x.file_size for x in entries)<=MAX_ARCHIVE,'backup too large')
            for x in entries: atomic(stage/x.filename,z.read(x))
        info=inspect(stage); atomic(stage/'STATE.json',packed(info['state'])+b'\n')
        require(not dest.exists(),'destination already exists'); stage.rename(dest)
    return {'status':'imported','campaign_id':info['state']['campaign_id'],'revision':info['state']['revision']}


def main():
    parser=argparse.ArgumentParser(description=__doc__); subs=parser.add_subparsers(dest='cmd',required=True)
    def cmd(name,args):
        p=subs.add_parser(name)
        for arg in args: p.add_argument(arg,type=int if arg=='rev' else str)
        return p
    cmd('init',['dir','canon','state']); cmd('load',['dir']); cmd('check-action',['dir','action']); cmd('roll',['dir','rev','event_id','plan']); cmd('commit',['dir','rev','state','event']); h=cmd('history',['dir']); h.add_argument('--query',default=''); h.add_argument('--limit',type=int,default=8); cmd('audit',['dir']); cmd('recover',['dir']); cmd('export',['dir','backup']); cmd('import',['backup','dir'])
    subs.choices['roll'].add_argument('intent')
    start = cmd('begin', ['dir','intent'])
    start.add_argument('--context', action='store_true')
    start.add_argument('--person', action='append', default=[])
    start.add_argument('--until')
    cmd('finish', ['dir','intent','changes','event'])
    cmd('settings', ['dir','values'])
    cmd('adopt', ['dir','intent'])
    ctx = cmd('context', ['dir'])
    ctx.add_argument('--until')
    ctx.add_argument('--person', action='append', default=[])
    pub = cmd('view', ['dir','section'])
    pub.add_argument('--id')
    pub.add_argument('--limit', type=int, default=12)
    choose = cmd('select', ['dir','rev','decision','letter'])
    choose.add_argument('--replay', action='store_true')
    cmd('render', ['dir','rev','output'])
    a=parser.parse_args()
    try:
        if a.cmd=='init': r=init(a.dir,a.canon,a.state)
        elif a.cmd=='load': r=load(a.dir)
        elif a.cmd=='check-action': r=check_action(a.dir,read_json(a.action))
        elif a.cmd=='roll': r=roll(a.dir,a.rev,a.event_id,read_json(a.plan),read_json(a.intent))
        elif a.cmd=='commit': r=commit(a.dir,a.rev,read_json(a.state),read_json(a.event))
        elif a.cmd=='begin': r=begin(a.dir,read_json(a.intent),a.context or a.person or a.until,a.person,a.until)
        elif a.cmd=='finish': r=finish(a.dir,read_json(a.intent),read_json(a.changes),read_json(a.event))
        elif a.cmd=='context': r=context(a.dir,a.person,a.until)
        elif a.cmd=='view': r=view(a.dir,a.section,a.id,a.limit)
        elif a.cmd=='settings': r=settings(a.dir,read_json(a.values))
        elif a.cmd=='select': r=select(a.dir,a.rev,a.decision,a.letter,a.replay)
        elif a.cmd=='render': r=render(a.dir,a.rev,a.output)
        elif a.cmd=='adopt': r=adopt(a.dir,read_json(a.intent))
        elif a.cmd=='history': r=history(a.dir,a.query,a.limit)
        elif a.cmd in ('audit','recover'): r=audit(a.dir,a.cmd=='recover')
        elif a.cmd=='export': r=export(a.dir,a.backup)
        else: r=import_save(a.backup,a.dir)
        print(json.dumps(r,ensure_ascii=False,allow_nan=False)); return 0
    except (SaveError,OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as e:
        print(json.dumps({'status':'error','message':str(e)},ensure_ascii=False)); return 1
if __name__=='__main__': sys.exit(main())
