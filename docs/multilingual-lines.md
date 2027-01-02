---
id: multilingual-lines
title: "ICU · BiDi · 다국어 줄바꿈"
summary: "ICU 경계와 실제 줄바꿈, BiDi 커서를 같은 폭의 Compose와 TextView에서 비교합니다."
category: line-breaking
language: ko
last_verified: "2027-01-02"
verification:
  source: true
  build: true
  emulator: true
  samsung_device: false
keywords: ["TextDirection", "LayoutDirection", "getHorizontalPosition", "getSecondaryHorizontal", "Justification", "TextAlign.Justify", "양쪽 정렬", "ICU", "BiDi", "LineBreak", "Hyphenation", "BreakIterator", "Unicode", "CJK", "금칙", "LineBreakConfig", "Hyphens", "줄바꿈 정책"]
related: ["briefing-visuals", "measurement", "text-input", "unicode-grapheme"]
---

# ICU · BiDi · 다국어 줄바꿈

**Lines** 탭은 한국어·영어 혼합, 일본어 괄호·문장부호, 아랍어·라틴 문자·숫자, 독일어 복합어, Emoji ZWJ를 제공합니다. **Sample locale**은 샘플에 맞는 언어를 적용합니다. **System locale** 또는 언어 태그를 선택해 같은 문장을 다른 언어 정책으로 비교할 수 있습니다.

**Maximum line panel width**로 양쪽의 최대 너비를 조절합니다. 창이 좁으면 실제 너비가 더 작아질 수 있으므로 화면과 JSON의 `layoutWidthPx`를 확인하세요. 태블릿에서는 설정을 열어 둔 채 좌우 비교를 볼 수 있습니다. 설정의 폰트, fontScale, 텍스트 크기, 패딩과 기준선 표시를 그대로 사용합니다. 20줄을 넘거나 폭을 초과하면 계측 화면에 잘린 범위를 표시합니다.

| 설정 | Compose | Android TextView |
| --- | --- | --- |
| 줄바꿈 전략 | `LineBreak.Strategy`의 Simple, HighQuality, Balanced | `breakStrategy` |
| 동아시아 금칙 규칙 | `LineBreak.Strictness`의 Loose, Normal, Strict | API 33+ `lineBreakStyle` |
| 어절 정책 | `LineBreak.WordBreak`의 Default, Phrase | API 33+ `lineBreakWordStyle`의 None, Phrase |
| 하이픈 허용 | `Hyphens.Auto` 또는 `None` | 현재 Compose Android 구현과 같은 `FULL_FAST` (33+) / `FULL` (26–32), 또는 `NONE` |
| 문단 방향 | `ContentOrLtr`, `ContentOrRtl`, `Ltr`, `Rtl` | 대응하는 `textDirection` 휴리스틱 |
| Locale | 단일 태그의 Compose `LocaleList` | `textLocale` |

API 26–32에서는 금칙 규칙과 Phrase 제어가 숨겨집니다. **Automatic hyphenation**은 하이픈 삽입을 허용하며 실제 결과는 전략과 언어 사전, 텍스트 폭에 따라 달라집니다. 예를 들어 독일어 샘플에 High quality를 선택한 다음 좁은 폭에서 스위치를 비교할 수 있습니다.

## 계측값

Grapheme 경계를 입력 오프셋과 비교하는 Kotlin 예제와 편집 시 주의점은 [Unicode Grapheme과 UTF-16 커서 경계](unicode-grapheme.md)에 정리했습니다.

- `lines`는 렌더링된 각 줄의 논리적 UTF-16 범위 `[start, end)`, 문단 방향, 위젯 기준선과 수평 범위를 기록합니다. 서로 같은 줄 범위에서도 위치는 달라질 수 있습니다. 좌우 범위는 레이아웃 API가 반환하는 값이며 글리프 잉크 경계에는 별도 계측이 필요합니다.
- `carets`는 각 ICU grapheme 시작점에서 실제 레이아웃이 반환한 BiDi run 방향과 기본·보조 커서 x 좌표입니다. 혼합 방향 경계에서 두 위치가 갈릴 수 있습니다. 선택 핸들 제스처는 **Selection** 탭에서 검증할 수 있습니다.
- `icuBoundaries`는 단말의 ICU 버전과 grapheme·단어·줄바꿈 후보 오프셋을 기록합니다. 폭과 글꼴은 실제 렌더링의 줄 경계에 영향을 줍니다.
- **Copy line report**는 위 데이터와 선택한 정책, 실측 폭, 폰트·fontScale·단말 정보를 JSON으로 복사합니다. 양쪽 줄 범위 비교는 `matchingMeasuredLineRanges`, 전체 내용이 표시됐는지는 `completeTextVisible`을 확인하세요.

