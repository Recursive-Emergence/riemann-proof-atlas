#!/usr/bin/env python3
"""make_atlas.py — the whole proof as one nested graph (map/atlas/data/*.json), from hg.sqlite.

Nesting = ownership. A declaration v is owned by the lowest declaration X such that every use of v lies
inside the proof of X (the immediate dominator of v in the dependency graph, rooted at the five theorems
of Main). What X owns is its private sub-proof; what several branches of X share sits at X's level and is
linked from each user. Results are placed by theorem-to-theorem uses only (a definition does not drag the
theorems it is built from to every place that mentions it); definitions and results reached only through
definitions are placed by all their users.

Per level of X the script precomputes the picture: for a narrow level the links between its parts
(transitive-redundant ones removed; "dashed" = only through a definition); for a wide level (more than
WIDE results) its main branches and the pools of parts shared by each set of branches.

Output: index.json (names, kinds, statuses, owner of every declaration) and chunk files with statement,
comment, notes, uses, users and the level picture. Read by map/atlas/atlas.html."""
import sqlite3, json, os, collections, datetime
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'map', 'atlas', 'data'); os.makedirs(OUT, exist_ok=True)
WIDE, BASIS, POOLS, CHUNK = 36, 6, 9, 210
db = sqlite3.connect(os.path.join(HERE, 'hg.sqlite'))
rows = list(db.execute("select id, key, name, kind, origin, module, line, doc, statement from nodes "
                       "where origin in ('src','auto') and in_proof=1 order by id"))
n = len(rows); ROOT = n
dense = {r[0]: i for i, r in enumerate(rows)}
KC = {'theorem': 't', 'def': 'd', 'type': 'y', 'field': 'f', 'instance': 'i'}
kind = [KC.get(r[3], 'd') if r[4] == 'src' else KC.get(r[3], 'd').upper() for r in rows]
isT = [k == 't' for k in kind]

uses = [set() for _ in range(n + 1)]; ext = [0] * n
for con, role, pre in db.execute("select conclusion, role, premise from edges"):
    if con in dense:
        if pre in dense:
            if pre != con: uses[dense[con]].add(dense[pre])
        else: ext[dense[con]] += 1
mains = [i for i, r in enumerate(rows) if r[5] == 'Main' and isT[i]]

def reach(starts, nb):
    seen = set(starts); st = list(starts)
    while st:
        v = st.pop()
        for w in nb(v):
            if w not in seen: seen.add(w); st.append(w)
    return seen
R1 = reach(mains, lambda v: (w for w in uses[v] if isT[w]))      # results reached by result-to-result uses
# the graph that decides ownership: drop "definition -> result" where the result is in R1
own = [set(w for w in uses[u] if isT[u] or w not in R1) for u in range(n)] + [set(mains)]
order = []; seen = {ROOT}; stack = [(ROOT, iter(own[ROOT]))]
while stack:
    v, it = stack[-1]
    for w in it:
        if w not in seen: seen.add(w); stack.append((w, iter(own[w]))); break
    else: order.append(v); stack.pop()
order.reverse()
for v in range(n):                                              # anything not reached hangs under the root
    if v not in seen: own[ROOT].add(v); order.append(v); seen.add(v)
users_own = [[] for _ in range(n + 1)]
for u in order:
    for w in own[u]: users_own[w].append(u)
par = [ROOT] * (n + 1); depth = [0] * (n + 1); done = {ROOT}
for v in order[1:]:
    ps = [u for u in users_own[v] if u in done]; d = ps[0]
    for u in ps[1:]:
        a, b = d, u
        while a != b:
            if depth[a] < depth[b]: a, b = b, a
            a = par[a]
        d = a
    par[v] = d; depth[v] = depth[d] + 1; done.add(v)
ch = [[] for _ in range(n + 1)]
for v in range(n): ch[par[v]].append(v)
size = [1] * (n + 1)
for v in reversed(order):
    if v != ROOT: size[par[v]] += size[v]

# links inside each level: head -> part, part -> part (a part stands for everything it owns)
head = collections.defaultdict(set); raw = collections.defaultdict(lambda: collections.defaultdict(set))
for u in range(n + 1):
    for w in own[u]:
        X = par[w]
        if u == X: head[X].add(w); continue
        a = u
        while par[a] != X: a = par[a]
        if a != w: raw[X][a].add(w)

