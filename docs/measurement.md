---
id: measurement
title: "텍스트 측정과 기준선"
summary: "DynamicLayout과 두 툴킷의 공유 레이아웃 경로를 구분하고 같은 조건에서 기준선을 비교합니다."
category: measurement
language: ko
created: "2026-11-29"
last_verified: "2026-12-12"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextLayoutResult", "StaticLayout", "BoringLayout", "DynamicLayout", "FontMetrics", "Baseline", "FontScale", "Density", "TextMeasurer", "PrecomputedText", "LineHeightStyle", "PerLine", "setFallbackLineSpacing"]
related: ["multilingual-lines", "rich-text", "effects-motion", "oem-compatibility", "validation"]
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
