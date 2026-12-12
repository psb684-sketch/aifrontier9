# AIFRONTIER 9 — 차기 홈페이지 (GitHub Pages 정적 사이트)

WordPress.com 등 특정 플랫폼에 종속되지 않는 독립 AI 전문 매체를 위한 정적 사이트 패키지입니다.
기사는 Markdown 파일로 관리하고, 저장소에 커밋하면 GitHub Actions가 사이트를 다시 만들어 GitHub Pages에 배포합니다.

> **최종 공개 여부는 사이트 운영자(이재휘 대표)가 결정합니다.**
> 이 패키지는 로컬 완성본이며, 실제 GitHub 저장소 생성과 배포는 운영자 승인 후 진행합니다.
> 배포는 커밋 기반이지만, 검수 없는 자동 공개를 전제로 하지 않습니다. 아래 "검수 흐름"을 따르십시오.

## 저장소 구조

```
.
├── articles/                  # 기사 원본 (Markdown, 파일 1개 = 기사 1편)
│   └── 2026-12-12-editorial-launch-test.md
├── assets/
│   └── style.css              # 사이트 스타일 (모바일 반응형)
├── build.py                   # 정적 사이트 생성기 (Markdown → HTML)
├── site.json                  # 사이트 설정 (제목, 설명, base_url)
├── requirements.txt           # 빌드 의존성 (markdown)
├── .github/workflows/
│   └── pages.yml              # push 시 빌드 + GitHub Pages 배포
└── dist/                      # 빌드 결과물 (자동 생성, 커밋하지 않음)
```

생성되는 페이지:

- `index.html` — HOME (최신 기사 목록)
- `ai-news/index.html`, `ai-insight/index.html`, `research/index.html` — 카테고리별 목록 (자동 생성)
- `articles/<slug>/index.html` — 기사 상세 (자동 생성)
- `about/index.html`, `contact/index.html`
- `sitemap.xml`, `robots.txt`, `404.html`

카테고리 목록과 기사 상세 페이지는 빌드 시 자동 생성됩니다.
**새 기사를 추가할 때 HTML이나 build.py를 손으로 수정할 필요가 없습니다.**

## 기사 추가 방법 (GPT가 GitHub MCP로 작업할 때)

1. `articles/` 폴더에 새 Markdown 파일을 만듭니다.
   - 파일명 규칙: `YYYY-MM-DD-<slug>.md` (예: `2026-12-13-openai-new-model.md`)
2. 파일 맨 위에 front matter를 작성합니다.

```markdown
---
title: "기사 제목"
date: 2026-12-13
category: ai-news
description: "검색 결과와 공유 미리보기에 쓰이는 한두 문장 요약"
slug: openai-new-model
draft: true
---

## 무슨 일이 있었나

본문을 Markdown으로 작성합니다.
```

front matter 항목:

| 항목 | 필수 | 설명 |
|---|---|---|
| `title` | 예 | 기사 제목 |
| `date` | 예 | 발행일 `YYYY-MM-DD` |
| `category` | 예 | `ai-news` / `ai-insight` / `research` 중 하나 |
| `description` | 예 | SEO 설명·공유 미리보기용 요약 |
| `slug` | 예 | URL 주소. 소문자 영문·숫자·하이픈만. 기존 기사와 중복 금지 |
| `draft` | 아니오 | `true`이면 빌드에서 제외되어 공개되지 않음 |

3. 파일을 커밋(푸시)하면 GitHub Actions가 `build.py`를 실행해 사이트를 다시 만들고 GitHub Pages에 배포합니다.
4. 기사 수정은 같은 파일을 고쳐 다시 커밋하면 됩니다. 변경 이력은 Git 커밋 기록으로 확인합니다.

## 검수 흐름 (자동 공개 방지)

- 새 기사는 **`draft: true` 상태로 먼저 커밋**합니다. 초안은 사이트에 나타나지 않습니다.
- 편집국장 검수와 운영자 최종 확인이 끝나면 `draft: true` 줄을 제거하고 다시 커밋합니다. 그때 공개됩니다.
- 즉, 커밋만으로 검수 없이 공개되는 구조가 아닙니다. 공개 시점은 사람이 결정합니다.

## 로컬 빌드

```bash
pip install -r requirements.txt
python3 build.py
```

결과물은 `dist/`에 생성됩니다. 로컬 확인은 `python3 -m http.server -d dist 8000` 후 브라우저에서 `http://localhost:8000` 접속.

## 배포 전 운영자가 해야 할 일

1. GitHub 저장소를 만들고 이 패키지를 푸시합니다.
2. 저장소 Settings → Pages → Source를 **GitHub Actions**로 설정합니다.
3. `site.json`의 `base_url`을 실제 주소로 바꿉니다.
   - 예: `https://<사용자명>.github.io/<저장소명>` 또는 연결한 자체 도메인
   - canonical URL, Open Graph, sitemap, robots.txt가 이 값을 사용합니다.
4. `build.py`의 CONTACT 페이지에 편집국 이메일 주소를 입력합니다.
5. Google Search Console에 사이트를 등록하고 `sitemap.xml`을 제출합니다.
   - 소유권 확인용 메타 태그가 필요하면 `build.py`의 `page_shell` head에 추가합니다.

## 보안·운영 원칙

- 공개 저장소에 비밀번호, API 키, 개인정보를 절대 저장하지 않습니다.
- 무료 운영을 우선합니다. 유료 서비스와 유료 API 호출은 사전 승인 없이 도입하지 않습니다.
- 특정 AI 서비스 하나에 종속되지 않습니다. 기사 원본은 표준 Markdown 파일이라 어떤 에이전트든 읽고 쓸 수 있습니다.
- 이미지와 대용량 미디어는 필요 최소한으로 사용합니다.

## 기존 WordPress 기사 이전 가능성

- WordPress.com 관리자 → 도구 → 내보내기에서 전체 글을 XML(WXR)로 내려받을 수 있습니다.
- 각 글을 Markdown 파일로 변환해 `articles/`에 넣으면 이 사이트로 이전됩니다. 제목·날짜·카테고리는 front matter로 옮기고, slug는 기존 URL과 비슷하게 맞추면 링크 단절을 줄일 수 있습니다.
- 본문 HTML은 Markdown으로 변환하거나, 변환이 어려운 부분은 HTML 그대로 본문에 넣어도 빌드가 처리합니다.
- 이미지 첨부 파일은 별도로 내려받아 저장소에 넣거나 외부 링크를 유지하는 방식 중 선택이 필요합니다. 이전 전 운영자 결정 사항입니다.
- 이전 후에는 기존 WordPress.com 사이트에 새 주소 안내를 남기는 것을 권장합니다.
