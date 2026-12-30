---
id: text-autosize
title: "Text AutoSize와 Android 14 비선형 글자 크기"
summary: "AutoSize의 크기 후보 탐색과 시스템 접근성 배율의 SP 변환을 구분하고 같은 제약에서 최종 크기를 계측합니다."
category: fontscale
language: ko
created: "2026-12-09"
last_verified: "2026-12-30"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TextAutoSize", "StepBased", "TextView", "fontScale", "nonlinear font scaling", "TypedValue", "접근성", "최소 가독성"]
related: ["briefing-visuals", "measurement", "text-performance", "oem-compatibility"]
---

# Text AutoSize와 Android 14 비선형 글자 크기

**AutoSize는 주어진 공간에 들어갈 텍스트 크기를 찾는 레이아웃 정책**입니다. **시스템 글자 크기 설정은 사용자가 읽기 편하도록 SP를 실제 크기로 바꾸는 접근성 정책**입니다. 둘을 함께 사용하면 더 큰 시스템 배율을 설정했는데도 좁은 영역에서 AutoSize가 더 작은 후보를 선택할 수 있습니다. 중요한 정보는 줄바꿈이나 컨테이너 확장으로 읽을 공간을 확보하는 편이 적절합니다.

Android 14(API 34)부터 큰 글자는 작은 글자와 다른 비율로 확대될 수 있습니다. `sp * density * fontScale`로 역산하면 틀릴 수 있습니다. View는 `TypedValue.applyDimension(COMPLEX_UNIT_SP, …)`과 API 34 이상의 `deriveDimension()`를, Compose는 현재 `Density`의 `TextUnit.toPx()`와 `Float.toSp()`를 사용합니다. 같은 글자 크기 설정을 고정 높이·패딩·간격에 기계적으로 적용하지 않습니다. [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)

```mermaid
flowchart TD
    A["타이포그래피 범위와 크기 후보"] --> B["현재 Density로 SP를 px로 변환"]
    S["시스템 글자 크기 설정"] --> B
    B --> C["폭 · 높이 · 줄 수 제약으로 레이아웃"]
    C --> D{"후보가 들어가는가?"}
    D -->|아니오| E["다른 후보를 탐색하거나 컨테이너를 확장"]
    E --> A
    D -->|예| F["최종 크기 · 줄 수 · 기준선 기록"]
```

| 항목 | Compose | Android View |
| --- | --- | --- |
| 크기 범위 | `BasicText(autoSize = TextAutoSize.StepBased(...))` | `setAutoSizeTextTypeUniformWithConfiguration()` |
| 고정 후보 목록 | 사용자 정의 `TextAutoSize`와 `TextAutoSizeLayoutScope.performLayout()` | `setAutoSizeTextTypeUniformWithPresetSizes()` |
| 최종 크기 | `onTextLayout`의 `layoutInput.style.fontSize` | `TextView.textSize`의 px |
| 줄 배치와 오버플로 | `lineCount`, `firstBaseline`, `hasVisualOverflow`, `isLineEllipsized()` | `TextView.layout`의 줄 수·기준선·`getEllipsisCount()` |
| 단위 변환 | 현재 레이아웃의 `Density` | `TypedValue.applyDimension()`, API 34+ `deriveDimension()` |

핀 고정된 Foundation 1.10.0의 `StepBased`와 AOSP Android 16의 View 범위 설정은 최솟값·최댓값·간격을 각각 px로 바꿉니다. 비선형 배율에서는 이렇게 얻은 px 간격이 각 SP 후보를 개별 변환한 간격과 다를 수 있습니다. 후보를 엄밀히 맞추려면 **같은 SP 배열**을 기준으로 View 후보 변환·반올림과 Compose 사용자 정의 탐색을 기록하세요. View는 정수 px를 쓰는 반면 Compose 레이아웃에는 소수 px가 남을 수 있습니다. Foundation 1.10.0의 `StepBased`는 `Ellipsis`로 잘린 후보를 들어가는 크기로 취급하지 않습니다. [Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar) · [AOSP Android 16 TextView](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/core/java/android/widget/TextView.java)

## Kotlin 예제

