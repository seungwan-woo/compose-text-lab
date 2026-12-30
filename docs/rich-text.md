---
id: rich-text
title: "AnnotatedString vs Spannable"
summary: "스타일 범위, 링크, 인라인 콘텐츠의 Compose와 View API 및 검증 범위를 비교합니다."
category: rich-text
language: ko
last_verified: "2026-12-30"
verification:
  source: true
  build: true
  emulator: true
  samsung_device: false
keywords: ["AnnotatedString", "Spannable", "LinkAnnotation", "InlineTextContent", "ReplacementSpan", "TextLinkStyles", "LinkMovementMethod", "ClickableSpan", "TextIndent", "LeadingMarginSpan", "가변 배지", "고정 배지", "PlaceholderVerticalAlign", "TextCenter", "TextDecoration", "Paint flags", "BaselineShift", "SuperscriptSpan", "SubscriptSpan", "createInlineBadgeTextView"]
related: ["measurement", "selection-toolbar", "text-accessibility"]
---

# AnnotatedString vs Spannable

ANDROID TEXT ENGINEERING · 02 · 2026.11.22

부분 텍스트 스타일, 링크, 클릭 이벤트, 커스텀 Span을 비교합니다. Android View의 `Spannable`은 텍스트 범위에 Span 객체를 붙입니다. Compose의 `AnnotatedString`은 범위별 스타일과 어노테이션을 담는 불변 데이터입니다.