LINKS, GROUPS = {}, {}
def level(X):
    Tp = [p for p in ch[X] if isT[p]]
    if not Tp: return None
    R = raw.get(X, {})
    def tclo(starts):                       # results reached directly (False) or only through definitions (True)
        out = {}; st = [(s, False) for s in starts]; seenV = set()
        while st:
            b, via = st.pop()
            if isT[b]:
                if not via or b not in out: out[b] = via and out.get(b, True)
            elif b not in seenV:
                seenV.add(b); st.extend((c, True) for c in R.get(b, ()))
        return out
    E = {X: tclo(head.get(X, ()))}
    for a in Tp: E[a] = tclo(R.get(a, ())); E[a].pop(a, None)
    if len(Tp) <= WIDE:
        memo = {}
        def rc(a):
            if a not in memo:
                memo[a] = s = set()
                for b in E.get(a, ()): s.add(b); s |= rc(b)
            return memo[a]
        e = []
        for a in [X] + Tp:
            for b, via in E[a].items():
                if not any(b in rc(c) for c in E[a] if c != b): e.append([a, b, 1 if via else 0])
        fl = [v for a, b, _ in e if a != X for v in (a, b)]
        if fl: LINKS[X] = fl
        return {'e': e}
    direct = sorted(E[X], key=lambda p: -size[p])
    basis = direct[:BASIS]
    basis = [b for b in basis if size[b] >= 10] if sum(size[b] >= 10 for b in basis) >= 2 else basis
    reachB = [reach([b], lambda v: E.get(v, ())) for b in basis]
    sig = collections.defaultdict(list)
    for p in Tp:
        if p in basis: continue
        sig[tuple(i for i, s in enumerate(reachB) if p in s)].append(p)
    groups = sorted(sig.items(), key=lambda kv: -sum(size[p] for p in kv[1]))
    pools = [{'s': list(s), 'p': sorted(ps, key=lambda p: -size[p])} for s, ps in groups[:POOLS]]
    rest = [p for s, ps in groups[POOLS:] for p in ps]
    if rest: pools.append({'s': None, 'p': sorted(rest, key=lambda p: -size[p])})
    LINKS[X] = [v for a in Tp for b in E[a] for v in (a, b)]
    GROUPS[X] = {'br': basis, 'pools': pools}
    return {'br': basis, 'pools': pools}

notes = collections.defaultdict(list); status = ['-'] * n
SC = {'stated': 's', 'sketched': 'k', 'understood': 'u', 'checked': 'c', 'question': 'q', 'doubt': 'x'}
for node, st, note, author, ts in db.execute("select node, status, note, author, ts from notes order by id"):
    if node in dense:
        notes[dense[node]].append([st, author or '', (ts or '')[:10], note or '']); status[dense[node]] = SC.get(st, '-')
used_by = [[] for _ in range(n)]
for u in range(n):
    for w in uses[u]: used_by[w].append(u)

mods = sorted({r[5] or '' for r in rows}); mi = {m: i for i, m in enumerate(mods)}
titles = {}
for line in open(os.path.join(HERE, 'map', 'nodes.tsv'), encoding='utf-8'):
    f = line.rstrip('\n').split('\t')
    if len(f) >= 3 and not line.startswith('#'):
        r = db.execute("select id from nodes where key=?", (f[1],)).fetchone()
        if r and r[0] in dense: titles[dense[r[0]]] = f[2]
wide = 0; nchunks = (n + 1 + CHUNK - 1) // CHUNK
for c in range(nchunks):
    rec = {}
    for i in range(c * CHUNK, min((c + 1) * CHUNK, n + 1)):
        if i == ROOT: d = {'s': '', 'd': 'The five theorems of Main.lean: the Riemann hypothesis and the generalized Riemann hypothesis for Dirichlet L-functions, in Mathlib\'s statement and spelled out.', 'u': sorted(mains), 'ub': []}
        else:
            r = rows[i]; d = {'s': r[8] or '', 'u': sorted(uses[i]), 'ub': sorted(used_by[i])}
            if r[7]: d['d'] = r[7]
            if r[6]: d['l'] = r[6]
            if ext[i]: d['x'] = ext[i]
            if i in notes: d['n'] = notes[i]
        g = level(i)
        if g: d['g'] = g; wide += 'br' in g
        rec[i] = d
    json.dump(rec, open(os.path.join(OUT, f'c{c:03d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
index = {'built': datetime.date.today().isoformat(), 'commit': '72fead102f663d5c7a407964a13dc0cf9d977207', 'chunk': CHUNK, 'root': ROOT,
         'ids': [r[0] for r in rows], 'names': [r[2] for r in rows] + ['The whole proof'], 'kind': ''.join(kind) + 'r',
         'st': ''.join(status) + '-', 'par': par, 'mod': [mi[r[5] or ''] for r in rows] + [0], 'mods': mods,
         'titles': {str(k): v for k, v in titles.items()}}
json.dump(index, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump({'G': GROUPS, 'L': LINKS}, open(os.path.join(OUT, 'map.json'), 'w', encoding='utf-8'), separators=(',', ':'))
print('level links', sum(len(v) for v in LINKS.values()) // 2, 'in', len(LINKS), 'levels; map.json', os.path.getsize(os.path.join(OUT, 'map.json')) // 1024, 'KB')
tot = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
big = max(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.startswith('c'))
print(f'{n} declarations ({sum(isT)} results), depth {max(depth)}, owners {sum(1 for c_ in ch if c_)}, wide levels {wide}; '
      f'{nchunks} chunks, largest {big // 1024} KB, index {os.path.getsize(os.path.join(OUT, "index.json")) // 1024} KB, total {tot // 1024 // 1024} MB')
page = open(os.path.join(HERE, 'map', 'atlas', 'atlas.html'), encoding='utf-8').read()
open(os.path.join(HERE, 'map', 'atlas', 'index.html'), 'w', encoding='utf-8').write(
    '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
    '<style>body{margin:0}[hidden]{display:none!important}</style></head><body>\n' + page + '</body></html>\n')   # local copy; needs a web server
print('top of the nesting:', ' > '.join(rows[v][2] for v in sorted(range(n), key=lambda v: -size[v])[:6]))
