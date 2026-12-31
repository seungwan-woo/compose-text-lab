---
id: measurement
title: "텍스트 측정과 기준선"
summary: "DynamicLayout과 두 툴킷의 공유 레이아웃 경로를 구분하고 같은 조건에서 기준선을 비교합니다."
category: measurement
language: ko
created: "2026-11-29"
last_verified: "2026-12-31"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextLayoutResult", "StaticLayout", "BoringLayout", "DynamicLayout", "FontMetrics", "Baseline", "FontScale", "Density", "TextMeasurer", "PrecomputedText", "LineHeightStyle", "PerLine", "setFallbackLineSpacing", "getBoundingBox", "TextGeometricTransform", "graphicsLayer", "TextOverflow", "말줄임", "Ellipsize", "MiddleEllipsis", "didOverflowHeight", "fillPathForRange", "getSelectionPath"]
related: ["briefing-visuals", "multilingual-lines", "rich-text", "effects-motion", "oem-compatibility", "validation"]
---

# 텍스트 측정과 기준선

같은 문자열과 글자 크기를 써도 레이아웃 폭, 위젯의 패딩, 줄바꿈 정책, 대체 글꼴을 맞춰야 기준선을 비교할 수 있습니다. 먼저 **위젯 좌표에서의 기준선**과 **텍스트 레이아웃 내부 기준선**을 기록하세요.

## Android 레이아웃 분기

```mermaid
flowchart LR
    subgraph VIEW["View 경로"]
        V["APK · AppCompatTextView"]
        T["OS · TextView.makeSingleLayout"]
        D["OS · DynamicLayout"]
        V --> T --> D
    end
    subgraph PLATFORM["OS · 공유 레이아웃 경로"]
        S["StaticLayout"]
        B["BoringLayout"]
        L["Layout / TextPaint"]
        N["네이티브 shaping · 그리기"]
        S --> L
        B --> L
        L --> N
    end
    subgraph COMPOSE["Compose 경로"]
        C["APK · BasicText / BasicTextField"]
        P["APK · MultiParagraph / AndroidParagraph"]
        A["APK · TextLayout"]
        C --> P --> A
    end
    T --> S
    T --> B
    D --> L
    S --- A
    B --- A
    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
    class V,C,P,A apk
    class T,D view
    class S,B,L,N shared
```

Android 14 AOSP `TextView.makeNewLayout()`은 본문 레이아웃을 `makeSingleLayout()`로 만듭니다. `useDynamicLayout()`에 해당하면 `DynamicLayout`을 사용합니다. 그 외에는 `BoringLayout`에 적합한지와 폭·말줄임 조건을 확인하고, 남은 경로는 `StaticLayout`으로 처리합니다. `Editor`는 편집 정책을 담당하며 이 분기의 필수 경유지가 아닙니다.

Compose UI Text 1.10.0의 Android `TextLayout`은 boring metrics가 있고 텍스트가 가용 폭 안에 들어가며 `BaselineShiftSpan`이 없을 때 `BoringLayout`을 선택합니다. 그 외에는 `StaticLayout`을 구성합니다. 도식의 Compose 쪽 선은 이 의존성을 표시합니다. `DynamicLayout`도 공개 Android API입니다. 여기서는 살펴본 Compose 경로에서 그 API를 호출하지 않는다는 의미로 View 쪽에 배치했습니다. [AOSP Android 14 TextView](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/widget/TextView.java) · [AndroidX UI Text 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-text-android/1.10.0/ui-text-android-1.10.0-sources.jar)

| 항목 | Compose | Android View |
| --- | --- | --- |
| 위젯 크기 | `Modifier.onSizeChanged` | `View.width`, `View.height` |
| 레이아웃 종류 | 공개 결과는 `TextLayoutResult`. 내부 클래스는 소스 또는 진단 계측으로 확인 | 배치 후 `TextView.layout?.javaClass?.simpleName` |
| 줄별 시작 오프셋 | `TextLayoutResult.getLineStart(index)` | `Layout.getLineStart(index)` |
| 재측정 요청 | 폭이나 레이아웃에 영향을 주는 상태 변경 | `requestLayout()`과 실제 레이아웃 콜백을 구별해서 기록 |
| 레이아웃 크기 | `TextLayoutResult.size` | `Layout.width`, `Layout.height` |
| 첫 기준선 | `TextLayoutResult.firstBaseline` | `TextView.getBaseline()` |
| 줄별 기준선 | `getLineBaseline(index)` | `Layout.getLineBaseline(index)` |
| 글꼴 여백 | `PlatformTextStyle(includeFontPadding = …)` | `TextView.setIncludeFontPadding()` |
| 미리 측정 | `TextMeasurer` | `StaticLayout.Builder`, `PrecomputedText`를 각 목적에 사용 |

`TextMeasurer`는 입력 제약에 따른 레이아웃 결과를 제공하고, `PrecomputedText`는 설정과 문자열에 대한 문자 메트릭을 사전 계산합니다. 동일한 캐시 구조를 가정하면 성능 비교에 혼선이 생길 수 있습니다.

## 측정 예제

```kotlin
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextLayoutResult

@Composable
fun MeasureComposeText(text: String, onLayout: (TextLayoutResult) -> Unit) {
    Text(text = text, onTextLayout = onLayout)
}
```

