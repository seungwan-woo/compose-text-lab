---
id: effects-motion
title: "Text Effect · TextMotion"
summary: "레이어 이동, Canvas 다시 그리기, 가변 폰트의 호출 횟수와 첫 줄 폭을 비교합니다."
category: effects
language: ko
last_verified: "2027-01-02"
verification:
  source: true
  build: true
  emulator: true
  samsung_device: false
keywords: ["서브픽셀", "isLinearText", "Shadow", "Gradient", "Stroke", "Marquee", "TextMotion", "FrameMetrics", "Perfetto"]
related: ["effects-selection-toolbar", "measurement"]
---

# Text Effect · TextMotion

**Effects** 탭은 위쪽에서 두 렌더러의 결과를 보여주고, 별도 설정 영역에서 효과와 파라미터를 바꿉니다. Motion을 선택하면 Compose의 `TextMotion.Static` / `Animated`를 바꿀 수 있습니다. View 쪽에서는 같은 실험 조건으로 subpixel·linear text·hinting 플래그를 조절합니다.

| 항목 | 구현 및 검증 범위 |
|---|---|
| FX-01 Shadow | 같은 X/Y 오프셋과 블러 반경을 dp로 조절합니다. |
| FX-02 Gradient | 두 엔진에서 물리적 왼쪽→오른쪽 레이아웃 폭을 사용합니다. 문단 방향을 RTL로 바꿔 볼 수 있습니다. 줄별·글리프별 Gradient와 픽셀 일치 검증은 별도 항목입니다. |
| FX-03 Stroke | 공통 두께와 Padding을 바꿔 경계와 잘림을 관찰합니다. |
| FX-04 Fill + Stroke | 한 레이아웃을 활용해 테마의 강조색 외곽선과 본문색 채우기를 두 번에 나눠 그립니다. |
| FX-05 Marquee | 두 엔진에 반복을 설정합니다. 속도·간격·시작 지연은 Compose에서 조절합니다. TextView의 속도·간격·포커스는 플랫폼 정책을 따릅니다. CI는 두 엔진에서 실제 이동을 확인합니다. |
| FX-06 TextMotion | 레이어 이동과 Canvas 다시 그리기를 같은 이동 폭과 시간으로 비교합니다. CI는 Animated 정책·View 플래그, 레이어 이동 중 양쪽 텍스트 레이아웃 유지, Canvas draw 호출을 확인합니다. |
| FX-07 Variable Font | 양쪽에서 같은 Roboto Variable의 `wght` 300→800 및 `wdth` 75→100을 12단계로 재생합니다. CI는 실제 텍스트 레이아웃과 첫 줄 가로 폭이 갱신되는지 검사합니다. |
| FX-08 Frame Timeline | 앱 창 전체의 `FrameMetrics.TOTAL_DURATION`을 수집합니다. 60/120Hz 기기 비교와 UI Thread·RenderThread·GPU 분석에는 별도 단말과 Perfetto가 필요합니다. |
| FX-09 Dark / 시스템 폰트 | 공통 테마·폰트 설정을 효과에 적용할 수 있습니다. One UI 및 FlipFont 경로는 실기기 검증 항목입니다. |
| FX-10 FontScale | 효과에 공통 fontScale을 적용합니다. CI는 다크 테마에서 1.3 배율을 확인합니다. 효과별·배율별 전체 매트릭스는 수동 검증 범위입니다. |

Gradient 기준은 레이아웃의 가로 좌표입니다. Stroke/Shadow는 측정된 폭과 높이 바깥까지 그려질 수 있습니다. 전체 레이어 Blur는 이 실험에서 다루는 그림자와 적용 범위가 다르며 별도의 API 31+ 프로브가 필요합니다.

## 호출 횟수 읽기

1. **Motion → Layer translation** 또는 **Motion → Canvas redraw**를 선택하고 **Run FX sample**을 누릅니다. 두 경로 모두 같은 dx를 사용합니다. 레이어 이동은 Compose `graphicsLayer`와 `View.translationX`를 사용합니다. Canvas 경로는 기존 텍스트 레이아웃을 그리는 위치를 바꾸고 다시 draw를 요청합니다.
2. **Variable font → Run FX sample**은 앱에 포함된 Roboto Variable을 양쪽에 적용합니다. 다른 문자에 필요한 폰트는 플랫폼 fallback을 따릅니다.
3. **Copy FX report**로 호출 횟수와 처음·마지막 첫 줄의 가로 폭, 앱 환경을 JSON으로 복사합니다. Compose의 `measure`는 프로브 Layout Modifier, `textLayouts`는 `onTextLayout`, `composition`은 커밋된 프로브 구성을 셉니다. View의 `measure`는 `onMeasure`, `textLayouts`는 관찰된 `Layout` 인스턴스 교체, `draw`는 `onDraw`입니다. 각 API의 호출 단위가 달라 절대 횟수의 엔진 간 비교에는 주의가 필요합니다.
4. `windowFrames`의 P50/P95는 두 렌더러와 앱 UI를 함께 그린 창의 값입니다. 값은 단말·주사율·에뮬레이터 부하에 따라 달라집니다. 프레임 샘플이 없으면 JSON에 P50/P95가 생략됩니다.

