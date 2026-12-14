"""Incremental, local source lookup. Python 3.10+, SQLite FTS5."""
import argparse, hashlib, os, re, sqlite3, stat
from pathlib import Path

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('root', type=Path)
cli.add_argument('terms', nargs='*')
cli.add_argument('--limit', type=int, default=6)
cli.add_argument('--refresh', action='store_true')
cli.add_argument('--clear', action='store_true')
modes = cli.add_mutually_exclusive_group()
modes.add_argument('--map', action='store_true', help='Find declarations')
modes.add_argument('--diff', action='store_true', help='Changes since previous index scan')
modes.add_argument('--error', metavar='SIGNATURE', help='Recall a verified fix')
modes.add_argument('--visual', metavar='VIEW_KEY', help='Recall a prior visual check')
cli.add_argument('--remember', metavar='VERIFIED_NOTE')
args = cli.parse_intermixed_args()
if args.remember is not None and not (args.error or args.visual):
    cli.error('Use --remember with --error or --visual')
if (args.diff or args.error or args.visual) and args.terms:
    cli.error('Use positional terms with search or --map only')

root = args.root.resolve()
key = hashlib.sha256(os.path.normcase(str(root)).encode()).hexdigest()
cache = Path.cwd() / 'work' / 'context-cache'
db = cache / (key + '.sqlite3')
if args.clear:
    db.unlink(missing_ok=True)
    raise SystemExit(0)
if not root.is_dir() or root in (Path.home(), Path(root.anchor)):
    cli.error('Choose a project source folder')
tokens = [' '.join(re.findall(r'\w+', t, re.UNICODE)) for t in args.terms]
query = ' OR '.join('"' + t + '"*' for t in tokens if t.strip('_ '))
if not (query or args.diff or args.map or args.error or args.visual) or not 1 <= args.limit <= 20:
    cli.error('Supply search words and a limit between 1 and 20')
cache.mkdir(parents=True, exist_ok=True)
cx = sqlite3.connect(db, timeout=15)
cx.execute('CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, stamp TEXT)')
cx.execute('CREATE VIRTUAL TABLE IF NOT EXISTS hits USING fts5(path UNINDEXED, n UNINDEXED, line, words)')
skip = set('node_modules vendor build dist release target coverage out work outputs __pycache__'.split())
extensions = set('py js jsx cjs mjs ts tsx vue svelte css scss html go java kt rs cpp h c cs swift rb php sql glsl frag vert wgsl'.split())
private = re.compile(r'(secret|credential|password|private.key|\.min\.|\.generated\.)', re.I)
sensitive = re.compile(r'(?i)(password|api[_-]?key|access[_-]?token|secret|bearer\s|private key|sk-[a-z0-9]{16})')
def linked(p):
    reparse_flag = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)
    return bool(getattr(p.lstat(), 'st_file_attributes', 0) & reparse_flag) or p.is_symlink()
def fail(e):
    raise e
def lines(rel, source):
    for i, line in enumerate(source.splitlines(), 1):
        if not line.strip() or len(line)>800 or sensitive.search(line):
            continue
        words = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', line)
        yield rel, i, line.strip(), words if words != line else ''


import difflib, time
def clean(value):
    value = ' '.join(value.split())
    if not value or len(value)>220 or sensitive.search(value) or re.search(r'https?://|[\w.+-]+@[\w.-]+|[a-zA-Z0-9_/+=-]{40,}', value):
        cli.error('Use a short sanitized label or verified note')
    return value

def memo(kind,label,revision=''):
    label=clean(label).casefold()
    cx.execute('CREATE TABLE IF NOT EXISTS notes(kind TEXT, label TEXT, note TEXT, rev TEXT, ts INTEGER, PRIMARY KEY(kind,label))')
    if args.remember is not None:
        note=clean(args.remember)
        cx.execute('INSERT OR REPLACE INTO notes VALUES (?,?,?,?,?)',(kind,label,note,revision,int(time.time())))
        cx.execute('DELETE FROM notes WHERE kind=? AND rowid NOT IN (SELECT rowid FROM notes WHERE kind=? ORDER BY ts DESC,rowid DESC LIMIT 100)',(kind,kind))
        print('Saved')
        return
    row=cx.execute('SELECT note,rev,ts FROM notes WHERE kind=? AND label=?',(kind,label)).fetchone()
    if not row:
        print('No match')
    elif kind=='visual' and (row[1]!=revision or time.time()-row[2]>900 or time.time()<row[2]):
        print('Stale: check live')
    else:
        print('Prior observation:',row[0])

if args.error:
    with cx:
        memo('error',args.error)
    cx.close()
    raise SystemExit(0)

decl=re.compile(r'^\s*(?:(?:export|default|public|private|static|async|abstract|final|pub|internal)\s+)*(?:class|function\*?|def|interface|type|enum|fn|func|struct|const|let|var)\s+([\w$]+)')
def declaration(line):
    m=decl.match(line)
    if not m: return ''
    name=m.group(1)
    return name+' '+re.sub(r'(?<=[a-z0-9])(?=[A-Z])',' ',name)
