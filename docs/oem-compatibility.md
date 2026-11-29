---
id: oem-compatibility
title: "One UI · OEM 텍스트 호환성 매트릭스"
summary: "변경이 적용되는 계층을 기준으로 기존 View 및 Compose APK에서 확인할 호환성 조건을 정리합니다."
category: oem
language: ko
created: "2026-11-29"
last_verified: "2026-11-29"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["One UI", "FlipFont", "Minikin", "ActionMode", "Remote Selection Toolbar", "Accessibility", "Autofill", "IME", "Framework"]
related: ["measurement", "text-input", "selection-toolbar", "effects-selection-toolbar", "effects-motion"]
---

# One UI · OEM 텍스트 호환성 매트릭스

OEM 변경이 기존 앱에 전달될 가능성은 변경 계층에 따라 다릅니다. 공용 시스템 설정이나 플랫폼 서비스에 닿는 앱은 영향을 받을 수 있습니다. View 위젯의 특정 메서드나 스타일만 바꾸면 Compose UI의 해당 기능에 직접 적용되지 않습니다. 아래 매트릭스는 공개 API 구조에 근거한 **정성적 평가**입니다. One UI 실기기나 특정 3rd-party APK를 검증한 기록은 없습니다.

```mermaid
flowchart LR
    A["OEM 변경 지점"] --> B["플랫폼 설정 또는 공용 서비스"]
    A --> C["View 위젯 내부"]
    A --> D["앱의 Compose 코드"]
    B --> E["사용하는 양쪽 앱에 적용 가능"]
    C --> F["View 경로에 직접 적용"]
    D --> G["해당 Compose 코드와 버전에 한정"]
```

| 항목 | View 경로 | 기존 Compose APK | 확인할 근거 |
| --- | --- | --- | --- |
| 시스템 폰트 / FlipFont | 기본 `Typeface` 선택에 영향 가능 | 기본 시스템 계열을 사용하면 가능. 지정한 폰트, 캐시, fallback에 따라 달라짐 | [측정과 기준선](measurement.md) |
| `fontScale` | 시스템 `sp` 변환과 설정 적용 | 시스템 `Density`와 구성을 따르는 텍스트에 적용 가능 | [측정과 기준선](measurement.md) |
| Minikin / Shaping | 플랫폼 shaping 경로에 영향 가능 | 해당 Compose 버전이 공유 shaping 경로를 호출할 때 영향 가능 | [ICU · BiDi](multilingual-lines.md) |
| `TextView` 스타일 | 테마 속성과 위젯 구현에 영향 가능 | Material의 `TextStyle`에는 위젯 스타일이 직접 전달되지 않음 | [효과와 선택 메뉴](effects-selection-toolbar.md) |
| Editor 정책 | 플랫폼 `Editor`를 쓰는 위젯에 적용 가능 | Compose 편집 상태에 직접 전달되지 않음. 공용 IME 경로는 영향 가능 | [텍스트 입력과 IME](text-input.md) |
| 선택 핸들 | 플랫폼 핸들 리소스 변경에 영향 가능 | Compose가 자체 제공하는 핸들에는 위젯 리소스 변경이 직접 전달되지 않음 | [텍스트 선택과 툴바](selection-toolbar.md) |
| 원격 툴바 | 해당 `ActionMode` 및 시스템 경로를 쓰면 영향 가능 | 플랫폼 브리지를 통과하는 버전과 환경에서 가능 | [텍스트 선택과 툴바](selection-toolbar.md) |
| IME 연동 | `InputConnection`, `EditorInfo` 사용 | 플랫폼 IME 연동 가능. 편집기 세션과 조합 처리 차이 확인 | [텍스트 입력과 IME](text-input.md) |
| 접근성 | View 노드와 접근성 서비스 사용 | Compose semantics의 가상 노드가 서비스를 통과할 때 영향 가능 | [Compose Semantics](https://developer.android.com/develop/ui/compose/accessibility/semantics) |
| Autofill 서비스 | 위젯과 서비스가 선언한 입력정보를 처리 | 관련 Compose API와 힌트를 쓰는 APK에서 가능. 서비스별 지원 범위 검증 필요 | [Compose Autofill](https://developer.android.com/develop/ui/compose/text/autofill) |
| `InputFilter` | `Editable`을 사용하는 View 편집기에 적용 | Compose `InputTransformation`에 View 필터가 직접 전달되지 않음 | [텍스트 입력과 IME](text-input.md) |
| 텍스트 레이아웃 캐시 | OEM이 변경한 위젯 경로에서 영향 가능 | Compose 자체 캐시에 직접 전달되지 않음. 하위 플랫폼 처리 비용은 별도로 측정 | [효과와 모션](effects-motion.md) |

## 같은 설정을 관찰하는 최소 예제

두 예제는 각 엔진이 읽는 `fontScale`을 표시합니다. 일치 여부를 보려면 앱과 시스템의 실제 구성 값을 따로 기록하세요. 예제의 독립 빌드와 OEM 배포는 미검증입니다.

```kotlin
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalDensity

@Composable
fun ComposeScaleProbe() {
    Text("fontScale=${LocalDensity.current.fontScale}")
}
```

```kotlin
import android.content.Context
import android.widget.TextView

fun viewScaleProbe(context: Context): TextView =
    TextView(context).apply {
        text = "fontScale=${resources.configuration.fontScale}"
    }
```

## 실기기 검증 기록

검증 시 OS 빌드 ID, One UI 버전, 테스트 APK 버전, AndroidX 버전, 시스템 설정, IME와 재현 데이터를 함께 적습니다. 공개 가능한 합성 입력과 캡처만 저장하세요.

- 기본 폰트와 명시적으로 패키지에 포함한 폰트를 나란히 비교합니다.
- 기설치 APK의 수정 전후 상태를 비교하고, 재시작·회전·멀티윈도우를 다시 검사합니다.
- 툴바의 원격 렌더링을 주장하려면 메뉴 캡처와 별도로 시스템 트레이스나 공개 로그에서 해당 실행 경로를 확인합니다.
- 렌더링 비교는 줄 수, 기준선, 시각적 차이와 프레임 측정을 따로 기록합니다.

## 공식 참고

- [AOSP Minikin 소스](https://android.googlesource.com/platform/frameworks/minikin/+/refs/heads/main/)
- [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)
- [Compose FontFamily](https://developer.android.com/develop/ui/compose/text/fonts)

## 변경 이력

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.
