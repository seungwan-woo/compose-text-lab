---
id: briefings
title: "기술 문서와 실험 발행 이력"
summary: "저장소에서 확인할 수 있는 기술 문서와 실험 변경을 발행 순서로 찾아봅니다."
category: briefings
language: ko
created: "2026-11-29"
last_verified: "2026-11-29"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["변경 이력", "Android Text Engineering", "GitHub Actions", "APK", "GitHub Pages"]
related: ["measurement", "text-input", "oem-compatibility", "rich-text", "selection-toolbar", "multilingual-lines", "effects-motion", "validation"]
---

# 기술 문서와 실험 발행 이력

문서에 적힌 원 발행일을 확인할 수 있으면 그 날짜를 유지합니다. 아래 **병합일**은 GitHub PR에서 조회한 한국 시간입니다. 발행 이력과 별개로 각 기술 문서에서 적용 버전과 실제 검증 범위를 확인할 수 있습니다.

| 병합일 | 변경 | 문서 및 증거 |
| --- | --- | --- |
| 2026-11-25 | TextMotion, Canvas 다시 그리기, 가변 폰트 | [Effects](effects-motion.md) · [PR #11](https://github.com/seungwan-woo/compose-text-lab/pull/11) · [main 검증](https://github.com/seungwan-woo/compose-text-lab/actions/runs/45510300190) |
| 2026-11-24 | 상단 비교 고정, 설정과 결과의 독립 스크롤 | [PR #10](https://github.com/seungwan-woo/compose-text-lab/pull/10) |
| 2026-11-24 | 다국어 줄바꿈, ICU, BiDi | [Lines](multilingual-lines.md) · [PR #9](https://github.com/seungwan-woo/compose-text-lab/pull/9) |
| 2026-11-23 | 태블릿 레이아웃과 선택 툴바 검증 범위 | [선택 툴바](selection-toolbar.md) · [PR #8](https://github.com/seungwan-woo/compose-text-lab/pull/8) |
| 2026-11-22 | Rich Text 기술 문서와 캡처 | [Rich Text](rich-text.md) · [PR #7](https://github.com/seungwan-woo/compose-text-lab/pull/7) |
| 2026-11-22 | API 37.2 검증 전환 | [PR #6](https://github.com/seungwan-woo/compose-text-lab/pull/6) |
| 2026-11-22 | AnnotatedString/Spannable 프로브와 우클릭·오버플로·Marquee | [PR #5](https://github.com/seungwan-woo/compose-text-lab/pull/5) · [PR #4](https://github.com/seungwan-woo/compose-text-lab/pull/4) |
| 2026-11-21 | RTL·나란히 비교 및 Pages 캡처 발행 | [PR #3](https://github.com/seungwan-woo/compose-text-lab/pull/3) · [PR #2](https://github.com/seungwan-woo/compose-text-lab/pull/2) |
| 2026-11-21 | 초기 앱과 API 36.1 기록 | [초기 검증](validation.md) · [PR #1](https://github.com/seungwan-woo/compose-text-lab/pull/1) |

원문과 발행 근거를 확보하지 못한 회차는 여기에 기재하지 않습니다. 다른 세션 자료를 확보하면 기존 기술 문서의 범위를 확인하고, 중복 내용은 추가 근거와 원 발행 이력을 보존하며 통합합니다.