```kotlin
import android.widget.TextView

fun reportViewText(view: TextView, report: (String, Int, Int, List<Int>) -> Unit) {
    view.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
        val layout = view.layout ?: return@addOnLayoutChangeListener
        val lineStarts = List(layout.lineCount) { layout.getLineStart(it) }
        report(layout.javaClass.simpleName, layout.width, view.baseline, lineStarts)
    }
}
```

예제는 API 설명을 위한 코드입니다. 앱에 포함된 계측 구현은 [TextProbes.kt](../app/src/main/java/io/github/seungwanwoo/composetextlab/TextProbes.kt)와 [Measurements.kt](../app/src/main/java/io/github/seungwanwoo/composetextlab/Measurements.kt)에서 확인할 수 있습니다.

## 실험과 OEM 검증

1. **Render**에서 같은 가용 폭·패딩·Locale·글꼴을 적용하고 **Show baselines**를 켭니다.
2. **Report**에서 `widgetWidthPx`, `layoutWidthPx`, 줄 수, 첫/마지막 위젯 기준선을 수집합니다.
3. 짧은 단일행, 다국어, 편집 가능한 `Spannable`을 같은 폭(px), 폰트, Locale, `maxLines`, 패딩, 줄간격으로 비교합니다. 줄 수, `lineStart`, 좌표 기준을 명시한 기준선과 View의 실제 Layout 타입을 캡처와 함께 기록합니다.
4. `fontScale` 기본값과 확대 설정에서 반복합니다. Android 14 이상의 비선형 크기 변환을 비교할 때는 크기별 px 값을 따로 기록합니다.
5. 폴더블·멀티윈도우에서는 실제 가용 폭과 구성 변경 시점을 함께 수집합니다. OEM 글꼴이 기존 APK에 적용되는지는 `FontFamily.Default`에 의존하는 앱과 명시적 글꼴을 쓰는 앱에서 따로 검증합니다.

Android 14 AOSP와 Compose UI Text 1.10.0의 Android 구현을 2026년 12월 9일 확인했습니다. 예제의 독립 빌드와 단말 실행은 미검증입니다. 저장소의 실제 앱 조합과 에뮬레이터 수행 이력은 [발행 및 검증 이력](briefings.md)에서 확인할 수 있습니다.

## 다국어 줄 높이와 PerLine

