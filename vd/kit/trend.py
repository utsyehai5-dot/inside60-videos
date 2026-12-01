import sys, json, subprocess, urllib.parse
# sp: CAMSAggC = today + sort by views ; CAMSAggD = this week + sort by views
q, sp, n = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv)>3 else 12
url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&sp=" + sp
r = subprocess.run(["yt-dlp","--no-warnings","--js-runtimes","node","--flat-playlist","-J","--playlist-end",str(n),url],capture_output=True,text=True)
if r.returncode: print("ERR", r.stderr[-300:]); sys.exit()
def f(v):
    if v is None: return "?"
    for u,d in (("M",1e6),("K",1e3)):
        if v>=d: return f"{v/d:.1f}{u}"
    return str(v)
for i,e in enumerate(json.loads(r.stdout).get("entries",[]),1):
    d=e.get("duration") or 0
    print(f"{i:2}. {f(e.get('view_count')):>6} | {int(d//60)}:{int(d%60):02d} | {e.get('channel')} | {e.get('title')} | {e.get('id')}")
