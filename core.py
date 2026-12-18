from __future__ import annotations
import json, hashlib, re

def obj(value, required, optional=()):
    if not isinstance(value,dict) or not required.issubset(value) or set(value)-set(required)-set(optional):
        raise ValueError("invalid object fields")

def label(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}",value):
        raise ValueError("invalid identifier")
    return value

def labels(value):
    if not isinstance(value,list) or len(value)>10000: raise ValueError("invalid identifiers")
    result=[label(x) for x in value]
    if len(set(result))!=len(result): raise ValueError("duplicate identifier")
    return sorted(result)

def integer(value, lo, hi):
    if type(value) is not int or not lo<=value<=hi: raise ValueError("integer out of range")
    return value

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def evaluate(d):
    obj(d,{'now','max_age','cloud','local'})
    now=integer(d['now'],0,10**12); age=integer(d['max_age'],1,10**9)
    c=d['cloud']; l=d['local']; obj(c,{'enabled','scope','interval'}); obj(l,{'enabled','scope','interval','last_success','verified'})
    for v in (c['enabled'],l['enabled'],l['verified']):
        if type(v) is not bool: raise ValueError("boolean required")
    cs=set(labels(c['scope'])); ls=set(labels(l['scope']))
    if not cs: raise ValueError("cloud scope required")
    ci=integer(c['interval'],1,10**9); li=integer(l['interval'],1,10**9)
    ts=l['last_success']; fresh=ts is not None and 0<=now-integer(ts,0,10**12)<age
    issues=[]
    if not cs<=ls: issues.append('missing_scope')
    if li>ci: issues.append('slower_cadence')
    if not l['verified'] or not fresh: issues.append('local_run_unverified')
    if not l['enabled']: issues.append('local_disabled')
    if not c['enabled'] and not l['enabled']: issues.append('no_active_owner')
    if c['enabled'] and l['enabled'] and cs&ls: issues.append('overlap_review')
    parity=cs<=ls and li<=ci and l['verified'] and fresh and l['enabled']
    return {'migration_certified':parity and not c['enabled'],'eligible_for_manual_handoff_review':parity and c['enabled'],'issues':issues}