이 저장소의 **Rich text** 탭은 영어, 한국어, 아랍어와 이모지가 섞인 하나의 샘플을 두 방식으로 렌더링합니다. 넓은 창에서는 자동으로 왼쪽에 Compose, 오른쪽에 TextView가 표시됩니다. **Side by side**를 선택해 이 배치를 고정할 수 있습니다. 각 패널은 첫 기준선, 줄 수, 텍스트 영역 높이를 px로 표시합니다. [비교 캡처](https://seungwan-woo.github.io/compose-text-lab/lab/#rich-text)

## 1. API 대응표

| 기능 | Android View | Jetpack Compose |
| --- | --- | --- |
| 부분 색상 | `ForegroundColorSpan` | `SpanStyle(color)` |
| 부분 굵기 | `StyleSpan` | `SpanStyle(fontWeight)` |
| 배경색 | `BackgroundColorSpan` | `SpanStyle(background)` |
| 밑줄 | `UnderlineSpan` | `TextDecoration.Underline` |
| URL 링크 | `URLSpan` | `LinkAnnotation.Url` |
| 커스텀 클릭 | `ClickableSpan` | `LinkAnnotation.Clickable` |
| 문단 스타일 | `AlignmentSpan`, `LeadingMarginSpan` 등 | `ParagraphStyle` 범위 |
| 인라인 이미지·배지 | `ImageSpan`, `ReplacementSpan` | `InlineTextContent`, `Placeholder` |
| 범위에 대한 커스텀 측정·그리기 | `ReplacementSpan.getSize()`와 `draw()` | 직접적인 1:1 대응 없음 |
| 변경 가능한 텍스트 | `SpannableStringBuilder`와 Span 경계 플래그 | 상태를 변경해 새 `AnnotatedString` 생성 |

`Spannable`은 Span을 추가하거나 제거할 수 있다는 뜻입니다. 텍스트 자체도 편집해야 한다면 `SpannableStringBuilder`를 사용합니다.

## 2. 구조 비교

```mermaid
flowchart TD
    A["Rich Text 요구사항"] --> B{"UI Framework"}
    B --> C["Android View"]
    B --> D["Jetpack Compose"]
    C --> E["Spannable"]
    E --> F["CharacterStyle / MetricAffectingSpan"]
    E --> G["ReplacementSpan / ClickableSpan"]
    D --> H["AnnotatedString"]
    H --> I["SpanStyle / ParagraphStyle"]
    H --> J["LinkAnnotation / Annotation"]
    G --> K["View의 Span 기반 동작"]
    J --> L["Compose의 링크·입력 처리"]
    F --> M["TextPaint·측정·그리기 영향"]
    I --> N["Compose Text Layout"]
```

`Hello Compose and Android`에서 `Compose`는 `[6, 13)`, `Android`는 `[18, 25)`입니다. 이 값은 UTF-16 문자 범위의 경계입니다. 화면 좌표나 사용자가 인식하는 글자 개수와는 다릅니다. 편집 시 이모지나 결합 문자를 다룰 때는 글자 경계를 별도로 확인해야 합니다.

## 3. Compose 구현: 부분 스타일과 링크

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.withStyle

@Composable
fun ComposeRichText() {
    val text = buildAnnotatedString {
        append("Hello ")
        withStyle(SpanStyle(color = Color(0xFF1565C0), fontWeight = FontWeight.Bold)) {
            append("Compose")
        }
        append(" and ")
        withLink(LinkAnnotation.Url(
            url = "https://developer.android.com",
            styles = TextLinkStyles(style = SpanStyle(textDecoration = TextDecoration.Underline)),
        )) {
            append("Android")
        }
    }
    BasicText(text)
}
```

Compose가 링크 범위를 처리하므로 앱에서 탭 좌표를 텍스트 오프셋으로 변환할 필요가 없습니다. 이 실험 앱은 `FontFamily(Typeface)`로 Android 글꼴을 공유합니다. 이 방식은 요청한 굵기만으로 글꼴을 다시 고르지 않으므로, 강조 범위에는 실제 굵은 `Typeface`도 명시합니다. [앱 구현](../app/src/main/java/io/github/seungwanwoo/composetextlab/RichTextProbes.kt)

## 4. Android View 구현: SpannableStringBuilder

```kotlin
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.text.Spannable
import android.text.SpannableStringBuilder
import android.text.method.LinkMovementMethod
import android.text.style.ForegroundColorSpan
import android.text.style.StyleSpan
import android.text.style.URLSpan
import android.widget.TextView

fun createViewRichText(context: Context): TextView {
    val text = SpannableStringBuilder("Hello ")
    val boldStart = text.length
    text.append("Compose")
    text.setSpan(StyleSpan(Typeface.BOLD), boldStart, text.length, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
    text.setSpan(ForegroundColorSpan(Color.rgb(21, 101, 192)), boldStart, text.length, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
    text.append(" and ")
    val linkStart = text.length
    text.append("Android")
    text.setSpan(URLSpan("https://developer.android.com"), linkStart, text.length, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
    return TextView(context).apply {
        this.text = text
        movementMethod = LinkMovementMethod.getInstance()
    }
}
```

이 구성에서는 `LinkMovementMethod`가 링크 탭을 `URLSpan` 또는 `ClickableSpan`으로 전달합니다. 실험 앱의 **Android docs**와 **Details**는 URL 또는 앱 내 클릭 이벤트를 기록합니다. URL 검증은 두 엔진의 이벤트 전달과 목적지 값까지 확인합니다.

## 5. 커스텀 Span 마이그레이션

`ReplacementSpan`은 `getSize()`로 너비를 제공하고 필요하면 `FontMetricsInt`를 수정할 수 있습니다. `draw()`에서는 선택한 범위의 콘텐츠를 Canvas에 직접 그립니다. 일반 스타일은 `SpanStyle`로 표현할 수 있지만, 임의의 `ReplacementSpan`과 `MetricAffectingSpan`의 동작은 `AnnotatedString`에 그대로 옮길 수 없습니다.

인라인 배지처럼 공간과 콘텐츠를 따로 지정할 수 있는 경우 Compose에서는 `Placeholder`로 공간을 예약하고 `InlineTextContent`로 Composable을 넣습니다.

```kotlin
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.InlineTextContent
import androidx.compose.foundation.text.appendInlineContent
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.Placeholder
import androidx.compose.ui.text.PlaceholderVerticalAlign
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em

@Composable
fun InlineBadgeExample() {
    val text = buildAnnotatedString {
        append("새 메시지 ")
        appendInlineContent("badge", "[새 알림]")
        append(" 확인")
    }
    val badge = InlineTextContent(Placeholder(1.em, 1.em, PlaceholderVerticalAlign.TextCenter)) {
        Box(Modifier.size(12.dp).background(Color.Red, CircleShape))
    }
    Text(text = text, inlineContent = mapOf("badge" to badge))
}
```

샘플의 원형 배지는 두 방식으로 재구현했습니다. 배지 외에 기존 Span이 글꼴 메트릭을 조작하거나 글리프를 직접 그린다면 해당 동작을 따로 분류하고, 줄 높이와 접근성 의미도 별도로 확인해야 합니다. [Android ReplacementSpan API](https://developer.android.com/reference/android/text/style/ReplacementSpan)

## 6. OEM 공통 프레임워크에서의 설계

```mermaid
flowchart TD
    A["Common RichText Model"] --> B["Text ranges / Styles / Links"]
    B --> C["View Adapter"]
    B --> D["Compose Adapter"]
    C --> E["SpannableStringBuilder"]
    D --> F["AnnotatedString"]
    E --> G["TextView"]
    F --> H["Compose Text"]
    B --> I["Unsupported feature report"]
```

공통 컴포넌트는 `TextSpan(start, end, style)`·`LinkRange(start, end, target)`처럼 중립적인 범위 모델을 두고 렌더러별로 변환할 수 있습니다. 이 앱도 같은 텍스트 조각을 두 변환기에 전달합니다. 커스텀 측정, 렌더링, 접근성 동작은 단순 스타일과 분리해 각 엔진의 지원 여부를 명시하는 편이 좋습니다.

| 검증 영역 | 확인할 내용 |
| --- | --- |
| 시스템 폰트·FlipFont | 시스템 글꼴 변경 후 범위별 Typeface가 다시 생성되는지, 대체 글꼴은 어떻게 적용되는지 |
| 링크와 접근성 | TalkBack 탐색 순서, 링크 안내, 길게 누르기와 클릭 영역 |
| 인라인 배지 | 줄 높이, 기준선, 배지가 줄 경계나 글꼴 크기 변경 시 잘리는지 |
| Rich Text 편집 | 삽입·삭제에 따른 범위 변환과 View Span 경계 플래그 |
| 다국어 | 한국어·영어·아랍어·이모지 혼합과 BiDi, 대체 글꼴 |

## 7. 테스트 앱 검증 결과

Android 17 · API 37.2 에뮬레이터의 fontScale 1.6 미리보기에서, 이 샘플은 양쪽 첫 기준선이 **71px**, 줄 수가 **5줄**, 패딩을 포함한 텍스트 영역 높이가 **413px**였습니다. 이 값은 캡처에서 관찰한 결과입니다. [검증 실행](https://github.com/seungwan-woo/compose-text-lab/actions/runs/44964159694) · [캡처 원본 ZIP](https://github.com/seungwan-woo/compose-text-lab/actions/runs/44964159694/artifacts/14730499841)

| 항목 | 확인한 범위 |
| --- | --- |
| 부분 색상·굵기·밑줄 | 스타일 범위와 Compose의 실제 굵은 Typeface를 검사하고 화면을 캡처했습니다. 렌더링 일치를 픽셀 단위로 검사하지는 않았습니다. |
| URLSpan과 LinkAnnotation 클릭 | 양쪽 URL과 커스텀 링크를 눌러 같은 목적지·이벤트가 전달되는 것을 검증했습니다. |
| TalkBack 탐색·접근성 | 별도 기기 검증이 필요합니다. |
| 인라인 배지의 기준선·줄 높이 | Compose 플레이스홀더와 View `ReplacementSpan`이 적용됨을 검사했습니다. 위 수치는 배지를 포함한 전체 텍스트 영역의 관찰값입니다. |
| 시스템 폰트·fontScale | 미리보기 1.6에서 스타일과 클릭을 확인했습니다. 시스템 폰트와 FlipFont 변경은 미검증입니다. |
| 삽입·삭제 시 Span 범위 | 편집 중 동작은 미검증입니다. |
| 스크린샷·국소 픽셀 비교 | 양쪽 캡처를 저장합니다. 국소 픽셀 차이 또는 허용 오차 비교는 미검증입니다. |

[Android 테스트 소스](../app/src/androidTest/java/io/github/seungwanwoo/composetextlab/RichTextTest.kt)

## 인라인 링크 상태와 이벤트 계약

`TextLinkStyles`와 `LinkAnnotation`은 Compose UI Text 1.7.0에 도입됐습니다. Foundation 1.10.0 소스에서 활성 상태의 스타일은 **기본 → 포커스 → 호버 → 누름** 순서로 병합됩니다. 뒤 스타일에서 지정한 속성만 우선합니다. 예를 들어 누름의 빨간 글자색, 포커스의 배경, 호버의 밑줄이 동시에 유지될 수 있습니다. [TextLinkStyles API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLinkStyles) · [Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

| 비교 항목 | Android View | Jetpack Compose |
| --- | --- | --- |
| URL | `URLSpan.onClick` | `LinkAnnotation.Url` |
| 앱 내부 동작 | `ClickableSpan.onClick` | `LinkAnnotation.Clickable` |
| 상태별 스타일 | `updateDrawState`와 앱의 별도 상태 처리 | `TextLinkStyles` |
| 링크 입력 처리 | `LinkMovementMethod` 등 View 구성 | `BasicText`의 링크 처리 |
| 접근성 | 플랫폼 Span과 접근성 노드 | Compose Semantics 및 Android 접근성 브리지 |

`LinkAnnotation.Url`에 리스너를 제공하면 기본 `UriHandler.openUri` 대신 해당 리스너가 호출됩니다. 기록 후 열기가 필요하면 리스너에서 열기 동작을 명시합니다. `LinkAnnotation.Clickable`에는 앱 동작을 연결합니다. [LinkAnnotation.Url API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/LinkAnnotation.Url)

```mermaid
flowchart LR
    C["Compose 링크 범위"] --> S["기본 → 포커스 → 호버 → 누름"]
    C --> L["링크 입력 처리"]
    L --> A["앱 콜백"]
    L --> U["URL 기본 열기"]
    V["TextView 링크 범위"] --> M["LinkMovementMethod"]
    M --> P["ClickableSpan.onClick"]
```

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withLink

@Composable
fun LinkStateProbe(onDetails: () -> Unit) {
    BasicText(buildAnnotatedString {
        append("Read ")
        withLink(LinkAnnotation.Clickable(
            tag = "details",
            styles = TextLinkStyles(
                style = SpanStyle(color = Color.Blue),
                focusedStyle = SpanStyle(background = Color.Yellow),
                hoveredStyle = SpanStyle(textDecoration = TextDecoration.Underline),
                pressedStyle = SpanStyle(color = Color.Red),
            ),
            linkInteractionListener = { onDetails() },
        )) { append("details") }
    })
}
```

```kotlin
import android.content.Context
import android.graphics.Color
import android.text.SpannableString
import android.text.Spanned
import android.text.TextPaint
import android.text.method.LinkMovementMethod
import android.text.style.ClickableSpan
import android.view.View
import android.widget.TextView

fun createLinkProbe(context: Context, onDetails: () -> Unit) = TextView(context).apply {
    text = SpannableString("Read details").apply {
        setSpan(object : ClickableSpan() {
            override fun onClick(widget: View) = onDetails()
            override fun updateDrawState(ds: TextPaint) {
                super.updateDrawState(ds)
                ds.color = Color.BLUE
            }
        }, 5, length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
    }
    movementMethod = LinkMovementMethod.getInstance()
}
```

View 예제는 기본 링크 스타일과 클릭 콜백을 보여줍니다. 기존 View APK가 해당 플랫폼 경로를 사용하면 OEM의 `LinkMovementMethod`·`ClickableSpan` 변경이 영향을 줄 수 있습니다. Compose의 스타일 병합과 입력 처리는 번들된 AndroidX나 앱 동작에 따릅니다. 시스템 접근성 서비스나 Intent 해석의 변경은 실제 경로에 따라 양쪽에 영향을 줄 수 있습니다. [LinkMovementMethod API](https://developer.android.com/reference/android/text/method/LinkMovementMethod) · [OEM 호환성](oem-compatibility.md)

터치·마우스, Tab/Shift+Tab/Enter, D-pad, TalkBack에서 링크별 콜백이 한 번이고 링크 바깥에서는 0회인지 확인합니다. 좁은 폭·RTL·200% fontScale의 여러 줄 링크와 `SelectionContainer` 안의 길게 누르기도 별도로 봅니다. 2026-12-12에 공식 문서와 Foundation 1.10.0 소스를 확인했습니다. 아래 기존 Lab의 에뮬레이터 결과는 앞선 링크 클릭 예제에 해당합니다. 새 상태별 예제의 Kotlin 빌드, 에뮬레이터, 삼성 단말 및 TalkBack 검증은 수행하지 않았습니다. [접근성 검증](text-accessibility.md#트리와-단말-검증-절차) · [브라우저 링크 상태 모형](briefing-visuals.md#lab-link-styles) · [공개 원고 #29](https://github.com/seungwan-woo/compose-text-lab/issues/29)

## 8. 적용 버전 및 Toolchain

2026년 11월 22일 기준입니다.

| 항목 | 이 프로젝트에서 검증한 조합 | Compose 1.13.0 전환 시 고려할 점 |
| --- | --- | --- |
| Compose UI / Foundation | BOM `2025.12.00`, UI/Foundation `1.10.0` | `1.13.0` Stable은 11월 18일 릴리스입니다. BOM `2026.11.01`은 UI와 Foundation을 모두 `1.13.0`으로 매핑합니다. |
| AGP / SDK | AGP `8.13.2`, `compileSdk` / `targetSdk` 36, `minSdk` 26 | `ui-android`와 `foundation-android` 1.13.0의 AAR 메타데이터는 **compile SDK 37.1 이상**, **AGP 9.1.0 이상**을 요구합니다. |
| Kotlin | Kotlin과 Compose compiler 플러그인 `2.2.21` | AGP와 Kotlin 플러그인 조합을 별도 빌드로 검증해야 합니다. |
| `LinkAnnotation` | 현재 조합에서 동작 확인 | Compose 1.7부터 사용할 수 있으며, 새 코드는 `addUrlAnnotation()` 대신 이 API를 사용합니다. |

에뮬레이터를 API 37.2로 올린 변경은 실행 환경에 적용됩니다. Compose 1.13.0 조합의 빌드나 `targetSdk` 37 동작은 검증 범위에 포함하지 않았습니다.

- [Compose 텍스트 선택 및 링크](https://developer.android.com/develop/ui/compose/text/user-interactions)
- [AnnotatedString.Builder API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/AnnotatedString.Builder)
- [Compose UI 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-ui#1.13.0)
- [Compose BOM 2026.11.01 POM](https://dl.google.com/dl/android/maven2/androidx/compose/compose-bom/2026.11.01/compose-bom-2026.11.01.pom)
- [Compose UI 1.13.0 AAR](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-android/1.13.0/ui-android-1.13.0.aar) · [Foundation 1.13.0 AAR](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.13.0/foundation-android-1.13.0.aar)

다음 비교 주제는 `EditText`와 Compose `TextField`의 IME 연결, 입력 필터, `TextFieldState`, 선택 범위와 조합 범위입니다.

## 가변 배지와 예약 폭

[원고 #33](https://github.com/seungwan-woo/compose-text-lab/issues/33) · [브라우저 개념 실험](briefing-visuals.md#lab-text33)

2026-12-13 원고의 출처 확인 범위를 기준으로 합니다. 이 절의 두 예제는 별도 파일로 사용하세요. 신규 빌드와 단말 검증은 수행하지 않았습니다.

ReplacementSpan은 getSize에서 폭과 선택적 FontMetricsInt를 제공하고 draw에서 렌더링한다. InlineTextContent는 먼저 Placeholder의 sp/em 크기를 예약한 후 자식을 측정한다. 자식의 자연 크기가 예약 공간을 자동 확장하지 않는다. 가변 배지는 선측정하거나 최대 폭/크기 구간을 예약한다. 선측정 결과가 자식 측정 캐시에 자동 공유된다고 가정하지 않는다.

|기능|View|Compose|
|---|---|---|
|폭|Paint.measureText + padding|getSize 대응: TextMeasurer + Placeholder.width|
|높이|FontMetricsInt|Placeholder.height|
|정렬|baseline y|PlaceholderVerticalAlign|
|그리기|Canvas|자식 Composable|
|갱신|새 Spannable/Span|state 및 placeholder 재계산|
|관찰|Layout, baseline|TextLayoutResult.placeholderRects|
|접근성|원문/Span 설명|alternateText 및 semantics; 중복 낭독 검증|

```mermaid
flowchart TD
 subgraph APK["Application APK"]
 D["Badge label"] --> M["TextMeasurer"]
 M --> P["Placeholder"]
 P --> C["BasicText + child"]
 D --> S["Custom ReplacementSpan"]
 end
 subgraph OS["Android framework"]
 V["TextView / Layout"]
 E["Shared font and shaping"]
 end
 V -.-> S
 M -.-> E
 C -.-> E
 V --> E
 classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
 classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
 classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
 class D,M,P,C,S apk
 class V view
 class E shared
```
점선은 조건부 연동, 호출 스택이 아닌 책임 개념도.

### Compose probe
```kotlin
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.InlineTextContent
import androidx.compose.foundation.text.appendInlineContent
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.Placeholder
import androidx.compose.ui.text.PlaceholderVerticalAlign
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun BadgeProbe(label: String) {
    require(label.isNotEmpty())
    val density = LocalDensity.current
    val style = TextStyle(fontSize = 12.sp, color = Color.White)
    val measured = rememberTextMeasurer().measure(
        text = label, style = style, maxLines = 1, softWrap = false
    )
    val w = with(density) { (measured.size.width + 16.dp.toPx()).toSp() }
    val h = with(density) { (measured.size.height + 6.dp.toPx()).toSp() }
    val badge = InlineTextContent(
        Placeholder(w, h, PlaceholderVerticalAlign.TextCenter)
    ) {
        Box(Modifier.background(Color.Blue), contentAlignment = Alignment.Center) {
            BasicText(label, style = style, maxLines = 1, softWrap = false)
        }
    }
    BasicText(
        text = buildAnnotatedString {
            append("Messages ")
            appendInlineContent("badge", label)
        },
        inlineContent = mapOf("badge" to badge),
        style = TextStyle(fontSize = 20.sp),
        onTextLayout = { android.util.Log.d("BadgeProbe", it.placeholderRects.toString()) }
    )
}
```
호스트 Activity의 setContent에서 BadgeProbe("999+") 호출. px→sp→px 반올림 및 비선형 fontScale 검증 필요. 비동기 폰트 갱신 및 자식의 실제 크기 계측 필요.

### View probe
```kotlin
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.text.SpannableString
import android.text.Spanned
import android.text.style.ReplacementSpan
import android.util.TypedValue
import android.widget.TextView
import kotlin.math.ceil
import kotlin.math.floor

class BadgeSpan(private val label: String, private val pad: Float,
                private val vertical: Float, private val size: Float) : ReplacementSpan() {
    private fun ink(p: Paint) = Paint(p).apply { textSize = size; color = Color.WHITE }
    override fun getSize(paint: Paint, text: CharSequence, start: Int, end: Int,
                         fm: Paint.FontMetricsInt?): Int {
        val p = ink(paint)
        if (fm != null) {
            val base = paint.fontMetricsInt
            fm.ascent = minOf(base.ascent, floor(p.ascent() - vertical).toInt())
            fm.descent = maxOf(base.descent, ceil(p.descent() + vertical).toInt())
            fm.top = minOf(base.top, fm.ascent)
            fm.bottom = maxOf(base.bottom, fm.descent)
            fm.leading = base.leading
        }
        return ceil(p.measureText(label) + 2 * pad).toInt()
    }
    override fun draw(canvas: Canvas, text: CharSequence, start: Int, end: Int,
                      x: Float, top: Int, y: Int, bottom: Int, paint: Paint) {
        val p = ink(paint)
        val w = getSize(paint, text, start, end, null)
        val bg = Paint(paint).apply { color = Color.BLUE; style = Paint.Style.FILL }
        canvas.drawRect(x, y + p.ascent() - vertical, x + w,
                        y + p.descent() + vertical, bg)
        canvas.drawText(label, x + pad, y.toFloat(), p)
    }
}
fun badgeView(context: Context, label: String): TextView {
    require(label.isNotEmpty())
    val m = context.resources.displayMetrics
    fun dp(n: Float) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, n, m)
    val size = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, 12f, m)
    val prefix = "Messages "
    return TextView(context).apply {
        textSize = 20f
        text = SpannableString(prefix + label).apply {
            setSpan(BadgeSpan(label, dp(8f), dp(3f), size), prefix.length,
                length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        }
    }
}
```
Activity.setContentView(badgeView(this,"999+")). 갱신 시 새 Span 설정. 오전 예제와 달리 줄 높이 확장 계약을 추가했다. View baseline 정렬과 Compose TextCenter는 동일하지 않으므로 픽셀 동등성을 주장하지 않는다.

### 시각 모델 및 재현
입력 label=1/99/999+, font=10~26, padding=2~16, available=120~310, policy=fixed/dynamic. 상태 변경마다 required=label.length*font*0.65+2*padding; reserved=fixed?40:ceil(required); overflow=required>reserved; wrap=reserved+115>available. SVG에 Messages와 예약 폭 사각형을 그려 overflow는 빨강, 정상은 파랑, wrap이면 다음 줄에 배치. 합성 단일 줄 모델이며 실제 shaping/FontScale/줄바꿈 데이터 아님. 원본 별도 SVG/Draw.io/HTML 파일 없음. 크기 구간 대안: 1~9,10~99,100~999,999+; 각 구간 최대 폭을 실제 측정해 예약. 비례 숫자 글꼴에서는 같은 자릿수라도 폭이 다를 수 있음.

### OEM / 검증
플랫폼 TextView/Span 처리 변경은 기존 View APK에 조건부 반영되나 Compose APK의 Placeholder 정책은 일반적으로 앱 업데이트 필요. 공유 폰트/셰이핑 변경은 양쪽에 조건부 영향. 공통 정책은 Fixed/ContentMeasured/SizeBucket 및 의미 정보로 정의하고 1:1 Span 포팅을 피한다.
회귀: 1→99→999+, 동일 자릿수, 좁은 폭/RTL, 100/150/200% fontScale, 비선형 변환, 비동기 폰트, baseline/클리핑, TalkBack 중복 낭독, 복사 alternateText, LazyColumn 프레임 시간. 동일 APK 해시로 OS 변경과 AndroidX 재빌드를 분리. 측정 횟수/프레임 시간은 미측정.
Lab BOM 2025.12.00, UI/Foundation 1.10.0(정본 기준), compileSdk/targetSdk 36, minSdk 26, AGP 8.13.2, Kotlin/Compose plugin 2.2.21, JVM17. InlineTextContent/Placeholder 1.0.0, TextMeasurer 1.3.0, ReplacementSpan API1. 최신 안정판 및 소스 구현은 원고 작성 시 미재검증.
공식 API 페이지 재조회 2026-12-19:
- https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/InlineTextContent
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/Placeholder
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextMeasurer
- https://developer.android.com/reference/android/text/style/ReplacementSpan
검증: API 문서를 다시 조회했습니다. AndroidX/AOSP 구현 소스 대조, Kotlin 빌드, 에뮬레이터 및 삼성 단말 검증은 수행하지 않았습니다. 신규 분석이며 이전 실측을 재사용하지 않습니다.

## 고정 배지와 수직 정렬

업데이트 문구에 NEW 배지를 넣을 때는 문단이 예약하는 공간과 배지 자체가 그려지는 크기를 따로 확인하세요. 아래 Compose 예제의 2.5em × 1.2em은 본문 크기에 비례합니다. 배경을 그리는 Box가 그 영역을 모두 채운다고 가정하면 안 됩니다.

| 기능 | Compose | Android View |
|---|---|---|
| 인라인 콘텐츠 삽입 | `InlineTextContent` | `ReplacementSpan` |
| 문자열 범위 연결 | `appendInlineContent()` | `Spannable.setSpan()` |
| 영역 크기 지정 | `Placeholder` | `getSize()` |
| 수직 정렬 | `PlaceholderVerticalAlign` | `FontMetricsInt`, draw 좌표 |
| 이미지 삽입 | `Image` | `ImageSpan` |
| Drawable 삽입 | Composable로 구현 | `DynamicDrawableSpan` |
| 렌더링 | Composable의 Draw 단계 | `ReplacementSpan.draw()` |
| 애니메이션 | Compose Animation API | Drawable·Canvas 및 invalidate |
| 독립적인 입력 처리 | Modifier 활용 가능 | 별도 hit testing 필요 |
| 접근성 | Semantics 및 대체 문자열 | Span·TextView 접근성 계약 |
| 편집 가능한 Rich Text | 별도 설계 필요 | `Editable`과 Span 활용 가능 |

특히 `ReplacementSpan`은 단순한 이미지 삽입 API가 아닙니다. 개발자가 직접 폭을 계산하고 FontMetrics를 조정하며 Canvas에 원하는 콘텐츠를 그릴 수 있습니다.

반면 `InlineTextContent`는 일반적인 Compose UI 구성 방식을 재사용할 수 있지만, 텍스트 레이아웃에 예약할 영역의 크기를 먼저 결정해야 합니다.

---

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        A["BasicText"]
        B["AnnotatedString"]
        C["InlineTextContent"]
        D["Placeholder"]
        E["Inline Composable"]
        F["Compose Layout / Draw"]

        A --> B --> C
        C --> D
        C --> E --> F
    end

    subgraph OS["Android OS"]
        V["TextView"]
        S["Spannable"]
        R["ReplacementSpan contract"]
        G["getSize"]
        H["draw"]
        L["Platform Text Layout"]
        K["Canvas / Rendering"]

        V --> S --> R
        R --> G --> L
        R --> H --> K
        L --> K
    end

    D -->|"AndroidX text layout bridge"| L
    L -.->|"Placeholder geometry"| F
    F --> K

    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef platform fill:#dcfce7,stroke:#16a34a,color:#052e16

    class A,B,C,D,E,F apk
    class V,S,R,G,H view
    class L,K platform
```

이 도식은 논리적 책임과 배포 경계를 표현합니다. `ReplacementSpan`의 구체적인 구현 클래스는 앱 APK에 존재할 수도 있으며, AndroidX 내부에서도 플랫폼 Span을 활용할 수 있습니다. 모든 Span이 View 전용이라는 의미는 아닙니다.

### 기준선과 앞 글자 비교

[정렬 실험](briefing-visuals.md#lab-text47)에서 배지 높이를 고정하고 기준을 바꿔 보세요. AboveBaseline은 배지 아래를 기준선에 붙입니다. TextTop, TextCenter, TextBottom은 각각 앞 글자의 위, 중앙, 아래에 맞춥니다. 서로 다른 크기의 글자가 섞인 줄에서는 줄 전체를 기준으로 삼는 Center와 TextCenter가 다를 수 있습니다.

### Compose 고정 배지 예제

```kotlin
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.InlineTextContent
import androidx.compose.foundation.text.appendInlineContent
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.Placeholder
import androidx.compose.ui.text.PlaceholderVerticalAlign
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

@Composable
fun InlineBadgeSample() {
    val content = buildAnnotatedString {
        append("Software update ")
        appendInlineContent(
            id = "badge",
            alternateText = "NEW"
        )
        append(" available")
    }

    val inlineContent = mapOf(
        "badge" to InlineTextContent(
            placeholder = Placeholder(
                width = 2.5.em,
                height = 1.2.em,
                placeholderVerticalAlign =
                    PlaceholderVerticalAlign.TextCenter
            )
        ) {
            Box(
                modifier = Modifier.background(
                    color = Color(0xFF1565C0),
                    shape = RoundedCornerShape(4.dp)
                ),
                contentAlignment = Alignment.Center
            ) {
                BasicText(
                    text = "NEW",
                    style = TextStyle(
                        color = Color.White,
                        fontSize = 10.sp
                    )
                )
            }
        }
    )

    BasicText(
        text = content,
        style = TextStyle(fontSize = 18.sp),
        inlineContent = inlineContent
    )
}
```

### View 비교와 적용 범위

[기존 #33의 View Kotlin 예제](#view-probe)는 getSize에서 예약 폭과 줄 메트릭을 제공하고 draw에서 기준선에 맞춰 그립니다. #47은 폭을 본문 크기의 2.5배로 고정합니다. #33과 이름이 같은 BadgeSpan은 별도 파일과 패키지로 구분하세요.

2026-12-30 · #47의 6.2절에서 확인한 두 코드 발췌입니다. 첫 블록은 ReplacementSpan 하위 클래스 내부의 메서드이고 두 번째는 그 클래스의 호출부입니다. draw 후반은 확보하지 못해 독립 실행할 수 없습니다.

```kotlin
override fun getSize(
    paint: Paint,
    text: CharSequence,
    start: Int,
    end: Int,
    fm: Paint.FontMetricsInt?
): Int {
    return ceil(paint.textSize * 2.5f).toInt()
}
```

```kotlin
fun createInlineBadgeTextView(context: Context): TextView {
    val content = "Software update NEW available"
    val start = content.indexOf("NEW")
    val spannable = SpannableString(content).apply {
        setSpan(BadgeSpan(), start, start + 3, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
    }
    return TextView(context).apply {
        textSize = 18f
        text = spannable
    }
}
```

확인한 draw 앞부분은 본문 크기 1배 높이의 배경을 글꼴 ascent와 descent의 중앙에 맞춥니다. getSize는 폭을 올림하고 fm을 갱신하지 않습니다. Compose 예제의 예약 높이 1.2em과 View 배경 높이는 서로 다른 값입니다. [ReplacementSpan](https://developer.android.com/reference/android/text/style/ReplacementSpan) · [Canvas](https://developer.android.com/reference/android/graphics/Canvas)

후속 원고에서는 배지와 상태 애니메이션에 인라인 UI를 사용하되 문장 전체를 글자별로 분할할 때는 별도 검증을 권합니다. 아랍어 연결과 합자, 양방향 순서, 이모지 묶음, 선택·편집 동작을 확인하세요.

- Rich Text 실험에서 본문 글꼴과 폭을 고정한 뒤 배지 높이와 fontScale을 각각 바꿉니다. Compose의 placeholderRects와 View의 draw 좌표를 같은 줄 기준선에 맞춰 비교합니다. 큰 글자와 RTL에서 잘림, 줄 높이, 대체 문자열과 TalkBack 중복 낭독을 확인합니다.
- OEM의 TextView 변경은 해당 경로를 쓰는 기존 앱에 영향을 줄 수 있습니다. 앱에 포함된 사용자 정의 Span과 Compose의 예약 크기 정책은 앱 갱신이 필요하고, 공유 글꼴 변경은 양쪽 측정에 영향을 줄 수 있습니다.
- InlineTextContent·Placeholder·PlaceholderVerticalAlign은 1.0.0, ReplacementSpan은 API 1부터 제공됩니다. 기존 앱의 BOM 2025.12.00과 compileSdk 36은 위 예제의 빌드 근거가 아닙니다. 신규 예제 컴파일과 에뮬레이터·삼성 단말 실행은 미검증입니다.

2026-12-29 · [#47 부분 원고](https://github.com/seungwan-woo/compose-text-lab/issues/47)에서 6.1절까지 확인했습니다. 12월 28일 오후 별도 원문과 이번 회차 전체 원문은 미확보입니다.

[InlineTextContent](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/InlineTextContent) · [Placeholder](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/Placeholder) · [PlaceholderVerticalAlign](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/PlaceholderVerticalAlign) · [ReplacementSpan](https://developer.android.com/reference/android/text/style/ReplacementSpan)

## 문단 들여쓰기와 가용 폭

[원고 #36](https://github.com/seungwan-woo/compose-text-lab/issues/36) · [브라우저 개념 실험](briefing-visuals.md#lab-text36)

2026-12-18 원고의 출처 확인 범위를 기준으로 합니다. 이 절의 두 예제는 별도 파일로 사용하세요. 신규 빌드와 단말 검증은 수행하지 않았습니다.

Compose ParagraphStyle은 부분 범위에도 시각적 문단 경계를 형성한다. 실제 문자열에 개행을 삽입하지 않는다. View SPAN_PARAGRAPH는 실제 문단 경계를 요구한다. AndroidX 공개 커밋 f14914be1910f6350067ee342e4727b4737f46a2의 setTextIndent는 SP 또는 EM을 px로 해석하고 ceil로 정수화한 뒤 플랫폼 LeadingMarginSpan.Standard를 적용한다. 이 커밋과 Lab의 1.10.0 바이너리 동일성은 미검증이다. 따라서 TextView를 우회해도 공유 플랫폼 Span/Layout 변경은 조건부로 영향을 줄 수 있다.

| 기능 | Compose | View |
|---|---|---|
| 첫 줄/이후 줄 | TextIndent(firstLine, restLine) | LeadingMarginSpan.Standard(first, rest) |
| 단위 | SP/EM | 정수 px |
| 문단 범위 | ParagraphStyle | SPAN_PARAGRAPH |
| 처음 N줄 | 직접 대응 없음 | LeadingMarginSpan2 |
| 사용자 정의 여백 그리기 | 별도 구현 | drawLeadingMargin |
| 컨테이너 여백 | Modifier.padding | setPadding |

```mermaid
flowchart TD
 subgraph APK
 C[AnnotatedString / TextIndent] --> X[SP or EM to px / ceil]
 V[Spannable]
 end
 subgraph OS
 T[TextView] --> L[Platform Layout]
 S[LeadingMarginSpan] --> L
 end
 V --> T
 X -. verified source snapshot .-> S
 classDef apk fill:#dbeafe,stroke:#2563eb
 classDef view fill:#fee2e2,stroke:#dc2626
 classDef shared fill:#dcfce7,stroke:#16a34a
 class C,X,V apk
 class T view
 class S,L shared
```

### Compose
```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextIndent
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import android.util.Log

@Composable
fun IndentProbe() {
    BasicText("A long paragraph for testing first line indentation and wrapping.",
        modifier = Modifier.width(240.dp),
        style = TextStyle(fontSize = 18.sp,
            textIndent = TextIndent(24.sp, 0.sp)),
        onTextLayout = { r ->
            repeat(r.lineCount) { i ->
                Log.d("IndentProbe", "$i: "+r.getLineStart(i)+","+r.getLineLeft(i))
            }
        })
}
```
기존 ComponentActivity의 setContent에서 호출.

### View
```kotlin
import android.content.Context
import android.text.SpannableString
import android.text.Spanned
import android.text.style.LeadingMarginSpan
import android.util.TypedValue
import android.widget.TextView
import kotlin.math.ceil

fun indentProbe(context: Context): TextView {
    val px = ceil(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP,
        24f, context.resources.displayMetrics)).toInt()
    return TextView(context).apply {
        textSize = 18f
        includeFontPadding = false
        setPadding(0,0,0,0)
        text = SpannableString("A long paragraph for testing first line indentation and wrapping.").apply {
            setSpan(LeadingMarginSpan.Standard(px,0),0,length,Spanned.SPAN_PARAGRAPH)
        }
    }
}
```
Activity에서 240dp 폭의 부모에 배치. 동일 Typeface, 실제 폭, 줄바꿈 정책, font padding을 통제해야 한다.

### 개념 도식 데이터
| 폭 px | 첫 줄 indent px | 이후 indent px | 첫 줄 가용 폭 | 이후 가용 폭 |
|---|---|---|---|---|
|240|24|0|216|240|
|240|0|24|240|216|
|240|24|24|216|216|
브라우저 재현: 입력 W=120..300, first/rest=0..80, 고정 advance 12px, 48개 문자. 각 줄 capacity=max(1,floor((W-indent)/12)); 남은 문자에서 capacity만큼 차감. 실제 shaping/BiDi/줄바꿈이 아닌 개념 모델. 반올림 실험은 px 입력에 floor/round/ceil 출력. 문단 범위 충돌 모델은 A=[0,5+n), B=[5,10+n), n=0..5, 겹침 n; 실제 편집 엔진 실행 아님.

### OEM 및 회귀
TextView 전용 변경은 기존 Compose APK에 일반적으로 전달되지 않는다. 플랫폼 Span/Layout 변경은 실제 호출 경로에 따라 양쪽에 반영될 수 있다. AndroidX 변환 정책 변경은 APK 업데이트 필요. RTL leading edge, 100/150/200% fontScale, 폭 120/240/360dp, 문단 경계, clipboard 원문, 동일 APK OS 업데이트 전후를 비교. View에서 px로 저장한 margin은 fontScale 변경 시 재생성 필요. adb logcat -s IndentProbe:D 및 View.layout.getLineStart/getLineLeft 비교.

### 버전/검증
ParagraphStyle 1.0.0, LeadingMarginSpan.Standard API 1. 저장소 실제 Gradle: BOM 2025.12.00, AGP 8.13.2, Kotlin/Compose plugin 2.2.21, JVM17, minSdk26, compile/targetSdk36. 의존성 해석 및 최신 릴리스 미검증. 출처 재확인 2026-12-19; Kotlin build=false, emulator=false, samsung_device=false.
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/ParagraphStyle
- https://developer.android.com/reference/android/text/style/LeadingMarginSpan
- https://android.googlesource.com/platform/frameworks/support/+/f14914be1910f6350067ee342e4727b4737f46a2/compose/ui/ui-text/src/androidMain/kotlin/androidx/compose/ui/text/platform/extensions/SpannableExtensions.android.kt
`ParagraphStyle` API는 2026-12-19에 다시 확인했습니다. 고정 커밋의 `setTextIndent`는 역사적 소스 스냅샷이며 Lab의 해석된 1.10.0 바이너리와 동일한지는 확인하지 않았습니다. View 링크는 참고용입니다.

## TextDecoration과 플랫폼 Paint 렌더링 책임

[원고 #39](https://github.com/seungwan-woo/compose-text-lab/issues/39) · [브라우저 개념 실험](briefing-visuals.md#lab-text39)

표준 밑줄과 취소선은 텍스트 측정 폭·높이를 늘리는 API가 아니라 그리기 속성이다. 커스텀 선은 clipping, 여러 줄, BiDi, 선택 영역과 접근성을 별도 검증해야 한다. 가격 취소선처럼 의미가 달라지는 경우에는 시각 효과만으로 전달하지 말고 접근성용 설명도 제공한다.

| 기능 | Android View | Compose |
|---|---|---|
| 전체 밑줄 | `Paint.UNDERLINE_TEXT_FLAG` | `TextDecoration.Underline` |
| 전체 취소선 | `Paint.STRIKE_THRU_TEXT_FLAG` | `TextDecoration.LineThrough` |
| 부분 범위 | `UnderlineSpan` / `StrikethroughSpan` | `SpanStyle.textDecoration` |
| 결합 | bitwise OR | `Underline + LineThrough` |
| 명시적 제거 | 해당 Paint flag만 clear | `TextDecoration.None` |
| 미지정 | 기존 `paintFlags`와 Span에 의존 | 병합 전 `null`; 최종 적용 동작은 구현 스냅샷 확인 |
| 마스크 복원 | 장식 비트를 목록과 비교 | `TextDecoration.valueOf(mask)` (1.10.0) |
| 두께·위치 변경 | 별도 Canvas 그리기 | 별도 DrawScope 그리기 |

```mermaid
flowchart TD
 subgraph APK["Application APK"]
 C["Compose TextDecoration"] --> A["AndroidTextPaint"]
 V["View application"]
 end
 subgraph OS["Android Framework"]
 T["TextView / CharacterStyle"] --> P["TextPaint / Paint flags"] --> R["Platform text drawing"]
 end
 V --> T
 A -.-> P
 classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
 classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
 classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
 class C,A,V apk
 class T view
 class P,R shared
```

### Compose probe

```kotlin
import android.util.Log
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.sp

@Composable
fun DecorationProbe() {
    Column {
        listOf(
            TextDecoration.None,
            TextDecoration.Underline,
            TextDecoration.LineThrough,
            TextDecoration.Underline + TextDecoration.LineThrough
        ).forEach { decoration ->
            BasicText(
                text = "Android Typography",
                style = TextStyle(fontSize = 24.sp, textDecoration = decoration),
                onTextLayout = {
                    Log.d(
                        "DecorationProbe",
                        "mask=" + decoration.mask + " size=" + it.size +
                            " baseline=" + it.firstBaseline
                    )
                }
            )
        }
    }
}
```

`ComponentActivity.setContent { DecorationProbe() }`에서 실행한다. 부분 범위는 `buildAnnotatedString`과 `withStyle(SpanStyle(textDecoration = ...))`로 지정한다. 이 예제는 이번 통합에서 컴파일하지 않았다.

### View probe

```kotlin
import android.content.Context
import android.graphics.Paint
import android.util.Log
import android.widget.LinearLayout
import android.widget.TextView

fun decorationProbe(context: Context): LinearLayout {
    val decorations = Paint.UNDERLINE_TEXT_FLAG or Paint.STRIKE_THRU_TEXT_FLAG
    return LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        listOf(0, Paint.UNDERLINE_TEXT_FLAG, Paint.STRIKE_THRU_TEXT_FLAG, decorations)
            .forEach { selected ->
                addView(TextView(context).apply {
                    text = "Android Typography"
                    textSize = 24f
                    includeFontPadding = false
                    setPadding(0, 0, 0, 0)
                    paintFlags = (paintFlags and decorations.inv()) or selected
                    addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
                        Log.d(
                            "DecorationProbe",
                            "flags=" + paintFlags + " size=" + width + "x" + height +
                                " baseline=" + baseline
                        )
                    }
                })
            }
    }
}
```

Activity에서 `setContentView(decorationProbe(this))`로 실행한다. 부분 범위는 `SpannableString.setSpan(StrikethroughSpan(), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)`처럼 적용한다. 다른 Paint flag를 보존하려고 장식 비트만 지운 뒤 선택 비트를 더한다. 이 예제도 이번 통합에서 컴파일하지 않았다.

### 병합, 구현 스냅샷과 OEM 경계

`TextStyle` 병합 단계의 `null`은 미지정이다. 반면 이 원고가 인용한 AndroidX 고정 커밋 `1200825…`의 `AndroidTextPaint.setTextDecoration`은 최종 적용 시 `null`을 `None`으로 바꾼다. 다른 AndroidX 커밋에는 `null`이면 기존 상태를 유지하는 구현도 있으므로 고정 스냅샷의 동작을 현재 모든 버전으로 일반화하지 않는다. 실제 Lab 1.10.0 바이너리와 그 커밋의 동일성도 확인하지 않았다.

TextView 전용 정책은 기존 View APK에 조건부 반영되며 Compose에는 일반적으로 전달되지 않는다. 공유 `TextPaint`, 글꼴 또는 플랫폼 렌더러 변경은 실제 호출 경로에 따라 두 툴킷에 조건부로 영향을 줄 수 있다. AndroidX 구현 변경은 Compose 라이브러리를 포함한 APK 업데이트가 필요하다. 동일 APK의 OTA 전후, fontScale 1/1.5/2, 한글·영문·아랍어·emoji, 부분 범위, clipping, clipboard 원문과 TalkBack 의미를 비교한다.

같은 글꼴·폭·lineHeight·padding으로 네 장식 상태의 크기와 기준선을 기록한다. 로그는 `adb logcat -s DecorationProbe:D`에서 확인한다.

### 버전과 검증 범위

`TextDecoration`은 Compose UI 1.0.0, `TextDecoration.valueOf(mask)`는 1.10.0에 추가되었다. View Paint 장식 flag는 API 1부터 존재한다. 저장소 조합은 BOM 2025.12.00, AGP 8.13.2, Kotlin/Compose plugin 2.2.21, JVM 17, minSdk 26, compile/targetSdk 36이다. 실제 dependency resolution, Kotlin 빌드, 에뮬레이터 및 삼성 단말 검증은 수행하지 않았다.

- [TextDecoration API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextDecoration) — 2026-12-22 재확인
- [TextStyle API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextStyle) — 2026-12-22 재확인
- [AndroidTextPaint 고정 소스](https://android.googlesource.com/platform/frameworks/support/+/1200825284a60254ff72367f509bc65ff993edd1/compose/ui/ui-text/src/androidMain/kotlin/androidx/compose/ui/text/platform/AndroidTextPaint.android.kt) — 역사적 스냅샷

접수된 원고는 공개용 재구성본이다. 전체 원문과 원본 UI 위젯·SVG는 미확보 상태다. 연결된 HTML 실험은 원고의 공개 재현 명세로 새로 만든 접근 가능한 개념 모델이며 원본 복원이거나 Android 실행 증거가 아니다.

## 위첨자와 아래첨자

숫자 2가 작아지는 효과와 기준선 이동을 따로 비교합니다. 먼저 글자 크기를 유지한 채 위치만 바꾸고 다음으로 크기를 줄입니다. 같은 배율도 글꼴의 ascent와 크기에 따라 실제 이동 거리가 달라질 수 있습니다. [기준선 실험](briefing-visuals.md#lab-text40)에서 두 변수를 바꿔 보세요.

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        A["SpannableString"]
        B["AnnotatedString"]
        C["SpanStyle"]
        D["Compose Paragraph policy"]
        B --> C --> D
    end

    subgraph OS["Android Framework"]
        E["TextView"]
        F["SuperscriptSpan / SubscriptSpan"]
        G["TextPaint / Font Metrics"]
        H["Platform text layout"]
        I["Text rendering"]
        E --> F
        F --> G
        G --> H --> I
    end

    A --> E
    D -. Android backend .-> G

    classDef apk fill:#dbeafe,stroke:#2563eb
    classDef view fill:#fee2e2,stroke:#dc2626
    classDef shared fill:#dcfce7,stroke:#16a34a

    class A,B,C,D apk
    class E view
    class F,G,H,I shared
```

그림은 논리적 책임을 나타냅니다. AndroidX가 어떤 플랫폼 Span을 호출하는지까지 검증한 호출 스택은 아닙니다. View 전용 변경은 그 경로를 거치는 기존 APK에만 영향을 줄 수 있습니다. APK에 포함된 Compose 정책을 고치려면 앱을 다시 빌드해야 합니다. 공통 글꼴·플랫폼 메트릭 변경은 실제로 공유하는 경로에서 양쪽에 영향을 줄 수 있습니다.

|기능|View|Compose|
|---|---|---|
|위첨자/아래첨자|SuperscriptSpan / SubscriptSpan|BaselineShift.Superscript / Subscript|
|사용자 이동량|MetricAffectingSpan, TextPaint.baselineShift|BaselineShift(multiplier)|
|상대 크기|RelativeSizeSpan|SpanStyle.fontSize(em)|
|절대 크기|AbsoluteSizeSpan|SpanStyle.fontSize(sp)|
|부분 서식|SpannableString|AnnotatedString|
|측정/그리기|updateMeasureState / updateDrawState|Paragraph 측정 및 그리기|
|줄 baseline|Layout.getLineBaseline|TextLayoutResult.getLineBaseline|

### 같은 숫자를 다른 위치에 그리기

두 예제는 같은 문자열의 UTF-16 범위 [1, 2)와 [6, 7)에 원래 크기의 65%와 이동을 함께 지정합니다. Compose는 Activity의 setContent에서 BaselineShiftProbe()를 호출합니다.

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

@Composable
fun BaselineShiftProbe() {
    val sample = buildAnnotatedString {
        append("x")

        withStyle(
            SpanStyle(
                fontSize = 0.65.em,
                baselineShift = BaselineShift.Superscript
            )
        ) {
            append("2")
        }

        append("   H")

        withStyle(
            SpanStyle(
                fontSize = 0.65.em,
                baselineShift = BaselineShift.Subscript
            )
        ) {
            append("2")
        }

        append("O")
    }

    BasicText(
        text = sample,
        style = TextStyle(fontSize = 32.sp)
    )
}
```

View는 Activity의 setContentView(baselineShiftViewProbe(this))로 연결합니다.

```kotlin
import android.content.Context
import android.text.SpannableString
import android.text.Spanned
import android.text.style.RelativeSizeSpan
import android.text.style.SubscriptSpan
import android.text.style.SuperscriptSpan
import android.widget.TextView

fun baselineShiftViewProbe(
    context: Context
): TextView {

    val sample = SpannableString("x2   H2O")
    val flags = Spanned.SPAN_EXCLUSIVE_EXCLUSIVE

    sample.setSpan(
        RelativeSizeSpan(0.65f), 1, 2, flags
    )
    sample.setSpan(
        SuperscriptSpan(), 1, 2, flags
    )

    sample.setSpan(
        RelativeSizeSpan(0.65f), 6, 7, flags
    )
    sample.setSpan(
        SubscriptSpan(), 6, 7, flags
    )

    return TextView(context).apply {
        text = sample
        textSize = 32f
        includeFontPadding = false
        setPadding(0, 0, 0, 0)
    }
}
```

### 문자열과 화면을 따로 검사하기

| 입력 | 화면에서 의도한 표현 | 복사한 일반 텍스트와 검색 기준 |
| --- | --- | --- |
| x², H₂O | 첨자 문자 자체 | ²와 ₂의 코드 포인트 유지 여부 확인 |
| x2, H2O + 범위 스타일 | 숫자 2를 위나 아래로 이동 | 서식을 제거한 뒤 일반 2인지 확인 |

검색기의 정규화와 TalkBack 발화는 따로 기록합니다. [접근성 점검](text-accessibility.md)에서 선택 범위와 읽기 순서를 확인하고 수식이나 화학식의 의미가 음성으로도 전달되는지 들어 보세요.

1. 기존 앱의 Rich Text 화면을 비교 출발점으로 삼고 위 예제는 별도 화면에 배치합니다. 같은 글꼴·굵기·부모 제약에서 두 쪽의 줄 높이와 글꼴 패딩 조건을 맞춥니다. 예제 자체가 동일한 픽셀 결과를 보장하지 않습니다.
2. 50·65·80% 크기와 시스템 글자 크기 100·150·200%를 교차합니다. 한글·아랍어·이모지를 섞어 첫 줄 위와 마지막 줄 아래가 잘리는지 패딩을 켜고 끄며 확인합니다. [측정 가이드](measurement.md)의 줄 기준선과 실제 글리프 경계를 구분합니다.
3. 선택 가능한 컨테이너와 선택을 허용한 TextView에서 복사·검색을 비교합니다. 같은 APK로 OTA 전후 시스템 글꼴을 바꾸며 OS와 글꼴, 줄 경계, 화면 캡처를 함께 남깁니다.

### 버전과 근거

- [BaselineShift](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/BaselineShift)의 Superscript와 Subscript는 1.0.0, 공개 multiplier 생성자는 1.2.0부터입니다. 이동 거리 공식은 `multiplier × (baseline − ascent)`입니다. [getLineBaseline](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult)은 줄의 기준선 위치를 제공합니다.
- [SuperscriptSpan](https://developer.android.com/reference/android/text/style/SuperscriptSpan), [SubscriptSpan](https://developer.android.com/reference/android/text/style/SubscriptSpan), [RelativeSizeSpan](https://developer.android.com/reference/android/text/style/RelativeSizeSpan)은 API 1부터입니다.
- 저장소 설정은 BOM 2025.12.00, compile/targetSdk 36, minSdk 26, AGP 8.13.2, Kotlin 2.2.21입니다. 기존 UI·Foundation 1.10.0 기록은 이번에 다시 해석하지 않았습니다. 별도 AGP 하한은 미확인입니다.

2026-12-26 · [#40](https://github.com/seungwan-woo/compose-text-lab/issues/40)의 비교표·도식·예제와 공개 API를 대조했습니다. 기존 문서의 빌드·에뮬레이터 검증은 이 절에 적용되지 않습니다. 새 Kotlin 빌드, 단말·TalkBack·OEM 실측은 미실행입니다.