cx.create_function('decl',1,declaration)
cx.execute('CREATE TABLE IF NOT EXISTS delta(seq INTEGER PRIMARY KEY, body TEXT)')
cx.execute('CREATE TABLE IF NOT EXISTS meta(id INTEGER PRIMARY KEY, rev INTEGER)')
cx.execute('INSERT OR IGNORE INTO meta VALUES (1,0)')
cx.commit()
updated = reused = skipped = 0
changes=[]
def compare(rel,before,after):
    if len(changes)>=120: return
    if before is None or after is None:
        changes.append(('added ' if before is None else 'removed ')+rel)
        return
    # Compare only indexed lines. Keep line numbers for direct local inspection.
    matcher=difflib.SequenceMatcher(None,[v for _,v in before],[v for _,v in after])
    start=len(changes)
    for op,i,j,k,l in matcher.get_opcodes():
        if op=='equal': continue
        for sign,rows in [('-',before[i:j]),('+',after[k:l])]:
            for num,line in rows[:4]:
                changes.append(f'{sign} {rel}:{num} {line[:180]}')
            if len(rows)>4: changes.append(f'{sign} ... {len(rows)-4} more')
        if len(changes)>=120: return
    if len(changes)==start: changes.append('Metadata or unindexed change: '+rel)

with cx:
    cx.execute('BEGIN IMMEDIATE')
    old = dict(cx.execute('SELECT path,stamp FROM files'))
    baseline=bool(old) or cx.execute('SELECT rev FROM meta').fetchone()[0]>0
    for base, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = [n for n in dirs if not n.startswith('.') and n.lower() not in skip and not linked(Path(base)/n)]
        for n in names:
            p = Path(base)/n
            if n.startswith('.') or p.suffix[1:].lower() not in extensions or private.search(n) or linked(p):
                continue
            rel = p.relative_to(root).as_posix()
            st = p.stat()
            if not stat.S_ISREG(st.st_mode) or st.st_size > 1500000:
                skipped += 1
                continue
            stamp = f'{st.st_mtime_ns}:{st.st_size}:{st.st_ino}'
            if not args.refresh and old.get(rel) == stamp:
                old.pop(rel)
                reused += 1
                continue
            try:
                text = p.read_text(encoding='utf-8-sig')
            except UnicodeError:
                skipped += 1
                continue
            if baseline:
                before=cx.execute('SELECT n,line FROM hits WHERE path=? ORDER BY n',(rel,)).fetchall() if rel in old else None
                compare(rel,before,[(i,line) for _,i,line,_ in lines(rel,text)])
            if rel in old:
                cx.execute('DELETE FROM hits WHERE path=?', (rel,))
                old.pop(rel)
            cx.executemany('INSERT INTO hits VALUES (?,?,?,?)', lines(rel,text))
            cx.execute('INSERT OR REPLACE INTO files VALUES (?,?)',(rel,stamp))
            updated += 1
    for rel in old:
        compare(rel,[],None)
        cx.execute('DELETE FROM hits WHERE path=?',(rel,))
        cx.execute('DELETE FROM files WHERE path=?',(rel,))

    if updated or old or not baseline:
        cx.execute('UPDATE meta SET rev=rev+1')
        cx.execute('DELETE FROM delta')
        cx.executemany('INSERT INTO delta(body) VALUES (?)',[(v,) for v in changes[:120]])
    result=[]
    if args.visual:
        revision=str(cx.execute('SELECT rev FROM meta').fetchone()[0])
        if skipped: print('Incomplete: check live')
        else: memo('visual',args.visual,revision)
    elif args.diff:
        rows=cx.execute('SELECT body FROM delta ORDER BY seq LIMIT ?', (args.limit+1,)).fetchall()
        if not rows: print('Baseline only; no prior changes indexed')
        else:
            print('Last indexed change (partial)' if len(rows)>args.limit else 'Last indexed change')
            for row in rows[:args.limit]: print(row[0])
    elif args.map:
        if query:
            terms=[t.casefold() for t in tokens if t]
            cx.create_function('wanted',1,lambda v: int(any(t in declaration(v).casefold() for t in terms)))
            result=cx.execute('SELECT path,n,line FROM hits WHERE hits MATCH ? AND wanted(line) ORDER BY rank LIMIT ?', (query,args.limit)).fetchall()
        else:
            result=cx.execute("SELECT path,n,line FROM hits WHERE decl(line)!='' ORDER BY rowid LIMIT ?",(args.limit,)).fetchall()
    else:
        result=cx.execute('SELECT path,n,line FROM hits WHERE hits MATCH ? ORDER BY rank LIMIT ?', (query,args.limit)).fetchall()
cx.close()
print(f'read={updated} reused={reused} removed={len(old)} skipped={skipped}')
for path, i, line in result:
    print(f'{path}:{i} {line[:200]}')


