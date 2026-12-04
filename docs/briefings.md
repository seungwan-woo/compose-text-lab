---
id: briefings
title: "기술 문서와 실험 발행 이력"
summary: "저장소에서 확인할 수 있는 기술 문서와 실험 변경을 발행 순서로 찾아봅니다."
category: briefings
language: ko
created: "2026-11-29"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["변경 이력", "Android Text Engineering", "GitHub Actions", "APK", "GitHub Pages"]
related: ["measurement", "text-input", "oem-compatibility", "rich-text", "selection-toolbar", "multilingual-lines", "effects-motion", "validation", "briefing-publication"]
---

# 기술 문서와 실험 발행 이력

문서에 적힌 원 발행일을 확인할 수 있으면 그 날짜를 유지합니다. 아래 **병합일**은 GitHub PR에서 조회한 한국 시간입니다. 발행 이력과 별개로 각 기술 문서에서 적용 버전과 실제 검증 범위를 확인할 수 있습니다.

| 병합일 | 변경 | 문서 및 증거 |
| --- | --- | --- |
| 2026-12-05 | 우선 주제 13개 정리, 원고 인계와 승인 기반 발행 | [PR #13](https://github.com/seungwan-woo/compose-text-lab/pull/13) · [문서 CI](https://github.com/seungwan-woo/compose-text-lab/actions/runs/47450104128) |
| 2026-11-29 | 기술 문서 포털, 검색, 기존 검증 결과 통합 | [PR #12](https://github.com/seungwan-woo/compose-text-lab/pull/12) · [Pages 배포](https://github.com/seungwan-woo/compose-text-lab/actions/runs/46245414405) |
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

## 2026-12-05 우선 주제 정리

현재 대화에 포함된 04편 선택 툴바, 05편 ICU·BiDi, 07편 텍스트 효과와 기존 포털 문서를 참고했습니다. 별도 정기 브리핑 대화에서 각 주제의 원문과 발행일은 확보하지 못했습니다. 아래 표는 공개 출처를 이용해 보완한 가이드의 위치입니다.

| 우선 주제 | 정리 위치 | 활용한 기존 자료 |
| --- | --- | --- |
| Unicode / Grapheme | [Grapheme과 UTF-16](unicode-grapheme.md) | 05편 ICU 경계와 Emoji ZWJ 계측 |
| Autofill | [Compose와 View Autofill](autofill.md) | 공개 출처 |
| TextMeasurer / Performance | [측정 캐시와 성능](text-performance.md) | 07편 TextMotion과 기존 기준선·Effects 계측 |
| InputTransformation | [입력 변환](text-input.md) | 기존 입력 변환 가이드 |
| Undo / Redo | [실행 취소와 다시 실행](undo-redo.md) | 공개 출처 |
| Magnifier | [선택 툴바와 Magnifier](selection-toolbar.md) | 04편 선택 제스처와 기존 프로브 |
| Remote Selection Toolbar | [선택 툴바와 원격 경로](selection-toolbar.md) | 04편 원격 계층 설명과 기존 프로브 |
| TextClassifier / Smart Selection | [텍스트 서비스](text-services.md) | 04편 선택 메뉴 맥락 |
| Spell Checker | [텍스트 서비스](text-services.md) | 공개 출처 |
| Text Accessibility | [텍스트 접근성](text-accessibility.md) | 04편 TalkBack 검증 항목 |
| Clipboard / Rich Content | [클립보드와 리치 콘텐츠](clipboard-rich-content.md) | 04편 클립보드와 기존 선택 프로브 |
| Hardware Keyboard | [하드웨어 키보드](hardware-keyboard.md) | 공개 출처 |
| IME Composition / InputConnection Lifecycle | [IME 조합과 연결 생명주기](ime-composition.md) | 기존 입력 가이드 |

예제의 검증 상태는 각 문서에 표시합니다. 별도 세션의 원문은 [자료 전달 절차](briefing-publication.md)를 통해 접수합니다.
