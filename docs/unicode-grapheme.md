---
id: unicode-grapheme
title: "Unicode Grapheme과 UTF-16 커서 경계"
summary: "코드 포인트, 사용자 인식 문자, 글리프의 경계를 구분하고 Compose와 View에서 같은 합성 입력을 계측합니다."
category: unicode
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["Grapheme", "UTF-16", "ICU", "BreakIterator", "Emoji ZWJ", "InputConnection", "단어 경계"]
related: ["multilingual-lines", "text-input", "selection-toolbar"]
---

# Unicode Grapheme과 UTF-16 커서 경계

Kotlin의 `String.length`는 UTF-16 코드 유닛 수입니다. `e\u0301`은 두 코드 포인트로 한 문자처럼 보이고, 가족 이모지는 여러 사람 이모지와 ZWJ로 이루어집니다. ICU의 문자 경계는 사용자 인식 문자에 가까운 확장 Grapheme 경계를 제공하며, 글리프 수는 shaping과 글꼴에 따라 달라집니다.

```mermaid
flowchart LR
    A["원문과 UTF-16 인덱스"] --> B["ICU Grapheme 경계"]
    A --> C["Android 텍스트 레이아웃"]
    C --> D["BiDi 배치와 시각적 커서"]
    B --> E["편집 정책과 반복 가능한 테스트"]
```

| 비교 축 | Compose | Android View |
| --- | --- | --- |
| 입력 오프셋 | `TextFieldState.selection`의 `TextRange` | `EditText.selectionStart`, `selectionEnd` |
| 예제의 Grapheme 경계 | `android.icu.text.BreakIterator`를 공유 | 동일한 샘플과 Locale의 ICU iterator 사용 |
| 화면상 x 위치 | `TextLayoutResult.getHorizontalPosition()` | `Layout.getPrimaryHorizontal()`, `getSecondaryHorizontal()` |
| IME 삭제 단위 | 입력 연결의 UTF-16 또는 코드 포인트 프로토콜 | `InputConnection.deleteSurroundingText()` / `deleteSurroundingTextInCodePoints()` |

코드 포인트 삭제로 바꾸면 surrogate 쌍 분할을 피할 수 있습니다. 결합 문자, ZWJ, modifier, 국기 쌍까지 한 단위로 다루려면 Grapheme 정책이 별도로 필요합니다. 조합 중인 IME에서 앱이 선택이나 원문을 강제로 재작성하면 조합 세션을 끊을 수 있습니다.

## 양쪽 엔진에서 합성 샘플 계측

아래 공통 함수는 정렬된 UTF-16 경계를 반환합니다. 각 위젯에 같은 `sample`을 전달하세요.

```kotlin
import android.icu.text.BreakIterator
import java.util.Locale

fun graphemeOffsets(text: String): List<Int> = buildList {
    val iterator = BreakIterator.getCharacterInstance(Locale.ROOT)
    iterator.setText(text)
    var offset = iterator.first()
    while (offset != BreakIterator.DONE) {
        add(offset)
        offset = iterator.next()
    }
}
```

```kotlin
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember

@Composable
fun ComposeGraphemeExample(sample: String) {
    val offsets = remember(sample) { graphemeOffsets(sample) }
    Text("$sample\nUTF-16: $offsets")
}
```

```kotlin
import android.content.Context
import android.widget.TextView

fun viewGraphemeExample(context: Context, sample: String) =
    TextView(context).apply {
        text = "$sample\nUTF-16: ${graphemeOffsets(sample)}"
    }
```

## 검증과 OEM 범위

- 합성 입력으로 `e\u0301`, `👩🏽‍💻`, `🇰🇷`, 한글 자모 조합, 아랍어와 숫자 혼합을 사용합니다. 경계 배열의 시작·끝이 항상 0과 UTF-16 길이인지 확인한 뒤, 줄 래핑과 화살표 이동을 따로 비교합니다.
- 플랫폼 ICU의 업데이트는 플랫폼 클래스에 직접 의존하는 기존 APK에 영향을 줄 수 있습니다. Compose 앱이 고정된 AndroidX 편집 구현이나 ICU 경계를 대체하는 자체 로직을 번들한 경우 해당 경로는 각 APK 버전에서 확인해야 합니다. 글꼴 fallback 교체는 시각 결과에 영향을 줄 수 있습니다.
- `android.icu.text.BreakIterator`는 API 24부터 제공됩니다. 예제는 Lab의 minSdk 26 범위에서 작성했습니다. 소스 확인만 수행했습니다. 아래 기존 Lab 에뮬레이터 증거는 Lines 탭의 ICU·BiDi 테스트 범위이며, 위 예제의 독립 빌드나 One UI 실동작을 검증하지 않습니다. [Lines 구현 및 계측](multilingual-lines.md)

## 공식 출처

- [Unicode UAX #29 Text Segmentation](https://www.unicode.org/reports/tr29/)
- [Android ICU BreakIterator](https://developer.android.com/reference/android/icu/text/BreakIterator)
- [Android InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)

## 변경 이력

- 2026-12-05 · 기존 Lines의 ICU 경계 분석에 편집 오프셋과 합성 샘플을 연결했습니다.
