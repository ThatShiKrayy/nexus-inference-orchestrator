#!/usr/bin/env python3
"""Read-only probes, deterministic assessment and private transition ledger."""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import urllib.request

BASE = Path(__file__).resolve().parent
UTC = dt.timezone.utc

def now():
    return dt.datetime.now(UTC).isoformat()

def http(url):
    with urllib.request.urlopen(url, timeout=3) as r:
        return json.load(r)

def docker(*args, data=None):
    return subprocess.run(['docker', *args], input=data, text=True,
                          capture_output=True, timeout=4, check=True).stdout

def probe(fn):
    try:
        return {'ok': True, 'at': now(), 'value': fn()}
    except Exception as e:
        return {'ok': False, 'at': now(), 'error': type(e).__name__}

def stats(g):
    raw = docker('exec', '-i', g['container'], 'socat', '-',
                 'UNIX-CONNECT:' + g['socket'], data='show stat\n')
    rows = csv.DictReader(io.StringIO(raw.lstrip('# ')))
    return {r['svname']: r for r in rows if r['pxname'] == g['backend']
            and r['svname'] not in ('BACKEND', 'FRONTEND')}

def models(url, endpoint):
    rows = http(url + endpoint)['models']
    if not isinstance(rows, list):
        raise ValueError('invalid models list')
    return sorted({r['name'] for r in rows})

def collect(intent):
    g = intent['gateway']
    jobs = {'stats': lambda: stats(g),
            'gateway_http': lambda: http(g['url'] + '/api/version')['version'],
            'docker_health': lambda: docker('inspect', '-f', '{{.State.Health.Status}}', g['container']).strip()}
    for name, n in intent['nodes'].items():
        jobs[name + ':installed'] = lambda n=n: models(n['url'], '/api/tags')
        jobs[name + ':resident'] = lambda n=n: models(n['url'], '/api/ps')
    with cf.ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {k: pool.submit(probe, f) for k, f in jobs.items()}
        return {k: f.result() for k, f in futures.items()}

def val(obs, key):
    p = obs.get(key, {})
    return p.get('value') if p.get('ok') else None

def evaluate(intent, obs):
    rows = val(obs, 'stats') or {}
    nodes = {}
    for name, spec in intent['nodes'].items():
        row = rows.get(name, {})
        status = row.get('status', '').split(' ')[0]
        available = True if status == 'UP' else False if status in ('DOWN', 'MAINT', 'DRAIN', 'NOLB') else None
        role = 'primary' if row.get('act') == '1' else 'standby' if row.get('bck') == '1' else None
        installed = val(obs, name + ':installed')
        resident = val(obs, name + ':resident')
        missing = None if installed is None else sorted(set(spec['required_models']) - set(installed))
        ready = False if available is False or missing else True if available is True and missing == [] else None
        residency = 'unknown' if resident is None else 'warm' if resident else 'cold'
        if available is None: state = 'unknown'
        elif not available: state = 'maintenance' if status == 'MAINT' else 'unavailable'
        elif missing: state = 'required_model_missing'
        elif ready is None: state = 'readiness_unknown'
        elif role != spec['role']: state = 'role_unknown' if role is None else 'role_mismatch'
        else: state = residency + '_' + ('standby' if role == 'standby' else 'primary')
        nodes[name] = {'role': role, 'expected_role': spec['role'], 'availability': available,
                       'haproxy_status': status or None, 'check_status': row.get('check_status'),
                       'required_models_present': None if missing is None else not missing,
                       'missing_required_models': missing, 'resident_models': resident,
                       'residency': residency, 'preferred_residency': spec['preferred_residency'],
                       'model_prerequisites_met': ready, 'state': state,
                       'sessions': int(row['scur']) if row.get('scur','').isdigit() else None}
    g_ok = obs.get('gateway_http', {}).get('ok')
    primary = [n for n in nodes.values() if n['expected_role']=='primary']
    standby = [n for n in nodes.values() if n['expected_role']=='standby']
    readiness = [n['model_prerequisites_met'] for n in nodes.values()]
    redundancy = 'available' if all(x is True for x in readiness) and all(n['role']==n['expected_role'] for n in nodes.values()) else 'lost' if all(x is False for x in readiness) else 'unknown' if None in readiness or any(n['role'] is None for n in nodes.values()) else 'degraded'
    route = 'unknown'
    if all(n['role']==n['expected_role'] and n['availability'] is not None for n in nodes.values()):
        route = 'primary' if any(n['availability'] for n in primary) else 'standby' if any(n['availability'] for n in standby) else 'none'
    availability = 'available' if g_ok is True else 'unknown' if g_ok is None else 'probe_failed'
    return {'schema_version': 1, 'observed_at': now(), 'availability': availability,
            'redundancy': redundancy, 'expected_routing_target': route,
            'gateway': {'node': intent['gateway']['node'], 'http_probe_ok': g_ok,
                        'docker_health': val(obs, 'docker_health'), 'single_point_of_failure': True},
            'nodes': nodes,
            'limitations': ['HTTP health and installed models do not prove live generation readiness', 'Automatic outage detection not yet empirically verified', 'Single inference gateway'],
            'probe_status': {k: {a:v for a,v in p.items() if a!='value'} for k,p in obs.items()}}


DDL = '''CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS current_state(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL);'''

def ledger(path, assessment=None, verification=None):
    with sqlite3.connect(path, timeout=4) as db:
        db.executescript(DDL)
        db.execute('BEGIN IMMEDIATE')
        if assessment is not None:
            state = {k: assessment[k] for k in ('availability','redundancy','expected_routing_target')}
            state['nodes'] = {k: {a:n[a] for a in ('state','availability','role','residency','model_prerequisites_met')} for k,n in assessment['nodes'].items()}
            prev = db.execute('SELECT payload FROM current_state WHERE id=1').fetchone()
            old = json.loads(prev[0]) if prev else None
            if old != state:
                db.execute('INSERT INTO events(at,kind,payload) VALUES(?,?,?)', (now(),'state_transition',json.dumps({'before':old,'after':state})))
                db.execute('INSERT INTO current_state VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload', (json.dumps(state),))
        if verification is not None:
            payload = json.dumps(verification, sort_keys=True)
            if not db.execute('SELECT 1 FROM events WHERE kind=? AND payload=?', ('failover_verification',payload)).fetchone():
                db.execute('INSERT INTO events(at,kind,payload) VALUES(?,?,?)',(now(),'failover_verification',payload))
        latest = db.execute("SELECT payload FROM events WHERE kind='failover_verification' ORDER BY id DESC LIMIT 1").fetchone()
        return json.loads(latest[0]) if latest else None

def atomic_json(path, value):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.'+path.name)
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(value,f,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument('--intent', type=Path, default=BASE/'infrastructure-intent.json')
    p.add_argument('--db', type=Path, default=BASE/'inference-events.sqlite3')
    p.add_argument('--output', type=Path)
    p.add_argument('--record-verification', type=Path)
    args = p.parse_args()
    if args.record_verification:
        verification = json.loads(args.record_verification.read_text())
        ledger(args.db, verification=verification)
        print('Historical verification recorded; no live probes performed.')
        return
    intent = json.loads(args.intent.read_text())
    assessment = evaluate(intent, collect(intent))
    assessment['last_failover_verification'] = ledger(args.db, assessment=assessment)
    if args.output: atomic_json(args.output, assessment)
    else: print(json.dumps(assessment, indent=2))

if __name__ == '__main__': main()