### 기기에서 Frame Timeline 확인

```bash
adb shell dumpsys gfxinfo io.github.seungwanwoo.composetextlab reset
# 단말에서 같은 폭과 fontScale로 실험 실행
adb shell dumpsys gfxinfo io.github.seungwanwoo.composetextlab framestats
```

60Hz와 120Hz에서 동일한 실험을 재생하고 Perfetto의 Frame Timeline에서 앱·디스플레이 프레임, UI Thread 및 RenderThread를 확인할 수 있습니다. 에뮬레이터 CI는 경로·레이아웃 갱신·캡처/JSON 생성 검증을 담당합니다. 픽셀 유사도(MSSIM)와 기기 성능 기준치는 별도의 검증이 필요합니다.

- [Android FrameMetrics](https://developer.android.com/reference/android/view/FrameMetrics)
- [Compose TextMotion](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextMotion)
- [Google Fonts Roboto Variable 원본](https://github.com/google/fonts/tree/main/ofl/roboto) · [APK에 포함된 SIL OFL 라이선스](../app/src/main/assets/licenses/roboto-OFL.txt)

## 서브픽셀 이동과 TextMotion

[#56 실험](briefing-visuals.md#lab-text56) · Effects → FX-06에서 레이어 이동과 Canvas 다시 그리기를 따로 비교합니다. View 예제는 두 플래그를 함께 바꾸므로 원인을 분리하려면 하나씩 바꾼 결과도 기록하세요. 글자 폭이 달라지는 조건은 레이아웃을 다시 계산한 사례와 구분하세요.

### 핵심 개념

Compose의 `TextMotion.Animated`는 움직이는 텍스트의 렌더링에 적합한 설정입니다. 정적인 텍스트와 달리 서브픽셀 위치 변화에 따른 시각적 불연속성을 줄이는 데 목적이 있습니다.

다음 세 가지는 서로 다른 기능입니다.

| 구분 | 역할 |
|---|---|
| TextMotion | 텍스트 렌더링 정책 |
| graphicsLayer | 렌더링 레이어의 변환 |
| fontSize 애니메이션 | 글자 크기 및 텍스트 레이아웃 변경 |

`TextMotion.Animated` 자체가 애니메이션을 실행하거나 모든 레이아웃 연산을 제거하는 것은 아닙니다.

### 렌더링 구조

Compose의 BasicText는 APK의 TextMotion과 레이어 설정을 거칩니다. View는 TextView와 TextPaint를 사용합니다. 두 경로는 플랫폼의 레이아웃·그리기 기능을 공유할 수 있습니다. 아래 그림은 책임 경계를 나타낸 개념도입니다.

```mermaid
flowchart TD
    subgraph APK
        A[Compose BasicText] --> B[TextMotion / Layer]
        C[View application]
    end
    subgraph OS
        D[TextView / TextPaint]
        E[Platform layout / Canvas / Paint]
        F[Native rendering / Skia]
        D --> E
        E --> F
    end
    C --> D
    B --> E
    classDef compose fill:#dbeafe,stroke:#2563eb
    classDef view fill:#fee2e2,stroke:#dc2626
    classDef shared fill:#dcfce7,stroke:#16a34a
    class A,B compose
    class D view
    class E,F shared
```

### Compose와 View API 비교

| 기능 | Compose | Android View |
|---|---|---|
| 움직이는 텍스트 정책 | `TextMotion.Animated` | `Paint` flags 조정 |
| 서브픽셀 설정 | TextMotion 정책 | `isSubpixelText` |
| 선형 텍스트 설정 | TextMotion 정책 | `isLinearText` |
| 위치 변환 | `graphicsLayer` | `translationX/Y` |
| 크기 변경 | `TextStyle.fontSize` | `setTextSize()` |
| 프레임 계측 | Macrobenchmark | Macrobenchmark |

두 API는 일대일로 완전히 동일하지 않습니다. 특히 `TextMotion`의 내부 정책과 View의 개별 Paint flag는 구분해야 합니다.

### 인터랙티브 개념 실험

기본 위치는 10.4px이고 글자 크기는 18 + 보정값입니다. 보정값은 0~10, 간격 1, 초기값 4입니다. 두 행에 정수와 소수 위치를 각각 표시하고 결과를 숫자로도 읽을 수 있게 합니다. 실제 Android의 래스터화나 레이어 이동을 재현하는 실험은 아닙니다. 입력 위치 x는 0~18, 간격은 0.1이다. 정수 모델은 `Math.round(x)`, 서브픽셀 모델은 `x`를 사용한다. 화면에서는 좌표 차이를 12배 확대한다.

### Kotlin 예제

#### Compose

```kotlin
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextMotion
import androidx.compose.ui.unit.sp

@Composable
fun MovingText(
    positionPx: Float,
    animated: Boolean
) {
    BasicText(
        text = "Moving text",
        modifier = Modifier.graphicsLayer {
            translationX = positionPx
        },
        style = TextStyle(
            fontSize = 24.sp,
            textMotion = if (animated) {
                TextMotion.Animated
            } else {
                TextMotion.Static
            }
        )
    )
}
```

#### Android View

```kotlin
import android.content.Context
import android.widget.TextView

fun createMovingText(context: Context): TextView {
    return TextView(context).apply {
        text = "Moving text"
        textSize = 24f
    }
}

fun updateMovingText(
    view: TextView,
    positionPx: Float,
    animated: Boolean
) {
    view.paint.isSubpixelText = animated
    view.paint.isLinearText = animated
    view.translationX = positionPx
    view.invalidate()
}
```

View 예제는 Paint flag를 비교하기 위한 실험 코드이며 Compose 내부 구현의 완전한 복제는 아닙니다.

### OEM 및 기존 3rd-party APK 영향

| OEM 변경 대상 | 기존 View APK | 기존 Compose APK |
|---|---|---|
| TextView 전용 렌더링 정책 | 적용 가능 | 직접 적용되지 않음 |
| Compose TextMotion 구현 | 해당 없음 | 라이브러리 업데이트 필요 |
| 플랫폼 Paint 구현 | 조건부 적용 | 조건부 적용 |
| Native 렌더링 엔진 | 조건부 적용 | 조건부 적용 |

SESL-Compose에서 텍스트 애니메이션 기능을 제공할 때는 위치 변환, 텍스트 레이아웃 변경, 렌더링 정책을 독립적으로 제어하는 것이 좋습니다.

### 회귀 테스트

- 0.1px 단위 이동 시 glyph의 시각적 불연속성 비교
- 60Hz·120Hz 환경의 프레임 시간 비교
- 한글·Arabic·Emoji ZWJ 문자열 비교
- 위치 변환과 fontSize 변경의 레이아웃 비용 분리
- 선택 가능한 텍스트의 hit-test 및 접근성 영역 검증

### 버전 및 공식 출처

| 항목 | 적용 조건 |
|---|---|
| TextMotion | Compose UI Text 1.4.0에서 실험적으로 도입, 1.5.0 계열에서 안정화 |
| View Paint flags | Android API 1부터 제공 |
| BOM | 실제 라이브러리 버전 매핑 확인 필요 |
| minSdk·AGP·Kotlin | 채택한 Compose 릴리스의 요구사항에 종속 |

공식 참조 URL:

- [AndroidX TextMotion](https://developer.android.com/reference/kotlin/androidx/compose/ui/text/style/TextMotion)
- [Android Paint](https://developer.android.com/reference/android/graphics/Paint)
- [Compose graphicsLayer](https://developer.android.com/develop/ui/compose/graphics/draw/modifiers)
- [Compose UI 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-ui)

2027-01-01 편집 검증에서 공식 API와 릴리스 노트를 대조해 원고의 도입 버전을 정정했습니다. 기존 FX-06의 CI 검증과 구분해 위 Kotlin 예제의 빌드, 에뮬레이터 및 삼성 단말 실행은 미검증으로 남깁니다. 레이어만 이동하면 글리프를 매 프레임 다시 그리지 않을 수 있으므로 Canvas 재그리기와 분리해 비교합니다.

2027-01-02 · [#56 원고](https://github.com/seungwan-woo/compose-text-lab/issues/56)의 공개 API를 확인했습니다. 저장소 설정은 BOM 2025.12.00, AGP 8.13.2, Kotlin 2.2.21, minSdk 26, compileSdk 36입니다. 문서 상단의 기존 검증 기록은 이 예제에 적용되지 않습니다. 새 예제의 컴파일·에뮬레이터·삼성 단말 검증은 수행하지 않았습니다.
