---
id: text-performance
title: "TextMeasurer와 Android 텍스트 성능 계측"
summary: "Compose와 View의 글꼴 선택·fallback, 캐시 수명과 레이아웃 비용을 구분해 계측합니다."
category: performance
language: ko
created: "2026-12-05"
last_verified: "2026-12-31"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["fontFeatureSettings", "tnum", "pnum", "liga", "wght", "wdth", "가변 폰트", "TextMeasurer", "StaticLayout", "PrecomputedText", "FrameMetrics", "Perfetto", "Macrobenchmark", "레이아웃 캐시", "FontFamily.Resolver", "Typeface", "glyph fallback", "FontVariation", "글꼴 캐시"]
related: ["measurement", "effects-motion", "multilingual-lines", "oem-compatibility"]
---

# TextMeasurer와 Android 텍스트 성능 계측

`TextMeasurer`는 텍스트, 스타일, 폭 제약 등의 입력에서 `TextLayoutResult`를 만들고 최근 레이아웃을 캐시할 수 있습니다. View의 `PrecomputedText`는 문자 메트릭을 먼저 계산합니다. 폭에 맞춘 최종 줄 배치까지 비교할 때는 `StaticLayout` 또는 `TextView.getLayout()`이 별도로 필요합니다.

```mermaid
flowchart TD
    A["같은 글꼴 · 문자열 · 폭 · 배율"] --> B["Compose TextMeasurer"]
    A --> C["View PrecomputedText"]
    C --> D["StaticLayout 또는 TextView Layout"]
    B --> E["줄 수 · 기준선 · 레이아웃 시간"]
    D --> E
    E --> F["Frame Timeline과 함께 해석"]
```

| 목표 | Compose | Android View |
| --- | --- | --- |
| 사전 계산 | `rememberTextMeasurer`, `TextMeasurer.measure()` | `PrecomputedText.create(text, params)` |
| 최종 폭과 줄 수 | `Constraints(maxWidth = …)`, `TextLayoutResult.lineCount` | `StaticLayout.Builder`, `Layout.lineCount` |
| 캐시 반복/우회 | 반복되는 요청의 LRU, 고유 입력에 `skipCache` | View의 현재 문자 메트릭과 같은 `Params`의 결과만 재사용 |
| 동적 효과 | 레이어 이동·Canvas draw와 레이아웃 구분 | `translationX`·`invalidate()`와 레이아웃 구분 |

색상과 그림자 등 그리기 속성만 변경할 때는 동일한 측정 결과를 재사용할 수 있습니다. 텍스트, 글자 크기, 가용 폭, 폭에 영향을 주는 글꼴 축이 바뀌는 경우에는 실제 레이아웃 입력이 달라집니다. 모든 요청이 고유하면 캐시를 크게 두는 비용이 효과보다 클 수 있습니다.

## Kotlin 예제

폭으로 줄 수를 얻는 Compose 예제입니다. 실제 화면과 비교할 때는 같은 스타일과 단위로 값을 넘깁니다.

```kotlin
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.Constraints

@Composable
fun composeLineCount(text: String, style: TextStyle, widthPx: Int): Int {
    val measurer = rememberTextMeasurer(cacheSize = 8)
    return measurer.measure(
        text = text,
        style = style,
        constraints = Constraints(maxWidth = widthPx.coerceAtLeast(1))
    ).lineCount
}
```

View 사전 계산 예제는 UI 스레드에서 `TextView.getTextMetricsParams()`와 불변 문자열을 확보한 뒤 백그라운드에서 호출합니다. UI 적용 시에는 현재 세대의 텍스트와 파라미터가 같은지 확인합니다.

```kotlin
import android.text.PrecomputedText
import android.text.StaticLayout
import android.text.TextPaint
import androidx.annotation.RequiresApi

fun viewLineCount(text: CharSequence, paint: TextPaint, widthPx: Int): Int =
    StaticLayout.Builder.obtain(text, 0, text.length, paint, widthPx.coerceAtLeast(1))
        .setIncludePad(false)
        .build()
        .lineCount

@RequiresApi(28)
fun precomputeOnWorker(
    text: String,
    params: PrecomputedText.Params
): PrecomputedText = PrecomputedText.create(text, params)
```

