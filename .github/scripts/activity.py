"""Draws activity.svg and activity-mobile.svg from the GitHub GraphQL API."""
import json, os, sys, urllib.request

# Repositories left out of the language mix (portfolio_ has committed build output).
SKIP = {"portfolio_"}
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{name
  languages(first:10){edges{size node{name color}}}}}}}"""

def fetch(user, token):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + token})
    body = json.load(urllib.request.urlopen(req))
    if "errors" in body:
        sys.exit(str(body["errors"]))
    return body["data"]["user"]

def draw(user, w):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in cal["weeks"]]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        if repo["name"] in SKIP:
            continue
        for edge in repo["languages"]["edges"]:
            n = edge["node"]
            size, _ = langs.get(n["name"], (0, None))
            langs[n["name"]] = (size + edge["size"], n["color"] or "#8B93B5")
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:5]
    total = sum(v[0] for _, v in top) or 1
    sans = "'Segoe UI',Helvetica,Arial,sans-serif"
    def text(x, y, s, size=12, fill="#9AA4C7", weight=400):
        return f'<text x="{x}" y="{y}" font-family="{sans}" font-size="{size}" font-weight="{weight}" fill="{fill}">{s}</text>'
    cols = 5 if w > 500 else 2
    h = 250 + ((len(top) + cols - 1) // cols) * 22
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="#0B0E17" stroke="#252D47"/>',
           text(24, 46, cal["totalContributions"], 30, "#F1F3FF", 700),
           text(24, 66, "contributions in the last year"),
           text(w - 150, 46, user["repositories"]["totalCount"], 30, "#F1F3FF", 700),
           text(w - 150, 66, "public repositories")]
    peak = max(weeks) or 1
    step = (w - 48) / len(weeks)
    for i, v in enumerate(weeks):
        bar = 3 + 66 * v / peak
        out.append(f'<rect x="{24+i*step:.1f}" y="{156-bar:.1f}" width="{step*.68:.1f}" height="{bar:.1f}" rx="1.5" fill="{"#6D8BFF" if v else "#252D47"}"/>')
    out += [text(24, 174, "weekly contributions", 11), text(24, 206, "Languages across public repositories", 13, "#F1F3FF", 600)]
    x = 24.0
    for _, (size, color) in top:
        seg = (w - 48) * size / total
        out.append(f'<rect x="{x:.1f}" y="218" width="{max(seg-2,1):.1f}" height="8" rx="3" fill="{color}"/>')
        x += seg
    for i, (name, (size, color)) in enumerate(top):
        cx, cy = 24 + (i % cols) * ((w - 48) / cols), 248 + (i // cols) * 22
        out.append(f'<circle cx="{cx+4}" cy="{cy-4}" r="4" fill="{color}"/>' + text(cx + 14, cy, f"{name} {100*size/total:.0f}%"))
    return "".join(out) + "</svg>"

if __name__ == "__main__":
    data = fetch(os.environ["GH_USER"], os.environ["GH_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    for name, width in (("activity", 860), ("activity-mobile", 420)):
        with open(f"dist/{name}.svg", "w") as f:
            f.write(draw(data, width))
