import json
import re
from collections import Counter
from datetime import date
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CATEGORIES = (
    ("weekly", "주간발굴단 소재", "패널들이 이번 회차에 바로 이야기할 수 있는 토크 주제."),
    ("feature", "기획영상 소재", "직접 플레이하거나 촬영해서 별도 영상으로 만들 아이디어."),
    ("live", "라이브", "진행자와 패널을 포함해 2~5명으로 진행하는 실시간 방송 기획."),
    ("other", "기타", "쇼츠·릴스, 커뮤니티 투표, 게스트 후보 등."),
)
REQUIRED = {"weekly": 10, "feature": 10}
SHORT_TABS = {"weekly": "주간 소재", "feature": "기획영상", "evidence": "근거 영상", "archive": "지난 회차"}
CAST = {
    "노피디": "nopd", "루모": "rumo", "손야희": "sonyahee", "위즐로": "wizzlo",
    "유정군": "yujeonggun", "정혁진": "jeonghyeokjin", "이솝": "isop",
}
STATUSES = {"후보", "채택", "방송완료", "보류"}
SLOTS = {"메인", "오프닝", "참여 코너", "토크", "기획", "라이브", "쇼츠", "커뮤니티", "섭외"}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

def e(value):
    return escape(str(value), quote=True)

def tab_link(key, label, count):
    short = SHORT_TABS.get(key, label)
    return (
        f'<a href="#{key}"><span class="tab-wide">{e(label)}</span>'
        f'<span class="tab-short">{e(short)}</span><span class="tab-count">{count}</span></a>'
    )

def source_link(url, label="근거 보기"):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or any(char.isspace() for char in url):
        raise ValueError("출처는 정상적인 HTTPS 주소여야 합니다.")
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'

def idea_id(idea):
    return idea.get("id") or sha256(idea["title"].encode("utf-8")).hexdigest()[:12]

def evidence_id(url):
    return "evidence-" + sha256(url.encode("utf-8")).hexdigest()[:12]

def audience_summary(audience):
    if not audience:
        return ""
    summary = f'<p>{e(audience["text"])}</p>' if audience.get("text") else ""
    comments = "".join(
        f'<li>{e(comment["text"])}{e(" · " + comment["engagement"]) if comment.get("engagement") else ""}</li>'
        for comment in (audience.get("comments") or []) if comment.get("text")
    )
    return summary + (f"<ul>{comments}</ul>" if comments else "")

def cast_member(name, host):
    css = "panel-member is-host" if name == host else "panel-member"
    role = "진행" if name == host else "패널"
    return (
        f'<span class="{css}"><img src="img/{CAST[name]}.png" alt="" width="28" height="28" loading="lazy">'
        f'{e(name)} <span class="panel-role">{role}</span></span>'
    )

