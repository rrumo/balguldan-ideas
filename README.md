# 게임발굴단 소재 게시판

[게시판 열기](https://rrumo.github.io/balguldan-ideas/)

주간발굴단 방송 소재 10개, 기획영상 소재 10개, 라이브와 기타 아이디어를 모으는 게시판입니다. 근거 영상 수치는 수집 시점 기준입니다.

## 회차 갱신

`feed.json`을 갱신하고 `py -3 -X utf8 render.py`를 실행합니다. 최신 페이지는 `docs/index.html`, 회차별 데이터와 페이지는 `feed/YYYY-MM-DD.json`, `docs/YYYY-MM-DD.html`에 저장됩니다. `main` 브랜치의 `/docs`가 GitHub Pages에 게시됩니다.

같은 기획은 제목을 다듬어도 `id`를 유지합니다. 코너와 분량은 `slot`, `minutes`에, 추천 순위는 분류별로 1부터 `priority`에 기록합니다. `evidenceUrls`에는 그 회차 근거 영상 목록의 주소를 넣고, 역참조 `usedBy`는 렌더러가 채웁니다. 기사나 공식 공지 링크는 `sourceUrl` 또는 `sources`로 연결합니다. `signal`에는 검증한 지표와 그 출처만 넣습니다.

모든 콘텐츠에는 최소 두 명을 추천하고, 출연진(`panel`) 중 한 명을 진행자(`host`)로 지정합니다. 노피디나 루모가 우선이며, 둘 다 패널로 들어가면 다른 출연자 한 명이 진행을 맡습니다. 주간발굴단은 보통 2~3명이며, 4명이 꼭 필요할 때는 `panelException`에 이유를 적습니다. 라이브는 진행자 포함 2~5명입니다.

## 팀 진행 상태

저장소 쓰기 권한이 있는 멤버는 [공유 상태 파일](https://github.com/rrumo/balguldan-ideas/edit/main/docs/status.json)을 수정하고 커밋할 수 있습니다. 카드 링크에서 `#idea-` 뒤에 붙는 ID를 키로 써서 `{"farland-remake": "채택"}`처럼 기록합니다. 상태는 후보, 채택, 방송완료, 보류 중 하나입니다. GitHub Pages 재게시 후 최신 회차와 보관 회차에 반영됩니다.

게시판과 저장소는 공개입니다. 게시 데이터에는 공개 원문과 방송 기획안만 포함합니다.
