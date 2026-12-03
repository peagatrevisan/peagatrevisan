"""
Gera dark_mode.svg e light_mode.svg: card estilo Neofetch para o README do perfil.
Roda no GitHub Actions todo dia (ver .github/workflows/build.yaml).

Variáveis de ambiente:
  ACCESS_TOKEN   token do GitHub (secret ACCESS_TOKEN no repositório)
  USER_NAME      usuário do GitHub (padrão: peagatrevisan)
  CONTACT_EMAIL  e-mail exibido no card (variável do repositório)
  OFFLINE=1      não consulta a API (útil para testar)
"""
import datetime as dt
import html
import json
import os
import time
import urllib.request

USER = os.environ.get("USER_NAME", "peagatrevisan")
TOKEN = os.environ.get("ACCESS_TOKEN", "")
OFFLINE = os.environ.get("OFFLINE") == "1"
EMAIL = os.environ.get("CONTACT_EMAIL") or "your.email@example.com"

# ---------------------------------------------------------------------------
# EDITE AQUI: seus dados
# ---------------------------------------------------------------------------
BIRTHDAY = None   # ex.: dt.date(2000, 5, 17) -> o "Uptime" vira a idade exata
AGE_FALLBACK = 26 # usado enquanto BIRTHDAY for None

LINE_WIDTH = 60   # largura (em caracteres) da coluna de informações

INFO = [
    ("title", f"{USER}@github"),
    ("kv", "OS", "Chemical Engineer, UFSM"),
    ("kv", "Uptime", "{uptime}"),
    ("kv", "Host", "Florianopolis, SC, Brazil"),
    ("kv", "Kernel", "Applied AI, Automation & Data"),
    ("kv", "Studying", "Data Engineering Postgrad, DSA"),
    ("blank",),
    ("kv", "Languages.Programming", "Python, SQL, Apps Script, VBA"),
    ("kv", "Languages.Data", "Power BI, Excel, ETL, PySpark"),
    ("kv", "Languages.Real", "Portuguese, English, French"),
    ("blank",),
    ("kv", "Hobbies.Sport", "Brazilian Jiu-Jitsu"),
    ("blank",),
    ("section", "Contact"),
    ("kv", "Email", "{email}"),
    ("kv", "LinkedIn", "pedro-henrique-trevisan"),
    ("blank",),
    ("section", "GitHub Stats"),
    ("stats_repos",),
    ("stats_commits",),
    ("stats_loc",),
]

THEMES = {
    "dark": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff",
                 dots="#616e7f", ascii="#c9d1d9", add="#3fb950", dele="#f85149"),
    "light": dict(bg="#f6f8fa", text="#24292f", key="#953800", value="#0a3069",
                  dots="#c2cfde", ascii="#24292f", add="#1a7f37", dele="#cf222e"),
}

# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------

def uptime():
    if not BIRTHDAY:
        return f"{AGE_FALLBACK} years"
    t = dt.date.today()
    y, m, d = t.year - BIRTHDAY.year, t.month - BIRTHDAY.month, t.day - BIRTHDAY.day
    if d < 0:
        m -= 1
        d += (t.replace(day=1) - dt.timedelta(days=1)).day
    if m < 0:
        y -= 1
        m += 12
    s = lambda n, w: f"{n} {w}{'s' if n != 1 else ''}"
    return f"{s(y, 'year')}, {s(m, 'month')}, {s(d, 'day')}"


def _req(url, body=None):
    headers = {"Authorization": f"bearer {TOKEN}", "User-Agent": USER}
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(r, timeout=60) as resp:
        return resp.status, json.loads(resp.read() or b"null")


def gql(query, **variables):
    _, out = _req("https://api.github.com/graphql", {"query": query, "variables": variables})
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]


def github_stats():
    if OFFLINE or not TOKEN:
        return dict(repos=0, contributed=0, stars=0, commits=0, followers=0, add=0, dele=0)

    base = gql("""query($login:String!){ user(login:$login){
        createdAt followers{totalCount}
        repositories(ownerAffiliations:OWNER, first:100, isFork:false){
          totalCount nodes{ nameWithOwner stargazerCount } }
        repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY]){totalCount}
    }}""", login=USER)["user"]

    repos = base["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)

    commits = 0  # soma ano a ano desde a criação da conta
    start = dt.datetime.fromisoformat(base["createdAt"].replace("Z", "+00:00")).year
    for year in range(start, dt.date.today().year + 1):
        c = gql("""query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
            contributionsCollection(from:$from,to:$to){
              totalCommitContributions restrictedContributionsCount } } }""",
                login=USER, **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})
        cc = c["user"]["contributionsCollection"]
        commits += cc["totalCommitContributions"] + cc["restrictedContributionsCount"]

    add = dele = 0  # linhas de código: suas adições/remoções em cada repositório seu
    for r in repos:
        url = f"https://api.github.com/repos/{r['nameWithOwner']}/stats/contributors"
        data = None
        for _ in range(6):  # a API responde 202 enquanto calcula
            try:
                status, data = _req(url)
            except Exception as err:  # falha de rede passageira: tenta de novo
                print("aviso:", r["nameWithOwner"], err)
                status, data = 0, None
            if status == 200:
                break
            time.sleep(5)
        if not isinstance(data, list):
            continue
        for c in data:
            if c.get("author") and c["author"]["login"].lower() == USER.lower():
                add += sum(w["a"] for w in c["weeks"])
                dele += sum(w["d"] for w in c["weeks"])

    return dict(repos=base["repositories"]["totalCount"],
                contributed=base["repositoriesContributedTo"]["totalCount"],
                stars=stars, commits=commits,
                followers=base["followers"]["totalCount"], add=add, dele=dele)

