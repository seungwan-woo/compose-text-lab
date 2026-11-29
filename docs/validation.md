---
id: validation
title: "2026-11-21 초기 검증 기록"
summary: "초기 앱에서 실행한 API 36.1 에뮬레이터 테스트와 당시의 제약을 보존합니다."
category: validation
language: ko
last_verified: "2026-11-21"
verification:
  source: false
  build: true
  emulator: true
  samsung_device: false
keywords: ["API 36.1", "Gradle", "Espresso", "Lint", "APK"]
related: ["briefings"]
---

# 2026-11-21 초기 검증 기록

이 문서는 2026-11-21의 초기 검증을 보존합니다. 아래 GitHub 워크플로 설명은 당시 상태입니다. 현재 CI는 API 37.2 에뮬레이터 테스트를 포함합니다. [후속 발행 및 검증 기록](briefings.md)

## 로컬 자동 검증

Windows, Eclipse Temurin JDK 17, Gradle 8.13, Android SDK 36 조합입니다. Android 통합 테스트는 Android 16 / API 36.1 x86_64 Play Store 이미지의 전용 Pixel 7 프로필에서 실행했습니다.

```text
gradlew.bat :app:connectedDebugAndroidTest :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
BUILD SUCCESSFUL
```

- **JVM 8개, 실패와 오류 0개** · 설정 범위, 시스템 배율, Marquee 줄바꿈 정규화, 유효하지 않거나 잘린 폰트 스트림, 실제 리포트의 필드와 Unicode JSON.
- **Android 5개, 실패와 오류 0개** · 폰트 읽기/가져오기/복원과 실패 시 기존 상태 보존, 양쪽 엔진의 굵기 700, Activity 재생성 후 공통 Unicode 입력과 1.6 배율, 실제 다크 Context와 JSON 클립보드 내보내기, 메뉴와 탭 변경 시 독립 입력 유지, Marquee 뷰포트/레이아웃 구분과 오버플로.
- **디버그 APK** · Android 통합 테스트에서 컴파일 및 설치했습니다.
- **Lint 오류 0개, 경고 17개** · 버전 고정, API 29의 이름으로 선언된 break-strategy 상수와 API 23의 TextView setter, IO 디스패처의 동기 환경설정 저장, 진단 할당, 백업 호환성, KTX/스타일, 실험 라벨 번역 경고가 포함됐습니다. 전역 억제와 기준 파일을 추가하지 않았습니다.
- 정적 검토에서 찾은 Typeface 굵기, Marquee 폭과 입력 정규화, 편집 상태 수명, 실패한 폰트의 승격 문제를 수정했습니다. UI 테스트에서 Typeface 래퍼를 반복 생성하면서 생긴 재레이아웃도 검출해 스타일을 기억하도록 바꿨습니다.

초기에 Compose가 전이 의존성으로 끌어온 Espresso 3.5.0은 당시 API 36/37 이미지에서 `InputManager.getInstance` 반사 호출 중 실패했습니다. Espresso 3.7.0을 명시한 뒤 최종 실행은 통과했습니다. 이 기록의 테스트에는 API 26–35나 Samsung One UI 하드웨어가 포함되지 않았습니다.

## 당시 GitHub 검증

당시 워크플로에서는 프로젝트 컴파일, JVM 테스트, Lint, Android 테스트 APK 컴파일과 디버그 APK 업로드를 수행했습니다. 에뮬레이터는 로컬에서 실행했습니다. GitHub 실행 결과는 당시 PR과 발행 기록에서 확인합니다.

## 검증 범위

이 초기 실행에는 삼성 One UI/FlipFont/SESL 실기기, 원격 툴바 서비스 트레이스, 스크린샷 픽셀 비교, 성능 계측, 선택 핸들과 메뉴의 자동 시각 비교가 포함되지 않았습니다. [수동 검증 매트릭스](effects-selection-toolbar.md)

원래 ChatGPT 샌드박스 아카이브를 확보하지 못해 당시 문서에 적힌 기능 범위를 재구현했습니다.
