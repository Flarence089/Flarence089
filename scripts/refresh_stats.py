"""Generate a restrained GitHub activity card from public events only.

No tokens are used to read GitHub data. Private repositories and events are
never queried. An empty public feed is not represented as zero contributions.
"""
import argparse
import datetime as dt
import html
import json
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

USER = "Flarence089"
OUT = Path(__file__).resolve().parents[1] / "assets" / "editorial"
BASE = "https://api.github.com"

def fetch_json(path):
    req = Request(BASE + path, headers={"Accept":"application/vnd.github+json",
        "User-Agent":"Flarence089-profile-public-activity","X-GitHub-Api-Version":"2022-11-28"})
    with urlopen(req, timeout=30) as response:
        return json.load(response)

def public_snapshot():
    user = fetch_json(f"/users/{USER}")
    if user.get("login","").lower() != USER.lower():
        raise ValueError("Unexpected GitHub user")
    # Events API exposes at most the recent public timeline. We display its
    # most recent timestamp only. We do not invent a contributions total.
    latest = None
    for page in range(1,4):
        events = fetch_json(f"/users/{USER}/events/public?per_page=100&page={page}")
        if not isinstance(events,list): raise ValueError("Unexpected events response")
        for event in events:
            if event.get("public") is not True: continue
            stamp = event.get("created_at")
            if not isinstance(stamp,str): continue
            moment = dt.datetime.fromisoformat(stamp.replace("Z","+00:00")).astimezone(dt.timezone.utc)
            if latest is None or moment>latest:latest=moment
        if len(events)<100: break
    return {"last_public_event":latest.date().isoformat() if latest else None,
            "date":dt.datetime.now(dt.timezone.utc).date().isoformat()}

def txt(x,y,value,size=14,color="#b7c3d6",weight="400"):
    return f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(value))}</text>'

def svg(data,w):
    mobile=w<700; h=113 if mobile else 106
    date=dt.date.fromisoformat(data["date"]).isoformat()
    raw=data.get("last_public_event")
    if raw is not None:
        last=dt.date.fromisoformat(raw).isoformat()
        desc=f"Latest public event: {last} UTC"
    else:
        desc="Explore the live contribution calendar."
    inside=txt(20,37,"GitHub activity",28 if mobile else 31,"#e3eaf5","700")
    inside+=txt(20,65,desc,16 if mobile else 17)
    inside+=txt(20,91,f"Public API checked {date} UTC",14 if mobile else 14,"#a4b4cd")
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Public GitHub activity"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="#141c2c" stroke="#525e74" stroke-width="2"/>{inside}</svg>\n'

def render(data, out=OUT):
    files={f"activity-{mode}.svg":svg(data,w) for mode,w in [("desktop",1060),("mobile",520)]}
    for v in files.values():ET.fromstring(v)
    out.mkdir(parents=True,exist_ok=True)
    for name,value in files.items():(out/name).write_text(value,encoding="utf-8")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--fixture",type=Path)
    parser.add_argument("--output",type=Path,default=OUT)
    options=parser.parse_args()
    render(json.loads(options.fixture.read_text()) if options.fixture else public_snapshot(),options.output)
if __name__=="__main__":main()