Compose UI 릴리스 노트에서 `LineHeightStyle.Mode.PerLine`의 첫 공개는 **1.13.0-alpha03, 2026-09-09**입니다. 해당 릴리스 노트에는 `compileSdk 37.1` 요구도 함께 기록되어 있습니다. 아래 Compose 예제는 2026-12-02에 나온 안정판 **UI 1.13.1**의 API를 기준으로 합니다. 이 저장소의 디버그 APK 구성은 BOM 2025.12.00과 UI 1.10.0, compileSdk 36이므로 `PerLine`을 참조할 수 없습니다. 새 조합의 BOM, AAR 요구 사항과 Gradle 빌드는 별도 확인이 필요합니다. [Compose UI 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-ui#1.13.0-alpha03)

| 비교 항목 | Android View | Jetpack Compose |
| --- | --- | --- |
| 요청 높이 | `TextView.setLineHeight(px)` (API 28+) | `TextStyle.lineHeight` |
| 줄 사이 여유 | `setLineSpacing(add, mult)` | `lineHeight`와 `LineHeightStyle.Alignment` |
| fallback 글꼴 메트릭 | `setFallbackLineSpacing(true)` (API 28+) | 플랫폼이 전달한 메트릭과 `LineHeightStyle.Mode` |
| 문단 경계 여유 | `includeFontPadding` | `PlatformTextStyle.includeFontPadding`과 `LineHeightStyle.Trim` |
| 계측 | `Layout.getLineTop/Bottom/Baseline` | `TextLayoutResult.getLineTop/Bottom/Baseline` |

`Fixed`, `Minimum`, `Tight`는 문단 첫 줄의 메트릭을 기준으로 계산합니다. `Minimum`은 요청 높이가 첫 줄의 자연 높이보다 작으면 그 줄의 메트릭을 유지합니다. 뒤쪽의 더 큰 줄을 별도로 확장하지는 않습니다. `Fixed`에는 문단 양끝 보정이 있을 수 있고 `Tight`는 그 보정을 생략합니다. `PerLine`은 각 줄에서 전달받은 메트릭을 사용하고, 높이가 요청값 이상이면 유지합니다. AndroidX 1.13.1 소스에는 같은 스타일 런 안에서 `StaticLayout`이 이전 줄의 수정된 메트릭을 넘길 수 있다는 주석이 있습니다. 실제 줄별 독립성과 글리프 클리핑은 계측으로 확인합니다. [공식 API](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/LineHeightStyle.Mode) · [UI Text 1.13.1 소스](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-text-android/1.13.1/ui-text-android-1.13.1-sources.jar)

```mermaid
flowchart LR
    C["Compose Text"] --> M["LineHeightStyle.Mode"]
    M --> F["첫 줄 메트릭"]
    M --> P["줄마다 전달된 메트릭"]
    V["TextView"] --> S["LineSpacing과 fallback 정책"]
    F --> L["줄 상단·하단·기준선"]
    P --> L
    S --> L
```

같은 문단에서 큰 글꼴 범위가 뒤쪽 줄에 오도록 폭을 조절합니다. 명시적 개행이 있는 입력은 문단 경계가 달라질 수 있어 별도 케이스로 유지합니다.

```kotlin
import android.util.Log
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun PerLineProbe(perLine: Boolean) {
    val sample = buildAnnotatedString {
        append("Display settings and text preferences ")
        withStyle(SpanStyle(fontSize = 40.sp)) { append("العربية မြန်မာ") }
        append(" Font settings")
    }
    val mode = if (perLine) LineHeightStyle.Mode.PerLine else LineHeightStyle.Mode.Minimum
    BasicText(
        text = sample,
        modifier = Modifier.width(180.dp),
        style = TextStyle(
            fontSize = 16.sp,
            lineHeight = 24.sp,
            platformStyle = PlatformTextStyle(includeFontPadding = false),
            lineHeightStyle = LineHeightStyle(
                LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None, mode,
            ),
        ),
        onTextLayout = { result ->
            repeat(result.lineCount) { i ->
                Log.d("PerLineProbe", "line=$i start=${result.getLineStart(i)} " +
                    "top=${result.getLineTop(i)} bottom=${result.getLineBottom(i)} " +
                    "baseline=${result.getLineBaseline(i)}")
            }
        },
    )
}
```

```kotlin
import android.content.Context
import android.os.Build
import android.text.SpannableString
import android.text.Spanned
import android.text.style.AbsoluteSizeSpan
import android.util.Log
import android.util.TypedValue
import android.widget.TextView
import kotlin.math.roundToInt

fun createLineProbe(context: Context) = TextView(context).apply {
    val metrics = resources.displayMetrics
    fun px(sp: Float) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sp, metrics).roundToInt()
    val large = "العربية မြန်မာ"
    val sample = SpannableString("Display settings and text preferences $large Font settings")
    val start = sample.indexOf(large)
    sample.setSpan(AbsoluteSizeSpan(px(40f)), start, start + large.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
    text = sample
    textSize = 16f
    includeFontPadding = false
    setPadding(0, 0, 0, 0)
    if (Build.VERSION.SDK_INT >= 28) {
        setFallbackLineSpacing(true)
        setLineHeight(px(24f))
    }
    addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
        layout?.let { result ->
            repeat(result.lineCount) { i ->
                Log.d("ViewLineProbe", "line=$i start=${result.getLineStart(i)} " +
                    "top=${result.getLineTop(i)} bottom=${result.getLineBottom(i)} " +
                    "baseline=${result.getLineBaseline(i)}")
            }
        }
    }
}
```

View에도 같은 180dp 폭과 글꼴 설정을 사용합니다. `setFallbackLineSpacing`은 fallback 글꼴의 메트릭을 줄에 고려하는 플랫폼 정책입니다. OEM이 `TextView` 자체에서 변경한 간격 정책은 해당 View 경로를 쓰는 기존 APK에 적용될 수 있습니다. 공유 레이아웃·글꼴을 변경하면 실제로 그 경로를 사용하는 양쪽 APK에 영향이 갈 수 있습니다. Compose 모드 자체를 적용하려면 해당 AndroidX를 포함해 APK를 다시 빌드해야 합니다. [TextView API](https://developer.android.com/reference/android/widget/TextView) · [OEM 계층과 기존 APK](oem-compatibility.md)

같은 APK 해시로 OS만 바꾼 결과와 AndroidX를 바꿔 다시 빌드한 결과를 구분합니다. 한글·일본어·아랍어·버마어·이모지, 100·150·200% fontScale, 자동 줄바꿈과 고정/가변 높이를 교차 비교합니다. 줄 좌표와 기준선 외에 글리프의 실제 잘림을 스크린샷으로 확인합니다. 2026-12-12에 공식 문서와 UI Text 1.13.1의 구현을 확인했습니다. 이 예제의 Kotlin 빌드, 에뮬레이터 및 삼성 단말 검증은 수행하지 않았습니다. [브라우저 줄 높이 모형](briefing-visuals.md#lab-perline) · [공개 원고 #28](https://github.com/seungwan-woo/compose-text-lab/issues/28)

## 공식 참고

- [Compose TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult)
- [StaticLayout](https://developer.android.com/reference/android/text/StaticLayout) · [BoringLayout](https://developer.android.com/reference/android/text/BoringLayout) · [DynamicLayout](https://developer.android.com/reference/android/text/DynamicLayout)
- [TextView](https://developer.android.com/reference/android/widget/TextView)
- [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)

## 변경 이력

- 2026-12-12 · #28을 반영해 PerLine의 적용 버전, 다국어 계측 및 브라우저 실험을 연결했습니다.

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.

- 2026-12-09 · 두 툴킷의 Layout 선택 지점과 동일 조건에서 비교할 계측값을 보강했습니다.

## 브리핑 시각 자료

[공개 이관 원고 #16](https://github.com/seungwan-woo/compose-text-lab/issues/16) · [편집용 Draw.io](visuals/issue-16.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)

## 문자 상자와 잉크 경계

[원고 #34](https://github.com/seungwan-woo/compose-text-lab/issues/34) · [브라우저 개념 실험](briefing-visuals.md#lab-text34)

2026-12-14 원고의 출처 확인 범위를 기준으로 합니다. 이 절의 두 예제는 별도 파일로 사용하세요. 신규 빌드와 단말 검증은 수행하지 않았습니다.

Widget bounds(패딩 포함), layout bounds(문단 배치), character layout box(UTF-16 offset), glyph ink bounds(글리프 시각 영역), 최종 픽셀 영역(효과/클리핑 포함)은 다른 계약이다. getBoundingBox는 픽셀 외곽선이 아니다. Paint.getTextBounds는 단순 문자열의 경계이며 Spanned 스타일을 반영하지 않는다. 실제 픽셀은 캡처에서 배경과 효과를 고려해 분석한다. 새 range API는 한 줄의 연속 시각 구간별 Rect를 반환하며 BiDi로 분리된 구간을 단일 사각형으로 합치지 않는다. 구버전에서는 getPathForRange 또는 개별 box를 사용하되 동일 결과라고 가정하지 않는다.

| 기능 | View | Compose |
|---|---|---|
| 위젯 크기 | width/height | onSizeChanged |
| 레이아웃 | Layout.width/height | TextLayoutResult.size |
| 기준선 | getLineBaseline | getLineBaseline |
| 문자 영역 | fillCharacterBounds | getBoundingBox |
| 범위 | getSelectionPath | getPathForRange |
| 시각 구간 | 개별 bounds 후 구간 처리 | getBoundingBoxesForRange (1.14.0-alpha03) |
| 좌표 역변환 | getOffsetForHorizontal | getOffsetForPosition |
| ink 추정 | Paint.getTextBounds | 별도 Paint 계측 |
| 최종 픽셀 | 캡처 | 캡처 |

```mermaid
flowchart TD
 subgraph APK["APK"]
 C["BasicText"] --> R["TextLayoutResult"]
 R --> A["Geometry adapter"]
 end
 subgraph OS["OS"]
 V["TextView"] --> L["Layout"]
 L --> P["TextPaint / shaping"]
 end
 C -.-> L
 L --> A
 P --> B["Rendered pixels"]
 A --> D["Geometry-aware comparison"]
 B --> D
 classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
 classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
 classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
 class C,R,A apk
 class V view
 class L,P,B shared
```
책임 경계 개념도이며 실제 호출 스택 아님.

### Compose 예제
```kotlin
import android.util.Log
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.sp

@Composable
fun GeometryProbe(sample: String = "Agj 한글") {
    BasicText(
        text = sample,
        modifier = Modifier.onSizeChanged { Log.d("Geometry", "widget=$it") },
        style = TextStyle(fontSize = 32.sp),
        onTextLayout = { r ->
            Log.d("Geometry", "layout=${r.size}")
            repeat(r.lineCount) { i ->
                Log.d("Geometry", "line=$i baseline=${r.getLineBaseline(i)}")
            }
            sample.indices.forEach { i ->
                Log.d("Geometry", "offset=$i box=${r.getBoundingBox(i)}")
            }
        }
    )
}
```
기존 ComponentActivity.setContent에서 GeometryProbe() 호출. UTF-16 offset이며 grapheme 수가 아니다. 새 alpha API 실험은 별도 빌드 조합에서 r.getBoundingBoxesForRange(0, sample.length) 호출; 기존 BOM에서는 사용하지 않는다.

### View 예제
```kotlin
import android.content.Context
import android.graphics.Rect
import android.os.Build
import android.util.Log
import android.widget.TextView

fun viewGeometryProbe(context: Context, sample: String = "Agj 한글"): TextView =
    TextView(context).apply {
        text = sample
        textSize = 32f
        includeFontPadding = false
        setPadding(0, 0, 0, 0)
        addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
            val r = layout ?: return@addOnLayoutChangeListener
            Log.d("Geometry", "widget=${width}x$height layout=${r.width}x${r.height}")
            repeat(r.lineCount) { i ->
                Log.d("Geometry", "line=$i baseline=${r.getLineBaseline(i)}")
            }
            if (Build.VERSION.SDK_INT >= 34 && sample.isNotEmpty()) {
                val b = FloatArray(sample.length * 4)
                r.fillCharacterBounds(0, sample.length, b, 0)
                Log.d("Geometry", b.contentToString())
            }
            val ink = Rect()
            paint.getTextBounds(sample, 0, sample.length, ink)
            Log.d("Geometry", "paintBounds=$ink")
        }
    }
```
Activity.setContentView(viewGeometryProbe(this)). 고정 합성 문자열만 기록; 실사용 텍스트 로그 금지. Layout local과 widget local을 구분하고 padding, gravity, scroll, transform을 반영한다. Paint bounds는 원점 기준이며 최종 화면 픽셀과 다르다.

### 시각 자료 및 재현
개념 SVG/HTML 모델: fontSize f=20..72px, padding p=0..36px, sample=Agj/WWW/한글, italic boolean. advance=0.65*f*UTF16length, lineHeight=1.3*f, inkWidth=0.87*advance+(italic?0.15*f:0), widgetWidth=advance+2*p+10. SVG에서 회색 widget, 파랑 layout, 초록 character boxes, 주황 ink, 보라 baseline을 그린다. 실제 글꼴 측정이 아니며 고정 계수라 WWW와 Agj 차이를 재현하지 못한다. 추가 도식: 논리 a b c [d e R1 R2] R3 f g → 시각 a b c [d e] R3 [R2 R1] f g. 두 개의 rect를 유지하고 R3를 덮는 단일 union rect를 피한다. Mermaid 원본과 모델 규칙 전달; 별도 SVG/Draw.io 파일 없음.

### OEM / 회귀
TextView 내부 정책 변경은 기존 View APK에 조건부 반영, Compose APK 내부 정책은 앱 업데이트 필요. 공유 Layout, 폰트, shaping 변경은 두 경로에 조건부 영향. 동일 APK/OS 교차 매트릭스로 검증. Padding 0/8/16dp, fontScale 1/1.5/2, italic overhang, fi/ffi, emoji ZWJ, 결합 문자, RTL 혼합, fallback, shadow/stroke, resize, baseline 정렬 전후 pixel diff. BiDi 범위에서 시각 구간 사이의 미선택 문자가 덮이지 않는지 확인. 좌표계 및 범위 종류를 결과 스키마에 명시하고 미측정 값은 null. 접근성 hit target을 ink bounds로 축소하지 않는다.

### 버전
저장소 실제 설정 재조회: BOM 2025.12.00, 기존 UI 1.10.0 기준, AGP 8.13.2, Kotlin/Compose plugin 2.2.21, JVM17, compile/targetSdk36, minSdk26. getBoundingBox 1.0.0, Layout/Paint String getTextBounds API1, fillCharacterBounds API34 가드. 새 getBoundingBoxesForRange 1.14.0-alpha03는 별도 실험이며 BOM/compileSdk/AGP 요구는 미확인. 기존 프로젝트 업그레이드 지시 아님.

### 공식 출처 (2026-12-19 재조회)
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult
- https://developer.android.com/reference/android/text/Layout
- https://developer.android.com/reference/android/graphics/Paint
공식 API를 다시 조회해 `getBoundingBoxesForRange`의 도입 버전을 1.14.0-alpha03으로 정정했습니다. 함수 계약과 기존 `getBoundingBox`, 플랫폼 `Layout`·`Paint` API를 대조했습니다. AndroidX 구현 소스 대조, Kotlin 빌드, 에뮬레이터 및 삼성 단말 검증은 수행하지 않았습니다.

## 가로 배율과 줄바꿈

[원고 #35](https://github.com/seungwan-woo/compose-text-lab/issues/35) · [브라우저 개념 실험](briefing-visuals.md#lab-text35)

2026-12-15 원고의 출처 확인 범위를 기준으로 합니다. 이 절의 두 예제는 별도 파일로 사용하세요. 신규 빌드와 단말 검증은 수행하지 않았습니다.

텍스트 자체의 가로 배율은 측정에 참여하지만 레이어 배율은 측정된 크기를 바꾸지 않는다. 좁은 폭에서 줄바꿈을 바꾸려면 전자, 시각적 확대 애니메이션이면 후자를 고려한다. 글꼴의 wdth 축은 별도 글꼴 디자인 선택이며 기하학적 압축과 동일하지 않다. 접근성 fontScale을 상쇄하기 위한 압축은 피한다.

| 기능 | View | Compose |
|---|---|---|
| 텍스트 가로 배율 | TextView.setTextScaleX (API 1) | TextStyle.textGeometricTransform / TextGeometricTransform(scaleX) (1.0.0) |
| 부분 가로 배율 | ScaleXSpan | SpanStyle.textGeometricTransform |
| 레이어 배율 | View.scaleX (API 11) | Modifier.graphicsLayer |
| 자간 | setLetterSpacing (API 21, em) | letterSpacing (em 또는 sp) |
| 측정 관찰 | Layout.lineCount/getLineEnd | TextLayoutResult.lineCount/getLineEnd |

AOSP main TextView.setTextScaleX는 값 변경 시 TextPaint를 변경하고 기존 Layout이 있으면 nullLayouts/requestLayout/invalidate를 호출한다. Compose 공식 graphicsLayer 문서는 측정 크기 및 배치를 변경하지 않는다고 명시한다. AndroidX 내부 Paint 적용 경로는 원고 작성 시 직접 확인하지 못했으므로 아래는 책임 경계 개념도이다.

```mermaid
flowchart TD
 subgraph APK
 C[Compose TextStyle] --> M[Compose text layout]
 G[graphicsLayer] --> D[Layer transform]
 end
 subgraph OS
 V[TextView.setTextScaleX] --> P[TextPaint / Layout]
 P --> R[Rendering]
 end
 M -.-> P
 M --> D
 D --> R
 classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
 classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
 classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
 class C,M,G,D apk
 class V view
 class P,R shared
```

### Compose 예제
```kotlin
import android.util.Log
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextGeometricTransform
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun ScaleProbe(scale: Float = 0.75f) {
    val sample = "Android text layout comparison"
    Column {
        for (metric in listOf(true, false)) {
            BasicText(
                text = sample,
                modifier = Modifier.width(160.dp).then(
                    if (metric) Modifier else Modifier.graphicsLayer {
                        scaleX = scale
                        transformOrigin = TransformOrigin(0f, 0f)
                    }
                ),
                style = TextStyle(
                    fontSize = 24.sp,
                    textGeometricTransform = TextGeometricTransform(
                        scaleX = if (metric) scale else 1f
                    )
                ),
                onTextLayout = { r ->
                    Log.d("ScaleProbe", "metric=$metric size=${r.size} lines=${r.lineCount} ends=${(0 until r.lineCount).map { r.getLineEnd(it) }}")
                }
            )
        }
    }
}
```
기존 ComponentActivity.setContent에서 ScaleProbe() 호출. 160dp 이상 부모 폭 필요.

### View 예제
```kotlin
import android.content.Context
import android.util.Log
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.roundToInt

fun viewScaleProbe(context: Context, scale: Float = 0.75f): LinearLayout =
    LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        val widthPx = (160 * resources.displayMetrics.density).roundToInt()
        for (metric in listOf(true, false)) {
            val v = TextView(context).apply {
                text = "Android text layout comparison"
                textSize = 24f
                includeFontPadding = false
                setPadding(0, 0, 0, 0)
                textScaleX = if (metric) scale else 1f
                scaleX = if (metric) 1f else scale
                pivotX = 0f
                pivotY = 0f
                addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
                    val r = layout ?: return@addOnLayoutChangeListener
                    Log.d("ScaleProbe", "metric=$metric width=${r.width} lines=${r.lineCount} ends=${(0 until r.lineCount).map { r.getLineEnd(it) }}")
                }
            }
            addView(v, LinearLayout.LayoutParams(widthPx, LinearLayout.LayoutParams.WRAP_CONTENT))
        }
    }
```
Activity.setContentView(viewScaleProbe(this)). 기본 폰트/줄바꿈 정책 차이가 있어 두 Toolkit의 절대 동일성을 주장하지 않는다. 같은 Toolkit 내부의 metric/layer 차이를 우선 검증한다.

### 시각 자료 재현
개념 모델: 고정 폭 160, 문자 advance 20, 문자 12개, 배율 s=0.5..1.5. metric capacity=max(1,floor(160/(20*s))), layer capacity=8; 줄 수=ceil(12/capacity). SVG에서 각 줄을 capacity로 분할, metric은 폭 20*s의 셀, layer는 폭 20의 셀을 배치한 뒤 x축만 s배. 부모 폭 160 고정. s=.75이면 metric 10+2, layer 8+4. 실제 단어 줄바꿈/kerning/BiDi/글꼴 측정 아님. Mermaid 및 재현 규칙 전달, 별도 이미지 파일 없음.

### OEM / 회귀
TextView 전용 정책은 기존 View APK에 조건부 반영, Compose 스타일 정책은 APK 업데이트 필요. 공유 Paint/폰트/렌더러 변경은 두 경로에 조건부 영향. 동일 APK를 OS 전후 비교하고 fontScale 1/1.5/2, 배율 .75/1/1.25, 폭 120/160/240dp, 한글/영어/아랍어/emoji, ellipsis, 선택 및 TalkBack bounds, 부모 clipping과 인접 위젯 겹침을 확인. layer 배율 변경 시 lineCount와 lineEnd 유지 여부, metric 변경 시 재측정과 줄바꿈 변화 여부를 확인. 실제 레이아웃 콜백 횟수는 Perfetto 등으로 측정하고 성능 수치를 추정하지 않는다. 실사용 텍스트 로그 금지.

### 버전
저장소 재조회: BOM 2025.12.00, AGP 8.13.2, Kotlin/Compose plugin 2.2.21, JVM17, minSdk26, compile/targetSdk36. TextGeometricTransform 1.0.0, View textScaleX API1, View scaleX API11. 신규 alpha 불필요. BOM 개별 artifact 매핑 및 실제 의존성 해석 미검증.

### 출처 (2026-12-15 조회)
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextGeometricTransform
- https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextStyle
- https://developer.android.com/reference/kotlin/android/widget/TextView
- https://developer.android.com/develop/ui/compose/graphics/draw/modifiers
- https://android.googlesource.com/platform/frameworks/base/+/main/core/java/android/widget/TextView.java
공식 API와 AOSP main 소스 확인. AndroidX 구현 소스, 최신 릴리스 번호, Kotlin 빌드, 에뮬레이터, 삼성 단말 미검증. 과거 미확보 원문 복원하지 않음.

## 말줄임과 잘라내기

한 줄짜리 파일 이름에서 확장자를 남기려면 중간 말줄임을 시험하세요. 먼저 영역 초과 여부와 말줄임표가 실제로 들어갔는지 따로 기록합니다. Clip은 텍스트가 잘려도 말줄임표를 넣지 않습니다. Visible은 부모가 그리기를 자르거나 이웃 요소가 겹치면 전체가 보이지 않을 수 있습니다.

| 기능 | Compose | TextView |
|---|---|---|
| 끝부분 말줄임 | `TextOverflow.Ellipsis` | `TruncateAt.END` |
| 앞부분 말줄임 | `TextOverflow.StartEllipsis` | `TruncateAt.START` |
| 중간 말줄임 | `TextOverflow.MiddleEllipsis` | `TruncateAt.MIDDLE` |
| 영역 잘림 | `TextOverflow.Clip` | Ellipsize 미설정 및 clipping |
| 영역 밖 표시 | `TextOverflow.Visible` | 부모 clipping 등 별도 제어 |
| 최대 줄 수 | `maxLines` | `setMaxLines()` |
| 줄바꿈 금지 | `softWrap = false` | `setSingleLine(true)` 등 |
| Marquee | `Modifier.basicMarquee()` | `TruncateAt.MARQUEE` |
| Overflow 검사 | `hasVisualOverflow` | `Layout` 및 영역 검사 |
| 말줄임 발생 검사 | `isLineEllipsized()` | `getEllipsisCount()` |
| 말줄임 위치 | 직접 대응 API 제한 | `getEllipsisStart()` |

Android에서 Compose의 `StartEllipsis`, `MiddleEllipsis`는 단일 행을 대상으로 지원되며, 다중 행에서는 Clip으로 대체됩니다. `TextView` 역시 두 줄 이상으로 maxLines를 지정하면 END와 MARQUEE만 지원합니다. 이 설정만으로 스크롤이 시작되지는 않습니다.

**API 이름이 대응한다고 해서 실제 동작까지 동일하다는 의미는 아닙니다.** 특히 `softWrap = false`와 `setSingleLine(true)`는 개행 처리와 수평 스크롤 측면에서 차이가 있습니다.

### APK와 OS의 책임

```mermaid
flowchart TD
    subgraph APK["Application APK"]
        A["Compose BasicText"]
        B["Constraints / maxLines / softWrap"]
        C["TextOverflow policy"]
        D["AndroidParagraph / TextLayout"]
        A --> B --> C --> D
        M["basicMarquee modifier"]
        A -.-> M
    end

    subgraph OS["Android OS"]
        V["TextView"]
        P["Ellipsize / maxLines policy"]
        L["StaticLayout / BoringLayout"]
        F["Font metrics / shaping"]
        R["Canvas / rendering"]
        V --> P --> L
        L --> F --> R
        T["TextView Marquee"]
        V -.-> T
    end

    D -->|"플랫폼 및 버전별 경로"| L
    M -.-> R
    T -.-> R

    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef platform fill:#dcfce7,stroke:#16a34a,color:#052e16
    class A,B,C,D,M apk
    class V,P,T view
    class L,F,R platform
```

이 다이어그램은 논리적인 책임 분리를 표현합니다. AndroidX 및 AOSP 버전별 정확한 호출 스택은 이번 회차에서 소스 재검증을 완료하지 못했습니다.

OEM이 TextView 기본값이나 Marquee 처리를 바꾸면 해당 경로를 이용하는 기존 View APK에 영향을 줄 수 있습니다. Compose 정책은 앱에 포함되므로 정책 변경에는 APK 갱신이 필요합니다. 공유 글꼴이나 플랫폼 측정이 달라지면 같은 APK에서도 양쪽 생략 위치가 달라질 수 있습니다.

[다섯 가지 표시 방식 비교](briefing-visuals.md#lab-text45)에서 폭과 정책을 바꿔 보세요. [기존 앱의 Overflow 캡처](https://seungwan-woo.github.io/compose-text-lab/lab/index.html#overflow)는 Clip과 끝 말줄임 비교용입니다.

### Compose 예제

```kotlin
import android.util.Log
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun OverflowSample() {
    val content = "Samsung One UI Toolkit"

    val modes = listOf(
        TextOverflow.Clip,
        TextOverflow.Ellipsis,
        TextOverflow.StartEllipsis,
        TextOverflow.MiddleEllipsis,
        TextOverflow.Visible
    )

    Column {
        modes.forEach { mode ->
            BasicText(
                text = content,
                modifier = Modifier.width(140.dp),
                style = TextStyle(fontSize = 18.sp),
                maxLines = 1,
                overflow = mode,
                onTextLayout = { result ->
                    Log.d(
                        "ComposeOverflow",
                        "mode=$mode " +
                        "overflow=${result.hasVisualOverflow} " +
                        "ellipsized=${result.isLineEllipsized(0)}"
                    )
                }
            )
        }
    }
}
```

### View 예제

```kotlin
import android.content.Context
import android.text.TextUtils
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.roundToInt

fun createOverflowSample(
    context: Context
): LinearLayout {

    val container = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
    }

    val widthPx = (
        140 * context.resources.displayMetrics.density
    ).roundToInt()

    val modes = listOf(
        null,
        TextUtils.TruncateAt.END,
        TextUtils.TruncateAt.START,
        TextUtils.TruncateAt.MIDDLE
    )

    modes.forEach { mode ->
        val label = TextView(context).apply {
            text = "Samsung One UI Toolkit"
            textSize = 18f
            maxLines = 1
            ellipsize = mode
            includeFontPadding = false
        }

        container.addView(
            label,
            LinearLayout.LayoutParams(
                widthPx,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )

        label.post {
            label.layout?.let { result ->
                if (result.lineCount > 0) {
                    android.util.Log.d(
                        "ViewOverflow",
                        "mode=$mode " +
                        "start=${result.getEllipsisStart(0)} " +
                        "count=${result.getEllipsisCount(0)}"
                    )
                }
            }
        }
    }

    return container
}
```

View 예제에는 `Visible`을 포함하지 않았습니다. TextView에서 부모의 clipping을 해제하는 것만으로 Compose의 `TextOverflow.Visible`과 동일한 동작이 보장되지는 않기 때문입니다.

두 예제 모두 실제 Kotlin 빌드 및 실행은 미검증 상태입니다.

### 버전과 검증 범위

| 항목 | 조건 |
|---|---|
| Compose `Clip`, `Ellipsis` | UI 1.0.0 |
| Compose `Visible` | UI 1.0.0 |
| `StartEllipsis`, `MiddleEllipsis` | UI 1.8.0 |
| 예제 의존성 후보 | `foundation:1.8.0` |
| BOM 후보 | 2025.04.01 |
| View `TextView.setEllipsize()` | API 1 |
| View `TextUtils.TruncateAt` | API 1 |
| compileSdk / AGP / Kotlin | AAR metadata 및 Compiler 조합 검증 필요 |

최신 안정 버전 전체와 BOM의 정확한 매핑은 이번 회차에서 확정하지 않았습니다. 위 BOM은 적용 후보이며 검증된 빌드 환경으로 표시하지 않습니다.

기존 앱 설정은 0.2.0, minSdk 26, compileSdk·targetSdk 36, Compose BOM 2025.12.00입니다. 위 두 예제의 새 빌드, 에뮬레이터 및 삼성 단말 검증은 미수행입니다.

### 회귀 검사

- 합성 문구로 140dp·18sp에서 시작해 실제 콘텐츠 폭, 글꼴, padding과 fontScale을 맞춥니다. View의 post 시점에 layout이 없다면 레이아웃 완료 후 읽습니다.
- 폭을 늘려 모두 들어가는 경우와 줄여서 넘치는 경우를 비교합니다. View의 getEllipsisStart는 줄 시작 기준이므로 전체 오프셋은 getLineStart를 더해 구합니다. 생략 개수가 0이면 위치를 해석하지 않습니다.
- maxLines를 1에서 2로 바꾸고 명시적 개행, RTL, 이모지, 큰 글꼴에서 앞·중간 말줄임의 대체 동작과 주변 요소 겹침을 점검합니다.

2026-12-28 · [#45 부분 원고](https://github.com/seungwan-woo/compose-text-lab/issues/45)의 1~7절을 통합했습니다. 전체 원문과 원본 위젯은 미확보입니다. Visible은 공식 API의 1.0.0 표기로 정정했습니다.

[TextOverflow](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextOverflow) · [TextView](https://developer.android.com/reference/android/widget/TextView) · [Layout](https://developer.android.com/reference/android/text/Layout) · [TextUtils.TruncateAt](https://developer.android.com/reference/android/text/TextUtils.TruncateAt) · [TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult)

### 말줄임 회귀 지표

2026-12-30 · #45의 8·9절 발췌를 반영했습니다. 본문은 영역 확장과 줄바꿈, 제목은 여러 줄을 먼저 검토하세요. 버튼은 폭을 늘리기 어려울 때만 자동 축소를 검토하고 고정 위젯에서는 최소 가독성을 지킵니다. 접근성 안내는 사용자 글자 크기를 우선합니다. 화면 차이가 작아도 파일 확장자나 금액 단위가 사라지면 검토 대상으로 남깁니다.

| 확인 항목 | 관찰 방법 |
| --- | --- |
| 영역 초과 | Compose에서 didOverflowWidth와 didOverflowHeight를 분리해 기록 |
| 실제 생략 | Compose의 isLineEllipsized와 View의 getEllipsisCount를 줄마다 비교하고 View의 getEllipsisStart로 위치 확인 |
| 정보 전달 | 접근성 노드와 실제 낭독에 중요한 정보가 남는지 별도 확인 |
| 비용 | 폭을 반복해서 바꿀 때 레이아웃 시간과 측정 횟수를 기록 |

[TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult) · [Layout](https://developer.android.com/reference/android/text/Layout). 위 항목은 시험 계획이며 실측값은 없습니다.

## 선택 범위의 윤곽

2026-12-31 · [#41 영문 보충 자료](https://github.com/seungwan-woo/compose-text-lab/issues/41)를 편집했습니다. 12월 22~23일 원래 브리핑과 위젯은 미확보입니다.

여러 줄에 걸친 선택 영역을 둥글게 강조하려면 먼저 같은 줄에서 떨어진 구간을 보존하세요. 모든 상자를 하나의 사각형으로 감싸면 양방향 텍스트에서 선택하지 않은 문자까지 칠할 수 있습니다.

```mermaid
flowchart LR
  R[Logical text range] --> C[Compose TextLayoutResult]
  R --> V[View Layout]
  C --> P[getPathForRange]
  C --> F[fillPathForRange: radius and mergeLines]
  V --> S[getSelectionPath]
  P --> G[Layout-local drawing geometry]
  F --> G
  S --> G
```

| 목적 | Compose UI Text | Android View |
|---|---|---|
| 기본 강조 경로 | getPathForRange | Layout.getSelectionPath, API 1. 시작과 끝이 같으면 빈 경로 |
| 모서리와 줄 연결 | 1.14.0-alpha03의 fillPathForRange에서 cornerRadius, mergeLines 지정 | 같은 옵션이 없어 별도 그리기 정책 필요 |

```kotlin
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.text.TextLayoutResult

fun plainRangePath(layout: TextLayoutResult, start: Int, end: Int): Path =
    layout.getPathForRange(start, end)

// Requires Compose UI Text 1.14.0-alpha03 or a compatible later API.
fun roundedRangePath(
    layout: TextLayoutResult,
    start: Int,
    end: Int,
    radiusPx: Float,
    mergeLines: Boolean,
): Path = Path().also { target ->
    layout.fillPathForRange(start, end, target,
        CornerRadius(radiusPx), mergeLines)
}

fun viewRangePath(layout: android.text.Layout, start: Int, end: Int) =
    android.graphics.Path().also { layout.getSelectionPath(start, end, it) }
```

[모서리 실험](briefing-visuals.md#lab-text41)에서 먼저 반경을 0으로 놓고 병합을 끄세요. 반경을 키우면 각 상자의 모서리가 따로 보입니다. 병합을 켜면 수평으로 겹치고 수직으로 맞닿은 연속 줄의 바깥 윤곽과 안쪽 꺾임을 둥글게 처리합니다. 같은 줄의 떨어진 두 구간은 그대로입니다.

실제 테스트에서는 동일 문자열·폰트·폭을 고정하고 빈 범위, 줄바꿈, RTL 혼합 구간을 비교하세요. 레이아웃 원점 이동은 한 번만 적용합니다. 강조 경로를 바꿔도 선택 핸들, 입력 판정과 접근성 동작은 각각 검증해야 합니다. OEM의 TextView 그리기 수정만으로 기존 APK에 포함된 Compose 라이브러리의 호출 코드가 바뀌지는 않습니다.

[TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult) · [Layout](https://developer.android.com/reference/android/text/Layout) · 2026-12-31 API 문서 확인. 알파 예제는 별도 호환 의존성이 필요하며 Kotlin 빌드와 단말 검증은 미실행입니다.
