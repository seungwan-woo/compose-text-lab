---
id: text-services
title: "Smart Selection과 Spell Checker"
summary: "TextClassifier의 선택 확장과 Android Spell Checker의 문장 제안이 앱에 전달되는 조건을 비교합니다."
category: selection
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextClassifier", "Smart Selection", "TextSelection", "TextClassification", "PROCESS_TEXT", "Spell Checker", "SpellCheckerSession", "SuggestionSpan", "KeyboardOptions"]
related: ["selection-toolbar", "text-input", "oem-compatibility"]
---

# Smart Selection과 Spell Checker

길게 눌렀을 때 단어를 더 넓게 선택하는 것, 선택 메뉴에 전화·지도 같은 동작을 추가하는 것, 편집 중 오타를 표시하는 것은 각각 결과를 따로 관찰해야 합니다. 테스트할 때 합성 문장, Locale, 선택 범위, 선택된 IME와 선택된 Spell Checker를 함께 기록하세요.

| 기능 | Android View | Jetpack Compose |
| --- | --- | --- |
| 선택 확장 | `TextView` 편집기와 `TextClassifier.suggestSelection()` | Foundation 1.10.0 Android 구현에 플랫폼 분류 경로가 있습니다. `BasicTextField`와 `SelectionContainer`에서 조건에 따라 사용합니다. |
| 메뉴 분류 | `classifyText()`가 엔터티와 후보 액션을 반환 | 플랫폼 분류를 시도하고 결과가 유효하면 메뉴를 구성할 때 후보 액션을 사용합니다. |
| 분류기 지정 | `TextView.setTextClassifier()` API 26 | View 속성이 Compose 필드로 전달되는 공개 대응 메서드는 없습니다. 직접 호출 결과는 앱에서 자체 UI나 메뉴로 연결할 수 있습니다. |
| 맞춤법 검사와 키보드 제안 | 일반 편집기의 `inputType`, 플랫폼 `SpellCheckerSession` 요청, 필요할 경우 `SuggestionSpan` | `KeyboardOptions.autoCorrectEnabled`로 IME에 의도를 전달합니다. 앱이 요청하는 플랫폼 맞춤법 검사는 별도의 서비스 연결로 구현합니다. |
| 결과 범위 | `TextSelection`의 시작·끝, `SentenceSuggestionsInfo`의 오프셋·길이 | 문서 예제의 선택 범위를 사용하고, 비동기 결과를 적용하기 전 원문과 선택이 그대로인지 검사합니다. |

```mermaid
flowchart LR
    A["선택 범위와 Locale"] --> B["TextClassifier"]
    B --> C["선택 확장 또는 메뉴 후보"]
    D["편집 중 문장"] --> E["SpellCheckerSession"]
    E --> F["오프셋과 오타 교정 제안"]
    G["편집기의 KeyboardOptions 또는 inputType"] --> H["IME의 자체 제안"]
```

## Smart Selection

