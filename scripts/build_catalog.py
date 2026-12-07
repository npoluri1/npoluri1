"""Builds PROJECTS.md (a colourful catalogue of every public repo) and refreshes
the project counters in README.md between the PROJECTS:START / PROJECTS:END markers.
Runs daily from .github/workflows/catalog.yml using the built-in GITHUB_TOKEN."""
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "npoluri1")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
NL = chr(10)

CATEGORIES = [
    ("🤖 Agentic AI & Multi-Agent Systems", "7F00FF",
     ["agent", "agentic", "langgraph", "crewai", "autogen", "multi-agent", "mcp", "orchestr", "copilot", "assistant", "ira", "momentum"]),
    ("🧠 RAG, Knowledge & Enterprise AI", "E100FF",
     ["rag", "knowledge", "pdf", "qa", "retriev", "vector", "embedding", "enterprise", "mind", "search", "graphrag", "llamaindex"]),
    ("✨ LLM Apps & Generative AI", "FF6A00",
     ["llm", "gpt", "genai", "generative", "ai", "openai", "claude", "gemini", "ollama", "prompt", "chatbot", "chat", "film", "video", "voice", "digest", "meeting"]),
    ("📊 Data, ML & MLOps", "00A67E",
     ["ml", "data", "model", "train", "mlops", "analytics", "kpi", "pandas", "spark", "forecast", "predict", "toto", "dashboard", "notebook"]),
    ("🌐 Full-Stack & Web Apps", "3178C6",
     ["react", "next", "web", "app", "frontend", "ui", "blog", "portal", "hub", "site", "mobile", "flutter"]),
    ("☕ Backend, Java & Microservices", "ED8B00",
     ["spring", "java", "api", "service", "microservice", "bank", "medical", "go", "kafka", "jenkins", "backend"]),
    ("☁️ DevOps, Cloud & Tools", "2496ED",
     ["docker", "kubernetes", "k8s", "terraform", "aws", "azure", "gcp", "devops", "ci", "cd", "infra", "deploy", "proxy", "tool", "cli"]),
    ("📚 Learning, Lists & Experiments", "FFD200",
     ["learn", "awesome", "course", "tutorial", "docs", "guide", "practice", "test", "demo", "sample", "git"]),
]
OTHER = ("🧩 Other Projects", "9AA0B8")
LANG_COLORS = {"Python": "3776AB", "TypeScript": "3178C6", "JavaScript": "F7DF1E", "Java": "ED8B00",
               "Go": "00ADD8", "HTML": "E34F26", "CSS": "1572B6", "Jupyter Notebook": "F37626",
               "Kotlin": "7F52FF", "C#": "239120", "Shell": "4EAA25", "Vue": "4FC08D", "Dart": "0175C2"}


def fetch_repos():
    repos, page = [], 1
    while True:
        url = "https://api.github.com/users/" + USER + "/repos?per_page=100&type=owner&sort=updated&page=" + str(page)
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   **({"Authorization": "Bearer " + TOKEN} if TOKEN else {})})
        with urllib.request.urlopen(req) as r:
            batch = json.load(r)
        if not batch:
            return repos
        repos += batch
        page += 1


def categorise(repo):
    text = " ".join([repo["name"], repo.get("description") or "", " ".join(repo.get("topics") or [])]).lower()
    words = set(re.split("[^a-z0-9]+", text.replace("_", "-").replace("-", " ")))
    best, best_score = OTHER, 0
    for title, color, keys in CATEGORIES:
        score = sum(2 if k in words else (1 if len(k) > 3 and k in text else 0) for k in keys)
        if score > best_score:
            best, best_score = (title, color), score
    return best


def badge(label, color, logo=""):
    label = label.replace("-", "--").replace("_", "__").replace(" ", "_")
    label = urllib.parse.quote(label, safe="_-.")
    return ("![](https://img.shields.io/badge/-" + label + "-" + color
            + ("?logo=" + logo + "&logoColor=white" if logo else "") + ")")


