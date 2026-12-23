"""Generate self-contained GitHub profile SVGs from public GitHub REST data only."""
import argparse
import datetime as dt
import html
import json
from pathlib import Path
from urllib.request import Request, urlopen

USER = "Flarence089"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "editorial"
BASE = "https://api.github.com"

def fetch_json(path):
    # No token: the endpoints are public and cannot expose private user data.
    req = Request(BASE + path, headers={"Accept": "application/vnd.github+json",
        "User-Agent": "Flarence089-profile-stat-refresh", "X-GitHub-Api-Version": "2022-11-28"})
    with urlopen(req, timeout=30) as response:
        return json.load(response)

def public_snapshot():
    user = fetch_json(f"/users/{USER}")
    if user.get("login", "").lower() != USER.lower():
        raise ValueError("Unexpected GitHub user")
    seen = set()
    for page in range(1, 4):
        events = fetch_json(f"/users/{USER}/events/public?per_page=100&page={page}")
        if not isinstance(events, list):
            raise ValueError("Unexpected GitHub events response")
        for event in events:
            if event.get("public") is True and event.get("id"):
                seen.add(str(event["id"]))
        if len(events) < 100:
            break
    return {"public_repos": user["public_repos"], "followers": user["followers"],
            "public_events": len(seen), "date": dt.datetime.now(dt.timezone.utc).date().isoformat()}

def num(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid public statistic")
    return str(value)

def txt(x,y,value,size=14,color="#aab7ca",weight="400"):
    return f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(value))}</text>'

def svg(w,h,inner,label):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label,quote=True)}"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="#141c2c" stroke="#525e74" stroke-width="2"/>{inner}</svg>\n'

def stats(data,w):
    mobile=w<700; h=92 if mobile else 104
    labels=[(num(data["public_repos"]),"PUBLIC REPOS"),(num(data["followers"]),"FOLLOWERS"),("4","SELECTED WORKS")]
    block=""
    for i,(value,label) in enumerate(labels):
        x=20+i*((w-20)//3)
        if i:block+=f'<path d="M {x-9} 20 V {h-18}" stroke="#3b4558"/>'
        block+=txt(x,45,value.zfill(2),31 if mobile else 38,"#e0e6f4","700")
        block+=txt(x,70 if mobile else 76,label,12 if mobile else 16)
    return svg(w,h,block,"Public repositories, followers, and four featured projects")

def activity(data,w):
    h=123 if w<700 else 115
    date=dt.date.fromisoformat(data["date"]).isoformat()
    value=data.get("public_events")
    if value is None:
        headline="Public activity"
        sub="Open GitHub contribution history"
    else:
        headline=f"{num(value)} public events"
        sub="Recent public events returned by GitHub API (up to 30 days)"
    if w<700 and value is not None:
        block=txt(20,39,headline,29,"#e0e6f4","700")+txt(20,65,"Recent public events, up to 30 days",14)+txt(20,91,f"Checked {date} UTC",13)
    else:
        block=txt(20,43,headline,32,"#e0e6f4","700")+txt(20,72,sub,16)+txt(20,96,f"Checked {date} UTC",14)
    return svg(w,h,block,"Public GitHub activity snapshot; link to contribution history is below")

def render(data, out=OUT):
    num(data["public_repos"]);num(data["followers"]);dt.date.fromisoformat(data["date"])
    if data.get("public_events") is not None:num(data["public_events"])
    out.mkdir(parents=True,exist_ok=True)
    files={}
    for mode,w in [("desktop",1060),("mobile",520)]:
        files[f"stats-{mode}.svg"]=stats(data,w)
        files[f"activity-{mode}.svg"]=activity(data,w)
    # Validate all content before replacing any existing files.
    import xml.etree.ElementTree as ET
    for value in files.values():ET.fromstring(value)
    for name,value in files.items():
        path=out/name; path.write_text(value,encoding="utf-8")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--fixture",type=Path,help="Render a verified offline snapshot instead of contacting GitHub")
    parser.add_argument("--output",type=Path,default=OUT)
    options=parser.parse_args()
    data=json.loads(options.fixture.read_text()) if options.fixture else public_snapshot()
    render(data,options.output)

if __name__=="__main__":main()