같은 라벨과 한 줄 제약을 설정합니다. 부모가 View에도 Compose와 동등한 160dp × 48dp의 제약을 제공해야 합니다. 비교할 때는 공통 글꼴·weight·Locale에 더해 양쪽의 위젯 여백과 실제 측정 가능한 영역을 기록하세요.

```kotlin
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.TextAutoSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun ComposeAutoSizeProbe(report: (TextLayoutResult) -> Unit) {
    BasicText(
        "Display settings",
        modifier = Modifier.size(160.dp, 48.dp),
        style = TextStyle(platformStyle = PlatformTextStyle(includeFontPadding = false)),
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
        autoSize = TextAutoSize.StepBased(12.sp, 24.sp, 1.sp),
        onTextLayout = report,
    )
}
```

```kotlin
import android.content.Context
import android.text.TextUtils
import android.util.TypedValue
import android.widget.TextView

fun viewAutoSizeProbe(context: Context): TextView = TextView(context).apply {
    text = "Display settings"
    maxLines = 1
    ellipsize = TextUtils.TruncateAt.END
    includeFontPadding = false
    setPadding(0, 0, 0, 0)
    setAutoSizeTextTypeUniformWithConfiguration(12, 24, 1, TypedValue.COMPLEX_UNIT_SP)
}
```

## 검증과 OEM 범위

