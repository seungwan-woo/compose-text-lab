---
id: text-input
title: "텍스트 입력 변환과 IME"
summary: "Compose 상태 기반 입력과 View의 필터를 비교하고 IME 조합을 검증하는 방법을 정리합니다."
category: input
language: ko
created: "2026-11-29"
last_verified: "2026-12-09"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["BasicTextField", "TextFieldState", "TextFieldValue", "InputTransformation", "OutputTransformation", "InputFilter", "TextWatcher", "InputConnection", "IME", "EditorInfo", "BasicSecureTextField", "TextObfuscationMode", "PasswordTransformationMethod", "TEXT_SHOW_PASSWORD"]
related: ["selection-toolbar", "multilingual-lines", "ime-composition", "undo-redo", "hardware-keyboard", "oem-compatibility", "autofill"]
---

# 텍스트 입력 변환과 IME

입력 제한, 표시 형식, 저장 원문을 분리하면 붙여넣기와 한글 조합을 비교하기 쉽습니다. `TextFieldState`는 원문과 선택, 조합을 관리합니다. `InputTransformation`은 사용자 입력에 적용되고, `OutputTransformation`은 화면에 표시하는 내용을 변환합니다. View에서는 편집기의 `Editable`, `InputFilter`, `TextWatcher`를 용도에 따라 사용합니다.

```mermaid
flowchart TD
    A["키보드 또는 붙여넣기"] --> B["사용자 입력 변환"]
    B --> C["원문 · 선택 · 조합"]
    C --> D["표시 서식"]
    C --> E["저장 또는 전송"]
```

| 관심사 | Compose | Android View |
| --- | --- | --- |
| 편집 상태 | `TextFieldState` 또는 값 기반 `TextFieldValue` | `Editable`과 `Selection` |
| 길이 제한 | `InputTransformation.maxLength` | `InputFilter.LengthFilter` |
| 표시 서식 | `OutputTransformation` | 요구에 따라 `TransformationMethod`, Span 또는 편집기 수준의 포맷 |
| 편집 상태 관찰 | `snapshotFlow` 또는 값 기반 콜백 | `TextWatcher`, `onSelectionChanged` |
| IME 연결 | Compose 편집기와 플랫폼 텍스트 입력 세션 | `InputConnection`, `EditorInfo` |

## 입력 길이 제한 예제

다음 예제는 길이 상한 6을 적용합니다. 기본 Compose 변환은 초과하는 사용자 편집을 취소하고, View 필터는 들어갈 수 있는 부분을 남길 수 있습니다. Unicode에서 UTF-16 길이는 눈에 보이는 글자 수와 다를 수 있으므로 grapheme 제한은 별도로 검증합니다. Compose 예제는 Foundation 1.7 이상에서 도입된 상태 기반 API를 사용합니다.

```kotlin
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.InputTransformation
import androidx.compose.foundation.text.input.maxLength
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.runtime.Composable

@Composable
fun LimitedComposeInput() {
    BasicTextField(
        state = rememberTextFieldState(),
        inputTransformation = InputTransformation.maxLength(6),
    )
}
```

```kotlin
import android.content.Context
import android.text.InputFilter
import android.widget.EditText

fun limitedViewInput(context: Context): EditText =
    EditText(context).apply {
        filters = arrayOf(InputFilter.LengthFilter(6))
    }
```

`InputFilter`는 주어진 범위의 교체를 처리하며, 0 길이의 입력은 삭제일 수 있습니다. 사용자 입력 검증과 모델에서 프로그램으로 넣은 문자열의 검증을 따로 두세요.

## 공백이 섞인 붙여넣기 처리

아래 예제에서 Compose는 적용될 **전체 버퍼**를 보고 새 편집을 한 번에 유지하거나 취소합니다. View의 `InputFilter.filter`는 `source[start, end)`가 기존 `dest[dstart, dend)`를 바꿀 때 적용되는 **교체 텍스트**를 반환합니다. 두 예제는 ASCII 공백과 숫자를 입력 사례로 쓰며, 문자열 저장 전 모델 검증은 계속 필요합니다.

```kotlin
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.InputTransformation
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.runtime.Composable

@Composable
fun ComposeDigits() {
    BasicTextField(
        state = rememberTextFieldState(),
        inputTransformation = InputTransformation {
            if (asCharSequence().any { it !in '0'..'9' }) {
                revertAllChanges()
            }
        },
    )
}
```

```kotlin
import android.text.InputFilter
import android.widget.EditText

fun installDigitPasteFilter(editor: EditText) {
    editor.filters = editor.filters + InputFilter { source, start, end, _, _, _ ->
        val incoming = source.subSequence(start, end)
        if (incoming.all { it in '0'..'9' }) null else incoming.filter { it in '0'..'9' }
    }
}
```

