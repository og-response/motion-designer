"""Talks to `ovid mcp` as an agent's program would and checks every answer.
usage: client.py OVID STORY.json OUT.mp4 OUT.png"""
import base64, json, os, subprocess, sys, time
exe, story, out, png = map(os.path.abspath, sys.argv[1:5])
p = subprocess.Popen([exe, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
n = 0
def ask(method, **params):
    global n
    n += 1
    p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}, ensure_ascii=False) + "\n").encode())
    p.stdin.flush()
    a = json.loads(p.stdout.readline())
    assert a["id"] == n and a["jsonrpc"] == "2.0", a
    return a
def tool(name, /, **args):
    t = time.time()
    r = ask("tools/call", name=name, arguments=args)["result"]
    print(f"\n== {name}: {time.time() - t:.1f} s{', refused' if r.get('isError') else ''}")
    return r
hello = ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "check", "version": "1"})["result"]
assert hello["serverInfo"]["name"] == "ovid" and "tools" in hello["capabilities"]
p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
tools = ask("tools/list")["result"]["tools"]
print("tools:", ", ".join(t["name"] for t in tools))
for t in tools: assert t["description"] and t["inputSchema"]["type"] == "object"
assert ask("resources/list")["error"]["code"] == -32601
guide = tool("ovid_guide")["content"][0]["text"]
assert "## The shots" in guide
s = json.load(open(story, encoding="utf-8"))
s["music"] = os.path.normpath(os.path.join(os.path.dirname(story), s["music"]))
print(tool("ovid_listen", music=s["music"])["content"][0]["text"])
look = tool("ovid_look", story=s)["content"]
open(png, "wb").write(base64.b64decode(look[0]["data"]))
print(len(look[0]["data"]) // 1024, "KB of picture\n" + look[1]["text"])
for bad in ({}, {"story": {"shots": [{"kind": "dance"}]}}, {"story": {"shots": [], "sizes": 1}}, {"file": "C:/none.json"}, {"story": {**s, "music": "C:/none.mp3"}}):
    r = tool("ovid_look", **bad)
    assert r["isError"]; print(r["content"][0]["text"])
r = tool("ovid_make", story=s, out=out, replace=True)
assert not r.get("isError"), r
print(r["content"][0]["text"])
brief = {"name": "Ovid", "claim": "Your code makes *the video*", "line": "Films from code", "facts": ["60 fps in every film", "No browser", "Any size"], "music": s["music"]}
t = tool("ovid_film", out=out, replace=True, draft=True, **brief)["content"]
assert base64.b64decode(t[0]["data"])[:4] == b"\x89PNG" and "nothing to put right" in t[1]["text"], t[1]
print(t[1]["text"], "\n", len(json.dumps(brief)) // 4, "tokens or so asked,", len(t[1]["text"]) // 4, "and a picture answered")
kept = json.load(open(out[:-4] + ".story.json", encoding="utf-8"))
assert [x["kind"] for x in kept["shots"]][-1] == "name"
assert not tool("ovid_look", story=kept).get("isError")
r = tool("ovid_film", out=out[:-4] + "-2.mp4", name="Ovid", claim="")
assert r["isError"]; print(r["content"][0]["text"])
r = tool("ovid_make", story=s, out=out)
assert r["isError"] and "already" in r["content"][0]["text"]; print(r["content"][0]["text"])
p.stdin.close()
assert p.wait(5) == 0
print("\nthe server ended when its input did")