위 줄 수 예제는 `StaticLayout.Builder`의 줄바꿈 기본값을 사용합니다. 엔진 간 픽셀 정합성을 검증할 때는 Compose 스타일과 View builder의 줄바꿈 전략, 방향 휴리스틱, 행 여백을 함께 맞춰야 합니다.

## 재현과 OEM 범위

- Cold/steady-state, 같은 입력 반복/서로 다른 입력, 폭 고정/리사이즈를 나눠 측정합니다. AndroidX 버전과 fontScale, 기기 빌드, 앱 빌드 유형을 기록합니다.
- 레이아웃 횟수와 프레임 시간의 원인 분석은 같이 보되 동일한 지표로 해석하지 않습니다. 운영 성능 비교는 실기기 Macrobenchmark와 Perfetto Frame Timeline에서 반복 측정하세요. Lab의 `FrameMetrics`는 두 렌더러가 함께 보이는 창 전체에서 수집한 값입니다. [Effects 계측](effects-motion.md)
- OEM의 글꼴·shaping·HWUI 변경은 해당 플랫폼 경로를 호출하는 APK에 영향을 줄 수 있습니다. 앱에 번들된 Compose 캐시 용량과 재사용 정책에 동일한 변경이 적용되는지는 APK의 버전과 호출 경로를 확인해야 합니다.

`TextMeasurer`는 Compose UI 1.3.0부터 제공되며, 이 예제는 Lab의 Compose UI 1.10.0 API 범위를 대상으로 작성했습니다. 플랫폼 `PrecomputedText`는 API 28부터 제공됩니다. 신규 예제의 독립 빌드·에뮬레이터·실기기 결과는 미검증입니다.

## Font resolution과 glyph fallback

