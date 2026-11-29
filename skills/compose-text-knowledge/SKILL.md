---
name: compose-text-knowledge
description: Find evidence about Android text rendering, Compose and View APIs, OEM compatibility, and Text Lab experiments. Use the local or published index to find relevant Korean articles first.
---

# Android Text Engineering 지식 검색

1. 저장소의 `docs/index.json`을 읽습니다. 저장소가 열려 있지 않다면 [공개 인덱스](https://seungwan-woo.github.io/compose-text-lab/index.json)를 확인합니다.
2. ID, category, title, keywords에서 사용자가 묻는 API·증상을 찾고 필요한 Markdown 문서만 읽습니다. 후보가 여러 개면 관련 ID를 따라갑니다.
3. 출처 확인, 빌드, 에뮬레이터와 삼성 단말 검증을 분리해 해석합니다. 메타데이터 배지와 본문 검증 근거를 함께 확인합니다.
4. 새 AndroidX 릴리스를 묻는 경우 저장소에 기록된 앱 조합과 공식 릴리스 노트를 각각 확인합니다. 3rd-party 호환성은 앱에서 쓰는 API와 해당 OEM 변경 계층에 근거해 설명합니다.
5. 결과에서 관련 기술 문서, [검증 갤러리](https://seungwan-woo.github.io/compose-text-lab/lab/), 공개 공식 출처를 연결합니다. 사용자가 자료를 편집하려는 경우 저장소의 `AGENTS.md`와 작성 템플릿을 적용합니다.
