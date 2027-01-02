---
id: briefing-visuals
title: "브리핑 도식과 브라우저 실험"
summary: "APK와 플랫폼 경계, 레이아웃, 편집, 선택 및 글꼴 도식을 열람하고 개념 모델을 조작합니다."
category: briefings
language: ko
created: "2026-12-09"
last_verified: "2027-01-02"
verification:
  source: false
  build: false
  emulator: false
  samsung_device: false
keywords: ["서브픽셀", "isLinearText", "TextDirection", "LayoutDirection", "getHorizontalPosition", "getSecondaryHorizontal", "Justification", "TextAlign.Justify", "양쪽 정렬", "Mermaid", "Draw.io", "SVG", "PNG", "Focus Restoration", "Semantics", "AutoSize", "Variable Fonts", "Font Cache", "PerLine", "TextLinkStyles", "InlineTextContent", "Text Geometry", "TextGeometricTransform", "TextIndent", "TextDecoration", "BaselineShift", "SuperscriptSpan", "SubscriptSpan", "CJK", "금칙", "LineBreakConfig", "Hyphens", "TextOverflow", "말줄임", "Ellipsize", "MiddleEllipsis", "최소 가독성", "fillPathForRange", "getSelectionPath", "fontFeatureSettings", "tnum", "pnum", "liga", "wght", "wdth", "가변 폰트"]
related: ["multilingual-lines", "oem-compatibility", "measurement", "selection-toolbar", "ime-composition", "text-accessibility", "text-autosize", "text-performance", "briefing-publication", "rich-text"]
---

# 브리핑 도식과 브라우저 실험