CI는 일본어 전략·Locale·금칙 규칙 적용, 독일어 하이픈 설정, Emoji 가족 시퀀스의 ICU 경계와 아랍어·숫자 BiDi를 확인합니다. 아랍어 샘플에서 원본 레이아웃 API와 JSON 줄 범위를 대조하고, 그 화면과 JSON을 Actions 아티팩트 및 GitHub Pages에 싣습니다. 개별 fallback 글꼴 식별, 픽셀 유사도(MSSIM), One UI 단말과 FlipFont, IME와 선택 핸들 실동작은 별도 기기 검증 항목입니다.

- [Compose LineBreak API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/LineBreak)
- [Android TextView API](https://developer.android.com/reference/android/widget/TextView)
- [Android ICU BreakIterator API](https://developer.android.com/reference/android/icu/text/BreakIterator)

## CJK 금칙 처리와 줄바꿈 전략

일본어 문장에서 줄 경계를 /로 표시하면 **こんにちは / 。次の文章です**는 다음 줄이 마침표로 시작합니다. **こんにちは。 / 次の文章です**는 이를 피한 예입니다. 금칙은 줄을 나눌 수 있는 위치에 제약을 주고, 전략은 후보 중 어디서 나눌지에 영향을 줍니다. 같은 폭에서도 언어와 정책에 따라 결과가 달라질 수 있습니다.

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        A["Compose BasicText / Text"]
        B["TextStyle / LineBreak / Hyphens"]
        C["AndroidParagraph"]
        D["AndroidX TextLayout"]
        A --> B --> C --> D
    end

    subgraph OS["Android OS"]
        E["TextView / EditText"]
        F["View Layout Policy"]
        G["StaticLayout / DynamicLayout 등"]
        H["Android Line Breaking"]
        I["Minikin / ICU / Font Shaping"]
        E --> F --> G
        G --> H --> I
    end

    D -->|"플랫폼 API 및 버전별 분기"| G

    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef platform fill:#dcfce7,stroke:#16a34a,color:#052e16

    class A,B,C,D apk
    class E,F view
    class G,H,I platform
```

그림은 논리적 경로입니다. APK의 Compose 스타일은 AndroidX 단락 구현을 거쳐 플랫폼 레이아웃에 전달됩니다. View는 프레임워크 위젯의 정책을 거칩니다. 구체적인 클래스와 호출 순서는 OS와 문단에 따라 달라집니다. OEM의 TextView 기본값 변경은 해당 기본값에 의존하는 기존 View 앱에 영향을 줄 수 있습니다. 기존 APK에 포함된 Compose 정책을 바꾸려면 앱 업데이트가 필요합니다. 공유 엔진·언어 데이터·글꼴 변경은 같은 APK에서도 양쪽 결과를 바꿀 수 있습니다.

### 정책 선택

| 기능 | TextView / EditText | Compose |
|---|---|---|
| 단순 전략 | `BREAK_STRATEGY_SIMPLE` | `LineBreak.Strategy.Simple` |
| 단락 최적화 | `BREAK_STRATEGY_HIGH_QUALITY` | `Strategy.HighQuality` |
| 균형 잡힌 줄 길이 | `BREAK_STRATEGY_BALANCED` | `Strategy.Balanced` |
| CJK 금칙 처리 | `setLineBreakStyle()` | `LineBreak.Strictness` |
| 구문 기반 줄바꿈 | `setLineBreakWordStyle()` | `LineBreak.WordBreak.Phrase` |
| 자동 하이픈 | `hyphenationFrequency` | `Hyphens.Auto` |
| 하이픈 비활성화 | `HYPHENATION_FREQUENCY_NONE` | `Hyphens.None` |
| 언어 지정 | `textLocale`, `textLocales` | `TextStyle.localeList` |
| 줄바꿈 위치 검사 | `Layout.getLineEnd()` | `TextLayoutResult.getLineEnd()` |
| 줄바꿈 정책 프리셋 | 직접 대응 없음 | `Simple`, `Heading`, `Paragraph` |

Compose는 줄바꿈 관련 정책을 `TextStyle`에 통합할 수 있다는 장점이 있습니다. 반면 View는 플랫폼에서 제공하는 하이픈 빈도 등을 보다 세분화하여 지정할 수 있습니다.

### Compose 프리셋의 실무 선택 기준

| 프리셋 | 권장 사용처 | 특성 |
|---|---|---|
| `LineBreak.Simple` | TextField, 검색창 | 입력 중 재배치 최소화 |
| `LineBreak.Heading` | 카드 제목, 짧은 제목 | 제목에 적합한 줄바꿈 |
| `LineBreak.Paragraph` | 설명문, 긴 본문 | 단락 가독성 우선 |
| `Strategy.Balanced` | 좁은 화면에서 비교할 후보 | 프리셋과 별개인 균형 전략 |

[줄 채움 도식과 조작 실험](briefing-visuals.md#lab-text43)에서 단어와 폭을 바꿔 마지막 줄의 길이를 비교하세요. CJK 금칙은 아래 Android 예제로 따로 확인합니다.

### Compose 예제

```kotlin
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.intl.Locale
import androidx.compose.ui.text.intl.LocaleList
import androidx.compose.ui.text.style.Hyphens
import androidx.compose.ui.text.style.LineBreak
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun CjkLineBreakSample() {
    BasicText(
        text = "あなたに寄り添う最先端のテクノロジー。",
        modifier = Modifier.width(160.dp),
        style = TextStyle(
            fontSize = 18.sp,
            localeList = LocaleList(Locale("ja-JP")),
            lineBreak = LineBreak(
                strategy = LineBreak.Strategy.HighQuality,
                strictness = LineBreak.Strictness.Strict,
                wordBreak = LineBreak.WordBreak.Phrase
            ),
            hyphens = Hyphens.None
        ),
        onTextLayout = { result ->
            repeat(result.lineCount) { line ->
                android.util.Log.d(
                    "ComposeBreak",
                    "line=$line " +
                    "start=${result.getLineStart(line)} " +
                    "end=${result.getLineEnd(line)}"
                )
            }
        }
    )
}
```

### View 예제

```kotlin
import android.content.Context
import android.os.Build
import android.text.Layout
import android.graphics.text.LineBreakConfig
import android.widget.TextView
import java.util.Locale

fun createCjkTextView(context: Context): TextView {
    return TextView(context).apply {
        text = "あなたに寄り添う最先端のテクノロジー。"
        textSize = 18f
        textLocale = Locale.JAPAN

        if (Build.VERSION.SDK_INT >= 23) {
            breakStrategy =
                Layout.BREAK_STRATEGY_HIGH_QUALITY

            hyphenationFrequency =
                Layout.HYPHENATION_FREQUENCY_NONE
        }

        if (Build.VERSION.SDK_INT >= 33) {
            lineBreakStyle =
                LineBreakConfig.LINE_BREAK_STYLE_STRICT

            lineBreakWordStyle =
                LineBreakConfig.LINE_BREAK_WORD_STYLE_PHRASE
        }

        post {
            layout?.let { result ->
                repeat(result.lineCount) { line ->
                    android.util.Log.d(
                        "ViewBreak",
                        "line=$line " +
                        "start=${result.getLineStart(line)} " +
                        "end=${result.getLineEnd(line)}"
                    )
                }
            }
        }
    }
}
```

### 재현 조건과 검증 범위

1. 예제는 별도 파일로 두고 View 부모에서 폭을 160dp로 고정합니다. 양쪽의 실제 콘텐츠 폭, padding, typeface, fontScale, 18sp, ja-JP를 맞춥니다. View의 post 시점에 layout이 없으면 레이아웃 완료 후 다시 읽습니다.
2. 앱의 Lines 탭에서 일본어 샘플을 선택하고 HighQuality와 하이픈 끄기를 고정합니다. API 33 이상에서 Strict와 Phrase를 한 번에 하나씩 바꿔 줄 시작·끝과 문장부호 위치를 비교합니다. API 32 이하에서는 두 설정을 적용한 결과로 해석하지 않습니다.
3. 폭을 좁히고 넓히며 Copy line report의 실제 폭과 UTF-16 범위를 대조합니다. 같은 APK로 OS 전후를 비교하고, 같은 OS에서는 앱 버전만 바꿉니다. 실사용 문자열은 기록하지 않습니다.

| 구분 | 적용 범위 |
| --- | --- |
| Compose UI Text | 프리셋 1.3.0, 위 공개 생성자 1.9.0. 원고의 Foundation 1.9.0은 예제 기준이며 BOM 매핑·AAR의 최소 compileSdk·AGP와 Kotlin 조합은 미검증 |
| View | 전략과 하이픈 빈도 API 23, 금칙과 구문 설정 API 33. View 예제 컴파일에는 compileSdk 33 이상 필요 |
| 기존 실험 앱 | 앱 0.2.0, minSdk 26, compileSdk와 targetSdk 36, Compose BOM 2025.12.00. 상단의 빌드·에뮬레이터 상태는 기존 앱에 한정 |

2026-12-27 · [#43 공개 부분 원고](https://github.com/seungwan-woo/compose-text-lab/issues/43)의 1~7절을 반영했습니다. 전체 원문과 원본 위젯은 미확보입니다. [단락 스타일](https://developer.android.com/develop/ui/compose/text/style-paragraph), [LineBreak](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/LineBreak), [TextView](https://developer.android.com/reference/android/widget/TextView), [LineBreakConfig](https://developer.android.com/reference/android/graphics/text/LineBreakConfig)를 확인했습니다. 신규 Kotlin 예제의 컴파일, 에뮬레이터 및 삼성 단말 검증은 수행하지 않았습니다.

### 기존 APK에서 달라지는 줄바꿈

2026-12-30 · #43의 8·9절 발췌를 추가했습니다. 제목과 본문을 비교할 때 Typography에 언어 태그, LineBreak, Hyphens를 함께 기록하세요. 같은 폰트 크기와 줄 높이만으로 줄 끝 위치를 재현하기 어렵습니다.

| 변경 위치 | 기존 View 앱 | 기존 Compose 앱 |
| --- | --- | --- |
| TextView 기본 전략과 전용 금칙 처리 | 기본값·해당 경로 사용 시 영향 | BasicText에 직접 전파되지 않음 |
| 공유 ICU 데이터와 플랫폼 줄바꿈 엔진 | 언어와 호출 경로에 따라 영향 | 같은 경로를 쓰면 영향 |
| 앱에 포함된 AndroidX와 공통 Compose 타이포그래피 | 일반 TextView에는 직접 영향 없음 | 정책을 바꾼 라이브러리로 앱 갱신 필요 |

같은 APK로 OS만 바꾼 결과와 같은 OS에서 앱만 갱신한 결과를 분리합니다. [단락 스타일](https://developer.android.com/develop/ui/compose/text/style-paragraph) · [플랫폼 금칙 설정](https://developer.android.com/reference/android/graphics/text/LineBreakConfig)

회귀 검사에서는 줄별 시작·끝 오프셋과 폭, 전체 줄 수, 말줄임 여부를 함께 저장하세요. 편집 중에는 이미 입력한 줄 중 다시 배치된 줄 수를 세고, 같은 기기에서 레이아웃 시간의 중앙값과 95백분위수를 비교합니다. 아직 실측한 수치는 없습니다.

## 줄바꿈 이후의 양쪽 정렬

기존 줄바꿈 전략과 달리, 이번 주제는 **줄바꿈 이후 남은 공간을 어떻게 분배하는가**에 초점을 맞춥니다.

### Compose와 View API 비교

| 기능 | Compose | Android View |
|---|---|---|
| 양쪽 정렬 | `TextAlign.Justify` | `setJustificationMode()` |
| 시작 정렬 | `TextAlign.Start` | `Gravity.START` |
| 단락 스타일 | `ParagraphStyle` | `Layout` 및 위젯 속성 |
| 단어 간격 조정 | 내부 레이아웃 정책 | `JUSTIFICATION_MODE_INTER_WORD` |
| 문자 간격 기반 정렬 | `TextAlign`에 문자 간격 전용 값 없음 | `JUSTIFICATION_MODE_INTER_CHARACTER` |
| 줄별 폭 계측 | `TextLayoutResult` | `Layout.getLineWidth()` |

양쪽 정렬은 `letterSpacing`과 다릅니다. `letterSpacing`은 글자 간격 자체를 변경하지만, Justification은 줄의 가용 공간을 채우기 위한 배치 정책입니다.

### 인터랙티브 개념 실험

[간격 실험](briefing-visuals.md#lab-text55)에서 Android, text, layout, engine의 폭은 각각 65, 28, 43, 49px입니다. 가용 폭은 220~340px(기본 310, 5씩 변경)입니다. Start 간격은 8px, Justify는 (가용 폭 − 185) / 3입니다. 사용 폭은 185 + 3 × 간격입니다. 마지막 줄은 자연 폭으로 표시합니다. 실제 글꼴을 측정하지 않는 교육용 모델입니다.

### APK와 OS 책임 경계

```mermaid
flowchart TD
    subgraph APK
        C[Compose BasicText] --> P[TextAlign.Justify]
        P --> A[AndroidParagraph]
    end
    subgraph OS
        V[TextView] --> J[JustificationMode]
        J --> L[Platform Layout]
        L --> S[Shaping and Drawing]
    end
    A -.-> L
    classDef apk fill:#dbeafe,stroke:#2563eb
    classDef view fill:#fee2e2,stroke:#dc2626
    classDef shared fill:#dcfce7,stroke:#16a34a
    class C,P,A apk
    class V,J view
    class L,S shared
```

논리적 책임 분리 도식이며 버전별 실제 호출 스택은 추가 검증이 필요합니다.

### Kotlin 예제

**Compose**

```kotlin
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun JustificationProbe() {
    BasicText(
        text = "Android text layout distributes " +
            "available space across multiple lines.",
        modifier = Modifier.width(200.dp),
        style = TextStyle(
            fontSize = 18.sp,
            textAlign = TextAlign.Justify
        ),
        onTextLayout = { result ->
            repeat(result.lineCount) { i ->
                android.util.Log.d(
                    "Justification",
                    "line=$i left=${result.getLineLeft(i)} " +
                        "right=${result.getLineRight(i)}"
                )
            }
        }
    )
}
```

**Android View**

```kotlin
import android.content.Context
import android.os.Build
import android.text.Layout
import android.widget.TextView

fun createJustificationProbe(
    context: Context
): TextView = TextView(context).apply {
    text = "Android text layout distributes " +
        "available space across multiple lines."
    textSize = 18f
    includeFontPadding = false
    setPadding(0, 0, 0, 0)

    if (Build.VERSION.SDK_INT >= 26) {
        justificationMode =
            Layout.JUSTIFICATION_MODE_INTER_WORD
    }

    addOnLayoutChangeListener {
        _, _, _, _, _, _, _, _, _ ->
        layout?.let { result ->
            repeat(result.lineCount) { i ->
                android.util.Log.d(
                    "Justification",
                    "line=$i width=${result.getLineWidth(i)}"
                )
            }
        }
    }
}
```

View의 부모 레이아웃에서도 너비를 200dp로 지정해야 합니다. 실제 비교 시 폰트, 패딩, Locale, 줄바꿈 정책도 통제해야 합니다.

### OEM 적용 가능성

| 변경 계층 | 기존 View APK | 기존 Compose APK |
|---|---|---|
| TextView 기본 정렬 정책 | 조건부 적용 | 직접 적용되지 않음 |
| AndroidX 정렬 정책 | 영향 없음 | 일반적으로 APK 업데이트 필요 |
| 공유 Layout 구현 | 조건부 적용 | 조건부 적용 |
| 플랫폼 글꼴·shaping | 조건부 적용 | 조건부 적용 |

One UI 공통 컴포넌트에서는 정렬 정책과 플랫폼 구현을 분리해서 관리하는 것이 적절합니다. 특히 한글·일본어처럼 영문과 단어 경계가 다른 언어의 결과를 별도로 검사해야 합니다.

### 회귀 검증 체크리스트

- 한글·영문·일본어·아랍어 비교
- 마지막 줄과 명시적 개행 비교
- fontScale 100%, 150%, 200% 비교
- 좁은 화면 및 폴더블 너비 변경
- 동일 APK에서 OS 변경 전후 비교
- AndroidX 업데이트 전후 비교

### 버전 및 공식 참고 자료

| 항목 | 적용 조건 |
|---|---|
| `TextAlign.Justify` | Compose UI 1.0.0부터 제공 |
| `setJustificationMode()` | Android API 26 이상 |
| 문자 간격 기반 Justification | Android API 35 이상 |
| 기존 Lab BOM | 2025.12.00 |
| 기존 Lab AGP | 8.13.2 |
| 기존 Lab Kotlin | 2.2.21 |
| 기존 Lab minSdk / compileSdk | 26 / 36 |

공식 참고 자료

[Compose TextAlign](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextAlign) · [Android Layout](https://developer.android.com/reference/android/text/Layout) · [TextView](https://developer.android.com/reference/android/widget/TextView) · [Compose 단락 스타일](https://developer.android.com/develop/ui/compose/text/style-paragraph)

2026-12-31 공개 API 문서 확인. Kotlin 예제 빌드, 에뮬레이터 및 삼성 단말 검증은 미수행입니다.

첫 줄의 좌우 좌표 차이와 View의 줄 폭은 후행 공백 처리 등이 달라 직접 비교하기 어렵습니다. 같은 줄 끝 인덱스를 먼저 확인하고, 양쪽에서 getLineLeft와 getLineRight를 기록한 뒤 마지막 줄과 중간 줄을 구분하세요. View에서 시작 정렬로 돌아갈 때는 gravity와 별도로 justificationMode를 NONE으로 되돌립니다.

2026-12-31 · [#55 양쪽 정렬](https://github.com/seungwan-woo/compose-text-lab/issues/55)을 추가했습니다. 문서 상단 빌드·에뮬레이터 기록은 기존 실험에만 해당합니다.

## 배치 방향과 문단 방향

[#57 실험](briefing-visuals.md#lab-text57) · 숫자만 있는 문단에서 Content와 Ltr을 번갈아 설정한 뒤 문단 방향과 정렬 위치를 따로 기록합니다.

기존 RTL·BiDi 분석을 확장하여, UI의 배치 방향과 텍스트 문단의 방향을 독립적으로 제어하는 방법을 살펴봅니다.

RTL 화면에서도 전화번호 문단에 LTR을 지정할 수 있습니다.

전화번호, URL, 제품 모델명, 아랍어와 영어가 혼합된 문자열에서 이 차이가 중요합니다.

### 아키텍처 비교

View에서는 TextView와 EditText가 View.textDirection과 방향 판정 정책을 거쳐 Layout으로 연결됩니다. Compose에서는 APK 안의 BasicText와 Text가 TextStyle.textDirection을 통해 문단 방향을 결정합니다. 두 경로 모두 Android의 텍스트 배치와 BiDi 처리에 의존할 수 있습니다. 8절 그림은 논리적 책임을 나타내며 실제 호출 경로는 버전에 따라 다릅니다.

### API 대응표

| 기능 | Compose | Android View |
|---|---|---|
| UI 배치 방향 | `LocalLayoutDirection` | `layoutDirection` |
| 문단 방향 | `TextStyle.textDirection` | `textDirection` |
| LTR 강제 | `TextDirection.Ltr` | `TEXT_DIRECTION_LTR` |
| RTL 강제 | `TextDirection.Rtl` | `TEXT_DIRECTION_RTL` |
| 내용 기반 LTR fallback | `ContentOrLtr` | `TEXT_DIRECTION_FIRST_STRONG_LTR` |
| 내용 기반 RTL fallback | `ContentOrRtl` | `TEXT_DIRECTION_FIRST_STRONG_RTL` |
| 정렬 | `TextAlign` | `gravity`, `textAlignment` |

두 API의 대응 관계는 의미상 유사하지만 모든 입력에 대한 픽셀 단위 동일성을 보장하지 않습니다.

### 방향 제어 인터랙티브 Lab

UI 방향은 LTR·RTL, 문단 정책은 LTR·RTL·Content를 선택합니다. 입력 예시는 123-456, Galaxy 123, مرحبا 123, 모델 123입니다. 초기값과 초기화 결과는 RTL UI, Content, 123-456입니다.

고정 문단 방향은 선택한 값을 따릅니다. 이 예제의 Content는 첫 강한 방향 문자로 결정하며, 숫자와 하이픈만 있으면 UI 방향을 따릅니다. RTL UI에서 123-456의 문단은 Content일 때 RTL, Ltr을 지정하면 LTR입니다. 숫자의 표시 순서를 뒤집는다는 뜻은 아닙니다. Compose Paragraph를 직접 생성할 때는 강한 방향 문자가 없으면 LocaleList가 기준이 될 수 있습니다.

배치 방향에 따라 시작 쪽에 사각형을 놓고 문단 방향에 맞춰 예시 문자열을 표시합니다. 두 결과를 화살표와 텍스트로 함께 읽을 수 있게 하고 키보드로 선택과 초기화를 지원합니다. 네 입력을 설명하는 모델이며 Unicode BiDi 전체나 커서 이동을 모사하지 않습니다.

### Kotlin 구현

#### Compose

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.sp

@Composable
fun DirectionProbe() {
    CompositionLocalProvider(
        LocalLayoutDirection provides LayoutDirection.Rtl
    ) {
        BasicText(
            text = "123-456",
            style = TextStyle(
                fontSize = 20.sp,
                textDirection = TextDirection.Ltr
            )
        )
    }
}
```

#### Android View

```kotlin
import android.content.Context
import android.view.View
import android.widget.TextView

fun createDirectionProbe(context: Context): TextView {
    return TextView(context).apply {
        text = "123-456"
        textSize = 20f

        layoutDirection = View.LAYOUT_DIRECTION_RTL
        textDirection = View.TEXT_DIRECTION_LTR
    }
}
```

두 예제는 RTL UI에서 LTR 문단을 명시적으로 요청합니다. 실제 정렬 위치와 문단 방향을 동일한 개념으로 해석하면 안 됩니다.

### OEM 상품화 관점

| 변경 계층 | 기존 View APK | 기존 Compose APK |
|---|---|---|
| TextView 방향 결정 정책 | 적용 가능 | 직접 적용되지 않음 |
| Compose TextStyle 기본 정책 | 해당 없음 | 라이브러리 업데이트 필요 |
| 공유 플랫폼 BiDi 처리 | 영향 가능 | 영향 가능 |
| 시스템 글꼴 및 shaping | 영향 가능 | 영향 가능 |

One UI에서 방향 처리 정책을 상품화할 경우, TextView 수정만으로 기존 서드파티 Compose APK까지 동일한 동작을 보장하기 어렵습니다.

특히 명시적인 `TextDirection.Ltr` 같은 앱의 의도를 OEM 기본 정책으로 덮어쓰지 않도록 해야 합니다.

### 회귀 테스트

| 테스트 입력 | 검증 대상 |
|---|---|
| `123-456` | 강한 방향 문자가 없는 문자열 |
| `Galaxy 123` | LTR 문단 |
| `مرحبا 123` | RTL 문단과 숫자 혼합 |
| `모델 123` | 한국어 문단 |
| `ABC مرحبا` | 혼합 방향 문자열 |
| URL 및 괄호 포함 문자열 | 중립 문자 및 구두점 처리 |

각 입력에 대해 UI 방향 2종과 문단 방향 정책 3종을 조합하면 총 36개 기본 테스트 케이스를 구성할 수 있습니다.

추가로 편집 가능한 텍스트에서는 커서 이동, 선택 범위, 복사 결과를 확인해야 합니다.

### 버전 및 검증 범위

| 항목 | 적용 조건 |
|---|---|
| Compose TextDirection | Compose UI Text 1.0.0부터 제공 |
| View 배치 방향 및 강제 LTR·RTL | Android API 17 이상 |
| TEXT_DIRECTION_FIRST_STRONG_LTR 및 RTL | Android API 23 이상 |
| Compose 예제 | Foundation 및 UI Text 의존성 필요 |
| BOM | 채택한 Compose 릴리스에 맞춰 선택 |
| AGP/Kotlin | 채택한 라이브러리 및 컴파일러 요구사항에 종속 |

공식 API 문서 확인. Kotlin 빌드, 에뮬레이터 및 삼성 단말 검증은 미실행입니다.

최신 릴리스 변경사항으로 확인된 내용은 아니며 기존 API의 심화 분석입니다.

### Mermaid 원본

```mermaid
flowchart TD
    subgraph APK
        C[Compose BasicText] --> S[TextStyle]
        S --> D[Paragraph direction]
        V[View API call]
    end
    subgraph OS
        V --> T[TextView]
        T --> H[Direction heuristic]
        H --> L[Android text layout]
        D --> L
        L --> R[BiDi and shaping]
    end
    classDef view fill:#fce8e6,stroke:#c44
    classDef compose fill:#e5eeff,stroke:#4682b4
    classDef shared fill:#e4f4e9,stroke:#39854a
    class V,T,H view
    class C,S,D compose
    class L,R shared
```

### 공식 출처

공식 문서 조회 기준일: 2027-01-01.

- [Compose TextDirection API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextDirection)
- [Compose TextStyle API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextStyle)
- [Android TextView API](https://developer.android.com/reference/android/widget/TextView)
- [Android View 방향 상수](https://developer.android.com/reference/android/view/View#TEXT_DIRECTION_FIRST_STRONG_LTR)

2027-01-02 · [#57 원고](https://github.com/seungwan-woo/compose-text-lab/issues/57)의 공개 API를 확인했습니다. 저장소 설정은 BOM 2025.12.00, AGP 8.13.2, Kotlin 2.2.21, minSdk 26, compileSdk 36입니다. 문서 상단의 기존 검증 기록은 이 예제에 적용되지 않습니다. 새 예제의 컴파일·에뮬레이터·삼성 단말 검증은 수행하지 않았습니다.

## BiDi 경계의 두 커서 좌표

[#59 실험](briefing-visuals.md#lab-text59) · 기존 다국어 실험의 carets 데이터와 비교합니다. 오프셋 3에서 두 좌표가 달라도 실제 커서가 두 개 그려져야 한다는 뜻은 아닙니다. 좌표 변환은 [측정 가이드](measurement.md)도 참고하세요.

앞 절의 `TextDirection`과 `LayoutDirection` 분석을 확장하여 **하나의 논리적 텍스트 offset이 서로 다른 두 개의 시각적 커서 위치를 가질 수 있는 문제**를 살펴봅니다.

고정 폭 예시에서 오프셋 3은 C 다음이자 히브리어 구간의 논리적 시작입니다. 같은 경계를 왼쪽 구간의 끝으로 보면 3칸, 오른쪽에서 시작하는 구간의 시작으로 보면 6칸입니다.

### 논리적 offset과 시각적 좌표

영문과 히브리어가 혼합된 LTR 문단을 예로 들어보겠습니다.

논리적 순서는 A, B, C, 알레프, 베트, 기멜입니다. LTR 문단에서 화면 왼쪽부터 A, B, C, 기멜, 베트, 알레프가 보입니다.

BiDi 방향 전환 지점에서는 문단의 기본 방향에 대응하는 위치와 반대 방향에 대응하는 위치가 달라질 수 있습니다. Compose와 View 모두 이를 조회하는 API를 제공합니다.

### Compose와 View API 비교

| 기능 | Compose | Android View |
|---|---|---|
| Primary 좌표 | `getHorizontalPosition(offset, true)` | `Layout.getPrimaryHorizontal()` |
| Secondary 좌표 | `getHorizontalPosition(offset, false)` | `Layout.getSecondaryHorizontal()` |
| 문단 방향 | `getParagraphDirection(offset)` | `getParagraphDirection(line)` |
| Run 방향 | `getBidiRunDirection()` | `isRtlCharAt()` |
| 좌표 → offset | `getOffsetForPosition()` | `getOffsetForHorizontal()` |
| 커서 영역 | `getCursorRect()` | `getCursorPath()` |

주의할 점은 Compose의 상대 좌표 계약과 View Layout의 좌표계를 무조건 동일하다고 가정하면 안 된다는 것입니다. 특히 RTL 문단과 padding, 스크롤, 부모 좌표 변환을 함께 확인해야 합니다.

### 처리 구조

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        C["Compose BasicText"]
        R["TextLayoutResult"]
        P["Primary / Secondary 조회"]
        C --> R --> P
    end
    subgraph OS["Android Framework"]
        V["TextView / EditText"]
        L["Layout"]
        B["BiDi Run 및 문자 배치"]
        V --> L --> B
    end
    P -.-> L
    classDef apk fill:#dbeafe,stroke:#2563eb
    classDef view fill:#fee2e2,stroke:#dc2626
    classDef shared fill:#dcfce7,stroke:#16a34a
    class C,R,P apk
    class V view
    class L,B shared
```

파랑은 APK 내장 Compose, 빨강은 View 종속, 초록은 공유 가능한 플랫폼 계층입니다. 점선은 조건부 연계이며 실제 버전별 호출 스택을 확정한 것은 아닙니다.

### Kotlin 예제

#### Compose

```kotlin
import android.util.Log
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.unit.sp

@Composable
fun BidiCursorProbe() {
    val sample = "ABC\u05D0\u05D1\u05D2"

    BasicText(
        text = sample,
        style = TextStyle(
            fontSize = 24.sp,
            textDirection = TextDirection.Ltr
        ),
        onTextLayout = { result ->
            for (offset in 0..sample.length) {
                val primary =
                    result.getHorizontalPosition(
                        offset, true
                    )
                val secondary =
                    result.getHorizontalPosition(
                        offset, false
                    )

                Log.d(
                    "BidiProbe",
                    "$offset: $primary / $secondary"
                )
            }
        }
    )
}
```

#### Android View

```kotlin
import android.content.Context
import android.util.Log
import android.view.View
import android.widget.TextView

fun createBidiCursorProbe(
    context: Context
): TextView = TextView(context).apply {
    text = "ABC\u05D0\u05D1\u05D2"
    textSize = 24f
    textDirection = View.TEXT_DIRECTION_LTR
    includeFontPadding = false
    setPadding(0, 0, 0, 0)

    addOnLayoutChangeListener {
        _, _, _, _, _, _, _, _, _ ->
        layout?.let { result ->
            for (offset in 0..text.length) {
                val primary =
                    result.getPrimaryHorizontal(offset)
                val secondary =
                    result.getSecondaryHorizontal(offset)

                Log.d(
                    "BidiProbe",
                    "$offset: $primary / $secondary"
                )
            }
        }
    }
}
```

두 예제는 기존 Activity에 추가하는 컴포넌트 단위 프로브입니다. 한 줄에 전체 문자열이 들어가는 충분한 너비를 제공해야 합니다. 실제 빌드는 미실행입니다.

### 인터랙티브 BiDi Lab

초기 offset은 3, 폭은 35px(25~45px, 5px 간격)이고 Primary를 강조합니다. 논리 순서와 시각 순서를 함께 보여 주며 고정 폭 모델로 한정합니다. 입력 offset 0~6, 문자 폭 w, primary 선택 여부. Primary 인덱스 배열 `[0,1,2,3,5,4,6]`, Secondary 배열 `[0,1,2,6,5,4,3]`. 각 인덱스에 w를 곱하여 SVG 커서 좌표를 출력한다. 좌표 차이는 두 값의 절댓값 차이다.

### One UI/OEM 호환성

| OEM 수정 대상 | 기존 View APK | 기존 Compose APK |
|---|---|---|
| Editor 커서 위치 정책 | 영향 가능 | 직접 적용 안 됨 |
| TextView 커서 Drawable | 영향 가능 | 직접 적용 안 됨 |
| 공유 Layout 좌표 계산 | 조건부 적용 | 조건부 적용 |
| 플랫폼 BiDi 처리 | 영향 가능 | 영향 가능 |
| Compose 커서 선택 정책 | 해당 없음 | APK 업데이트 필요 |

OEM에서 커서 위치 문제를 수정할 때는 **문자 배치 엔진의 오류인지, 편집기가 커서 좌표를 선택하는 정책의 오류인지** 먼저 분리해야 합니다.

공유 플랫폼의 좌표 계산이 정확하더라도 Compose 내부에서 다른 좌표를 선택하면 TextView 수정만으로 해결되지 않습니다.

### 회귀 테스트

| 입력 | 검증 목적 |
|---|---|
| `ABC` | 단일 방향 기준값 |
| `ABCאבג` | LTR → RTL 경계 |
| `אבגABC` | RTL → LTR 경계 |
| `ABC123אבג` | 숫자 혼합 |
| Emoji 포함 문자열 | UTF-16 및 Grapheme 경계 |
| 강제 줄바꿈 문자열 | 줄 경계와 방향 경계 중첩 |

실제 검증 시 offset, primary/secondary 좌표, 문단 방향, Run 방향, 커서 스크린샷을 함께 기록합니다. 문자열의 모든 UTF-16 offset이 사용자에게 유효한 커서 정지점이라는 가정은 금지합니다.

### 버전 및 공식 출처

| 항목 | 확인 결과 |
|---|---|
| Compose `getHorizontalPosition()` | 1.0.0 도입 |
| View `getSecondaryHorizontal()` | API 1 도입 |
| View 예제 방향 설정 | API 17 이상 |
| BOM·AGP·Kotlin·compileSdk | 아래 저장소 설정 참고 |
| Compose minSdk | 채택 라이브러리 요구사항에 종속 |

2027-01-02에 확인한 Compose UI 릴리스 표에는 2026-12-16 기준 안정판 1.13.1과 알파판 1.14.0-alpha03이 표시됩니다. 두 버전은 이 실험의 실행 기록과 구분합니다.

- [TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult)
- [Android Layout](https://developer.android.com/reference/android/text/Layout)
- [Compose UI 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-ui)

2027-01-02 · [#59 원고](https://github.com/seungwan-woo/compose-text-lab/issues/59)의 공개 API를 확인했습니다. 저장소 설정은 BOM 2025.12.00, AGP 8.13.2, Kotlin 2.2.21, minSdk 26, compileSdk 36입니다. 문서 상단의 기존 검증 기록은 이 예제에 적용되지 않습니다. 새 예제의 컴파일·에뮬레이터·삼성 단말 검증은 수행하지 않았습니다.