def idea_card(idea, statuses):
    brief = idea["brief"]
    key = idea_id(idea)
    status = statuses.get(key, idea.get("status", "후보"))
    slot, priority = idea.get("slot", ""), idea.get("priority", "")
    minutes = idea.get("minutes", "").replace("-", "–")
    signal = idea.get("signal") or {}
    audience = audience_summary(brief.get("audienceAsking"))
    fields = [
        ("지금 다룰 이유", brief["whyNow"]),
        ("기존 방송·타 채널과 다른 점", brief.get("differentiator")),
        ("오프닝 멘트", brief["suggestedHook"]),
        ("진행·제작 방법", brief["howToAction"]),
        ("출연 구성 이유", idea.get("panelReason")),
        ("4명 편성 이유", idea.get("panelException")),
        ("쇼츠·재활용", " · ".join(brief.get("repurposeAs", []))),
        ("기존 방송과 연결", idea.get("pastCoverage")),
    ]
    details = "".join(f"<dt>{e(label)}</dt><dd>{e(text)}</dd>" for label, text in fields if text)
    if audience:
        details = f"<dt>시청자 반응</dt><dd>{audience}</dd>" + details
    links = [source_link(idea["sourceUrl"])]
    links.extend(source_link(source["url"], source["label"]) for source in idea.get("sources", []))
    evidence = idea.get("evidenceUrls", [])
    links.extend(f'<a href="#{evidence_id(url)}">근거 영상 {index}</a>' for index, url in enumerate(evidence, 1))
    if signal and signal.get("url") and signal["url"] != idea["sourceUrl"] and signal["url"] not in idea.get("evidenceUrls", []):
        links.append(source_link(signal["url"], "수치 출처"))
    if signal and signal.get("url") in idea.get("evidenceUrls", []):
        number = idea["evidenceUrls"].index(signal["url"]) + 1
        fields_text = f"근거 영상 {number}의 수집 시점 지표"
        details += f"<dt>숫자 근거</dt><dd>{e(fields_text)}</dd>"
    links.append(f'<a href="#idea-{e(key)}">이 소재 링크</a>')
    badges = [f"추천 {priority}위" if priority else "", slot, f"{minutes}분" if minutes else ""]
    stats = []
    if evidence:
        stats.append(f"근거 영상 {len(evidence)}개")
    if signal.get("multipleOfMedian") is not None:
        stats.append(f'채널 중앙값의 {signal["multipleOfMedian"]:g}배')
    for metric, label in (("views", "조회"), ("comments", "댓글")):
        if signal.get(metric) is not None:
            stats.append(f'{label} {signal[metric]:,}')
    badges_html = "".join(f'<span class="idea-badge">{e(badge)}</span>' for badge in badges if badge)
    badges_html += "".join(f'<span class="idea-badge idea-stat">{e(stat)}</span>' for stat in stats)
    if stats:
        details += f'<dt class="brief-signal">근거 지표</dt><dd class="brief-signal">{e(" · ".join(stats))}</dd>'
    badges_html += f'<span class="idea-badge idea-status">{e(status)}</span>'
    host = idea.get("host")
    members = idea.get("panel", [])
    order = [host, *(name for name in members if name != host)] if host else members
    panel = "".join(cast_member(name, host) for name in order)
    panel_html = f'<span class="idea-panel"><span>추천 출연</span>{panel}</span>' if panel else ""
    return (
        f'<details id="idea-{e(key)}" data-idea-id="{e(key)}" data-slot="{e(slot)}" data-priority="{e(priority)}">'
        f'<summary><h3>{e(idea["title"])}</h3><p>{e(idea["concept"])}</p>'
        f'<span class="idea-meta">{badges_html}</span>{panel_html}</summary>'
        f'<div class="brief"><dl>{details}</dl><p class="links">{"".join(links)}</p></div></details>'
    )

def resource_card(post, related):
    metrics = post.get("engagement", {})
    metrics_text = " · ".join(
        f"{label} {metrics[key]:,}" for key, label in (("views", "조회"), ("likes", "좋아요"), ("replies", "댓글"))
        if isinstance(metrics.get(key), int)
    )
    links = "".join(f'<a href="#idea-{e(idea_id(idea))}">{e(idea["title"])}</a>' for idea in related)
    return (
        f'<article class="resource" id="{evidence_id(post["url"])}" data-time="{e(post.get("timestamp") or "")}" '
        f'data-views="{int(metrics.get("views") or 0)}" data-creator="{e(post["displayName"])}">'
        f'<p class="muted">{e(post["displayName"])} · {e((post.get("timestamp") or "")[:10])}</p>'
        f'<h3>{source_link(post["url"], post["title"])}</h3><p class="metrics">{e(metrics_text)}</p>'
        f'<p>{e(post.get("why") or post.get("text") or "")}</p>'
        + (f'<p class="links"><strong>연결 소재</strong>{links}</p>' if links else "") + "</article>"
    )

