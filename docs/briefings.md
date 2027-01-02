---
id: briefings
title: "기술 문서와 실험 발행 이력"
summary: "저장소에서 확인할 수 있는 기술 문서와 실험 변경을 발행 순서로 찾아봅니다."
category: briefings
language: ko
created: "2026-11-29"
last_verified: "2027-01-02"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["서브픽셀", "isLinearText", "TextDirection", "LayoutDirection", "getHorizontalPosition", "getSecondaryHorizontal", "Justification", "TextAlign.Justify", "양쪽 정렬", "변경 이력", "Android Text Engineering", "GitHub Actions", "APK", "GitHub Pages", "BaselineShift", "SuperscriptSpan", "SubscriptSpan", "CJK", "금칙", "LineBreakConfig", "Hyphens", "TextOverflow", "말줄임", "Ellipsize", "MiddleEllipsis", "AutoSize", "fillPathForRange", "getSelectionPath", "fontFeatureSettings", "tnum", "pnum", "liga", "wght", "wdth", "가변 폰트"]
related: ["measurement", "text-input", "oem-compatibility", "rich-text", "selection-toolbar", "multilingual-lines", "effects-motion", "validation", "briefing-publication", "briefing-visuals"]
---

# 기술 문서와 실험 발행 이력

문서에 적힌 원 발행일을 확인할 수 있으면 그 날짜를 유지합니다. 아래 **병합일**은 GitHub PR에서 조회한 한국 시간입니다. 발행 이력과 별개로 각 기술 문서에서 적용 버전과 실제 검증 범위를 확인할 수 있습니다. [Issue별 발행 문서로 이동](#issue별-발행-문서)

| 병합일 | 변경 | 문서 및 증거 |
| --- | --- | --- |
| 2026-12-05 | 우선 주제 13개 정리, 원고 인계와 승인 기반 발행 | [우선 주제 13개](#2026-12-05-우선-주제-정리) · [발행 절차](briefing-publication.md) · [PR #13](https://github.com/seungwan-woo/compose-text-lab/pull/13) · [문서 CI](https://github.com/seungwan-woo/compose-text-lab/actions/runs/47450104128) |
| 2026-11-29 | 기술 문서 포털, 검색, 기존 검증 결과 통합 | [배포 검증](validation.md) · [PR #12](https://github.com/seungwan-woo/compose-text-lab/pull/12) · [Pages 배포](https://github.com/seungwan-woo/compose-text-lab/actions/runs/46245414405) |
| 2026-11-25 | TextMotion, Canvas 다시 그리기, 가변 폰트 | [Effects](effects-motion.md) · [PR #11](https://github.com/seungwan-woo/compose-text-lab/pull/11) · [main 검증](https://github.com/seungwan-woo/compose-text-lab/actions/runs/45510300190) |
| 2026-11-24 | 상단 비교 고정, 설정과 결과의 독립 스크롤 | [비교 앱 검증](validation.md) · [PR #10](https://github.com/seungwan-woo/compose-text-lab/pull/10) |
| 2026-11-24 | 다국어 줄바꿈, ICU, BiDi | [Lines](multilingual-lines.md) · [PR #9](https://github.com/seungwan-woo/compose-text-lab/pull/9) |
| 2026-11-23 | 태블릿 레이아웃과 선택 툴바 검증 범위 | [선택 툴바](selection-toolbar.md) · [PR #8](https://github.com/seungwan-woo/compose-text-lab/pull/8) |
| 2026-11-22 | Rich Text 기술 문서와 캡처 | [Rich Text](rich-text.md) · [PR #7](https://github.com/seungwan-woo/compose-text-lab/pull/7) |
| 2026-11-22 | API 37.2 검증 전환 | [GitHub 검증 기록](validation.md#당시-github-검증) · [PR #6](https://github.com/seungwan-woo/compose-text-lab/pull/6) |
| 2026-11-22 | AnnotatedString/Spannable 프로브와 우클릭·오버플로·Marquee | [Rich Text](rich-text.md) · [선택 툴바](selection-toolbar.md) · [텍스트 효과](effects-motion.md) · [PR #5](https://github.com/seungwan-woo/compose-text-lab/pull/5) · [PR #4](https://github.com/seungwan-woo/compose-text-lab/pull/4) |
| 2026-11-21 | RTL·나란히 비교 및 Pages 캡처 발행 | [다국어 줄바꿈](multilingual-lines.md) · [검증 갤러리 근거](validation.md) · [PR #3](https://github.com/seungwan-woo/compose-text-lab/pull/3) · [PR #2](https://github.com/seungwan-woo/compose-text-lab/pull/2) |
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

## 2026-12-09 Issue 자료 이관

### Issue별 발행 문서

문서 링크는 해당 변경을 설명하는 절로 이동합니다.

| Issue | 기존 정본과 통합 범위 | 원문 상태 |
| --- | --- | --- |
| [#15](https://github.com/seungwan-woo/compose-text-lab/issues/15) | [OEM 계층과 APK 경계](oem-compatibility.md) | 이슈 재구성 원고 |
| [#16](https://github.com/seungwan-woo/compose-text-lab/issues/16) | [DynamicLayout과 공유 레이아웃](measurement.md#android-레이아웃-분기) | 이슈 재구성 원고 |
| [#17](https://github.com/seungwan-woo/compose-text-lab/issues/17) | [선택 정책과 과거 원격 툴바 경로](selection-toolbar.md#원격-렌더링의-플랫폼-경계) | 이슈 재구성 원고 |
| [#18](https://github.com/seungwan-woo/compose-text-lab/issues/18) | [입력 연결과 복원](ime-composition.md#리사이즈-포커스-복원-세션-복구), [편집 상태](text-input.md#커서가-보이는-영역과-스크롤) | 이슈 재구성 원고 |
| [#19](https://github.com/seungwan-woo/compose-text-lab/issues/19) | [Semantics와 가상 접근성 노드](text-accessibility.md#트리와-단말-검증-절차) | 이슈 재구성 원고 |
| [#20](https://github.com/seungwan-woo/compose-text-lab/issues/20) | [AutoSize와 Android 14의 FontScale](text-autosize.md#검증과-oem-범위) | 이슈 재구성 원고 |
| [#21](https://github.com/seungwan-woo/compose-text-lab/issues/21) | [글꼴 선택·fallback·캐시 계층](text-performance.md#font-resolution과-glyph-fallback) | 이슈 재구성 원고 |
| [#22](https://github.com/seungwan-woo/compose-text-lab/issues/22) | [CursorAnchorInfo](ime-composition.md#cursoranchorinfo와-커서의-화면-좌표) · [손글씨](text-input.md#stylus-handwriting-지원-계층) · [BringIntoView](text-input.md#커서가-보이는-영역과-스크롤) | [25~27회 원본 자료](issue-22-briefing-recovery.md) 확인 · 위젯은 새 개념 모델 |
| [#23](https://github.com/seungwan-woo/compose-text-lab/issues/23) | [편집 가능한 도식과 브라우저 실험](briefing-visuals.md#정적-도식) · [브라우저 실험](briefing-visuals.md#브라우저-개념-실험) | 원본 SVG·PNG·Draw.io·인터랙션 미확보. 공개 요약으로 재구성 |
| [#26](https://github.com/seungwan-woo/compose-text-lab/issues/26) | [보안 입력의 표시 정책](text-input.md#보안-입력의-표시-정책) | 이슈 재구성 원고 |
| [#28](https://github.com/seungwan-woo/compose-text-lab/issues/28) | [다국어 줄 높이와 PerLine](measurement.md#다국어-줄-높이와-perline) · [줄 높이 실험](briefing-visuals.md#lab-perline) | 이슈 제출 원고 |
| [#29](https://github.com/seungwan-woo/compose-text-lab/issues/29) | [인라인 링크 상태와 이벤트 계약](rich-text.md#인라인-링크-상태와-이벤트-계약) · [접근성 검증](text-accessibility.md#트리와-단말-검증-절차) · [링크 스타일 실험](briefing-visuals.md#lab-link-styles) | 이슈 제출 원고 |
| [#33](https://github.com/seungwan-woo/compose-text-lab/issues/33) | [가변 배지와 예약 폭](rich-text.md#가변-배지와-예약-폭) · [개념 실험](briefing-visuals.md#lab-text33) | 이슈 제출 원고 |
| [#47](https://github.com/seungwan-woo/compose-text-lab/issues/47) | [고정 배지와 수직 정렬](rich-text.md#고정-배지와-수직-정렬) · [정렬 실험](briefing-visuals.md#lab-text47) | 2026-12-29 오전 · #33 관련 후속. 12월 30일 View getSize와 호출부 추가, draw 후반 미확보 |
| [#34](https://github.com/seungwan-woo/compose-text-lab/issues/34) | [문자 상자와 잉크 경계](measurement.md#문자-상자와-잉크-경계) · [개념 실험](briefing-visuals.md#lab-text34) | 이슈 제출 원고 |
| [#35](https://github.com/seungwan-woo/compose-text-lab/issues/35) | [가로 배율과 줄바꿈](measurement.md#가로-배율과-줄바꿈) · [개념 실험](briefing-visuals.md#lab-text35) | 이슈 제출 원고 |
| [#36](https://github.com/seungwan-woo/compose-text-lab/issues/36) | [문단 들여쓰기와 가용 폭](rich-text.md#문단-들여쓰기와-가용-폭) · [개념 실험](briefing-visuals.md#lab-text36) | 이슈 제출 원고 |
| [#39](https://github.com/seungwan-woo/compose-text-lab/issues/39) | [TextDecoration과 Paint 렌더링 책임](rich-text.md#textdecoration과-플랫폼-paint-렌더링-책임) · [개념 실험](briefing-visuals.md#lab-text39) | 공개용 재구성 원고 · 전체 원문과 원본 위젯/SVG 미확보, 새 개념 모델 |
| [#40](https://github.com/seungwan-woo/compose-text-lab/issues/40) | [기준선 이동과 크기](rich-text.md#위첨자와-아래첨자) · [첨자 실험](briefing-visuals.md#lab-text40) | 2026-12-26 오전 원고 · Kotlin 두 예제와 Mermaid 보존, 원본 위젯 미확보 · 재현 모델 |
| [#41](https://github.com/seungwan-woo/compose-text-lab/issues/41) | [선택 범위의 윤곽](measurement.md#선택-범위의-윤곽) · [모서리 실험](briefing-visuals.md#lab-text41) | 2026-12-31 · 영문 보충 자료를 한국어로 편집하고 웹 모델 추가. 과거 원본과 위젯 미확보 |
| [#43](https://github.com/seungwan-woo/compose-text-lab/issues/43) | [CJK 금칙 처리](multilingual-lines.md#cjk-금칙-처리와-줄바꿈-전략) · [줄 채움 실험](briefing-visuals.md#lab-text43) | 2026-12-27 오전 공개 원고 1~7절 · Kotlin 두 예제와 Mermaid 보존. 12월 30일 8·9절 발췌 추가, 전체 원문과 위젯 미확보 |
| [#45](https://github.com/seungwan-woo/compose-text-lab/issues/45) | [말줄임과 잘라내기](measurement.md#말줄임과-잘라내기) · [표시 범위 실험](briefing-visuals.md#lab-text45) | 2026-12-28 오전 1~7절 · 양쪽 Kotlin과 Mermaid 보존, 12월 30일 8·9절 발췌 추가, 전체 원문과 위젯 미확보 |
| [#49](https://github.com/seungwan-woo/compose-text-lab/issues/49) | [한 줄 라벨과 최소 가독성](text-autosize.md#한-줄-라벨과-최소-가독성) · [자동 축소 실험](briefing-visuals.md#lab-text49) | 2026-12-29 오후 · Kotlin 두 예제와 Mermaid, 계산식 발췌. 전체 원문과 위젯 미확보 |
| [#53](https://github.com/seungwan-woo/compose-text-lab/issues/53) | [OpenType 숫자 폭과 합자](text-performance.md#opentype-숫자-폭과-합자) · [숫자 폭 비교](briefing-visuals.md#lab-text53) | 2026-12-30 오후 · 31일 발췌 이관. View 후반과 전체 원문, 원본 위젯 미확보 |
| [#51](https://github.com/seungwan-woo/compose-text-lab/issues/51) | [가변 폰트의 굵기와 폭](text-performance.md#가변-폰트의-굵기와-폭) · [폭 계산 실험](briefing-visuals.md#lab-text51) | 2026-12-31 오전 · 비교표, 양쪽 Kotlin 예제, Mermaid와 계산식 발췌. 전체 원문과 위젯 미확보 |
| [#55](https://github.com/seungwan-woo/compose-text-lab/issues/55) | [줄바꿈 이후의 양쪽 정렬](multilingual-lines.md#줄바꿈-이후의-양쪽-정렬) · [단어 간격과 회귀 검사](briefing-visuals.md#lab-text55) | 2026-12-31 오후 · 공개 기술 원고와 계산 명세 이관. 예제 빌드·단말 미검증 |
| [#56](https://github.com/seungwan-woo/compose-text-lab/issues/56) | [서브픽셀 이동과 TextMotion](effects-motion.md#서브픽셀-이동과-textmotion) · [#56 실험](briefing-visuals.md#lab-text56) | 2027-01-01 오전 · 비교표, 양쪽 Kotlin, Mermaid 및 실험 명세. 단말 미검증 |
| [#57](https://github.com/seungwan-woo/compose-text-lab/issues/57) | [배치 방향과 문단 방향](multilingual-lines.md#배치-방향과-문단-방향) · [#57 실험](briefing-visuals.md#lab-text57) | 2027-01-01 오후 · 비교표, 양쪽 Kotlin, Mermaid 및 실험 명세. 단말 미검증 |
| [#59](https://github.com/seungwan-woo/compose-text-lab/issues/59) | [BiDi 경계의 두 커서 좌표](multilingual-lines.md#bidi-경계의-두-커서-좌표) · [#59 실험](briefing-visuals.md#lab-text59) | 2027-01-02 오전 · 비교표, 양쪽 Kotlin, Mermaid 및 실험 명세. 단말 미검증 |

재구성 도식과 시뮬레이터는 웹 검증 범위에 속합니다. 신규 Kotlin 스니펫의 컴파일, Android 에뮬레이터 실행 및 삼성 단말 검증은 별도로 수행해야 합니다. 기존 APK와 실험 결과는 종전 검증 범위를 유지합니다. [Issue 발행·마감 규칙](briefing-publication.md)

## Issue #26 · 보안 입력

[Secure TextField와 시스템 비밀번호 표시 정책](text-input.md#보안-입력의-표시-정책)에서 Foundation 1.10.0과 최신 API 문서의 차이를 확인할 수 있습니다.
