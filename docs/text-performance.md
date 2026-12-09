---
id: text-performance
title: "TextMeasurer와 Android 텍스트 성능 계측"
summary: "Compose와 View의 글꼴 선택·fallback, 캐시 수명과 레이아웃 비용을 구분해 계측합니다."
category: performance
language: ko
created: "2026-12-05"
last_verified: "2026-12-09"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextMeasurer", "StaticLayout", "PrecomputedText", "FrameMetrics", "Perfetto", "Macrobenchmark", "레이아웃 캐시", "FontFamily.Resolver", "Typeface", "glyph fallback", "FontVariation", "글꼴 캐시"]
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

## 브리핑 시각 자료

[공개 이관 원고 #21](https://github.com/seungwan-woo/compose-text-lab/issues/21) · [편집용 Draw.io](visuals/issue-21.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
