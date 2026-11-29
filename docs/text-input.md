---
id: text-input
title: "텍스트 입력 변환과 IME"
summary: "Compose 상태 기반 입력과 View의 필터를 비교하고 IME 조합을 검증하는 방법을 정리합니다."
category: input
language: ko
created: "2026-11-29"
last_verified: "2026-11-29"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["BasicTextField", "TextFieldState", "TextFieldValue", "InputTransformation", "OutputTransformation", "InputFilter", "TextWatcher", "InputConnection", "IME", "EditorInfo"]
related: ["selection-toolbar", "multilingual-lines", "oem-compatibility"]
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

## 공식 참고

- [Compose 텍스트 입력](https://developer.android.com/develop/ui/compose/text/user-input)
- [Android InputFilter](https://developer.android.com/reference/android/text/InputFilter)
- [Android InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)

## 변경 이력

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.