**Font resolution**은 family·weight·style 요청을 실제 글꼴로 해석합니다. **Glyph fallback**은 선택한 글꼴로 표현할 수 없는 문자나 shaping cluster를 어떤 글꼴로 표시할지 결정합니다. 앱이 Latin 글꼴을 포함해도 한글·아랍어·이모지는 플랫폼 fallback의 영향을 받을 수 있습니다. 명시적 사용자 fallback 체인을 사용하는 APK는 그 순서도 따로 확인해야 합니다. [Compose 글꼴 가이드](https://developer.android.com/develop/ui/compose/text/fonts) · [Typeface.CustomFallbackBuilder](https://developer.android.com/reference/android/graphics/Typeface.CustomFallbackBuilder) · [AOSP Android 16 Minikin](https://android.googlesource.com/platform/frameworks/minikin/+/refs/tags/android-16.0.0_r1/)

```mermaid
flowchart TD
    A["View TextAppearance의 family · weight · style"] --> C["Typeface"]
    B["Compose TextStyle의 FontFamily 요청"] --> R["FontFamily.Resolver"]
    R --> C
    C --> F["플랫폼 글꼴 컬렉션과 fallback"]
    F --> G["shaping · glyph metrics"]
    G --> L["텍스트 레이아웃과 그리기"]
```

| 비교 축 | Compose | Android View |
| --- | --- | --- |
| 기본 선택 | `TextStyle`, `FontFamily`, `FontWeight`, `FontStyle` | `TextAppearance`, `Typeface`, `TextView.setTypeface()` |
| 해석 결과 관찰 | `FontFamily.Resolver.resolve()`의 `State<Any>` | `TextView.typeface` |
| 가변 글꼴 | 글꼴 선언의 `FontVariation.Settings` | API 26+ `TextView.setFontVariationSettings()` |
| 비동기 글꼴 | Resolver의 상태 갱신·재측정 경로 | Downloadable Fonts의 비동기 결과를 받아 위젯에 적용 |
| 사용자 fallback | Android 글꼴을 사용하고 실제 fallback을 기기에서 확인 | API 29+ `Typeface.CustomFallbackBuilder`로 제어하는 경로도 가능 |

가변 글꼴의 `wght`, `wdth`, `slnt`, `opsz` 지원과 범위는 파일에 따라 다릅니다. 축을 바꿀 때의 레이아웃 비용은 [Effects 가변 글꼴 실험](effects-motion.md)처럼 실제 호출을 기록합니다. Lab에서 계측한 Roboto Variable의 `wght`·`wdth` 결과를 임의 글꼴·축이나 실제 단말에 일반화할 수 없습니다.

## OpenType 숫자 폭과 합자

타이머가 11:11에서 08:08로 넘어갈 때 자릿수는 같아도 표시 폭은 달라질 수 있습니다. 숫자만 같은 전진 폭으로 표시하려면 글꼴의 `tnum` 지원부터 확인합니다. 글자 전체의 폭 축을 바꾸는 `wdth`와 구분하세요.

| 선택 | Compose | View | 확인할 결과 |
|---|---|---|---|
| 비례 숫자 pnum | TextStyle | TextView | 숫자마다 전진 폭이 다를 수 있음 |
| 표 숫자 tnum | TextStyle | TextView | 숫자의 전진 폭을 통일. 구두점은 별도 |
| 표준 합자 liga | SpanStyle | MetricAffectingSpan | office의 글리프 결합이 달라져도 원래 문자열은 유지 |

### 처리 경로

```mermaid
flowchart TD
  subgraph APK["Application APK"]
  A["Compose BasicText"]
  B["TextStyle / SpanStyle"]
  C["AndroidX Paragraph"]
  D["AndroidTextPaint"]
  A --> B --> C --> D
  E["View Application"]
  end
  subgraph OS["Android OS"]
  V["TextView"]
  T["TextPaint"]
  L["Platform Text Layout"]
  M["Minikin / Font Selection"]
  H["HarfBuzz / OpenType Shaping"]
  R["Canvas / Rendering"]
  F["System Font / Fallback Font"]
  V --> T --> L
  L --> M --> H --> R
  F --> M
  end
  E --> V
  D --> L
  classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
  classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
  classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
  class A,B,C,D,E apk
  class V view
  class T,L,M,H,R,F shared
```

공개 API를 기준으로 책임을 나눈 개념도입니다. OEM의 TextView 기본 설정만 바뀌어도 앱에 포함된 Compose가 이를 자동 상속한다고 가정할 수 없습니다. 기존 APK에서도 OS의 대체 글꼴이 바뀌면 지원 기능이 달라질 수 있습니다.

### Compose 전체와 구간 설정

```kotlin
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.sp

@Composable
fun FontFeatureSample() {
    val baseStyle = TextStyle(fontSize = 32.sp, fontFamily = FontFamily.SansSerif)
    Column {
        BasicText("11:11 08:08", style = baseStyle.copy(fontFeatureSettings = "'pnum' 1"))
        BasicText("11:11 08:08", style = baseStyle.copy(fontFeatureSettings = "'tnum' 1"))
        BasicText(text = buildAnnotatedString {
            withStyle(SpanStyle(fontFeatureSettings = "'liga' 0")) { append("office") }
            append(" / ")
            withStyle(SpanStyle(fontFeatureSettings = "'liga' 1")) { append("office") }
        }, style = baseStyle)
    }
}
```

### View 측정과 그리기

원고에서 확인한 범위입니다. 마지막 구간을 화면에 붙이는 부분은 확보하지 못해 코드가 중간에서 끝납니다.

```kotlin
import android.content.Context
import android.graphics.Typeface
import android.os.Build
import android.text.SpannableString
import android.text.Spanned
import android.text.TextPaint
import android.text.style.MetricAffectingSpan
import android.widget.LinearLayout
import android.widget.TextView

class FontFeatureSpan(private val features: String) : MetricAffectingSpan() {
    override fun updateMeasureState(textPaint: TextPaint) { applyFeatures(textPaint) }
    override fun updateDrawState(textPaint: TextPaint) { applyFeatures(textPaint) }
    private fun applyFeatures(paint: TextPaint) {
        if (Build.VERSION.SDK_INT >= 21) {
            paint.fontFeatureSettings = features
        }
    }
}

fun createFontFeatureSample(context: Context): LinearLayout {
    return LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        fun addSample(features: String) {
            addView(TextView(context).apply {
                text = "11:11 08:08"
                textSize = 32f
                typeface = Typeface.SANS_SERIF
                if (Build.VERSION.SDK_INT >= 21) {
                    fontFeatureSettings = features
                }
            })
        }
        addSample("'pnum' 1")
        addSample("'tnum' 1")
        val content = SpannableString( "office / office" ).apply {
            setSpan( FontFeatureSpan("'liga' 0"), 0, 6, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE )
            setSpan( FontFeatureSpan("'liga' 1"), 9, 15, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE )
        }
```

### 검증 조건

Android TextView와 Paint의 설정은 API 21 이상입니다. Compose는 채택한 UI Text에서 TextStyle과 SpanStyle을 확인하세요. 이 저장소의 BOM 2025.12.00과 minSdk 26은 예제의 최소 요구 버전을 뜻하지 않습니다. 동일한 파일과 배율로 숫자 폭과 합자 표시를 각각 비교하세요. [숫자 폭 비교 실험](briefing-visuals.md#lab-text53)의 합성 모델은 0~9 순서로 0.58, 0.36, 0.56, 0.56, 0.58, 0.56, 0.58, 0.52, 0.60, 0.58em을 사용합니다. 표 숫자는 0.60em, 콜론은 두 경우 모두 0.25em입니다.

2026-12-31 공식 문서 확인. 예제 빌드 및 기기 실행 미확인.

- [OpenType pnum·tnum](https://learn.microsoft.com/en-us/typography/opentype/spec/features_pt)
- [OpenType liga](https://learn.microsoft.com/en-us/typography/opentype/spec/features_ko)
- [SpanStyle](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/SpanStyle)
- [TextView](https://developer.android.com/reference/android/widget/TextView)
- [TextStyle](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextStyle)

## 가변 폰트의 굵기와 폭

정적 글꼴에서 별도 파일로 제공하던 여러 굵기를 가변 글꼴은 한 파일의 축 값으로 표현할 수 있습니다. 예를 들어 550 굵기에 폭 90을 요청할 때는 파일이 두 축을 모두 지원하는지 먼저 확인합니다.

### 주요 Variation Axis

| Axis | 의미 | 일반적인 값 예시 |
|---|---|---|
| `wght` | Weight, 굵기 | 100~900 |
| `wdth` | Width, 글자 폭 | 75~125 |
| `opsz` | Optical Size | 8~72 |
| `slnt` | Slant, 기울기 | -12~0 |
| `ital` | Italic | 0 또는 1 |
| 사용자 정의 Axis | 폰트별 고유 디자인 속성 | 폰트마다 다름 |

위 범위는 설명용 예시입니다. 실제 지원 범위는 폰트의 `fvar` 테이블에 정의됩니다.

### OpenType Feature와의 차이

| 구분 | Font Feature | Font Variation |
|---|---|---|
| 대표 설정 | `tnum`, `liga` | `wght`, `wdth` |
| 주요 목적 | 글리프 선택 및 배치 | 글리프 디자인 변형 |
| Compose | `fontFeatureSettings` | `FontVariation.Settings` |
| View | `fontFeatureSettings` | `fontVariationSettings` |
| 값의 형태 | 활성화·비활성화 또는 정수 | 축별 수치 |
| 폰트 지원 필요 | 필요 | 필요 |


### Compose·View API 대응표

| 기능 | Compose | Android View |
|---|---|---|
| 가변 폰트 로드 | `Font()` | `Resources.getFont()` 또는 `Typeface.Builder` |
| Variation 설정 | `FontVariation.Settings` | `setFontVariationSettings()` |
| 굵기 선택 | `FontWeight` | `Typeface.create()` |
| 굵기 축 직접 제어 | `FontVariation.weight()` | `'wght' 550` |
| 폭 축 제어 | `FontVariation.width()` | `'wdth' 90` |
| Optical Size | `FontVariation.opticalSizing(24.sp)` | `'opsz' 24` |
| 사용자 정의 축 | `FontVariation.Setting()` | 축 태그 문자열 |
| 폰트 패밀리 | `FontFamily` | `Typeface` |
| 결과 측정 | `TextMeasurer` | `TextPaint` |
| 런타임 변경 | Compose State 및 재구성 | TextView 속성 변경 |

주의할 점은 Compose의 `FontWeight`가 폰트 선택을 위한 논리적 속성이고, `FontVariation.weight()`는 실제 Variation Axis 설정이라는 것입니다. 두 값을 일관되게 관리해야 합니다.



### APK와 OS의 책임

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        A["Compose Text / BasicText"]
        B["TextStyle / FontFamily"]
        C["FontVariation.Settings"]
        D["AndroidX Font Resolver"]
        E["Bundled Variable Font"]

        A --> B --> C --> D
        E --> D
    end

    subgraph OS["Android OS"]
        V["TextView"]
        S["fontVariationSettings"]
        T["Typeface / Font Builder"]
        F["System Font / Fallback"]
        M["Minikin / HarfBuzz"]
        R["Glyph Rendering"]

        V --> S --> T
        F --> T
        T --> M --> R
    end

    D --> T

    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16

    class A,B,C,D,E apk
    class V,S view
    class T,F,M,R shared
```

글꼴 선택과 렌더링의 개념도입니다. 실제 호출 순서나 모든 글리프의 폴백을 보장하지 않습니다. 공통 라이브러리에서는 타이포그래피 토큰과 글꼴 선택 정책을 분리하고 양쪽 어댑터에 같은 축 값을 전달하는 방식을 제안합니다. OEM이 TextView 기본값만 바꾸면 기존 APK에 포함된 Compose의 명시적 축 설정까지 바뀐다고 볼 수 없습니다. 시스템 폴백 글꼴 변경은 양쪽의 미지원 문자에 영향을 줄 수 있습니다.

[가변 폰트 실험](briefing-visuals.md#lab-text51)에서 문구, 굵기, 폭, 크기를 조절하세요. 예상 폭은 코드 포인트 수 × 크기 × 0.55 × 폭 / 100입니다. 이 계산은 굵기를 무시하지만 실제 굵기 변경은 자간과 줄바꿈에도 영향을 줄 수 있습니다.

### Kotlin 구현 예제

두 예제 모두 `res/font/variable_font.ttf`에 `wght`, `wdth` 축을 지원하는 동일한 폰트를 배치하는 것을 전제로 합니다.

#### 6.1 Compose

```kotlin
import android.os.Build
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.unit.sp

@OptIn(ExperimentalTextApi::class)
@Composable
fun VariableFontSample(
    weight: Int = 550,
    width: Float = 90f
) {
    val fontFamily = remember(weight, width) {
        if (Build.VERSION.SDK_INT >= 26) {
            FontFamily(
                Font(
                    resId = R.font.variable_font,
                    weight = FontWeight(weight),
                    variationSettings =
                        FontVariation.Settings(
                            FontVariation.weight(weight),
                            FontVariation.width(width)
                        )
                )
            )
        } else {
            FontFamily.SansSerif
        }
    }

    BasicText(
        text = "Variable Font 123",
        style = TextStyle(
            fontFamily = fontFamily,
            fontWeight = FontWeight(weight),
            fontSize = 32.sp
        ),
        onTextLayout = { result ->
            android.util.Log.d(
                "VariableFont",
                "width=${result.size.width}"
            )
        }
    )
}
```

실제 프로젝트에서는 `weight`와 `width`의 범위를 폰트가 지원하는 값으로 제한해야 합니다. `R`은 프로젝트의 리소스 클래스이며, 채택 Compose 버전에 따라 실험 API opt-in 요구사항이 달라질 수 있습니다.

#### 6.2 Android View

```kotlin
import android.content.Context
import android.graphics.Typeface
import android.os.Build
import android.widget.TextView

fun createVariableFontView(
    context: Context,
    weight: Int = 550,
    width: Float = 90f
): TextView {
    return TextView(context).apply {
        text = "Variable Font 123"
        textSize = 32f

        if (Build.VERSION.SDK_INT >= 26) {
            typeface = context.resources.getFont(
                R.font.variable_font
            )

            val applied = setFontVariationSettings(
                "'wght' $weight, 'wdth' $width"
            )

            android.util.Log.d(
                "VariableFont",
                "settingsApplied=$applied"
            )
        } else {
            typeface = Typeface.SANS_SERIF
        }

        post {
            android.util.Log.d(
                "VariableFont",
                "width=${paint.measureText(text.toString())}"
            )
        }
    }
}
```

`setFontVariationSettings()`의 반환값만으로 모든 축이 시각적으로 적용되었는지 판단하지 말고, 실제 측정 결과와 렌더링 결과를 함께 검사해야 합니다.

### 버전 및 빌드 조건

| 항목 | 조건 |
|---|---|
| 플랫폼 Variable Font | Android API 26 이상 |
| `TextView.setFontVariationSettings()` | API 26 이상 |
| `Resources.getFont()` | API 26 이상 |
| Compose `FontVariation` | UI Text 1.3.0부터 weight·width 제공 |
| Compose BOM | 채택 버전의 공식 매핑 확인 필요 |
| View 예제 compileSdk | 26 이상 |
| Compose minSdk | 채택 AndroidX 릴리스에 따름 |
| API 26 미만 | 예제에서는 시스템 폰트 fallback |
| AGP / Kotlin | AAR metadata 및 Compose Compiler 호환 조건 적용 |


### 비교 절차와 한계

Compose 로그는 제약이 반영된 레이아웃 폭이고 View 로그는 문자열의 전진 폭입니다. 두 숫자를 직접 빼지 마세요. 같은 컨테이너 폭과 글꼴 배율에서 두 레이아웃의 첫 줄 끝 인덱스와 줄 수, 잘림을 비교하고 한글과 이모지를 섞어 폴백을 별도로 확인합니다.

[기존 FX-07 실험](effects-motion.md)은 앱 0.2.0의 Roboto 리소스를 사용합니다. 앱 설정(Compose BOM 2025.12.00, compileSdk 36, minSdk 26)과 위 예제의 별도 리소스를 구분하세요. API 26 미만 분기는 이 앱에서 실행되지 않습니다.

2026-12-31 공개 API 문서 확인. 두 스니펫 컴파일, 에뮬레이터 및 삼성 단말 실측은 미수행입니다.

- [FontVariation](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/font/FontVariation)
- [TextView](https://developer.android.com/reference/android/widget/TextView)
- [Resources](https://developer.android.com/reference/android/content/res/Resources)
- [TextStyle](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextStyle)
- [Paint](https://developer.android.com/reference/android/graphics/Paint)
- [OpenType fvar](https://learn.microsoft.com/en-us/typography/opentype/spec/fvar)
- [Compose 글꼴](https://developer.android.com/develop/ui/compose/text/fonts)

## 캐시 수명과 갱신

| 소유 계층 | 확인할 값 | 동작을 해석하는 방법 |
| --- | --- | --- |
| Widget·Composition | 실제 스타일, 선택한 family, 현재 상태 | 상태를 다시 읽어도 논리적 요청이 같으면 기존 결과가 남을 수 있습니다. |
| Resolver·Typeface | 요청과 타입페이스 해석 결과, 비동기 완료 시점 | AndroidX 비동기 결과 갱신과 OEM 시스템 글꼴 변경 통지는 별개 경로입니다. |
| 레이아웃 | 폭·배율·줄 수·기준선, 레이아웃 입력 | `TextMeasurer(skipCache = true)`는 해당 호출의 레이아웃 캐시를 우회합니다. |
| 네이티브 글꼴 | 플랫폼 버전, family 컬렉션과 fallback | 앱의 그리기 무효화만으로 네이티브 캐시를 초기화할 수 있다고 가정하지 않습니다. |

```mermaid
flowchart TD
    A["시스템 글꼴 변경"] --> B{"앱과 레이아웃이 변경을 관찰했는가?"}
    B -->|예| C["현재 스타일과 family로 글꼴 해석"]
    B -->|아니오| D["기존 상태 유지 가능"]
    C --> E{"해석 결과 또는 메트릭이 달라졌는가?"}
    E -->|예| F["영향을 받은 레이아웃 재측정"]
    E -->|아니오| D
    F --> G["새 레이아웃 그리기"]
```

View의 `invalidate()`는 그리기를, `requestLayout()`은 측정·배치를 요청합니다. Compose에서 재구성이 발생해도 같은 글꼴 요청과 측정 입력이라면 기존 결과가 재사용될 수 있습니다. 이 호출을 Typeface 캐시 삭제 실험으로 해석하지 않습니다. [View API](https://developer.android.com/reference/android/view/View) · [Compose Resolver API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/font/FontFamily.Resolver) · [Compose UI Text 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-text-android/1.10.0/ui-text-android-1.10.0-sources.jar)

### Kotlin 관찰 예제

두 예제는 합성 문자열의 줄 수와 기준선을 전달합니다. `identityHashCode`는 프로세스에서 관찰한 객체의 진단 값입니다. 글꼴 파일 크기나 체크섬, fallback 글꼴 목록을 증명하지 않습니다.

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalFontFamilyResolver
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.sp

@Composable
fun ComposeFontProbe(report: (Int, Int, Float) -> Unit) {
    val family = FontFamily.Default
    val face = LocalFontFamilyResolver.current.resolve(fontFamily = family).value
    BasicText(
        text = "Android 한글 العربية 😀",
        style = TextStyle(fontFamily = family, fontSize = 22.sp),
        onTextLayout = { layout ->
            report(System.identityHashCode(face), layout.lineCount, layout.firstBaseline)
        },
    )
}
```

```kotlin
import android.graphics.Typeface
import android.widget.TextView
import androidx.core.view.OneShotPreDrawListener

fun probeViewFont(view: TextView, face: Typeface, report: (Int, Int, Int) -> Unit) {
    view.text = "Android 한글 العربية 😀"
    view.textSize = 22f
    view.typeface = face
    OneShotPreDrawListener.add(view) {
        val layout = view.layout ?: return@add
        report(System.identityHashCode(view.typeface), layout.lineCount, view.baseline)
    }
}
```

### 실기기 확인 순서와 OEM 호환성

- 동일 APK에서 시스템 기본 family, 명시적 SansSerif, 내장 Latin 글꼴을 같은 폭으로 비교합니다. Latin·한글·아랍어·이모지 캡처와 줄 수, 기준선을 함께 기록합니다. Compose 레이아웃 기준선과 View 위젯 기준선은 패딩을 맞추기 전까지 별도 좌표입니다. [측정 좌표 기준](measurement.md)
- 실시간 설정 변경, 그리기 요청, 재측정, Activity 재생성, 프로세스 재시작, 재부팅을 차례로 비교합니다. 각 단계를 구분하면 구성 변경 전달과 오래 남은 글꼴 선택을 추적하기 쉽습니다. 다운로드 글꼴은 완료 전후를 구분해 Figma의 목표 결과와 비교합니다.
- OEM 플랫폼의 시스템 글꼴·fallback 변경은 플랫폼에 의존하는 기존 View와 Compose APK에 영향을 줄 수 있습니다. View 위젯 정책만 변경하면 AndroidX 내부 편집기 경로에 같은 정책이 전달되지 않을 수 있습니다. Compose Resolver나 앱 고정 글꼴 정책에 대한 수정은 해당 APK의 번들 버전과 적용 경로를 따로 확인합니다. [One UI 호환성 범위](oem-compatibility.md)

`FontFamily.Resolver`의 공개 `resolve()`는 Compose UI 1.2.0부터 제공합니다. 글꼴 예제는 Lab의 Compose UI·UI Text 1.10.0과 minSdk 26을 기준으로 공개 레퍼런스, AndroidX 1.10.0 소스와 AOSP Android 16 태그를 2026-12-09에 대조했습니다. 신규 예제의 독립 빌드·에뮬레이터·삼성 단말 실행은 미검증입니다.

## 공식 출처

- [Compose TextMeasurer](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextMeasurer)
- [Android PrecomputedText](https://developer.android.com/reference/android/text/PrecomputedText)
- [Android StaticLayout.Builder](https://developer.android.com/reference/android/text/StaticLayout.Builder)
- [Macrobenchmark](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview)

## 변경 이력

- 2026-12-05 · 측정과 Effects 문서의 실험을 캐시·프레임 분석 가이드로 연결했습니다.
- 2026-12-09 · 공개용 브리핑 초안의 글꼴 해석, fallback, 가변 글꼴과 캐시 수명 분석을 기존 성능 문서에 통합했습니다. [Briefing inbox #21](https://github.com/seungwan-woo/compose-text-lab/issues/21)

- 2026-12-31 · [#53](https://github.com/seungwan-woo/compose-text-lab/issues/53)에서 숫자 폭과 합자 설정 발췌를 추가했습니다.
- 2026-12-31 · [#51](https://github.com/seungwan-woo/compose-text-lab/issues/51) 발췌에서 굵기·폭 비교, 두 예제와 측정 한계를 추가했습니다. 전체 원문과 위젯은 미확보입니다.

## 브리핑 시각 자료

[공개 이관 원고 #21](https://github.com/seungwan-woo/compose-text-lab/issues/21) · [편집용 Draw.io](visuals/issue-21.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