예를 들어 `12 34`를 빈 필드에 붙여 넣으면 위 Compose 버퍼 변환은 전체 편집을 취소하고 View 예제는 `1234`를 남깁니다. 교체할 범위가 선택된 상태에서 View 필터가 빈 문자열을 반환하면 기존 선택이 삭제될 수 있으므로, “편집 전체 취소”가 요구사항일 때는 이 필터를 그대로 쓰지 않습니다. 복합 스타일을 받을 때는 `Spanned` 유지 조건도 확인합니다. Compose에서 특정 프로그램 변경에 대한 검증은 `TextFieldState.edit`를 호출하는 쪽에서 합니다.

표시용 구분자에는 `OutputTransformation`을 사용하면 원문에 구분자를 저장할 필요가 없습니다. 아래 예제는 입력 받은 버퍼의 3번째 위치에 구분자를 표시합니다. 오프셋은 UTF-16이며, 참고 예제는 ASCII 숫자 입력으로 한정합니다.

```kotlin
import androidx.compose.foundation.text.input.OutputTransformation

val oneSeparator = OutputTransformation {
    if (length > 3) insert(3, "-")
}
```

이 값을 상태 기반 `BasicTextField`의 `outputTransformation`에 전달합니다. View에 같은 원문/표시 분리를 추가할 때는 변환 표시에 커서·선택 대응을 어떻게 제공할지 별도로 설계합니다. `TextWatcher`로 `Editable`에 구분자를 넣으면 원문도 바뀝니다. 실제 IME에서 확인할 범위는 [조합과 InputConnection 생명주기](ime-composition.md), [실행 취소와 다시 실행](undo-redo.md), [하드웨어 키보드](hardware-keyboard.md)를 참고하세요.

## 전화번호 서식 오프셋 모형

브라우저에서는 ASCII 숫자와 구분자 사이의 오프셋 대응을 살펴볼 수 있습니다. Android의 변환 API나 IME 커서 이동을 실행하는 결과와 범위가 다릅니다.

```phone-offset-demo
```

## 비교 앱과 실기기 점검

**Selection** 탭은 `BasicTextField(TextFieldValue)`와 `EditText`의 편집 상태를 독립적으로 유지합니다. [현재 프로브 코드](../app/src/main/java/io/github/seungwanwoo/composetextlab/SelectionProbes.kt)에서 선택 및 편집 이벤트를 확인할 수 있습니다. 위 상태 기반 코드의 별도 컴파일이나 IME별 조합 검증은 수행하지 않았습니다.

1. 같은 테스트 앱을 두 IME에서 열고 한글 조합 중 표시, 확정·취소, Backspace를 기록합니다.
2. 선택된 범위를 붙여넣기로 바꾸고 원문, 표시 문자열, 선택과 조합 범위를 따로 저장합니다.
3. 이모지와 결합 문자는 UTF-16 오프셋과 grapheme 경계를 함께 봅니다.
4. 다크 테마, 확대 글꼴, 가상 키보드·하드웨어 키보드, 멀티윈도우에서 커서와 재입력을 확인합니다.

기존 3rd-party APK에서 IME가 받는 단서와 OEM 동작은 `EditorInfo`의 값, 편집기와 IME의 버전, 선언한 입력 유형에 따라 달라집니다. 입력 이벤트를 기록할 때는 합성 문자열을 쓰고 실제 자격 증명은 기록하지 않습니다. [OEM 호환성 매트릭스](oem-compatibility.md)

## 커서가 보이는 영역과 스크롤

논리적 커서 위치가 같아도 읽을 수 있는 위치는 편집기 내부 스크롤, 조상 컨테이너의 스크롤, IME 인셋에 따라 달라집니다. 자동 스크롤이 실패하면 세 레이어의 경계와 오프셋을 따로 기록합니다.

```mermaid
flowchart LR
    Caret["선택 · 커서 좌표"] --> Editor["편집기의 내부 스크롤"]
    Editor --> Ancestors["조상 컨테이너 가시 영역"]
    Ancestors --> Window["창의 실제 가시 영역 · IME 인셋"]
    Caret -.-> IME["CursorAnchorInfo 갱신"]
```

| 확인 대상 | Android View | Compose |
| --- | --- | --- |
| 편집기 내부 | `TextView.bringPointIntoView(offset)` | 상태 기반 `BasicTextField`의 `scrollState`와 `lineLimits` |
| 조상 영역 | `requestRectangleOnScreen(rect)`에 로컬 사각형 전달 | `BringIntoViewRequester` 및 `Modifier.bringIntoViewRequester` |
| IME 가림 | 창 `WindowInsets.Type.ime()` 또는 호환 인셋 | `WindowInsets.ime`, `Modifier.imePadding()`을 컨테이너 구성에 맞게 적용 |
| 커서·문자 좌표를 IME에 보고 | `CursorAnchorInfo`와 Android 입력 연결 | 플랫폼 입력 세션을 통하며 편집기 구현·버전별로 검증 |

