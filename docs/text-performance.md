---
id: text-performance
title: "TextMeasurer와 Android 텍스트 성능 계측"
summary: "Compose 레이아웃 캐시와 View 문자 메트릭 사전 계산을 구분하고 프레임과 레이아웃을 각각 계측합니다."
category: performance
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextMeasurer", "StaticLayout", "PrecomputedText", "FrameMetrics", "Perfetto", "Macrobenchmark", "레이아웃 캐시"]
related: ["measurement", "effects-motion", "multilingual-lines"]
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

## 공식 출처

- [Compose TextMeasurer](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextMeasurer)
- [Android PrecomputedText](https://developer.android.com/reference/android/text/PrecomputedText)
- [Android StaticLayout.Builder](https://developer.android.com/reference/android/text/StaticLayout.Builder)
- [Macrobenchmark](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview)

## 변경 이력

- 2026-12-05 · 측정과 Effects 문서의 실험을 캐시·프레임 분석 가이드로 연결했습니다.
