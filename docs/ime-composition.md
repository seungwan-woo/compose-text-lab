---
id: ime-composition
title: "IME 조합과 InputConnection 생명주기"
summary: "한글 조합, 선택 보고, 연결 교체를 앱 및 키보드 관점에서 추적합니다."
category: ime
language: ko
created: "2026-12-05"
last_verified: "2026-12-09"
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

## 리사이즈, 포커스 복원, 세션 복구

아래 그림은 편집기 크기나 화면 구성이 바뀔 때 보존할 상태의 범위를 나타냅니다. 동일 편집기가 유지돼도 플랫폼이나 IME가 연결을 다시 요청할 수 있습니다.

```mermaid
flowchart TD
    Resize["리사이즈 · 회전 · 화면 재구성"] --> Identity{"편집기 인스턴스와 포커스 유지"}
    Identity -->|"유지"| Layout["재측정 및 커서 좌표 갱신"]
    Identity -->|"교체"| State["원문과 선택 복원"]
    State --> Focus["필요한 경우 포커스 요청"]
    Focus --> Session["플랫폼이 새 연결 요청"]
    Layout --> Check["연결과 조합 연속성은 별도 관찰"]
    Session --> Check
```

| 상태 | Android View | Compose | 복원 범위 |
| --- | --- | --- | --- |
| 원문과 선택 | `Editable`, `selectionStart/End` | `TextFieldState.text`, `selection` | 앱이 상태를 저장하고 같은 편집기로 복원할 수 있음 |
| 포커스 | `requestFocus()` 및 View 계층의 포커스 상태 | `FocusRequester`, 포커스 그룹의 `focusRestorer` | 활성 창, 트리, 포커스 정책에 따름 |
| 조합 표시 | `Editable`의 composing span | `TextFieldState.composition` | 편집 상태 복원과 IME 조합 연속성을 따로 확인 |
| 입력 연결 | `onCreateInputConnection(EditorInfo)` | Compose 플랫폼 텍스트 입력 세션 | 시스템이 요청하면 새 연결을 생성 |
| 키보드 표시 | IME 표시 요청과 창의 insets | 동일 플랫폼 표시 정책, Compose 포커스 및 인셋 | 편집기 포커스 복원만으로 보장되지 않음 |

Compose에서는 동일 편집기의 호출 위치와 상태를 유지하고 제약만 바꾸는 구성이 기본입니다. 접힘 상태나 가로 폭마다 서로 다른 `key`로 편집기 하위 트리를 생성하면 기존 포커스 및 입력 세션이 해제될 수 있습니다. `focusRestorer`는 그룹으로 돌아올 때 이전 포커스를 복원하는 API입니다. 세션 재연결은 Android 텍스트 입력 계층이 관리합니다.

```kotlin
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.Dp

@Composable
fun ResizableEditor(width: Dp) {
    val state = rememberTextFieldState()
    BasicTextField(state = state, modifier = Modifier.width(width))
}
```

View는 인스턴스를 재사용하면서 레이아웃 파라미터를 바꿀 수 있습니다. 재생성하는 경우에는 동일 리소스 ID로 View 계층 상태 복원을 시도하거나, 앱이 저장한 원문과 선택을 같은 논리적 편집기에 적용합니다. 서로 다른 텍스트를 복원할 때는 새 길이에 맞게 선택 범위를 제한합니다.

```kotlin
import android.widget.EditText

fun restoreTextAndSelection(
    editor: EditText,
    text: String,
    start: Int,
    end: Int,
) {
    editor.setText(text)
    editor.setSelection(
        start.coerceIn(0, editor.length()),
        end.coerceIn(0, editor.length()),
    )
}
```

`restoreTextAndSelection`은 재생성 뒤 초기화하는 예제입니다. 살아 있는 편집기의 리사이즈마다 호출하면 편집 기록이나 조합 상태를 잃을 수 있습니다.

### 구현 계층

AndroidX Foundation 1.10.0 소스에서는 값 기반 연결의 `RecordingInputConnection`과 상태 기반 연결의 `StatelessInputConnection`을 확인했습니다. 이 클래스는 앱이 의존할 공개 API가 아닙니다. AOSP `android-16.0.0_r1`에서는 `InputMethodManager`가 앱의 `InputConnection`과 `EditorInfo`를 얻고, 연결을 `RemoteInputConnectionImpl`로 감쌉니다. 시스템 서비스는 입력 시작과 포커스 전환을 조정하고, 활성 입력 연결을 IME의 입력 시작 호출에 전달합니다. 조합·확정 명령은 별도의 `IRemoteInputConnection` Binder 계약으로 IME에서 앱에 전달됩니다.

```mermaid
flowchart LR
    subgraph APP["앱 프로세스"]
        ViewEditor["EditText · EditableInputConnection"]
        ComposeEditor["Compose 플랫폼 입력 세션"]
        Remote["InputMethodManager · RemoteInputConnectionImpl"]
        ViewEditor --- Remote
        ComposeEditor --- Remote
    end
    subgraph SYS["system_server"]
        Manager["InputMethodManagerService"]
    end
    subgraph KEYBOARD["IME 프로세스"]
        Session["InputMethodService · 원격 연결"]
    end
    Remote -->|"입력 시작 · EditorInfo · 연결 참조"| Manager
    Manager -->|"활성 입력 세션"| Session
    Session -.->|"IRemoteInputConnection · 조합 및 확정"| Remote
```

