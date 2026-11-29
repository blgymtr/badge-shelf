"""Scan a GitHub user's public repositories and write a starting config.

Only one GitHub REST API call is needed per 100 repositories (the repo
list). Icons and READMEs come from raw.githubusercontent.com, which does
not count against the small unauthenticated API quota.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config as cfgmod
from . import net
from .icons import EXT_FOR_MIME, sniff

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"

ICON_PATHS = [
    "assets/icon.svg", "assets/icon.png", "assets/logo.svg", "assets/logo.png",
    "icon.svg", "icon.png", "logo.svg", "logo.png",
    "build/icon.png", "build/icon.svg",
    "docs/logo.svg", "docs/logo.png", "docs/icon.svg", "docs/icon.png",
    ".github/logo.svg", ".github/logo.png", "images/logo.png", "img/logo.png",
    "public/favicon.svg", "static/logo.png",
]
README_NAMES = ["README.md", "readme.md", "Readme.md", "README.markdown", "README"]
README_LINES = 40

# Hosts and patterns that are status badges, not project icons.
BADGE_HINTS = re.compile(
    r"shields\.io|badgen\.net|badge\.fury|travis-ci|circleci|codecov|coveralls|/badge|badge\.svg|"
    r"/actions/workflows/|readthedocs\.org/projects|github-readme-stats|komarev|visitor|"
    r"forthebadge|img\.youtube|buymeacoffee|ko-fi", re.I)

STOPWORDS = set("""
a an the and or but for of to in on at by with from into onto over under via as is are be
this that these those it its your my our their his her you we they i me us them
which who whom what when where why how all any some very just based using use uses
made make makes &
""".split())

# Words that only praise or qualify; they rarely help a two-word message.
FILLER = set("""
small simple fast fully offline private public calm secure local automated tiny little lightweight
minimal modern free new easy quick powerful beautiful personal own open-source cross-platform
cross-project zero-dependency yet another
""".split())

# Head nouns that usually name what a project is.
NOUNS = set("""
app apps application tool tools toolkit cli library lib framework engine editor viewer player
tracker dashboard game games bot plugin extension theme template generator converter recorder
manager launcher client server api sdk site website page pages policy docs documentation hosting
downloads releases notes images memory filter idler skill script scripts mod shader parser
compiler emulator simulator wrapper service checker analyzer scanner monitor timer calculator
font icons wallpaper starter boilerplate dotfiles portfolio blog journal notebook assistant agent
pipeline workflow action bridge interpreter recognizer reader writer builder runner
""".split())

PLATFORMS = {"windows", "macos", "mac", "linux", "ios", "android", "web", "desktop", "mobile", "browser"}

KEEP_UPPER = re.compile(r"^[A-Z0-9]{2,}$")
TOKEN_RE = re.compile(r"[^\W_][\w'+#.-]*[\w+#]|[^\W_]|[^\w\s]")


class ScanError(RuntimeError):
    pass


def prettify(name: str) -> str:
    """repo-name_like.this -> Repo Name Like This (keeps CamelCase and ACRONYMS)."""
    words = [w for w in re.split(r"[-_.\s]+", name) if w]
    out = []
    for w in words:
        if KEEP_UPPER.match(w) or any(c.isupper() for c in w[1:]):
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out) or name


def _is_word(tok: str) -> bool:
    return tok[:1].isalnum()


def _noun_phrase(tokens: list[str], max_words: int, max_chars: int) -> str | None:
    """Find "modifier modifier NOUN" where NOUN ends a phrase; prefer specific phrases."""
    best = None
    for i, tok in enumerate(tokens):
        low = tok.lower()
        if best and low in ("with", "via", "using", "through", "over", "by", "and"):
            break  # what follows is detail ("... app with an AI API")
        if low not in NOUNS:
            continue
        nxt = tokens[i + 1].lower() if i + 1 < len(tokens) else ""
        if nxt and _is_word(nxt) and nxt not in STOPWORDS and nxt not in NOUNS:
            continue  # "App Store": the phrase goes on
        mods = []
        j = i - 1
        while j >= 0 and len(mods) < max_words - 1:
            prev = tokens[j].lower()
            if not _is_word(prev) or prev in STOPWORDS or prev in FILLER:
                break
            mods.insert(0, prev)
            j -= 1
        words = mods + [low]
        while len(" ".join(words)) > max_chars and len(words) > 1:
            words.pop(0)
        phrase = " ".join(words)
        if len(phrase) > max_chars:
            continue
        # A phrase made only of a platform and a generic noun ("windows app") is a weak pick.
        weak = len(words) == 1 or all(w in PLATFORMS or w in ("app", "tool", "application") for w in words)
        if best is None or (best[1] and not weak):
            best = (phrase, weak)
        if not weak:
            break
    return best[0] if best else None


def short_message(description: str | None, language: str | None = None, max_words: int = 3,
                  max_chars: int = 24) -> str:
    """Pick a short message (two or three words) from a repo description."""
    text = (description or "").strip()
    tokens = TOKEN_RE.findall(text)
    phrase = _noun_phrase(tokens, max_words, max_chars)
    if phrase:
        return phrase
    # No known noun: take the first meaningful words of the first clause.
    first = re.split(r"\s[-–—|:]\s|[.;!?(\[]\s?|,\s|:\s", text, maxsplit=1)[0]
    picked = []
    for w in TOKEN_RE.findall(first):
        low = w.lower()
        if not _is_word(low) or low in STOPWORDS or low in FILLER:
            continue
        if len(" ".join(picked + [low])) > max_chars:
            break
        picked.append(low)
        if len(picked) >= max_words:
            break
    if picked:
        return " ".join(picked)
    return (language or "project").lower()


def _api_json(url: str):
    status, body, headers = net.http_get(url, net.github_headers())
    if status == 404:
        raise ScanError("GitHub user not found")
    if status in (403, 429):
        reset = headers.get("X-RateLimit-Reset") or headers.get("x-ratelimit-reset")
        hint = " Set GITHUB_TOKEN to raise the limit." if "Authorization" not in net.github_headers() else ""
        raise ScanError(f"GitHub API rate limit or access error (HTTP {status}, reset {reset}).{hint}")
    if status != 200:
        raise ScanError(f"GitHub API returned HTTP {status} for {url}")
    return json.loads(body.decode("utf-8"))


def list_repos(user: str, include_forks=False, include_archived=False) -> list[dict]:
    if not re.match(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$", user):
        raise ScanError(f"{user!r} is not a valid GitHub user name")
    repos, page = [], 1
    while True:
        q = urllib.parse.urlencode({"per_page": 100, "page": page, "type": "owner", "sort": "pushed"})
        batch = _api_json(f"{API}/users/{user}/repos?{q}")
        if not isinstance(batch, list):
            raise ScanError("unexpected GitHub API response")
        repos.extend(batch)
        if len(batch) < 100 or page >= 10:
            break
        page += 1
    out = []
    for r in repos:
        if r.get("private"):
            continue
        if r.get("fork") and not include_forks:
            continue
        if r.get("archived") and not include_archived:
            continue
        if r.get("name", "").lower() == user.lower():   # the profile README repo itself
            continue
        out.append(r)
    return out


def raw_url(owner: str, repo: str, branch: str, path: str) -> str:
    return f"{RAW}/{owner}/{repo}/{urllib.parse.quote(branch)}/{urllib.parse.quote(path)}"


def _raw_get(owner, repo, branch, path):
    status, body, _ = net.http_get(raw_url(owner, repo, branch, path))
    return body if status == 200 else None


def readme_image(text: str) -> str | None:
    """First <img src> or ![](...) in the top of a README that is not a status badge."""
    head = "\n".join(text.splitlines()[:README_LINES])
    pattern = re.compile(r"<img\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"']|!\[[^\]]*\]\(\s*<?([^)\s>]+)", re.I)
    for m in pattern.finditer(head):
        src = (m.group(1) or m.group(2) or "").strip()
        if not src or src.startswith("data:") or BADGE_HINTS.search(src):
            continue
        return src
    return None


def resolve_readme_src(src: str, owner: str, repo: str, branch: str) -> str | None:
    if src.startswith(("http://", "https://")):
        m = re.match(r"^https://github\.com/([^/]+)/([^/]+)/(?:blob|raw)/([^/]+)/(.+)$", src)
        if m:
            return raw_url(m.group(1), m.group(2), m.group(3), urllib.parse.unquote(m.group(4)))
        return src
    if src.startswith("//"):
        return "https:" + src
    path = urllib.parse.unquote(src.split("#")[0].split("?")[0])
    while path.startswith(("./", "/")):
        path = path[2:] if path.startswith("./") else path[1:]
    if not path or ".." in path.split("/"):
        return None
    return raw_url(owner, repo, branch, path)


def find_icon(owner: str, repo: str, branch: str) -> tuple[str, bytes] | None:
    """Return (source description, bytes) of the best icon candidate, or None."""
    for path in ICON_PATHS:
        data = _raw_get(owner, repo, branch, path)
        if data and sniff(data):
            return path, data
    for name in README_NAMES:
        data = _raw_get(owner, repo, branch, name)
        if data is None:
            continue
        src = readme_image(data.decode("utf-8", "replace"))
        if src:
            url = resolve_readme_src(src, owner, repo, branch)
            if url:
                status, img, _ = net.http_get(url)
                if status == 200 and sniff(img):
                    return f"README: {src}", img
        break
    return None


def _group_key(repo: dict, group_by: str) -> str:
    if group_by == "language":
        return repo.get("language") or "Other"
    if group_by == "topic":
        topics = repo.get("topics") or []
        return prettify(topics[0]) if topics else "Other"
    return "Projects"


def scan(user: str, config_path: str | Path, include_forks=False, include_archived=False,
         group_by: str = "none", fetch_icons: bool = True, log=print, workers: int = 8) -> dict:
    """Build a config for ``user`` and write it (plus downloaded icons) next to ``config_path``."""
    config_path = Path(config_path)
    base = config_path.parent
    repos = list_repos(user, include_forks, include_archived)
    log(f"found {len(repos)} public repositories for {user}")

    def work(r):
        if not fetch_icons:
            return r, None
        try:
            return r, find_icon(r["owner"]["login"], r["name"], r.get("default_branch") or "main")
        except Exception as exc:  # network trouble for one repo must not stop the scan
            log(f"  {r['name']}: icon lookup failed ({exc})")
            return r, None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        results = list(pool.map(work, repos))

    cfg = cfgmod.new_config(user)
    cfg["banner"]["title"] = user
    groups: dict[str, list] = {}
    icon_dir = base / "icons"
    used = set()
    for r, found in results:
        bid = cfgmod.slug(r["name"])
        while bid in used:
            bid += "-2"
        used.add(bid)
        icon = "monogram"
        if found:
            src, data = found
            ext = EXT_FOR_MIME.get(sniff(data), ".img")
            icon_dir.mkdir(parents=True, exist_ok=True)
            for old in icon_dir.glob(f"{bid}.*"):
                old.unlink()
            (icon_dir / f"{bid}{ext}").write_bytes(data)
            icon = f"icons/{bid}{ext}"
            log(f"  {r['name']}: icon from {src}")
        else:
            log(f"  {r['name']}: no icon found, using a monogram")
        b = cfgmod.new_badge(bid, prettify(r["name"]), short_message(r.get("description"), r.get("language")),
                             r.get("html_url") or f"https://github.com/{user}/{r['name']}", icon)
        b["repo"] = r.get("full_name") or f"{user}/{r['name']}"
        groups.setdefault(_group_key(r, group_by), []).append(b)
    cfg["groups"] = [{"title": title, "badges": items} for title, items in groups.items()] or \
        [{"title": "Projects", "badges": []}]
    cfgmod.save(cfg, config_path)
    return cfgmod.load(config_path)