def row(repo):
    name, url = repo["name"], repo["html_url"]
    desc = (repo.get("description") or "").replace("|", "/").strip() or "_No description yet_"
    lang = repo.get("language") or ""
    lang_b = badge(lang, LANG_COLORS.get(lang, "6E7681")) if lang else ""
    stars = "⭐ " + str(repo["stargazers_count"]) if repo["stargazers_count"] else ""
    updated = repo["pushed_at"][:10]
    home = " · [🌐 demo](" + repo["homepage"] + ")" if repo.get("homepage") else ""
    return "| **[" + name + "](" + url + ")**" + home + " | " + desc + " | " + lang_b + " | " + stars + " | " + updated + " |"


def main():
    repos = [r for r in fetch_repos() if not r.get("private")]
    own = [r for r in repos if not r["fork"] and not r.get("archived") and r["name"].lower() != USER.lower()]
    forks = [r for r in repos if r["fork"]]
    groups = {}
    for r in own:
        groups.setdefault(categorise(r), []).append(r)
    order = [(t, c) for t, c, _ in CATEGORIES] + [OTHER]
    langs = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    total_stars = sum(r["stargazers_count"] for r in own)
    now = datetime.now(timezone.utc).strftime("%d %b %Y")

    out = ['<div align="center">', "",
           '<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7F00FF,35:E100FF,70:FF6A00,100:FFD200&height=180&section=header&text=Project%20Catalogue&fontSize=52&fontColor=ffffff&animation=fadeIn&fontAlignY=38" width="100%"/>',
           "",
           badge("Own projects " + str(len(own)), "7F00FF") + " " + badge("Total stars " + str(total_stars), "FFD200")
           + " " + badge("Forks " + str(len(forks)), "FF6A00") + " " + badge("Updated " + now, "00A67E"),
           "", "**⭐ Star anything useful. It really helps! ⭐**", "", "</div>", "", "## 🧭 Jump to", ""]
    for t, c in order:
        if groups.get((t, c)):
            anchor = re.sub("[^a-z0-9 -]", "", t.lower()).replace(" ", "-")
            out.append("- [" + t + " (" + str(len(groups[(t, c)])) + ")](#" + anchor + ")")
    if forks:
        out.append("- [🍴 Forked & Studied (" + str(len(forks)) + ")](#-forked--studied)")
    out += ["", "**Languages:** " + " ".join(badge(l + " " + str(n), LANG_COLORS.get(l, "6E7681"))
                                             for l, n in sorted(langs.items(), key=lambda x: -x[1])[:12]), ""]
    for t, c in order:
        items = groups.get((t, c))
        if not items:
            continue
        items.sort(key=lambda r: (r["stargazers_count"], r["pushed_at"]), reverse=True)
        out += ["", "## " + t, "", badge(str(len(items)) + " projects", c), "",
                "| Project | Description | Language | Stars | Updated |", "|:--|:--|:--|:--|:--|"]
        out += [row(r) for r in items]
    if forks:
        out += ["", "## 🍴 Forked & Studied", "", "<details><summary>Show " + str(len(forks)) + " forks</summary>", "",
                "| Project | Description | Language | Stars | Updated |", "|:--|:--|:--|:--|:--|"]
        out += [row(r) for r in sorted(forks, key=lambda r: r["pushed_at"], reverse=True)]
        out += ["", "</details>"]
    out += ["", '<div align="center"><sub>Auto-generated daily by GitHub Actions · back to <a href="https://github.com/npoluri1">profile</a></sub></div>', ""]
    with open("PROJECTS.md", "w", encoding="utf-8") as f:
        f.write(NL.join(out))

    # refresh counters on the profile README
    summary = [
        "<!-- PROJECTS:START -->",
        '<div align="center">', "",
        '<a href="https://github.com/' + USER + '/' + USER + '/blob/main/PROJECTS.md"><img src="https://img.shields.io/badge/📦_Browse_all_' + str(len(own))
        + '_projects-Full_catalogue-7F00FF?style=for-the-badge"/></a>',
        "", " ".join(badge(t.split(" ", 1)[1] + " " + str(len(groups.get((t, c), []))), c)
                     for t, c in order if groups.get((t, c))),
        "", "</div>", "<!-- PROJECTS:END -->"]
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    start, end = readme.find("<!-- PROJECTS:START -->"), readme.find("<!-- PROJECTS:END -->")
    if start != -1 and end != -1:
        readme = readme[:start] + NL.join(summary) + readme[end + len("<!-- PROJECTS:END -->"):]
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(readme)
    print("own", len(own), "forks", len(forks))


if __name__ == "__main__":
    main()
