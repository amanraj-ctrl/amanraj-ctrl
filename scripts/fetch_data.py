#!/usr/bin/env python3
"""Fetch public GitHub data into data/. Needs GITHUB_TOKEN (read access to public data is enough)."""
import json, os, pathlib, sys, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/profile.json").read_text())


def http(url, payload=None):
    headers = {"User-Agent": "profile-readme-generator"}
    if payload:  # the token goes to the API only, never to the avatar host
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(url, json.dumps(payload).encode() if payload else None, headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == 3 or (isinstance(e, urllib.error.HTTPError) and e.code < 500):
                raise
            time.sleep(2 ** attempt)


def gql(query, **variables):
    out = json.loads(http("https://api.github.com/graphql", {"query": query, "variables": variables}))
    if out.get("errors"):
        sys.exit("GitHub API error: " + json.dumps(out["errors"]))
    return out["data"]


CAL = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"


def days(calendar):
    return [[d["date"], d["contributionCount"]] for w in calendar["weeks"] for d in w["contributionDays"]]


def main():
    login = CFG["username"]
    user = gql("""query($l:String!){user(login:$l){createdAt avatarUrl(size:320)
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{name isFork stargazerCount
        languages(first:10){edges{size node{name}}}}}
      contributionsCollection{contributionYears %s}}
      prs:search(query:"author:%s is:pr is:merged is:public",type:ISSUE){issueCount}}""" % (CAL, login), l=login)
    merged, user = user["prs"]["issueCount"], user["user"]
    years = user["contributionsCollection"]["contributionYears"]
    by_year = gql("query($l:String!){user(login:$l){%s}}" % " ".join(
        f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{CAL}}}' for y in years), l=login)["user"]
    projects = gql("{%s}" % " ".join(
        'p%d:repository(owner:"%s",name:"%s"){pushedAt stargazerCount forkCount primaryLanguage{name}}' % (i, *p["repo"].split("/"))
        for i, p in enumerate(CFG["projects"]) if p["repo"]))

    own = [r for r in user["repositories"]["nodes"] if not r["isFork"]]
    langs = {}
    for r in own:
        if r["name"] == login:  # this generator is not part of the portfolio
            continue
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    history = sorted(d for y in years for d in days(by_year[f"y{y}"]["contributionCalendar"]))
    best = run = 0
    for _, n in history:
        run = run + 1 if n else 0
        best = max(best, run)

    data = {
        "since": user["createdAt"][:10],
        "repos": len(own),
        "stars": sum(r["stargazerCount"] for r in own),
        "merged_prs": merged,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "lifetime": sum(n for _, n in history),
        "active_days": sum(1 for _, n in history if n),
        "longest_streak": best,
        "year": days(user["contributionsCollection"]["contributionCalendar"]),
        "projects": {p["id"]: {"pushed": projects[f"p{i}"]["pushedAt"][:10], "stars": projects[f"p{i}"]["stargazerCount"],
                               "forks": projects[f"p{i}"]["forkCount"], "language": (projects[f"p{i}"]["primaryLanguage"] or {}).get("name")}
                     for i, p in enumerate(CFG["projects"]) if p["repo"]},
    }
    (ROOT / "data/github.json").write_text(json.dumps(data, indent=1) + "\n")
    (ROOT / "data/avatar.img").write_bytes(http(user["avatarUrl"]))
    print(f"{login}: {data['lifetime']} contributions, {data['repos']} repositories")


if __name__ == "__main__":
    main()