[Issue #23](https://github.com/seungwan-woo/compose-text-lab/issues/23)의 시각 자료를 표준 웹과 편집 가능한 파일로 재구성했습니다. 상세 기술 근거와 적용 버전은 각 정본 문서에 있습니다. APK 경로는 파랑, View 전용 경로는 빨강, 공유 플랫폼 경로는 초록으로 표현하며 노드의 이름과 그룹으로도 구분합니다. 원격 선택 툴바 그림은 과거의 조건부 AOSP 경로를 보여줍니다.

## 브라우저 개념 실험

Issue #33~#36의 가변 배지 예약 폭, 문자 상자와 잉크 경계, 측정 배율과 레이어 배율, 문단 들여쓰기 모델을 포함합니다. 슬라이더와 막대는 이슈에 기록된 고정 계수 계산을 재현하는 브라우저 개념 모델이며 Android 측정값이 아닙니다. 입력과 계산 결과는 텍스트로도 제공되고, 기술 계약과 실제 검증 범위는 연결된 정본에서 확인합니다.

2026-12-29 · [배지 정렬 실험](#lab-text47)은 #47의 공개 명세를 바탕으로 새로 만들었습니다. 높이를 2em으로 키운 뒤 기준선에 붙였을 때와 앞 글자의 중앙에 맞췄을 때의 위·아래 경계를 비교하세요. [정본과 코드](rich-text.md#고정-배지와-수직-정렬)

```briefing-labs
```

## 정적 도식

Mermaid 렌더러가 연결되지 않아도 아래 SVG와 PNG를 열 수 있습니다. `.mmd`는 Mermaid 원본이며, `.drawio`는 diagrams.net에서 편집할 수 있는 파일입니다.

### APK와 OEM Framework 경계

![APK와 OEM Framework 경계](visuals/issue-15.svg)

[Mermaid](visuals/issue-15.mmd) · [Draw.io](visuals/issue-15.drawio) · [SVG](visuals/issue-15.svg) · [PNG](visuals/issue-15.png)

### DynamicLayout과 공유 레이아웃

![DynamicLayout과 공유 레이아웃](visuals/issue-16.svg)

[Mermaid](visuals/issue-16.mmd) · [Draw.io](visuals/issue-16.drawio) · [SVG](visuals/issue-16.svg) · [PNG](visuals/issue-16.png)

### 선택 정책과 원격 툴바 렌더링

![선택 정책과 원격 툴바 렌더링](visuals/issue-17.svg)

[Mermaid](visuals/issue-17.mmd) · [Draw.io](visuals/issue-17.drawio) · [SVG](visuals/issue-17.svg) · [PNG](visuals/issue-17.png)

### 편집 상태와 IME 연결

![편집 상태와 IME 연결](visuals/issue-18.svg)

[Mermaid](visuals/issue-18.mmd) · [Draw.io](visuals/issue-18.drawio) · [SVG](visuals/issue-18.svg) · [PNG](visuals/issue-18.png)

### 창 변경과 상태 복원

![창 변경과 상태 복원](visuals/issue-18-focus.svg)

[Mermaid](visuals/issue-18-focus.mmd) · [Draw.io](visuals/issue-18-focus.drawio) · [SVG](visuals/issue-18-focus.svg) · [PNG](visuals/issue-18-focus.png)

### Semantics와 가상 접근성 노드

![Semantics와 가상 접근성 노드](visuals/issue-19.svg)

[Mermaid](visuals/issue-19.mmd) · [Draw.io](visuals/issue-19.drawio) · [SVG](visuals/issue-19.svg) · [PNG](visuals/issue-19.png)

### AutoSize와 FontScale

![AutoSize와 FontScale](visuals/issue-20.svg)

[Mermaid](visuals/issue-20.mmd) · [Draw.io](visuals/issue-20.drawio) · [SVG](visuals/issue-20.svg) · [PNG](visuals/issue-20.png)

### 폰트 해석과 fallback

![폰트 해석과 fallback](visuals/issue-21.svg)

[Mermaid](visuals/issue-21.mmd) · [Draw.io](visuals/issue-21.drawio) · [SVG](visuals/issue-21.svg) · [PNG](visuals/issue-21.png)

### 글꼴 캐시 무효화

![글꼴 캐시 무효화](visuals/issue-21-cache.svg)

[Mermaid](visuals/issue-21-cache.mmd) · [Draw.io](visuals/issue-21-cache.drawio) · [SVG](visuals/issue-21-cache.svg) · [PNG](visuals/issue-21-cache.png)

### 커서 좌표·손글씨·BringIntoView의 검증 범위

![커서 좌표·손글씨·BringIntoView의 검증 범위](visuals/issue-22.svg)

[Mermaid](visuals/issue-22.mmd) · [Draw.io](visuals/issue-22.drawio) · [SVG](visuals/issue-22.svg) · [PNG](visuals/issue-22.png)

### Issue에서 Pages 발행까지

![Issue에서 Pages 발행까지](visuals/issue-23.svg)

[Mermaid](visuals/issue-23.mmd) · [Draw.io](visuals/issue-23.drawio) · [SVG](visuals/issue-23.svg) · [PNG](visuals/issue-23.png)

### 다국어 줄 높이 정책

![다국어 줄 높이 정책](visuals/issue-28.svg)

[Mermaid](visuals/issue-28.mmd) · [Draw.io](visuals/issue-28.drawio) · [SVG](visuals/issue-28.svg) · [PNG](visuals/issue-28.png) · [정본](measurement.md#다국어-줄-높이와-perline)

### 인라인 링크 상태와 이벤트

![인라인 링크 상태와 이벤트](visuals/issue-29.svg)

[Mermaid](visuals/issue-29.mmd) · [Draw.io](visuals/issue-29.drawio) · [SVG](visuals/issue-29.svg) · [PNG](visuals/issue-29.png) · [정본](rich-text.md#인라인-링크-상태와-이벤트-계약)


### TextDecoration과 Paint flags

[장식 비트 개념 실험](#lab-text39) · [정본](rich-text.md#textdecoration과-플랫폼-paint-렌더링-책임)

장식 마스크, 상위·하위 스타일 병합, 커스텀 선 클리핑, OEM 변경 계층을 조작한다. SVG는 합성 좌표 모델이며 결과를 텍스트로도 제공한다. 원본 위젯·SVG는 미확보이며 공개 원고의 재현 명세로 새로 만든 HTML 모델이다. 화면 낭독기를 위한 label과 live output을 제공하지만 Android 렌더링이나 TalkBack 실측은 아니다.

## 위첨자와 아래첨자 실험

[이동과 크기 조절](#lab-text40) · [예제와 문자열 비교](rich-text.md#위첨자와-아래첨자)

2026-12-26 · #40의 재현 명세로 새로 만든 SVG와 조작 모델입니다. 원본 채팅 위젯은 확보하지 못했습니다. 본문 크기 × 크기 비율의 80%를 가상 ascent로 둡니다. 양수는 위로, 음수는 아래로 이동하며 프리셋은 실험용 값입니다. 글꼴 엔진의 측정값이나 AndroidX 상수값을 나타내지 않습니다.

## 줄 길이와 금칙 처리

[줄 채움 실험](#lab-text43) · [CJK 정책과 예제](multilingual-lines.md#cjk-금칙-처리와-줄바꿈-전략)

2026-12-27 · #43의 공개 명세로 만든 개념 모델입니다. 공백으로 나뉜 영문 단어를 순서대로 채우는 Simple과 마지막 줄을 포함해 남는 칸의 제곱합을 최소화하는 Balanced를 비교하세요. 평균 채움률은 줄 안의 공백을 포함한 문자 수 합계를 전체 줄 수와 폭의 곱으로 나눈 값입니다. 실제 글리프 폭, 언어별 금칙과 Android 최적화는 모사하지 않습니다.

## 말줄임 위치 비교

2026-12-28 · [표시 범위 실험](#lab-text45)에서 폭을 줄이고 파일 이름의 확장자가 보이는지 확인하세요. [두 툴킷의 측정 예제](measurement.md#말줄임과-잘라내기)와 달리 코드 포인트마다 한 칸을 배정합니다. #45 명세를 바탕으로 새로 만든 모델이며 결합 문자나 가족 이모지가 분리될 수 있습니다.

## 한 줄 라벨 실험

2026-12-30 · [#49 자동 축소 실험](#lab-text49) · [두 Kotlin 예제](text-autosize.md#한-줄-라벨과-최소-가독성)

기존 #20 실험과 별도로 #49의 선형 계산식을 사용합니다. 폭을 코드 포인트 수 × 0.52 × 배율로 나누고 내린 값을 허용 범위로 제한합니다. 빈 문자열이거나 자동 축소를 끄면 최대 크기를 선택합니다. 초기값은 예제에 맞춰 정했습니다. 실제 글리프 폭, 높이 제약, Android 14의 비선형 변환을 모사하지 않습니다.

## 선택 경로의 모서리

2026-12-31 · [#41 실험](#lab-text41) · [양쪽 Kotlin 코드](measurement.md#선택-범위의-윤곽)

위쪽은 두 줄이 일부 겹치는 예시이고 아래쪽은 같은 줄에서 떨어진 두 구간입니다. 위쪽만 병합할 수 있습니다. 공개 보충 명세로 재구성한 SVG로, 실제 Android 경로나 글꼴을 측정하지 않습니다.

## 타이머의 숫자 폭

2026-12-31 · [#53 숫자 폭 비교](#lab-text53) · [전체와 구간 설정 예제](text-performance.md#opentype-숫자-폭과-합자)

11:11을 08:08로 바꾸고 두 막대의 길이를 비교하세요. 원고의 수치로 다시 만든 모델이며 실제 글꼴의 합자나 커닝을 재현하지 않습니다.

## 가변 폰트의 예상 폭

2026-12-31 · [#51 폭 계산 실험](#lab-text51) · [축 설정과 두 Kotlin 예제](text-performance.md#가변-폰트의-굵기와-폭)

폭을 100에서 90으로 바꾸면 예상 폭이 10% 줄어듭니다. 굵기만 바꾸면 예상 폭은 그대로입니다. 기존 글꼴 실험과 달리 이 도식은 가로 배율을 바꾸며 실제 폰트의 축을 설정하지 않습니다. 원본 위젯 없이 발췌한 계산식을 새로 구현했습니다.

## 단어 사이의 남은 폭

2026-12-31 · [#55 정렬 실험](#lab-text55) · [Compose와 View 비교](multilingual-lines.md#줄바꿈-이후의-양쪽-정렬)

310px에서 시작 정렬은 209px를 쓰고, 양쪽 정렬은 세 간격을 각각 약 41.7px로 늘립니다. 마지막 줄은 그대로 둡니다. 체크 목록은 사용자가 직접 표시하며 새로고침하면 초기화됩니다.

## 이동과 다국어 커서 실험

2027-01-02 · 원고의 계산 명세로 만든 개념 모델입니다. 실제 Android 측정값은 각 정본의 절차로 확인하세요.

### 서브픽셀 이동과 TextMotion

[#56 실험](#lab-text56) · [서브픽셀 이동과 TextMotion](effects-motion.md#서브픽셀-이동과-textmotion)

위치 10.4px를 반올림하면 10px입니다. 그림에서 두 위치의 차이는 12배로 확대됩니다.

### 배치 방향과 문단 방향

[#57 실험](#lab-text57) · [배치 방향과 문단 방향](multilingual-lines.md#배치-방향과-문단-방향)

RTL 화면에서 숫자만 있는 문단을 Content에서 LTR로 바꿔 보세요. 배치 기준은 그대로입니다.

### BiDi 경계의 두 커서 좌표

[#59 실험](#lab-text59) · [BiDi 경계의 두 커서 좌표](multilingual-lines.md#bidi-경계의-두-커서-좌표)

고정 폭 35px에서 오프셋 3의 두 좌표는 105px와 210px입니다. 오프셋 4에서는 같은 위치를 가리킵니다.

## 원본과 검증 상태

도식은 Issue에 남아 있는 공개 요약과 Mermaid를 바탕으로 재구성한 것입니다. 과거 브리핑의 원본 이미지, Draw.io 파일 및 인터랙티브 구현은 확보되지 않았습니다. #22는 [25~27회 코드·도식 발췌](issue-22-briefing-recovery.md)를 확보했고 전체 본문과 원본 위젯은 미확보입니다. 브라우저 조작 결과는 Android·One UI 실측, Kotlin 컴파일 결과 또는 OEM 구현의 증거로 사용하지 않습니다.

도식과 시뮬레이터는 일반 PR에서 검토합니다. 원고 자동화의 `docs/*.md` 제한이 적용되므로 Issue 본문에서 SVG나 JavaScript를 내려받아 실행하거나 게시하지 않습니다. [자료 전달과 발행](briefing-publication.md)
