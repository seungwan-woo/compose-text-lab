---
id: measurement
title: "텍스트 측정과 기준선"
summary: "위젯과 텍스트 레이아웃의 좌표를 구분하고 같은 조건에서 기준선을 비교합니다."
category: measurement
language: ko
created: "2026-11-29"
last_verified: "2026-11-29"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextLayoutResult", "StaticLayout", "BoringLayout", "FontMetrics", "Baseline", "FontScale", "Density", "TextMeasurer", "PrecomputedText"]
related: ["multilingual-lines", "rich-text", "effects-motion", "oem-compatibility", "validation"]
---

# 텍스트 측정과 기준선

같은 문자열과 글자 크기를 써도 레이아웃 폭, 위젯의 패딩, 줄바꿈 정책, 대체 글꼴을 맞춰야 기준선을 비교할 수 있습니다. 먼저 **위젯 좌표에서의 기준선**과 **텍스트 레이아웃 내부 기준선**을 기록하세요.

```mermaid
flowchart LR
    A["문자열 · 글꼴 · 가용 폭"] --> B["Compose TextLayoutResult"]
    A --> C["TextView Layout"]
    B --> D["레이아웃 기준선"]
    C --> D
    D --> E["패딩을 더한 위젯 기준선"]
```

| 항목 | Compose | Android View |
| --- | --- | --- |
| 위젯 크기 | `Modifier.onSizeChanged` | `View.width`, `View.height` |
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

fun reportViewText(view: TextView, report: (Int, Int, Int) -> Unit) {
    view.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ ->
        val layout = view.layout ?: return@addOnLayoutChangeListener
        report(layout.width, layout.lineCount, view.baseline)
    }
}
```

예제는 API 설명을 위한 코드입니다. 앱에 포함된 계측 구현은 [TextProbes.kt](../app/src/main/java/io/github/seungwanwoo/composetextlab/TextProbes.kt)와 [Measurements.kt](../app/src/main/java/io/github/seungwanwoo/composetextlab/Measurements.kt)에서 확인할 수 있습니다.

## 실험과 OEM 검증

1. **Render**에서 같은 가용 폭·패딩·Locale·글꼴을 적용하고 **Show baselines**를 켭니다.
2. **Report**에서 `widgetWidthPx`, `layoutWidthPx`, 줄 수, 첫/마지막 위젯 기준선을 수집합니다.
3. `fontScale` 기본값과 확대 설정에서 반복합니다. Android 14 이상의 비선형 크기 변환을 비교할 때는 크기별 px 값을 따로 기록합니다.
4. 폴더블·멀티윈도우에서는 실제 가용 폭과 구성 변경 시점을 함께 수집합니다. OEM 글꼴이 기존 APK에 적용되는지는 `FontFamily.Default`에 의존하는 앱과 명시적 글꼴을 쓰는 앱에서 따로 검증합니다.

API 설명은 공개 자료 기준입니다. 예제의 독립 빌드와 단말 실행은 미검증입니다. 저장소의 실제 앱 조합과 에뮬레이터 수행 이력은 [발행 및 검증 이력](briefings.md)에서 확인할 수 있습니다.

## 공식 참고

- [Compose TextLayoutResult](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/TextLayoutResult)
- [TextView](https://developer.android.com/reference/android/widget/TextView)
- [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)

## 변경 이력

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.
