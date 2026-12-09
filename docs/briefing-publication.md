---
id: briefing-publication
title: "브리핑 자료 전달과 Pages 발행"
summary: "ChatGPT 원문 전달부터 공개 가능한 초안 검토, PR, 배포 확인까지의 절차입니다."
category: briefings
language: ko
created: "2026-12-05"
last_verified: null
verification:
  source: false
  build: false
  emulator: false
  samsung_device: false
keywords: ["정기 브리핑", "GitHub Actions", "자료 전달", "편집 검토", "GitHub Pages"]
related: ["briefings", "validation"]
---

# 브리핑 자료 전달과 Pages 발행

기술 내용을 작성하는 단계와 공개 저장소에서 발행하는 단계를 분리합니다. 작성자가 기존 문서 ID와 비교해 초안을 정리하고, 저장소 소유자는 공개 가능한 변경과 발행할 커밋을 검토합니다.

## 원문 전달

정기 브리핑이 별도 ChatGPT 대화 속에 있으면 해당 대화에서 Markdown 또는 텍스트로 내보내 이 작업 세션에 첨부합니다. 각 회차의 제목, 발행일, 원문 본문, 공개 출처 URL을 함께 전달합니다. 다이어그램은 이미지와 Mermaid 원본을 함께 제공하면 검증 상태를 구분하기 쉽습니다. 삼성 내부 문서, 파트너 이슈, 계정 데이터, 비밀은 공개 저장소나 Actions 아티팩트에 넣기 전에 제거합니다.

이관 담당자는 [문서 인덱스](index.json)와 [발행 이력](briefings.md)을 조회합니다. 이미 다루는 주제는 기존 ID를 유지하고 새 사실과 근거를 추가합니다. 원문이 확인된 회차에만 그 발행일과 출처를 붙입니다. 원문을 확보하지 못해 공개 자료로 보완한 내용은 별도로 표시합니다. [작성 템플릿](templates/article.md)

## 저장소 발행