다음 예제는 사용자 요청으로 Compose 편집기 전체를 조상 가시 영역으로 가져옵니다. 내부 스크롤에서 삽입 마커를 노출하거나 소프트 키보드를 열지는 않습니다. Foundation 1.10.0의 공개 상태 기반 API와 `BringIntoViewRequester`를 기준으로 확인했습니다.

```kotlin
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import kotlinx.coroutines.launch

@Composable
fun RevealEditor() {
    val requester = remember { BringIntoViewRequester() }
    val scope = rememberCoroutineScope()
    Column {
        BasicTextField(rememberTextFieldState(), Modifier.bringIntoViewRequester(requester))
        Button(onClick = { scope.launch { requester.bringIntoView() } }) {
            Text("편집기 표시")
        }
    }
}
```

다음 View 예제는 선택 끝 위치를 내부에 표시하도록 요청하고, 조상에게 편집기 크기의 사각형을 보고합니다. 실제 스크롤 결과는 View 계층의 요청 처리와 창 인셋에 따릅니다.

```kotlin
import android.graphics.Rect
import android.widget.EditText

fun revealViewEditor(editor: EditText) {
    val cursor = editor.selectionEnd
    if (cursor >= 0) editor.bringPointIntoView(cursor)
    editor.requestRectangleOnScreen(Rect(0, 0, editor.width, editor.height))
}
```

