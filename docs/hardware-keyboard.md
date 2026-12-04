---
id: hardware-keyboard
title: "하드웨어 키보드와 텍스트 편집 단축키"
summary: "물리 키 이벤트, 플랫폼 편집기 명령, Compose 키 핸들러의 경계를 확인합니다."
category: input
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["Hardware Keyboard", "KeyEvent", "onPreviewKeyEvent", "KEYCODE_ENTER", "Ctrl", "IME"]
related: ["text-input", "undo-redo", "ime-composition", "selection-toolbar", "oem-compatibility"]
---

# 하드웨어 키보드와 텍스트 편집 단축키

하드웨어 키를 앱이 직접 인터셉트하는 경로와 IME가 텍스트 편집 요청을 보내는 경로를 구분합니다. 포커스를 가진 편집기가 기본 문자 입력, 방향키, 선택 및 복사·붙여넣기를 처리할 수 있습니다. 앱 단축키에서는 의도한 조합만 소비하고 다른 이벤트는 기본 경로에 넘깁니다.

```mermaid
flowchart TD
    A["물리 키 입력"] --> B["OS · IME · 현재 포커스"]
    B --> C{"앱에 키 이벤트가 전달되는가"}
    C -->|"전달"| D["View KeyEvent 또는 Compose 키 이벤트"]
    C -->|"IME 편집 요청"| E["InputConnection"]
    D --> F{"등록한 단축키인가"}
    F -->|"예"| G["앱 명령"]
    F -->|"아니요"| H["기본 편집 경로"]
    E --> H
```

| 항목 | Compose | Android View |
| --- | --- | --- |
| 편집기 이전 키 필터 | `Modifier.onPreviewKeyEvent` | `View.OnKeyListener` 또는 컨테이너의 `dispatchKeyEvent` |
| 이벤트 소비 | 콜백에서 `true` 반환 | 리스너에서 `true` 반환 |
| 조합과 반복 | `KeyEvent.type`, `isCtrlPressed`, 네이티브 반복 정보 | `KeyEvent.action`, `isCtrlPressed`, `repeatCount` |
| IME의 완료 버튼 | `KeyboardActions` 또는 상태 기반 `onKeyboardAction` | `TextView.OnEditorActionListener` |
| API 기준 | `onPreviewKeyEvent`는 Compose UI 1.0.0부터. 예제는 저장소의 값 기반 `BasicTextField`와 같은 형태 | `View.OnKeyListener`와 `KeyEvent`는 Android 초기 공개 API |

## Kotlin 비교

같은 `Ctrl+Enter`를 눌렀다 떼면 합성 문장의 제출 콜백만 부릅니다. 키를 떼기 전에 Ctrl을 놓는 등 순서는 실제 기기에서 따로 확인합니다.

```kotlin
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.isCtrlPressed
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type

@Composable
fun ComposeShortcutInput(submit: (String) -> Unit) {
    var text by remember { mutableStateOf("") }
    BasicTextField(
        text,
        onValueChange = { text = it },
        modifier = Modifier.onPreviewKeyEvent { event ->
            if (event.key != Key.Enter || !event.isCtrlPressed) {
                false
            } else {
                if (event.type == KeyEventType.KeyUp) submit(text)
                true
            }
        },
    )
}
```

```kotlin
import android.view.KeyEvent
import android.widget.EditText

fun installShortcut(editor: EditText, submit: (String) -> Unit) {
    editor.setOnKeyListener { _, key, event ->
        if (key != KeyEvent.KEYCODE_ENTER || !event.isCtrlPressed) {
            false
        } else {
            if (event.action == KeyEvent.ACTION_UP) submit(editor.text.toString())
            true
        }
    }
}
```

## OEM 변경 계층과 검증

물리 키 매핑과 IME의 이벤트 처리 정책은 두 툴킷의 기존 APK에 영향을 줄 수 있습니다. 플랫폼 `EditText`의 기본 단축키를 바꾸는 것과 이미 배포된 Compose 앱의 자체 키 매핑을 바꾸는 것은 서로 다른 계층입니다. 앱의 커스텀 리스너와 시스템 단축키가 먼저 이벤트를 소비하는지도 확인합니다.

- 실제 키보드로 Tab, Shift+방향키, Ctrl+C/V/Z, Ctrl+Enter, 일반 Enter를 비교합니다. 포커스가 편집기 안팎에 있고 IME가 열리거나 닫힌 조건을 나눕니다.
- 키를 길게 누르기, 키보드 레이아웃 바꾸기, 한글 조합하기를 별도로 확인합니다. `adb shell input keyevent`로 재현한 값은 실제 하드웨어·IME 조합 결과와 따로 기록합니다.
- 이 예제는 공개 API와 저장소 버전을 기준으로 소스만 검토했습니다. 빌드, 에뮬레이터, 삼성 단말 검증은 수행하지 않았습니다.

## 공식 참고

- [Compose의 하드웨어 키보드 입력](https://developer.android.com/develop/ui/compose/touch-input/keyboard-input/commands)
- [Compose UI key API](https://developer.android.com/reference/kotlin/androidx/compose/ui/input/key/package-summary)
- [Android View.OnKeyListener](https://developer.android.com/reference/android/view/View.OnKeyListener)
- [Android KeyEvent](https://developer.android.com/reference/android/view/KeyEvent)

## 변경 이력

- 2026-12-05 · 물리 키 이벤트와 IME 완료 액션을 나누고 양쪽 단축키 예제를 추가했습니다.