1. 공개 가능한 원고를 `main`을 기준으로 한 발행용 브랜치 `briefing/inbox`에 넣습니다. 변경 범위는 `docs/*.md`의 추가·수정이며, [발행 이력](briefings.md)에도 배치 범위와 출처를 기록합니다. JSON 인덱스는 발행 작업에서 생성합니다. 발행 처리 중에는 같은 브랜치에 다음 배치를 덧붙이기보다 현재 배치의 상태를 먼저 확인합니다.
2. **Briefing publication** 작업은 제출 브랜치를 확인하고 변경분을 검증해 발행 PR을 준비합니다. 이미 반영된 원고를 다시 제출해도 빈 PR을 만들 필요가 없습니다. 저장소에서 Actions의 PR 생성 권한을 제한했다면 해당 실행 로그에 이유가 기록됩니다.
3. 저장소 소유자는 공개 범위, 고유 문서 ID, 출처, Kotlin 스니펫의 검증 표시를 검토합니다. 다음 정기 실행에서 발행하려면 해당 PR의 현재 커밋을 GitHub에서 승인합니다. 바로 발행하려면 소유자가 **Briefing publication**을 수동 실행하며 `pull_request`와 검토한 전체 `head_sha`를 지정합니다. 발행 작업은 그 커밋을 재검증하고 병합한 뒤 Pages를 요청합니다.
4. [Knowledge portal](https://github.com/seungwan-woo/compose-text-lab/actions/workflows/pages.yml)에서 배포를 확인합니다. 공개 `publication.json`의 커밋과 `index.json`을 대조하고 신규 문서와 Android APK 주소가 열리는지 검사합니다. [공개 포털](https://seungwan-woo.github.io/compose-text-lab/)

GitHub의 발행 작업은 매일 09:30 한국 시간에 시작하도록 예약되어 있습니다. 수집할 원고와 승인 대기 PR이 없으면 변경 없이 종료합니다. 기존 ChatGPT 작성 작업에는 [예약 브리핑 지시](templates/recurring-briefing.md)를 추가할 수 있습니다.

병합 후 배포 단계가 실패하면 같은 PR을 다시 병합할 필요 없이 **Knowledge portal**을 `main`에서 수동 실행하고 공개 커밋을 확인합니다.

## GitHub CLI로 시작하기

```bash
gh workflow run briefing-publication.yml --ref main
gh run list --workflow briefing-publication.yml --limit 5
```

자동 PR 생성 권한이 제한된 저장소에서는 검증과 발행용 브랜치 Push까지 진행한 뒤 실행이 실패로 표시됩니다. 실행 요약의 비교 링크에서 같은 브랜치로 PR을 만들면 이후 검증을 이어갈 수 있습니다. 소유자가 현재 PR의 전체 SHA를 확인한 뒤 다음과 같이 발행할 수 있습니다.

```bash
gh workflow run briefing-publication.yml --ref main -f pull_request=PR_NUMBER -f head_sha=REVIEWED_FULL_SHA
```

`main`에 후속 커밋이 쌓인 뒤의 재배포는 최신 `main`을 대상으로 Knowledge portal을 실행합니다.

## Issue 접수와 배포 후 마감

Codex 예약 작업은 공개 가능한 기술 원고를 작성하여 Issue로 등록합니다. 저장소의 **Briefing publication**은 오전 09:30 한국 시간에 미처리 Issue를 확인하고, 검토한 `briefing/inbox` 원고와 승인된 발행 PR을 처리합니다. 기술 내용을 검증해 정본 원고로 옮기는 작업은 Codex 편집 작업 또는 담당자 검토에서 수행합니다. Issue 등록과 별도로 편집을 예약한다면 Issue 등록 후, 발행 체크 전에 실행합니다.

채택한 Issue에는 기존 정본 ID, 검색 키워드, 공식 출처와 검증 상태를 연결합니다. 정본 Markdown과 인덱스를 함께 PR로 반영하면 Pages 가이드와 클론의 [AI 지식 검색 스킬](../.agents/skills/compose-text-knowledge/SKILL.md)이 같은 원문을 사용합니다. Pages는 배포가 끝난 SHA를, AI 스킬은 새 질문의 첫 조회에서 가져온 `origin/main` SHA를 표시합니다.

1. 공개 가능한 이관 원고로 `[Briefing inbox]` 접두어를 붙인 Issue를 게시합니다. 과거 전체 원문, 발췌·요약, 원본 첨부의 확보 여부를 각각 표시합니다. 정기 작업은 열린 Issue의 제목·작성자·본문 해시를 확인하고 검토 목록을 표시합니다. 원고 자체는 담당자가 읽고 기존 정본에 통합합니다.
2. 정적 그림이나 웹 도구는 별도 일반 PR에서 검토합니다. 공개 가능성을 확인한 원고만 `briefing/inbox`에 제출합니다. 자동 작업이 Issue 본문을 곧바로 발행하거나 거기에 포함된 HTML·JavaScript를 실행하지 않습니다.
3. 발행 검토자가 Issue 번호·원고 해시·정본 ID·원문 상태를 [마감 레지스트리](issue-inbox.json)에 일반 PR로 기록합니다. `missing-original`은 원문을 받을 때까지 열어 둡니다. 본문이 달라지면 다시 검토하고 해시를 갱신합니다.
4. Pages 발행이 성공하고 실제 URL을 확인한 뒤에만 마감합니다. 소유자의 수동 마감 작업은 정확한 공개 커밋, 대응 문서, Issue 본문 해시까지 확인합니다.

```bash
python .github/pages/publish-briefings.py --list-inbox --repository seungwan-woo/compose-text-lab
gh workflow run briefing-publication.yml --ref main -f close_issue=ISSUE_NUMBER -f publication_sha=LIVE_FULL_SHA
```

## 근거와 검증 범위

GitHub Actions의 토큰으로 수행한 변경은 일반 `push`와 `pull_request` 이벤트를 다시 일으키지 않을 수 있습니다. 발행 작업은 자체 검증 뒤 병합하고 Pages의 `workflow_dispatch`를 명시적으로 호출합니다. 문서만 발행할 때는 최근 검증된 Android 결과를 재사용합니다.

- [GITHUB_TOKEN으로 수행한 작업의 이벤트 동작](https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-guides/automatic-token-authentication)
- [GitHub Pages 사용자 지정 워크플로](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