- 기본 배율, 130·150·200%에서 폭을 바꾸며 한국어·독일어·아랍어 라벨을 각각 확인합니다. 최종 px, 줄 수, 잘림, 기준선과 프레임 비용을 기록합니다. 기준선은 위젯 좌표인지 레이아웃 좌표인지 구분합니다. [측정 좌표 기준](measurement.md) · [프레임 계측](text-performance.md)
- OEM의 플랫폼 글자 크기 변환이나 View AutoSize 변경은 해당 플랫폼 API를 쓰는 기존 APK에서 관찰할 수 있습니다. Compose의 후보 탐색은 APK에 포함된 Foundation 구현에 의존하므로 적용 AndroidX 버전을 기록합니다. 시스템 폰트 fallback이나 OEM 배율 곡선은 최종 줄 배치에도 영향을 줄 수 있습니다. [One UI 호환성 범위](oem-compatibility.md)
- 플랫폼 View AutoSize는 API 26, Android의 비선형 글자 크기는 API 34부터 적용됩니다. 공식 Compose 레퍼런스는 `TextAutoSize` 타입을 1.8.0, 현재 형태의 `StepBased` 시그니처를 1.10.0으로 표시합니다. 1.8.0 개발 이력의 명칭 변경과 초기 탐색 수정은 릴리스 노트에서 확인할 수 있습니다. Lab의 Compose BOM 2025.12.00은 Foundation과 UI를 1.10.0으로 지정합니다. [TextAutoSize API](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/TextAutoSize) · [Foundation 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-foundation) · [BOM 매핑](https://developer.android.com/develop/ui/compose/bom/bom-mapping)
- 2026-12-09에 공개 레퍼런스, Foundation 1.10.0 소스와 AOSP Android 16 태그를 확인했습니다. 위 예제의 독립 빌드, 에뮬레이터 및 삼성 단말에서의 동작은 미검증입니다.

## 공식 출처

- [Android TextView AutoSize](https://developer.android.com/develop/ui/views/text-and-emoji/autosizing-textview)
- [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)
- [Compose TextAutoSize](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/TextAutoSize)

## 변경 이력

- 2026-12-09 · 공개용 브리핑 초안의 AutoSize 정책과 비선형 단위 변환을 공식 API와 소스로 대조해 정리했습니다. [Briefing inbox #20](https://github.com/seungwan-woo/compose-text-lab/issues/20)

## 브리핑 시각 자료

[공개 이관 원고 #20](https://github.com/seungwan-woo/compose-text-lab/issues/20) · [편집용 Draw.io](visuals/issue-20.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)

## 한 줄 라벨과 최소 가독성

본문과 접근성 안내문은 사용자 글자 크기를 우선하고 줄바꿈과 영역 확장을 허용합니다. 버튼은 영역을 먼저 늘리고 배지·타이머·제한된 Wear OS 영역은 최소 가독성을 보장할 수 있을 때만 자동 축소를 검토합니다. 입력 필드는 크기 유지와 스크롤을 우선합니다.

```mermaid
flowchart TD
subgraph APK["Application APK"]
A["Compose BasicText"]
B["Layout Constraints"]
C["TextAutoSize Policy"]
D["Candidate Font Size"]
E["AndroidX Text Measurement"]
A --> B --> C --> D --> E
E -->|"재측정 필요"| C
X["AppCompat AutoSize"]
end
subgraph OS["Android OS"]
V["TextView"]
P["Platform AutoSize Policy"]
L["Platform Text Layout"]
F["Font Metrics / Shaping"]
R["Canvas / Rendering"]
V --> P --> L
L --> F --> R
end
E --> L
X -.->|"버전별 호환 경로"| V
X -.-> L
classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
class A,B,C,D,E,X apk
class V,P view
class L,F,R shared
```

도식은 정책의 소속을 설명합니다. AppCompat의 실제 위임 경로는 버전별로 확인해야 합니다. OEM이 TextView의 후보 탐색을 바꾸더라도 기존 BasicText가 같은 정책을 쓰게 되지는 않습니다.

### 180dp 라벨 비교

| 조건 | Compose | View |
| --- | --- | --- |
| 사용 공간 | 180dp × 48dp | 부모가 동일 크기로 배치 |
| 후보 | StepBased 12~24sp, 1sp 간격 | API 26 이상에서 같은 범위, 그 미만은 예제의 24sp 유지 |
| 결과 | 선택 크기와 시각적 초과 여부 | 실제 px와 줄 수 |

아래 코드는 별도 파일에서 비교하세요. 두 로그만으로 말줄임 여부를 단정하지 말고 위 표의 줄별 검사도 함께 수행합니다. View에서 post 시점에 layout이 없으면 배치가 끝난 뒤 다시 읽습니다.

```kotlin
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.TextAutoSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun AutoSizeTextSample() {
    BasicText(
        text = "Software update available",
        modifier = Modifier.size(width = 180.dp, height = 48.dp),
        style = TextStyle(fontSize = 24.sp),
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
        autoSize = TextAutoSize.StepBased(
            minFontSize = 12.sp, maxFontSize = 24.sp, stepSize = 1.sp
        ),
        onTextLayout = { result ->
            android.util.Log.d(
                "ComposeAutoSize",
                "fontSize=${result.layoutInput.style.fontSize}, " +
                    "overflow=${result.hasVisualOverflow}"
            )
        }
    )
}
```

```kotlin
import android.content.Context
import android.os.Build
import android.util.TypedValue
import android.widget.TextView
import android.text.TextUtils

fun createAutoSizeTextView(context: Context): TextView {
    return TextView(context).apply {
        text = "Software update available"
        textSize = 24f
        maxLines = 1
        ellipsize = TextUtils.TruncateAt.END
        if (Build.VERSION.SDK_INT >= 26) {
            setAutoSizeTextTypeUniformWithConfiguration(
                12, 24, 1, TypedValue.COMPLEX_UNIT_SP
            )
        }
        post {
            android.util.Log.d(
                "ViewAutoSize",
                "textSizePx=$textSize, " + "lineCount=${layout?.lineCount}"
            )
        }
    }
}
```

[최소 글자 크기 실험](briefing-visuals.md#lab-text49)에서 배율을 올리며 선택 크기와 초과 폭을 확인하세요. 최소 크기에서도 넘치면 문구를 줄이거나 공간을 확장하는 경우와 비교합니다. 실제 단말에서는 180dp의 콘텐츠 영역과 패딩을 맞춘 뒤 배율별 px와 말줄임을 기록하세요.

2026-12-30 · [12월 29일 오후 #49 발췌](https://github.com/seungwan-woo/compose-text-lab/issues/49)를 추가했습니다. [TextAutoSize](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/TextAutoSize)는 1.8.0, 현재 StepBased 시그니처는 1.10.0, [TextView 자동 크기 설정](https://developer.android.com/reference/android/widget/TextView#setAutoSizeTextTypeUniformWithConfiguration(int,int,int,int))은 API 26부터입니다. 기존 Lab의 BOM 2025.12.00과 별개로 이 예제는 컴파일·에뮬레이터·삼성 단말 미검증입니다.
