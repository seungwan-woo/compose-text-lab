---
id: oem-compatibility
title: "One UI · OEM 텍스트 호환성 매트릭스"
summary: "변경이 적용되는 계층을 기준으로 View·Compose의 APK와 OS 실행 경계를 나누고 기존 앱에 적용되는 조건을 정리합니다."
category: oem
language: ko
created: "2026-11-29"
last_verified: "2026-12-09"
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
    subgraph VIEW["View 경로 — 앱 프로세스"]
        V["APK · AppCompatEditText"]
        T["OS · TextView / EditText"]
        E["OS · Editor 정책"]
        D["OS · DynamicLayout 분기"]
        V --> T
        T --> E
        T --> D
    end
    subgraph PLATFORM["공유 플랫폼 경로"]
        L["OS · StaticLayout / BoringLayout"]
        F["OS · TextPaint / Typeface"]
        I["OS API · InputConnection / IMM"]
        N["네이티브 · Minikin / HarfBuzz / Skia"]
        L --> F --> N
    end
    subgraph COMPOSE["Compose 경로 — 앱 프로세스"]
        C["APK · BasicTextField"]
        S["APK · TextFieldState / Selection"]
        P["APK · AndroidParagraph / TextLayout"]
        C --> S
        C --> P
    end
    T --> L
    D --> F
    E -.-> I
    L --- P
    I -.- S
    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
    class V,C,S,P apk
    class T,E,D view
    class L,F,I,N shared
```

APK에 포함된 AndroidX와 OS가 제공하는 Framework 클래스가 모두 **앱 프로세스** 안에서 실행될 수 있습니다. 순수 Compose 편집기의 일반 경로는 `TextView`와 `Editor`를 거치지 않지만, 텍스트 레이아웃과 IME에서는 플랫폼 API를 사용합니다. 도식은 의존성을 표시합니다. Compose의 실선은 APK 쪽 텍스트 처리에서 OS 레이아웃으로 이어지는 연결이고, 점선은 편집기와 공통 입력 연결 API의 관계입니다. 네이티브 표기는 shaping·그리기에 관여하는 구성 요소를 묶은 것입니다. OS 내부의 단일 호출 순서나 모든 단말의 동일 경로를 뜻하지 않습니다.

`TextView`가 레이아웃을 고르는 책임과 `Editor`의 선택·편집 정책은 별개입니다. Framework 위젯에만 구현한 커서, 드래그, 선택 메뉴 변경은 같은 위젯을 사용하는 기존 APK에 전달될 수 있습니다. 기존 Compose APK가 사용하는 AndroidX 내부 정책을 변경할 때는 일반적으로 라이브러리를 갱신하고 APK를 다시 빌드해야 합니다. `StaticLayout`, `BoringLayout`, `TextPaint`, `Typeface`, Minikin 또는 공통 IME 서비스에서 변경한 경우 양쪽 모두 해당 호출과 설정을 사용하는지 확인합니다. [레이아웃 분기](measurement.md#android-레이아웃-분기) · [편집과 IME](text-input.md) · [툴바 프로세스 경계](selection-toolbar.md#원격-렌더링의-플랫폼-경계)

| 변경 지점 | 같은 View APK | 같은 순수 Compose APK |
| --- | --- | --- |
| `TextView` / `Editor` 전용 커서·선택·메뉴 정책 | 해당 위젯 경로 사용 시 영향 | 해당 위젯 없이 동작하는 경로에는 직접 전달되지 않음 |
| AndroidX 편집 구현 | View 위젯 동작과 별개 | 일반적으로 AndroidX 갱신과 APK 재빌드 필요 |
| `StaticLayout` / `BoringLayout` / `TextPaint` | 해당 플랫폼 구현 사용 시 조건부 | 해당 플랫폼 구현 사용 시 조건부 |
| `Typeface` / Minikin / 공통 IME 인프라 | 글꼴과 연결된 시스템 서비스에 따라 조건부 | 글꼴과 연결된 시스템 서비스에 따라 조건부 |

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
- OS 변경 전후에 동일 APK를 설치하고 SHA-256을 기록합니다. View와 Compose 경로 각각에서 공통 API를 호출하는 지점과 `TextView` / `Editor`를 경유하는 지점을 확인합니다. 재시작·회전·멀티윈도우의 영향도 함께 기록합니다.
- 툴바의 원격 렌더링을 주장하려면 메뉴 캡처와 별도로 시스템 트레이스나 공개 로그에서 해당 실행 경로를 확인합니다.
- 렌더링 비교는 줄 수, 기준선, 시각적 차이와 프레임 측정을 따로 기록합니다.

## 공식 참고

Android 14 AOSP 태그 `android-14.0.0_r1`과 Compose UI Text/Foundation 1.10.0 소스를 2026년 12월 9일 대조했습니다. 공개 AOSP 구조를 기준으로 작성했으며 신규 예제 빌드, 에뮬레이터 실행, One UI 실기기 검증은 수행하지 않았습니다.

- [AOSP TextView · Android 14](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/widget/TextView.java)
- [AOSP Editor · Android 14](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/widget/Editor.java)
- [AndroidX UI Text 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-text-android/1.10.0/ui-text-android-1.10.0-sources.jar)

- [AOSP Minikin 소스](https://android.googlesource.com/platform/frameworks/minikin/+/refs/heads/main/)
- [Android 14 비선형 글자 크기](https://developer.android.com/about/versions/14/features#non-linear-font-scaling)
- [Compose FontFamily](https://developer.android.com/develop/ui/compose/text/fonts)

## 변경 이력

- 2026-11-29 · 공개 근거와 현재 비교 앱의 범위를 정리했습니다.

- 2026-12-09 · APK·OS·네이티브 의존성과 기존 APK에 영향을 주는 변경 위치를 보강했습니다.

## 브리핑 시각 자료

[공개 이관 원고 #15](https://github.com/seungwan-woo/compose-text-lab/issues/15) · [편집용 Draw.io](visuals/issue-15.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
