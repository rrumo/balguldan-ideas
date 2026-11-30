import json
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CATEGORIES = (
    ("weekly", "주간발굴단 소재", "패널들이 이번 회차에 바로 이야기할 수 있는 토크 주제."),
    ("feature", "기획영상 소재", "직접 플레이하거나 촬영해서 별도 영상으로 만들 아이디어."),
    ("other", "기타", "쇼츠·릴스, 커뮤니티 투표, 게스트 후보 등."),
)
REQUIRED = {"weekly": 10, "feature": 10}

def e(value):
    return escape(str(value), quote=True)

def source_link(url, label="근거 보기"):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or any(char.isspace() for char in url):
        raise ValueError("출처는 정상적인 HTTPS 주소여야 합니다.")
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'

def idea_card(idea):
    brief = idea["brief"]
    fields = [
        ("지금 다룰 이유", brief["whyNow"]),
        ("오프닝 멘트", brief["suggestedHook"]),
        ("진행·제작 방법", brief["howToAction"]),
        ("쇼츠·재활용", " · ".join(brief.get("repurposeAs", []))),
        ("기존 방송과 연결", idea.get("pastCoverage")),
    ]
    details = "".join(f"<dt>{e(label)}</dt><dd>{e(text)}</dd>" for label, text in fields if text)
    links = [source_link(idea["sourceUrl"])]
    links.extend(source_link(source["url"], source["label"]) for source in idea.get("sources", []))
    return (
        f'<details><summary><h3>{e(idea["title"])}</h3><p>{e(idea["concept"])}</p></summary>'
        f'<div class="brief"><dl>{details}</dl><p class="links">{"".join(links)}</p></div></details>'
    )

def resource_card(post):
    metrics = post.get("engagement", {})
    metrics_text = " · ".join(
        f"{label} {metrics[key]:,}" for key, label in (("views", "조회"), ("likes", "좋아요"), ("replies", "댓글"))
        if isinstance(metrics.get(key), int)
    )
    return (
        f'<article class="resource" data-time="{e(post.get("timestamp") or "")}" '
        f'data-views="{int(metrics.get("views") or 0)}" data-creator="{e(post["displayName"])}">'
        f'<p class="muted">{e(post["displayName"])} · {e((post.get("timestamp") or "")[:10])}</p>'
        f'<h3>{source_link(post["url"], post["title"])}</h3><p class="metrics">{e(metrics_text)}</p>'
        f'<p>{e(post.get("why") or post.get("text") or "")}</p></article>'
    )

def render(feed, template):
    updated = date.fromisoformat(feed["updated"])
    posts = feed["posts"]
    ideas = feed["ideas"]["items"]
    counts = Counter(idea["category"] for idea in ideas)
    if any(counts[key] != value for key, value in REQUIRED.items()) or not 1 <= counts["other"] <= 10:
        raise ValueError("주간발굴단 10개, 기획영상 10개, 기타 1~10개가 필요합니다.")
    if set(counts) != {key for key, _, _ in CATEGORIES} or len({item["title"].strip() for item in ideas}) != len(ideas):
        raise ValueError("알 수 없는 분류나 중복 기획 제목이 있습니다.")
    if not posts or len({post["url"] for post in posts}) != len(posts):
        raise ValueError("출처 영상이 비어 있거나 중복되었습니다.")
    for idea in ideas:
        fields = (idea["title"], idea["concept"], *(idea["brief"][key] for key in ("whyNow", "suggestedHook", "howToAction")))
        if not all(isinstance(value, str) and value.strip() for value in fields):
            raise ValueError("기획 필수 항목이 비어 있습니다.")

    nav = []
    sections = []
    for category, name, intro in CATEGORIES:
        nav.append(f'<a href="#{category}">{name}<span>{counts[category]}</span></a>')
        cards = "".join(idea_card(idea) for idea in ideas if idea["category"] == category)
        sections.append(f'<section id="{category}"><h2>{name}</h2><p class="intro">{intro}</p><div class="grid">{cards}</div></section>')
    nav.append(f'<a href="#evidence">근거 영상<span>{len(posts)}</span></a>')
    creators = sorted({post["displayName"] for post in posts})
    options = "".join(f'<option>{e(name)}</option>' for name in creators)
    filters = (
        '<div class="filters"><label>채널 <select id="creator"><option value="">전체</option>'
        f'{options}</select></label><label>정렬 <select id="sort">'
        '<option value="popular">조회수순</option><option value="recent">최신순</option></select></label></div>'
    )
    resources = "".join(resource_card(post) for post in posts)
    sections.append(
        '<section id="evidence"><h2>근거 영상</h2>'
        f'<p class="intro">{e(feed["evidenceNote"])}</p>{filters}'
        f'<p id="resource-count" class="muted controls-note" aria-live="polite">{len(posts)}개 영상</p>'
        f'<div class="grid resources">{resources}</div></section>'
    )
    display_date = f"{updated.year}년 {updated.month}월 {updated.day}일 갱신 · 한국 시간"
    return (template.replace("__DATE__", display_date).replace("__NAV__", "".join(nav))
            .replace("__SECTIONS__", "".join(sections)))

if __name__ == "__main__":
    feed = json.loads((ROOT / "feed.json").read_text(encoding="utf-8"))
    html = render(feed, (ROOT / "template.html").read_text(encoding="utf-8"))
    assert html.count("<details>") == len(feed["ideas"]["items"]) and "<html lang=\"ko\">" in html
    target = ROOT / "docs" / "index.html"
    temp = target.with_suffix(".tmp")
    temp.write_text(html, encoding="utf-8")
    temp.replace(target)
    print(f"{len(feed['ideas']['items'])}개 기획 · {len(feed['posts'])}개 근거 영상")