# ---------------------------------------------------------------------------
# SVG
# ---------------------------------------------------------------------------
FONT = 16
CW = FONT * 0.6
LH = 20
PAD = 20
ART_FONT = 7.6   # fonte menor na arte = mais resolucao no rosto
ART_CW = ART_FONT * 0.6
ART_LH = ART_FONT * 1.1
esc = html.escape


def kv_line(key, value, width=LINE_WIDTH, prefix=". "):
    n = max(1, width - len(prefix) - len(key) - 2 - len(value) - 1)
    return [("text", prefix), ("key", key), ("text", ": "), ("dots", "." * n + " "), ("value", value)]


def pair_line(k1, v1, k2, v2, width=LINE_WIDTH):
    half = width // 2 + 2
    return kv_line(k1, v1, half) + [("text", " | ")] + kv_line(k2, v2, width - half - 3, prefix="")


def info_lines(st):
    up = uptime()
    lines = []
    for item in INFO:
        kind = item[0]
        if kind == "title":
            t = item[1]
            lines.append([("text", t + " "), ("dots", "-" * (LINE_WIDTH - len(t) - 1))])
        elif kind == "section":
            t = f"- {item[1]} "
            lines.append([("text", t), ("dots", "-" * (LINE_WIDTH - len(t)))])
        elif kind == "kv":
            lines.append(kv_line(item[1], item[2].replace("{uptime}", up).replace("{email}", EMAIL)))
        elif kind == "blank":
            lines.append([("text", "")])
        elif kind == "stats_repos":
            lines.append(pair_line("Repos", f"{st['repos']} {{Contributed: {st['contributed']}}}",
                                   "Stars", f"{st['stars']:,}"))
        elif kind == "stats_commits":
            lines.append(pair_line("Commits", f"{st['commits']:,}", "Followers", f"{st['followers']:,}"))
        elif kind == "stats_loc":
            a, d = f"{st['add']:,}++", f"{st['dele']:,}--"
            v = f"{st['add'] - st['dele']:,} ( "
            seg = kv_line("Lines of Code", v + a + ", " + d + " )")[:-1]
            lines.append(seg + [("value", v), ("add", a), ("text", ", "), ("dele", d), ("text", " )")])
    return lines


def render(theme, ascii_art, st):
    c = THEMES[theme]
    art = ascii_art.splitlines()
    art_cols = max(len(l) for l in art)
    lines = info_lines(st)
    art_h = len(art) * ART_LH
    info_h = len(lines) * LH
    x_info = PAD + art_cols * ART_CW + 30
    width = int(x_info + LINE_WIDTH * CW + PAD)
    height = int(PAD * 2 + max(art_h, info_h))
    art_y0 = PAD + (max(art_h, info_h) - art_h) / 2

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" font-family="ConsolasFallback,Consolas,\'Courier New\',monospace" '
           f'width="{width}px" height="{height}px" font-size="{FONT}px">',
           "<style>@font-face{src:local('Consolas'),local('Consolas Bold');font-family:'ConsolasFallback';"
           "font-display:swap;-webkit-size-adjust:109%;size-adjust:109%;}"
           f".key{{fill:{c['key']};}} .value{{fill:{c['value']};}} .dots{{fill:{c['dots']};}} "
           f".add{{fill:{c['add']};}} .dele{{fill:{c['dele']};}} text,tspan{{white-space:pre;}}</style>",
           f'<rect width="{width}px" height="{height}px" fill="{c["bg"]}" rx="15"/>',
           f'<text x="{PAD}" y="{art_y0 + ART_LH:.1f}" fill="{c["ascii"]}" font-size="{ART_FONT}px">']
    for i, l in enumerate(art):
        out.append(f'<tspan x="{PAD}" y="{art_y0 + (i + 1) * ART_LH - 2:.1f}">{esc(l)}</tspan>')
    out.append("</text>")
    out.append(f'<text x="{x_info:.0f}" y="{PAD + LH}" fill="{c["text"]}">')
    for i, segs in enumerate(lines):
        y = PAD + (i + 1) * LH - 4
        parts = "".join(esc(t) if cls == "text" else f'<tspan class="{cls}">{esc(t)}</tspan>' for cls, t in segs)
        out.append(f'<tspan x="{x_info:.0f}" y="{y}">{parts}</tspan>')
    out.append("</text></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "ascii.txt"), encoding="utf-8") as f:
        art = f.read()
    st = github_stats()
    for theme in THEMES:
        with open(os.path.join(here, f"{theme}_mode.svg"), "w", encoding="utf-8") as f:
            f.write(render(theme, art, st))
    print("ok", st)
