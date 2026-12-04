---
id: undo-redo
title: "텍스트 실행 취소와 다시 실행"
summary: "Compose UndoState와 Android 편집기의 작업 기록을 같은 사용자 제스처로 비교합니다."
category: input
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["UndoState", "TextFieldState", "EditText", "onTextContextMenuItem", "Undo", "Redo"]
related: ["text-input", "ime-composition", "hardware-keyboard", "selection-toolbar", "oem-compatibility"]
---

# 텍스트 실행 취소와 다시 실행

실행 취소의 사용자 단위는 입력 이벤트 개수와 다를 수 있습니다. 한글을 조합하는 여러 입력, 연속 입력, 선택 범위 교체와 붙여넣기에 대해 원문 및 선택을 각각 기록해야 합니다. Compose의 상태 기반 API에는 편집기의 기록을 조작하는 `UndoState`가 있습니다. View는 플랫폼 편집기의 기본 키 명령이나 컨텍스트 메뉴 동작을 사용합니다.

```mermaid
flowchart LR
    A["사용자 편집"] --> B["편집기가 작업 단위 구성"]
    B --> C["실행 취소 기록"]
    C -->|"Undo"| D["이전 원문과 선택"]
    D -->|"Redo"| E["되돌리기 전 상태"]
    D -->|"새 편집"| F["다시 실행 가능 여부 확인"]
```

| 항목 | Compose 상태 기반 | Android View |
| --- | --- | --- |
| 기록 소유 | `TextFieldState.undoState` | `EditText` 뒤의 플랫폼 편집기 |
| 실행 취소 및 다시 실행 | `UndoState.undo()`, `redo()` | 키 명령이나 컨텍스트 메뉴. AOSP에서 `onTextContextMenuItem(android.R.id.undo/redo)` 경로 사용 |
| 가능 여부 | `canUndo`, `canRedo` | AOSP의 `TextView.canUndo/canRedo`는 숨은 API. 앱에서는 편집기의 기본 메뉴 또는 앱이 소유한 별도 기록 사용 |
| 범위 | 해당 상태의 텍스트 편집 | 해당 플랫폼 편집기의 편집 |
| API 기준 | `UndoState`는 Foundation 1.7.0에서 도입. 저장소 기준 Foundation 1.10.0의 `undoState`에는 opt-in 필요 | 공개 `android.R.id.undo/redo` 상수는 API 23에서 도입. 실행 동작은 AOSP 구현과 단말에서 각각 확인 |

## Kotlin 비교

```kotlin
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ComposeUndoSample() {
    val state = rememberTextFieldState()
    val history = state.undoState
    Column {
        BasicTextField(state)
        TextButton(onClick = { history.undo() }, enabled = history.canUndo) {
            Text("실행 취소")
        }
        TextButton(onClick = { history.redo() }, enabled = history.canRedo) {
            Text("다시 실행")
        }
    }
}
```

```kotlin
import android.widget.EditText

fun dispatchPlatformUndo(editor: EditText, redo: Boolean) {
    val action = if (redo) android.R.id.redo else android.R.id.undo
    editor.onTextContextMenuItem(action)
}
```

AOSP의 메뉴 반환값은 기록을 실제로 되돌렸는지 보여주는 값으로 사용할 수 없습니다. 키보드와 메뉴는 실제 편집기에 입력한 합성 문자열로 확인합니다.

## OEM 변경 계층과 검증

플랫폼 편집기에서 그룹화 규칙을 바꾸면 해당 OS의 `EditText`를 쓰는 기존 APK에 영향을 줄 수 있습니다. 앱에 번들된 Compose가 자체 기록을 관리하므로 `TextView.Editor` 변경이 곧바로 Compose의 병합 규칙에 적용된다고 가정할 수 없습니다. 하드웨어 키가 앱에 전달되는 경로는 별도로 확인합니다.

- 연속 입력, 단어 단위 삭제, 한글 조합 후 확정, 붙여넣기, 선택 교체에서 Undo와 Redo 후 원문 및 선택 범위를 비교합니다.
- Undo 후 새 편집, 화면 재생성, 포커스 전환을 각각 분리해 기록합니다.
- 현재 앱 **Selection** 탭은 편집 값과 선택을 관찰할 수 있습니다. 이 문서의 상태 기반 버튼과 OEM별 Undo·Redo는 소스만 검토했습니다. 예제 빌드, 에뮬레이터, 삼성 단말 검증은 수행하지 않았습니다.

## 공식 참고

- [Compose UndoState](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/input/UndoState)
- [Android R.id.undo](https://developer.android.com/reference/android/R.id#undo)
- [AOSP TextView의 메뉴 경로](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/widget/TextView.java)

## 변경 이력

- 2026-12-05 · 공개 AndroidX와 AOSP 자료로 실행 취소의 두 경로와 확인 절차를 정리했습니다.