키보드 표시 전후, RTL, 접힌 창, 긴 단일·여러 줄 입력으로 결과를 비교합니다. 재생성 후 논리적 선택을 복원하는 것과 이전 물리적 스크롤 오프셋을 복원하는 것은 별도 검증 항목입니다. 좌표 보고의 공개 계약은 [IME 조합과 InputConnection](ime-composition.md#cursoranchorinfo와-커서의-화면-좌표)을 참고하세요.

## Stylus Handwriting 지원 계층

Android 14(API 34)부터 플랫폼은 지원되는 IME와 필기 입력을 연결합니다. `View.setAutoHandwritingEnabled` 자체는 API 33에 추가됐으며 `InputConnection.performHandwritingGesture`와 `HandwritingGesture`는 API 34부터 제공합니다. 편집기에 글자를 전달하는 세션과 선택·삭제 등의 필기 제스처 요청은 따로 확인합니다.

| 항목 | Android View | Compose |
| --- | --- | --- |
| 진입 | 지원되는 환경의 `EditText`와 플랫폼의 자동 필기 설정 | Foundation 1.10.0의 상태 기반 `BasicTextField` 필기 감지와 Android 입력 세션 |
| 편집 제스처 | IME가 `InputConnection.performHandwritingGesture`로 지원 여부와 결과를 확인 | 해당 AndroidX 버전의 입력 연결이 지원하는 제스처와 상태 변환을 확인 |
| 적용 조건 | OS 버전, 스타일러스, 기본 IME, 편집기 및 입력 유형 | 같은 플랫폼 조건과 앱에 번들된 Foundation 버전. 확인한 AndroidX 소스는 비밀번호·숫자 비밀번호 입력에서 필기 진입을 제한 |

OEM IME 또는 플랫폼 필기 진입 계층의 변경은 두 툴킷의 기존 APK에 영향을 줄 수 있습니다. 특정 제스처를 처리하는 `EditText` 구현 변경은 해당 기능을 AndroidX 코드에서 따로 처리하는 기존 Compose APK에 그대로 적용되지 않을 수 있습니다. 물리적 스타일러스와 지원 IME로 텍스트 입력·선택·삭제를 따로 확인하고, 터치 이벤트만 보낸 에뮬레이터 결과를 스타일러스 실기기 결과와 구분합니다.

이 절과 스크롤 절은 [이슈 #22](https://github.com/seungwan-woo/compose-text-lab/issues/22)의 요약을 참고한 별도 공개 소스 분석입니다. 이후 확인한 [26~27회 원본 코드와 도식](issue-22-briefing-recovery.md#26회-스타일러스-손글씨와-텍스트-편집)은 별도로 보존합니다. 신규 예제는 별도로 빌드하지 않았으며 에뮬레이터·삼성 단말 검증도 수행하지 않았습니다.

## 보안 입력의 표시 정책

비밀번호 표시와 편집 권한은 별개입니다. 기본 마스킹을 적용해도 원문은 편집 상태와 메모리에 존재합니다. 복사·잘라내기 정책, 상태 저장, Autofill, 화면 캡처는 각각 점검합니다. [공개 원고 #26](https://github.com/seungwan-woo/compose-text-lab/issues/26)

```mermaid
flowchart LR
    V["EditText"] --> T["PasswordTransformationMethod"]
    C["BasicSecureTextField"] --> O["TextObfuscationMode"]
    T --> D["표시 문자열"]
    O --> D
    V --> E["Editor 편집 정책"]
    C --> P["Secure Field 편집 정책"]
```

| 기능 | View | Compose |
| --- | --- | --- |
| 입력 상태 | `Editable` | `TextFieldState` |
| 비밀번호 입력과 마스크 | `TYPE_TEXT_VARIATION_PASSWORD` 및 `PasswordTransformationMethod` | `BasicSecureTextField`와 `TextObfuscationMode` |
| 마지막 문자 표시 | 플랫폼 설정과 transformation 구현에 의존 | 앱에 번들한 Foundation 버전의 모드에 의존 |
| 복사·잘라내기 | `TextView`·`Editor`의 정책 | Foundation 1.10.0의 SecureField는 기본 텍스트 메뉴·편집 단축키에서 차단 |

현재 공개 `TextObfuscationMode.System` 문서는 SDK 37 이상에서 터치·물리 키보드의 표시 설정을 구분하며 이전 SDK에서 `Settings.System.TEXT_SHOW_PASSWORD`를 따른다고 설명합니다. 저장소에 고정한 Foundation 1.10.0 소스에는 `System`이 없고, Android의 `RevealLastTyped` 구현이 `TEXT_SHOW_PASSWORD`를 관찰합니다. 현재 문서의 `RevealLastTyped` 설명을 이전 APK에 그대로 적용하면 결과가 달라질 수 있습니다. 표시를 항상 숨기는 Compose 예제는 `Hidden`을 지정합니다.

```kotlin
import androidx.compose.foundation.text.BasicSecureTextField
import androidx.compose.foundation.text.input.TextFieldState
import androidx.compose.foundation.text.input.TextObfuscationMode
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember

@Composable
fun SecureProbe() {
    val state = remember { TextFieldState() }
    BasicSecureTextField(state = state, textObfuscationMode = TextObfuscationMode.Hidden)
}
```

```kotlin
import android.content.Context
import android.text.InputType
import android.text.method.PasswordTransformationMethod
import android.widget.EditText

fun passwordProbe(context: Context) = EditText(context).apply {
    inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
    transformationMethod = PasswordTransformationMethod.getInstance()
    isSaveEnabled = false
}
```

View 예제는 플랫폼 기본 표시 정책을 따릅니다. 두 예제는 편집 값의 기본 상태 저장을 줄이지만 앱이 별도로 값을 저장하거나 노출하는 경로까지 제어하지는 않습니다. 기존 3P APK의 영향은 OEM 변경 계층에 따라 다릅니다. `Editor` 전용 변경의 영향과 시스템 설정·IME 계약의 영향은 동일 APK를 사용해 따로 관찰합니다. 합성 문자열과 표시 설정 on/off, 터치·물리 키보드, 포커스 상실, 접근성 password 속성, [Autofill](autofill.md), [선택 메뉴](selection-toolbar.md)를 교차 점검합니다.

검증 범위는 공식 API 문서와 Foundation 1.10.0 소스입니다. 이 스니펫에는 컴파일·에뮬레이터·휴대전화 실행 결과가 없습니다.

- [TextObfuscationMode 공식 API](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/input/TextObfuscationMode)
- [Foundation 1.10.0 Android 소스 JAR](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)
- [PasswordTransformationMethod 공식 API](https://developer.android.com/reference/android/text/method/PasswordTransformationMethod)

## 공식 참고

- [Compose 텍스트 입력](https://developer.android.com/develop/ui/compose/text/user-input)
- [Compose InputTransformation](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/input/InputTransformation)
- [Android InputFilter](https://developer.android.com/reference/android/text/InputFilter)
- [Android InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)

- [Compose BringIntoViewRequester](https://developer.android.com/reference/kotlin/androidx/compose/foundation/relocation/BringIntoViewRequester)
- [Android Stylus handwriting](https://developer.android.com/develop/ui/views/touch-and-input/stylus-input)
- [Android HandwritingGesture](https://developer.android.com/reference/android/view/inputmethod/HandwritingGesture)
- [Android View API](https://developer.android.com/reference/android/view/View)
- [AndroidX Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

## 변경 이력

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.
- 2026-12-05 · 입력 취소와 교체 텍스트의 차이, 표시 전용 서식 및 IME 심화 문서를 연결했습니다.
- 2026-12-09 · 이슈 #18 및 #22의 공개 요약을 참고해 스크롤·인셋 계층과 필기 진입 조건을 보완했습니다.
