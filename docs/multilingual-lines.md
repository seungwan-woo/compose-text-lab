---
id: multilingual-lines
title: "ICU · BiDi · 다국어 줄바꿈"
summary: "ICU 경계와 실제 줄바꿈, BiDi 커서를 같은 폭의 Compose와 TextView에서 비교합니다."
category: line-breaking
language: ko
last_verified: "2026-12-31"
verification:
  source: true
  build: true
  emulator: true
  samsung_device: false
keywords: ["Justification", "TextAlign.Justify", "양쪽 정렬", "ICU", "BiDi", "LineBreak", "Hyphenation", "BreakIterator", "Unicode", "CJK", "금칙", "LineBreakConfig", "Hyphens", "줄바꿈 정책"]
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