def validate_idea(idea, urls):
    key = idea_id(idea)
    panel = idea["panel"]
    category = idea["category"]
    maximum = 5 if category == "live" else 4 if category == "weekly" else len(CAST)
    if not 2 <= len(panel) <= maximum or len(panel) != len(set(panel)) or any(name not in CAST for name in panel):
        raise ValueError(f"패널 수 또는 이름 확인 필요: {key}")
    if idea.get("host") not in panel:
        raise ValueError(f"추천 출연진 중 진행자 한 명을 지정해야 합니다: {key}")
    if category == "weekly" and len(panel) == 4 and not idea.get("panelException", "").strip():
        raise ValueError(f"주간발굴단 4명 편성 이유가 필요합니다: {key}")
    if (not ID.fullmatch(idea["id"]) or idea["status"] not in STATUSES or idea["slot"] not in SLOTS
            or not str(idea.get("panelReason", "")).strip()):
        raise ValueError(f"ID, 상태, 코너 또는 출연 구성 이유 확인 필요: {key}")
    minutes = idea["minutes"]
    if not re.fullmatch(r"[1-9]\d{0,2}(?:-[1-9]\d{0,2})?", minutes):
        raise ValueError(f"분량 확인 필요: {key}")
    duration = list(map(int, minutes.split("-")))
    if duration != sorted(duration) or duration[-1] > 300:
        raise ValueError(f"분량 범위 확인 필요: {key}")
    links = idea["evidenceUrls"]
    if len(set(links)) != len(links) or not set(links) <= urls:
        raise ValueError(f"근거 영상은 같은 회차 목록에서 골라야 합니다: {key}")
    signal = idea.get("signal")
    if signal:
        source_link(signal["url"])
        for metric in ("views", "comments"):
            if metric in signal and (type(signal[metric]) is not int or signal[metric] < 0):
                raise ValueError(f"근거 지표 확인 필요: {key}")
        ratio = signal.get("multipleOfMedian")
        if ratio is not None and (type(ratio) not in (int, float) or not 0 < ratio <= 10000):
            raise ValueError(f"중앙값 배수 확인 필요: {key}")

def render(feed, template, archive_dates=(), statuses=None, archived=False):
    updated = date.fromisoformat(feed["updated"])
    posts = feed["posts"]
    ideas = feed["ideas"]["items"]
    counts = Counter(idea["category"] for idea in ideas)
    strict = feed.get("schemaVersion") == 2
    if (any(counts[key] != value for key, value in REQUIRED.items()) or not 1 <= counts["other"] <= 10
            or (strict and not 1 <= counts["live"] <= 10)):
        raise ValueError("주간발굴단·기획영상 각 10개, 기타 1~10개가 필요합니다. 새 피드는 라이브도 1~10개 넣어 주세요.")
    if not set(counts) <= {key for key, _, _ in CATEGORIES} or len({item["title"].strip() for item in ideas}) != len(ideas):
        raise ValueError("알 수 없는 분류나 중복 기획 제목이 있습니다.")
    urls = {post["url"] for post in posts}
    if not posts or len(urls) != len(posts):
        raise ValueError("출처 영상이 비어 있거나 중복되었습니다.")
    if len({idea_id(idea) for idea in ideas}) != len(ideas):
        raise ValueError("기획 ID는 중복될 수 없습니다.")
    statuses = statuses or {}
    if any(not ID.fullmatch(key) or value not in STATUSES for key, value in statuses.items()):
        raise ValueError("공유 상태 파일의 ID 또는 상태를 확인해 주세요.")
    related = {url: [] for url in urls}
    for idea in ideas:
        fields = (idea["title"], idea["concept"], *(idea["brief"][key] for key in ("whyNow", "suggestedHook", "howToAction")))
        if not all(isinstance(value, str) and value.strip() for value in fields):
            raise ValueError("기획 필수 항목이 비어 있습니다.")
        if strict:
            validate_idea(idea, urls)
        for url in idea.get("evidenceUrls", []):
            related[url].append(idea)

    nav = []
    sections = []
    for category, name, intro in CATEGORIES:
        if not counts[category]:
            continue
        nav.append(tab_link(category, name, counts[category]))
        group = sorted((idea for idea in ideas if idea["category"] == category), key=lambda idea: idea.get("priority", 0))
        if strict and [idea["priority"] for idea in group] != list(range(1, len(group) + 1)):
            raise ValueError(f"추천 순위는 분류마다 1부터 매겨야 합니다: {category}")
        cards = "".join(idea_card(idea, statuses) for idea in group)
        sections.append(f'<section id="{category}"><h2>{name}</h2><p class="intro">{intro}</p><div class="grid">{cards}</div></section>')
    nav.append(tab_link("evidence", "근거 영상", len(posts)))
    creators = sorted({post["displayName"] for post in posts})
    options = "".join(f'<option>{e(name)}</option>' for name in creators)
    filters = (
        '<div class="filters"><label>채널 <select id="creator"><option value="">전체</option>'
        f'{options}</select></label><label>정렬 <select id="sort">'
        '<option value="popular">조회수순</option><option value="recent">최신순</option></select></label></div>'
    )
    resources = "".join(resource_card(post, related[post["url"]]) for post in posts)
    sections.append(
        '<section id="evidence"><h2>근거 영상</h2>'
        f'<p class="intro">{e(feed["evidenceNote"])}</p>{filters}'
        f'<p id="resource-count" class="muted controls-note" aria-live="polite">{len(posts)}개 영상</p>'
        f'<div class="grid resources">{resources}</div></section>'
    )
    nav.append(tab_link("archive", "회차 보관", len(archive_dates)))
    archives = "".join(
        f'<li><a href="{e(day)}.html">{e(day)} 회차</a></li>' for day in reversed(archive_dates)
    )
    status_edit = "https://github.com/rrumo/balguldan-ideas/edit/main/docs/status.json"
    sections.append(
        '<section id="archive"><h2>회차 보관</h2>'
        '<p class="intro">날짜를 선택하면 그날의 추천과 근거를 볼 수 있어요.</p>'
        f'<p class="intro"><a href="index.html">최신 회차</a> · {source_link(status_edit, "GitHub에서 진행 상태 편집")}</p>'
        f'<ul class="archive-list">{archives}</ul></section>'
    )
    date_label = "보관 회차" if archived else "갱신"
    display_date = f"{updated.year}년 {updated.month}월 {updated.day}일 {date_label} · 한국 시간"
    return (template.replace("__DATE__", display_date).replace("__NAV__", "".join(nav))
            .replace("__SECTIONS__", "".join(sections)))

