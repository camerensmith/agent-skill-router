#!/usr/bin/env python3
"""Offline, dependency-free SkillRouter CLI (Python 3.9+)."""
import argparse, collections, hashlib, json, math, os, re, subprocess
from pathlib import Path

BEGIN = "<!-- skillrouter:begin v1 -->"
END = "<!-- skillrouter:end -->"
BLOCK = BEGIN + "\n## Agent context routing\nFor substantive repository tasks, use SkillRouter if available. Read .skillrouter/PROJECT.md when needed; route to relevant skills and verify current source. Avoid repeated discovery. Follow native scoped instructions. If unavailable, use targeted discovery.\n" + END
SKIP = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".skillrouter"}
def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())
def estimate(s):
    return math.ceil(len(s.encode("utf-8")) / 4)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    tmp.replace(p)
def load(p):
    return json.loads(p.read_text(encoding="utf-8"))
def walk(root):
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not (Path(base)/d).is_symlink())
        for f in sorted(files):
            p = Path(base)/f
            if not p.is_symlink():
                yield p
def registry(roots):
    result, seen = [], set()
    for root in roots:
        for p in walk(root):
            if p.name != "SKILL.md" or p.stat().st_size > 1000000:
                continue
            raw = p.read_bytes()
            h = digest(raw)
            if h in seen:
                continue
            s = raw.decode("utf-8", errors="replace")
            m = re.match(r"^---\s*\n(.*?)\n---(?:\n|$)", s, re.S)
            if not m:
                continue
            def field(key):
                a = re.search(r"^"+key+r":\s*([^\n]+)", m.group(1), re.M)
                return a.group(1).strip().strip("'\"") if a else ""
            name, desc = field("name"), field("description")
            if not name or not desc or name == "skillrouter":
                continue
            seen.add(h)
            result.append(dict(name=name, description=desc, path=str(p.resolve()), hash=h, estimated_tokens=estimate(s), dependencies=[x.strip() for x in field("dependencies").strip("[]").split(",") if x.strip()]))
    return sorted(result, key=lambda x:(x["name"],x["path"]))
def route(items, query, limit=5):
    q = set(tokens(query))
    docs = [collections.Counter(tokens(x["name"]+" "+x["name"]+" "+x["description"])) for x in items]
    df = collections.Counter(t for d in docs for t in d)
    avg = sum(map(lambda d:sum(d.values()),docs))/max(1,len(docs))
    ranked = []
    for x,d in zip(items,docs):
        score = sum(math.log(1+(len(docs)-df[t]+.5)/(df[t]+.5))*d[t]*2.2/(d[t]+1.2*(.25+.75*sum(d.values())/max(1,avg))) for t in q if d[t])
        if score:
            ranked.append((score,x))
    ranked.sort(key=lambda a:(-a[0],a[1]["name"],a[1]["path"]))
    chosen = [dict(x, score=round(s,4)) for s,x in ranked[:limit]]
    byname = collections.defaultdict(list)
    for x in items: byname[x["name"]].append(x)
    seen = {x["path"] for x in chosen}
    missing = []
    for x in chosen:
        for dep in x["dependencies"]:
            matches = byname[dep]
            if len(matches)!=1:
                missing.append(dep)
            elif matches[0]["path"] not in seen:
                seen.add(matches[0]["path"])
                chosen.append(dict(matches[0], score=None))
    return {"candidates":chosen,"unresolved_dependencies":sorted(set(missing)), "estimated_metadata_tokens":estimate(json.dumps(chosen)), "baseline_metadata_tokens":estimate(json.dumps([{"name":x["name"],"description":x["description"]} for x in items]))}
def project_map(root):
    try:
        raw = subprocess.check_output(["git","-C",str(root),"ls-files","-z","--cached","--others","--exclude-standard"],stderr=subprocess.DEVNULL)
        paths = [root/os.fsdecode(x) for x in raw.split(b"\0") if x]
    except (OSError,subprocess.CalledProcessError):
        paths = list(walk(root))
    result = {}
    for p in paths:
        rel = p.relative_to(root)
        if any(x in SKIP or x.startswith(".env") for x in rel.parts) or p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root) or p.stat().st_size>2000000:
            continue
        result[str(rel)] = digest(p.read_bytes())
    return result