그림은 위 태그에서 확인한 서비스 제어 경로와 편집 명령 경로를 간략화합니다. 공개 계약은 호출 횟수나 IPC 순서를 보장하지 않습니다.

### 회귀 시나리오

- 같은 APK와 합성 한글·일본어 문자열로 리사이즈, 접기·펼치기, 분할 화면, Activity 재생성, 프로세스 재시작을 비교합니다. 열려 있던 IME, 포커스, 목록 스크롤, 원문, 선택, 조합 및 연결 상태를 서로 다른 열에 기록합니다.
- Compose의 `DisposableEffect`는 Composition의 해제를 관찰하는 계측점입니다. 값이 바뀐 횟수나 입력 연결의 생성 횟수로 해석하지 않습니다. View의 연결 콜백과 `adb shell dumpsys input_method`, `adb shell dumpsys window`를 참고하되 공개 자료에는 합성 문자열과 비민감 이벤트만 남깁니다.
- 같은 텍스트와 선택에서 커서가 화면에 보이는지 확인합니다. 커서 좌표 보고는 아래 절, 편집기 내부 스크롤·조상 스크롤·인셋은 [텍스트 입력 변환과 IME](text-input.md#커서가-보이는-영역과-스크롤)를 참고하세요.

## CursorAnchorInfo와 커서의 화면 좌표

`CursorAnchorInfo`는 논리적 선택·조합 정보와 커서·문자 좌표를 함께 전달합니다. 삽입 마커와 문자 경계는 연결이 보고한 로컬 좌표에 있고, `getMatrix()`는 이 좌표를 화면 좌표로 변환합니다. 스크롤이나 확대가 발생하면 이전 프레임의 행렬과 새로운 커서 위치를 섞지 말아야 합니다. 좌표가 보고되지 않았거나 삽입 마커의 값이 유한하지 않으면 별도 결과로 기록합니다.

| 항목 | Android View | Compose |
| --- | --- | --- |
| 좌표 갱신 요청 | IME가 `InputConnection.requestCursorUpdates(mode)` 호출. API 33부터 `(mode, filter)` 오버로드 제공 | 앱 내 AndroidX 입력 연결이 플랫폼 요청을 처리. 보고 항목은 Foundation 버전과 편집기 구현 확인 필요 |
| 확인할 자료 | 로컬 마커, 좌표 변환 행렬, 선택 및 조합 범위 | `TextLayoutResult`의 로컬 커서 사각형과 `LayoutCoordinates`로 앱 내에서 비교 가능. 실제 IME가 받은 값은 별도 계측 |
| 플랫폼 버전 | `CursorAnchorInfo`와 단일 인자 요청은 API 21부터 | 이 문서의 AndroidX 소스 확인은 Foundation 1.10.0 |

동일 위치의 텍스트를 좌우 방향, 스크롤, 회전, 창 크기 변경 조건에서 비교할 때는 업데이트 요청이 받아들여졌는지와 화면 좌표가 실제로 갱신됐는지를 구분합니다. `IMMEDIATE`는 현재 갱신 요청이고 `MONITOR`는 이후 갱신 감시 요청입니다. AndroidX와 OEM별 필터 지원을 API 존재만으로 판단하지 않습니다.

이 절은 [이슈 #22](https://github.com/seungwan-woo/compose-text-lab/issues/22)의 요약을 참고한 공개 API 분석입니다. 이후 확인한 [25회 원본 코드와 도식](issue-22-briefing-recovery.md#25회-cursoranchorinfo와-ime-좌표)은 별도로 보존합니다. 위 신규 예제와 분석은 공개 소스만 검토했으며 별도 빌드·에뮬레이터·삼성 단말 검증을 하지 않았습니다.

## 공식 참고

- [Android InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)
- [Android EditorInfo](https://developer.android.com/reference/android/view/inputmethod/EditorInfo)
- [Android InputMethodManager](https://developer.android.com/reference/android/view/inputmethod/InputMethodManager)
- [Compose TextFieldValue](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/input/TextFieldValue)
- [Compose 텍스트 입력](https://developer.android.com/develop/ui/compose/text/user-input)

- [CursorAnchorInfo](https://developer.android.com/reference/android/view/inputmethod/CursorAnchorInfo)
- [Compose 포커스](https://developer.android.com/develop/ui/compose/touch-input/focus)
- [Compose 상태 저장](https://developer.android.com/develop/ui/compose/state-saving)
- [AOSP Android 16 EditableInputConnection](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/core/java/com/android/internal/inputmethod/EditableInputConnection.java)
- [AOSP Android 16 InputMethodManager](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/core/java/android/view/inputmethod/InputMethodManager.java)
- [AOSP Android 16 InputMethodManagerService](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/services/core/java/com/android/server/inputmethod/InputMethodManagerService.java)
- [AOSP Android 16 IRemoteInputConnection](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/core/java/com/android/internal/inputmethod/IRemoteInputConnection.aidl)
- [AndroidX Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

## 변경 이력

- 2026-12-05 · 공개 입력 연결 계약과 Compose·View 조합 관찰 범위를 정리했습니다.
- 2026-12-09 · 리사이즈·포커스·연결 복구와 커서 좌표 계약을 공개 소스로 보완했습니다. 이슈 #18 및 #22의 요약을 참고했습니다.

## 브리핑 시각 자료

[공개 이관 원고 #18](https://github.com/seungwan-woo/compose-text-lab/issues/18) · [편집용 Draw.io](visuals/issue-18.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
