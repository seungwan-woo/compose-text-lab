# 기술 문서 작성 템플릿

새 문서는 이 파일의 형식을 참고해 `docs/<id>.md`에서 작성합니다. 발행되는 제목과 검색용 요약은 YAML에 넣습니다.

```yaml
---
id: topic-slug
title: "한국어 제목"
summary: "이 문서가 답하는 질문을 한 문장으로 씁니다."
category: input
language: ko
created: null
last_verified: null
verification:
  source: false
  build: false
  emulator: false
  samsung_device: false
keywords: ["Kotlin", "AndroidX"]
related: []
---
```

- ID와 category는 소문자 kebab-case로 기록합니다. 기존 포털의 카테고리를 재사용하고, `related`는 다른 발행 문서 ID로 연결합니다.
- 확인 가능한 날짜에는 따옴표가 있는 ISO 날짜 문자열을 사용합니다. 검증하지 않은 날짜는 `null`을 유지합니다.
- 각 검증 상태가 참인 경우 본문에 근거를 남깁니다. 단말 검증에는 공개 가능한 OS 빌드, 기기와 적용 APK 버전을 기재합니다.

## 본문 순서

1. 핵심 요약과 적용 조건
2. 아키텍처 또는 호출 흐름 Mermaid
3. Compose와 View의 API 대응표
4. Compose/Android View Kotlin 예제와 검증 여부
5. 실험 앱 진입점, 비교 캡처 또는 데이터
6. OEM 변경 계층과 기존 3rd-party APK 호환성
7. 재현 절차, 디버깅 및 회귀 테스트
8. 도입 API와 검증한 버전 조합
9. 공식 출처
10. 날짜, 변경 내용, 근거 링크가 있는 변경 이력

동일한 주제를 다시 분석하면 새 글 대신 기존 문서에 추가합니다. 원 발행 날짜와 변경 기록을 남깁니다.