def inject_text(s):
    if s.count(BEGIN)!=s.count(END) or s.count(BEGIN)>1:
        raise ValueError("malformed managed markers")
    if BEGIN in s:
        a,b=s.index(BEGIN),s.index(END)
        if b<a: raise ValueError("reversed markers")
        return s[:a]+BLOCK+s[b+len(END):]
    pos=0
    if s.startswith("---\n"):
        m=re.search(r"\n---\s*\n",s[4:])
        if not m: raise ValueError("unclosed frontmatter")
        pos=4+m.end()
    # Preserve leading headings, badges and blank lines.
    for line in s[pos:].splitlines(keepends=True):
        if not line.strip() or line.startswith(("# ","[![","![")):
            pos+=len(line)
        else: break
    return s[:pos]+("\n" if pos and not s[:pos].endswith("\n\n") else "")+BLOCK+"\n\n"+s[pos:]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project",default=".")
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("index","refresh"):
        a=sub.add_parser(name); a.add_argument("--skills",action="append",default=[])
    a=sub.add_parser("route"); a.add_argument("query"); a.add_argument("--limit",type=int,default=5)
    a=sub.add_parser("inject"); a.add_argument("--apply",action="store_true"); a.add_argument("--doc",action="append",default=[])
    a=sub.add_parser("benchmark"); a.add_argument("dataset")
    a=p.parse_args(); root=Path(a.project).resolve(); state=root/".skillrouter"
    if not root.is_dir() or state.is_symlink(): p.error("invalid project or state path")
    if a.cmd in ("index","refresh"):
        config=state/"config.json"
        roots=a.skills or (load(config)["roots"] if config.exists() else [str(root/x) for x in (".agents/skills",".claude/skills","skills",".skillrouter/library")])
        roots=[str(Path(x).resolve()) for x in roots]
        items=registry([Path(x) for x in roots]); current=project_map(root)
        old=load(state/"MAP.json") if (state/"MAP.json").exists() else {}
        changed=sorted(k for k in current.keys()|old.keys() if current.get(k)!=old.get(k))
        save(config,{"roots":roots}); save(state/"registry.json",items); save(state/"MAP.json",current)
        for name,body in [("PROJECT.md","# Project context\nAgent: fill with verified architecture, commands and source references; this placeholder is not a project audit.\n"),("STATE.md","# Current state\nNo verified decisions recorded yet.\n")]:
            f=state/name
            if not f.exists(): f.write_text(body,encoding="utf-8")
        out={"skills":len(items),"changed_paths":changed,"indexed_paths":len(current)}
    elif a.cmd=="route":
        if not 1<=a.limit<=50: p.error("limit must be 1–50")
        out=route(load(state/"registry.json"),a.query,a.limit)
    elif a.cmd=="inject":
        out=[]
        for name in dict.fromkeys(["README.md","CLAUDE.md","AGENTS.md"]+a.doc):
            f=root/name
            if f.suffix.lower()!=".md" or f.name=="SKILL.md" or not f.resolve().is_relative_to(root) or f.is_symlink() or any(x in SKIP for x in Path(name).parts): raise ValueError("unsafe document: "+name)
            if not f.is_file(): continue
            raw=f.read_bytes(); newline="\r\n" if b"\r\n" in raw else "\n"
            s=raw.decode("utf-8"); new=inject_text(s.replace("\r\n","\n")).replace("\n",newline)
            if a.apply and new!=s: f.write_bytes(new.encode("utf-8"))
            out.append({"path":name,"changed":new!=s,"applied":a.apply,"preview":new if not a.apply and new!=s else None})
    else:
        items=load(state/"registry.json"); rows=load(Path(a.dataset)); results=[]
        for row in rows:
            r=route(items,row["query"]); expected=set(row["expected"]); found={x["name"] for x in r["candidates"]}
            results.append({"recall":len(expected&found)/len(expected) if expected else None,"baseline":r["baseline_metadata_tokens"],"routed":r["estimated_metadata_tokens"]})
        recalls=[x["recall"] for x in results if x["recall"] is not None]
        out={"tasks":len(rows),"mean_recall":sum(recalls)/len(recalls) if recalls else None,"baseline_estimated_tokens":sum(x["baseline"] for x in results),"routed_estimated_tokens":sum(x["routed"] for x in results),"note":"Metadata estimates only; not billed usage or task success."}
    print(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=="__main__":
    main()