`TextClassifier`와 `TextClassificationManager`는 API 26부터 제공됩니다. 아래의 요청 객체를 사용하는 예제와 Foundation 1.10.0에서 확인한 플랫폼 분류기 경로는 API 28 이상을 기준으로 합니다. Compose 소스의 Android 구현은 선택기와 편집기에 분류기를 연결하며, 길게 누르기·더블클릭에서 범위를 제안하고 메뉴 표시 시 분류합니다. API 31 이상에서는 선택 요청에 분류 결과도 포함하도록 요청할 수 있습니다. 서비스 가용성, Locale, 타임아웃, 메뉴 구현에 따라 선택이 확장되지 않거나 메뉴가 기본 항목만 포함할 수 있습니다. `ACTION_PROCESS_TEXT`를 제공하는 앱과 `TextClassifier`의 후보 액션도 따로 확인합니다. [Android TextClassifier](https://developer.android.com/reference/android/view/textclassifier/TextClassifier) · [TextSelection.Request.Builder](https://developer.android.com/reference/android/view/textclassifier/TextSelection.Request.Builder) · [확인한 Foundation 1.10.0 소스 JAR](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

**Android View** · API 26 이상 테스트 앱에서 위젯의 분류기를 바꿔 표준 분류와 분류 비활성화를 비교할 수 있습니다.

```kotlin
import android.view.textclassifier.TextClassifier
import android.widget.EditText
import androidx.annotation.RequiresApi

@RequiresApi(26)
fun withoutClassifier(field: EditText): () -> Unit {
    val previous = field.textClassifier
    field.textClassifier = TextClassifier.NO_OP
    return { field.textClassifier = previous }
}
```

**Compose** · 기본 선택 동작은 `SelectionContainer`에서 관찰할 수 있습니다. 특정 앱에서 분류기를 직접 진단할 때는 아래처럼 사용자 입력 대신 합성 문자열을 사용하고 UI 스레드 바깥에서 호출합니다. 직접 요청의 결과는 `SelectionContainer`의 기본 메뉴에 자동으로 들어가지 않습니다.

```kotlin
import android.content.Context
import android.view.textclassifier.TextClassificationManager
import android.view.textclassifier.TextSelection
import androidx.annotation.RequiresApi
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.runtime.Composable
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private const val sample = "Visit 100 Main Street for the demo."

@Composable
fun SelectionProbe() {
    SelectionContainer { BasicText(sample) }
}

@RequiresApi(28)
suspend fun suggestSyntheticAddress(context: Context): IntRange? =
    withContext(Dispatchers.IO) {
        val manager = context.getSystemService(TextClassificationManager::class.java)
            ?: return@withContext null
        val request = TextSelection.Request.Builder(sample, 6, 9).build()
        val result = manager.textClassifier.suggestSelection(request)
        result.selectionStartIndex until result.selectionEndIndex
    }
```

## Spell Checker와 IME Auto-correction

`SpellCheckerSession`은 API 14부터 사용 가능합니다. 아래 예제의 문장 단위 요청은 API 16 이상입니다. 콜백에서 `SentenceSuggestionsInfo.getOffsetAt()`과 `getLengthAt()`은 요청 문자열에 대한 값입니다. 콜백과 현재 편집기의 문서 버전이 일치할 때만 결과를 표시하세요. 요청 파일럿에서는 합성 문장만 사용하고 UI 변경은 메인 스레드에서 처리합니다. `TextServicesManager.newSpellCheckerSession()`이 null을 반환할 수 있고 세션을 사용한 뒤에는 `close()`가 필요합니다. [SpellCheckerSession](https://developer.android.com/reference/android/view/textservice/SpellCheckerSession) · [TextServicesManager](https://developer.android.com/reference/android/view/textservice/TextServicesManager) · [SentenceSuggestionsInfo](https://developer.android.com/reference/android/view/textservice/SentenceSuggestionsInfo)

**Android View** · 일반 텍스트의 IME 자동 교정 의도를 설정합니다. 별도 진단 화면에서 문장 제안을 요청할 경우 반환한 세션은 화면을 닫을 때 닫습니다.

```kotlin
import android.content.Context
import android.text.InputType
import android.view.textservice.SpellCheckerSession
import android.view.textservice.TextInfo
import android.view.textservice.TextServicesManager
import android.widget.EditText

fun configureEditor(field: EditText) {
    field.inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_AUTO_CORRECT
}

fun requestSyntheticSuggestions(
    context: Context,
    listener: SpellCheckerSession.SpellCheckerSessionListener,
): SpellCheckerSession? {
    val manager = context.getSystemService(TextServicesManager::class.java) ?: return null
    return manager.newSpellCheckerSession(null, null, listener, true)?.also {
        it.getSentenceSuggestions(arrayOf(TextInfo("Ths is a smaple.")), 3)
    }
}
```

**Compose** · 다음 예제의 `KeyboardOptions`는 IME 힌트입니다. 같은 함수로 별도 Spell Checker 요청을 연결할 수 있지만, 그 응답과 오타 강조 및 수정 UI는 앱이 관리합니다.

```kotlin
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.*

@Composable
fun AutoCorrectionProbe() {
    var text by remember { mutableStateOf("") }
    BasicTextField(
        value = text,
        onValueChange = { text = it },
        keyboardOptions = KeyboardOptions(autoCorrectEnabled = true),
    )
}
```

## OEM 호환성과 검증

- 플랫폼 분류기 모델·서비스 또는 시스템의 Spell Checker를 개선하면 **그 경로를 사용하는** 기존 APK의 결과가 달라질 수 있습니다. 앱이 `NO_OP`이나 자체 엔진을 사용하거나, 다른 Locale과 서비스를 선택하는 경우도 함께 시험합니다.
- 프레임워크 `Editor`에 추가한 밑줄·교정 메뉴가 AndroidX 편집기에도 적용되는지 판단하려면, 모델 응답과 UI 표시를 분리해 확인합니다. IME에서만 제공하는 제안의 표시 여부는 별도 항목입니다.
- API 26/28/31의 차이, en-US/ko-KR, View/Compose 읽기 전용·편집, 길게 누르기/더블클릭, 오프셋 일치 여부를 합성 문장으로 기록합니다. 선택이 바뀐 직후 이전 응답이 늦게 도착하는 경우도 포함합니다.

**검증 범위** · 공개 SDK와 Foundation 1.10.0 소스를 2026년 12월 5일에 확인했습니다. 예제 컴파일, 에뮬레이터 실행, One UI 실기기에서 제안 값을 확인하는 검증은 아직 수행하지 않았습니다.