def write_atomic(target, content):
    temp = target.with_suffix(".tmp")
    temp.write_text(content, encoding="utf-8")
    temp.replace(target)

if __name__ == "__main__":
    feed_path = ROOT / "feed.json"
    feed = json.loads(feed_path.read_text(encoding="utf-8"))
    day = date.fromisoformat(feed["updated"]).isoformat()
    archive_dir = ROOT / "feed"
    archive_dir.mkdir(exist_ok=True)
    archive_dates = sorted({day, *(entry.stem for entry in archive_dir.glob("????-??-??.json"))})
    for archive_day in archive_dates:
        date.fromisoformat(archive_day)
    docs = ROOT / "docs"
    statuses = json.loads((docs / "status.json").read_text(encoding="utf-8"))
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    prior = archive_dir / f"{day}.json"
    if prior.exists():
        prior = json.loads(prior.read_text(encoding="utf-8"))
        for idea in prior["ideas"]["items"]:
            if idea.get("status") not in (None, "후보") and idea_id(idea) not in statuses:
                statuses[idea_id(idea)] = idea["status"]
    html = render(feed, template, archive_dates, statuses)
    archive_html = render(feed, template, archive_dates, statuses, archived=True)
    assert html.count("<details") == len(feed["ideas"]["items"]) and '<html lang="ko">' in html
    used_by = {post["url"]: [] for post in feed["posts"]}
    for idea in feed["ideas"]["items"]:
        for url in idea.get("evidenceUrls", []):
            used_by[url].append(idea_id(idea))
    for post in feed["posts"]:
        post["usedBy"] = used_by[post["url"]]
    archive_feed = json.loads(json.dumps(feed))
    for idea in archive_feed["ideas"]["items"]:
        idea["status"] = statuses.get(idea_id(idea), idea.get("status", "후보"))
    write_atomic(archive_dir / f"{day}.json", json.dumps(archive_feed, ensure_ascii=False, indent=2) + "\n")
    write_atomic(docs / f"{day}.html", archive_html)
    write_atomic(docs / "index.html", html)
    write_atomic(feed_path, json.dumps(feed, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(feed['ideas']['items'])}개 기획 · {len(feed['posts'])}개 근거 영상")
