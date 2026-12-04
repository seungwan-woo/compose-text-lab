---
id: ime-composition
title: "IME 조합과 InputConnection 생명주기"
summary: "한글 조합, 선택 보고, 연결 교체를 앱 및 키보드 관점에서 추적합니다."
category: ime
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["IME Composition", "InputConnection", "EditorInfo", "InputMethodManager", "TextFieldValue", "setComposingText", "closeConnection", "한글 조합"]
related: ["text-input", "hardware-keyboard", "undo-redo", "oem-compatibility"]
---

# IME 조합과 InputConnection 생명주기

한글 조합 중인 문자는 이미 편집 버퍼에 보이면서 조합 범위로 표시될 수 있습니다. IME는 같은 범위를 여러 번 교체한 뒤 텍스트를 확정하거나 조합 표시를 끝냅니다. 포커스 이동이나 편집기 설정 변경에서는 이전 연결에서 온 요청과 새 편집기의 상태를 구분하는 것이 중요합니다.

```mermaid
sequenceDiagram
    participant I as IME
    participant P as Android 입력 관리
    participant E as 포커스된 편집기
    P->>E: EditorInfo와 InputConnection 요청
    E-->>P: 편집기 정보와 연결
    P-->>I: 현재 입력 세션
    I->>E: beginBatchEdit
    I->>E: setComposingText
    I->>E: commitText 또는 finishComposingText
    I->>E: endBatchEdit
    E-->>P: 선택과 조합 상태 갱신
    P-->>I: 선택 변경 통지
    Note over P,E: 포커스 전환 또는 재시작 시 연결 교체 가능
```

배치 호출은 IME가 선택할 수 있고, 위 순서는 고정된 계약이 아닙니다. `commitText`는 지정된 조합 또는 선택 범위에 확정 텍스트를 적용합니다. `finishComposingText`는 조합 표시를 끝냅니다. 연결 종료만으로 확정·취소를 추정할 수 없습니다.

| 항목 | Compose | Android View |
| --- | --- | --- |
| 선택·조합 관찰 | `TextFieldValue.selection`, `TextFieldValue.composition` 또는 `TextFieldState` | `EditText.selectionStart/End`, `BaseInputConnection.getComposingSpanStart/End` |
| 연결 제공 | Compose 호스트의 플랫폼 텍스트 입력 세션 | `onCreateInputConnection(EditorInfo)` |
| 입력 설정 | `KeyboardOptions`와 편집 상태 | `inputType`, `imeOptions`, `EditorInfo` |
| 연결 교체·종료 | 포커스·텍스트 입력 세션이 연결을 관리 | `InputMethodManager.restartInput(View)`, `InputConnection.closeConnection()` |
| 버전 기준 | 값 기반 `TextFieldValue`는 Compose UI Text 1.0.0부터. 상태 기반 API는 Foundation 1.7부터 | `closeConnection`은 API 24부터. 샘플 대상 앱의 minSdk는 26 |

## Kotlin 관찰 예제

Compose는 화면의 텍스트 값에서 선택과 조합 범위만 관찰합니다. 값을 다시 문자열로 분해해 편집기에 돌려보내면 선택과 조합 상태를 잃을 수 있으므로, 예제는 받은 `TextFieldValue` 전체를 유지합니다.

```kotlin
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue

@Composable
fun ObserveComposeComposition(onRanges: (TextRange, TextRange?) -> Unit) {
    var value by remember { mutableStateOf(TextFieldValue()) }
    BasicTextField(value, onValueChange = { edited ->
        value = edited
        onRanges(edited.selection, edited.composition)
    })
}
```

View 예제는 연결 생성·종료와 조합 마무리의 호출을 표시합니다. 실제 문자열을 기록하지 않습니다. 호출을 관찰하되 원래 연결에 그대로 위임합니다.

```kotlin
import android.content.Context
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputConnection
import android.view.inputmethod.InputConnectionWrapper
import android.widget.EditText

class ObserveConnectionEditText(
    context: Context,
    private val trace: (String) -> Unit,
) : EditText(context) {
    override fun onCreateInputConnection(outAttrs: EditorInfo): InputConnection? {
        val target = super.onCreateInputConnection(outAttrs) ?: return null
        trace("connection created")
        return object : InputConnectionWrapper(target, false) {
            override fun finishComposingText(): Boolean {
                val handled = super.finishComposingText()
                trace("finishComposingText: $handled")
                return handled
            }

            override fun closeConnection() {
                super.closeConnection()
                trace("connection closed")
            }
        }
    }
}
```

이 예제는 일부 공개 호출만 관찰합니다. IME가 제공하는 모든 편집 명령이나 연결 교체 원인을 수집하려면 해당 API·OS 조합별 계측이 필요합니다.

## OEM 변경 계층과 검증

IME 서비스와 Android 입력 세션 계층의 수정은 기존 Compose·View APK 모두에 도달할 수 있습니다. `TextView` 내부의 조합 범위 처리만 수정하면 앱에 번들된 Compose 편집기의 동일 정책까지 바뀐다고 볼 수 없습니다. 앱별 `EditorInfo`, 연결 구현, 포커스 정책과 IME 버전을 함께 기록합니다.

- 한글 입력 중 커서 이동, 후보 선택, 삭제, 확정 전에 다음 편집기로 전환을 각각 재현합니다.
- 키보드 변경, 입력 유형 변경, 화면 회전과 멀티윈도우에서 현재 포커스·연결과 이전 콜백을 함께 기록합니다.
- 에뮬레이터용 합성 문장과 실제 삼성 단말의 IME 결과를 구분합니다. 이 문서의 예제는 소스만 확인했으며, 예제 빌드·에뮬레이터·삼성 단말 검증은 수행하지 않았습니다.

## 공식 참고

- [Android InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)
- [Android EditorInfo](https://developer.android.com/reference/android/view/inputmethod/EditorInfo)
- [Android InputMethodManager](https://developer.android.com/reference/android/view/inputmethod/InputMethodManager)
- [Compose TextFieldValue](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/input/TextFieldValue)
- [Compose 텍스트 입력](https://developer.android.com/develop/ui/compose/text/user-input)

## 변경 이력

- 2026-12-05 · 공개 입력 연결 계약과 Compose·View 조합 관찰 범위를 정리했습니다.
