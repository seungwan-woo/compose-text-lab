---
id: text-accessibility
title: "텍스트 접근성과 편집 의미 정보"
summary: "TalkBack 같은 서비스에 표시 문자열, 레이블, 편집 및 선택 동작이 전달되는 경로를 확인합니다."
category: accessibility
language: ko
created: "2026-12-05"
last_verified: "2026-12-09"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TalkBack", "Semantics", "AccessibilityNodeInfo", "EditableText", "InputText", "ACTION_SET_SELECTION", "ACTION_SET_TEXT", "Text Accessibility"]
related: ["selection-toolbar", "text-input", "measurement", "oem-compatibility", "rich-text"]
---

# 텍스트 접근성과 편집 의미 정보

화면에서 같은 글자를 그려도 읽기 순서, 레이블, 선택 범위와 동작은 달라질 수 있습니다. 스크린샷과 텍스트 측정은 시각 값입니다. 서비스가 읽는 값은 접근성 노드의 속성과 동작을 확인해야 합니다. TalkBack 음성은 시스템 Locale, TTS, 서비스 버전과 접근성 설정에도 영향을 받습니다.

| 비교 항목 | Android View | Jetpack Compose |
| --- | --- | --- |
| 표시 텍스트 | `TextView`가 노드의 텍스트를 노출 | `Text`가 `SemanticsProperties.Text`를 제공 |
| 편집 필드 | `EditText`의 편집 상태, SDK의 텍스트 변경·선택 동작 | `BasicTextField` 등이 `EditableText`, 선택 범위와 지원 동작을 노출 |
| 필드 이름 | 레이블 View의 `labelFor`, 적절한 힌트 | Material `TextField`의 `label` 슬롯, 커스텀 필드는 의미 정보와 접근성 트리 확인 |
| 오류 | `EditText.setError()`, 필요 시 보이는 오류 문구 | Material `isError`와 오류 설명을 제공하는 `Modifier.semantics { error(...) }` |
| 탐색 그룹 | 뷰 계층과 `AccessibilityNodeProvider` | 의미 트리 병합 및 안드로이드 뷰 브리지 |
| 선택·텍스트 변경 | `AccessibilityNodeInfo`의 `ACTION_SET_SELECTION`, `ACTION_SET_TEXT` | 위젯과 상태가 제공하는 `setSelection`, `setText` 동작을 브리지가 내보냄 |

```mermaid
flowchart TD
    V["TextView / EditText View 노드"] --> N["AccessibilityNodeInfo"]
    C["Compose Text / BasicTextField"] --> S["Semantics 트리"]
    S --> B["Compose 접근성 브리지"]
    B --> G["가상 AccessibilityNodeInfo"]
    N --> F["Android 접근성 Framework"]
    G --> F
    F --> T["TalkBack 같은 접근성 서비스"]
    T -.->|동작 요청| F
    F -.->|가상 노드 동작 전달| B
```

Compose의 `LayoutNode` 또는 Semantics 노드마다 실제 자식 `View`가 생기는 구조는 아닙니다. UI 1.10.0의 Android 브리지는 호스트 View의 `AccessibilityNodeProvider`를 통해 가상 노드 정보를 만들고, 플랫폼의 `ACTION_SET_TEXT`와 `ACTION_SET_SELECTION`을 대응하는 Semantics 동작으로 연결합니다. 실제 노드에 노출되는 동작은 편집 가능 여부와 해당 속성·동작의 가용성에 따릅니다. [AccessibilityNodeInfo](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo) · [AccessibilityNodeProvider](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeProvider) · [AndroidX UI 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/ui/ui-android/1.10.0/ui-android-1.10.0-sources.jar)

## 레이블과 오류 예제

같은 이름과 오류 문구로 편집 가능한 필드를 비교합니다. 예제에 사용한 문자열은 합성 값입니다. 필드 내용 전체를 `contentDescription`으로 다시 적으면 기존 편집 텍스트·동작과 중복 안내가 생길 수 있습니다. 레이블은 컨트롤의 역할을 설명하고, 위젯이 원래 제공하는 편집 의미 정보는 유지합니다.

**Compose**

```kotlin
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.error
import androidx.compose.ui.semantics.semantics

@Composable
fun RecordNameField(value: String, onChange: (String) -> Unit, invalid: Boolean) {
    TextField(
        value = value,
        onValueChange = onChange,
        label = { Text("샘플 이름") },
        isError = invalid,
        supportingText = { if (invalid) Text("이름을 입력하세요") },
        modifier = Modifier.semantics {
            if (invalid) error("이름을 입력하세요")
        },
    )
}
```

**Android View**

```kotlin
import android.content.Context
import android.view.View
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView

fun recordNameField(context: Context, invalid: Boolean): LinearLayout {
    val editor = EditText(context).apply {
        id = View.generateViewId()
        if (invalid) error = "이름을 입력하세요"
    }
    return LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        addView(TextView(context).apply {
            text = "샘플 이름"
            labelFor = editor.id
        })
        addView(editor)
    }
}
```

## 트리와 단말 검증 절차

1. Compose UI 테스트에서 병합 트리와 `useUnmergedTree = true`의 결과를 각각 확인합니다. 편집기에 `clearAndSetSemantics`를 적용하면 기존 편집 속성이나 동작이 사라질 수 있습니다. 변경 전후에 `SetText`와 `SetSelection`이 유지되는지 확인하고 마스킹 필드의 실제 입력은 로그에 남기지 않습니다. [Compose Semantics 병합과 삭제](https://developer.android.com/develop/ui/compose/accessibility/merging-clearing)
2. 접근성 서비스가 받은 노드에서 레이블, 편집 가능 여부, 오류 상태, 탐색 순서를 확인합니다. 선택 텍스트의 시작·끝은 같은 원문으로 비교합니다. ZWJ나 결합 문자에서 화면상의 글자 수로 오프셋을 추정하지 않습니다.
3. TalkBack으로 서비스 탐색, 하드웨어 키보드, 편집과 선택, 확대 글꼴과 좁은 창을 확인합니다. 포커스 이동과 음성은 실제 단말에서 따로 기록합니다.
4. 접근성 서비스나 TTS에서 개선하면 두 툴킷의 앱에 모두 전달될 수 있습니다. 다만 누락된 Compose 의미 속성, 편집 동작, 가상 노드 구조는 해당 APK의 AndroidX와 앱 코드에 의존합니다. Framework `TextView` 쪽에만 추가한 보정은 가상 노드에도 적용되는지 별도로 확인합니다.

시각 비교와 함께 **Semantic Diff**를 기록합니다. 같은 합성 입력에 대해 Compose 병합·비병합 트리, 플랫폼 노드, 실제 서비스의 탐색과 동작을 각각 수집합니다. 엔진별 내부 노드 ID는 안정적인 비교 기준에서 제외하고, 역할과 테스트 레이블을 기준으로 텍스트·선택 범위·지원 동작·오류·탐색 순서를 비교합니다. AndroidX 접근성 브리지의 변경은 일반적으로 APK를 갱신해야 적용되며, 플랫폼 서비스 변경은 기존 APK가 제공하는 노드 계약 범위에서 영향을 줄 수 있습니다.

인라인 링크는 일반 본문과 분리해 TalkBack 탐색과 활성화, 키보드 포커스, 링크별 콜백 횟수를 비교합니다. [링크 상태와 이벤트 계약](rich-text.md#인라인-링크-상태와-이벤트-계약)

## 버전과 출처

플랫폼 `labelFor`는 API 17부터, `AccessibilityAction`은 API 21부터 사용 가능합니다. 이 저장소는 `minSdk` 26과 Compose UI/Foundation 1.10.0 조합을 사용합니다. 이 문서에서는 1.10.0의 텍스트 편집 의미 속성 소스를 확인했습니다. API 도입 버전이 다른 기능을 한꺼번에 적용할 때는 각 속성의 별도 도입 버전을 확인하세요. [Compose 접근성 의미 정보](https://developer.android.com/develop/ui/compose/accessibility/semantics) · [Android View 접근성 원칙](https://developer.android.com/guide/topics/ui/accessibility/principles) · [AccessibilityAction](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo.AccessibilityAction) · [Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

**검증 범위** · 공개 자료와 소스를 2026년 12월 9일에 대조했습니다. 이 Kotlin 예제의 컴파일, 에뮬레이터의 접근성 동작, TalkBack 또는 One UI 실기기 안내는 실행하지 않았습니다.

## 변경 이력

- 2026-12-09 · 플랫폼 가상 노드의 생성·동작 전달과 Semantic Diff의 회귀 검증 항목을 보강했습니다.

## 브리핑 시각 자료

[공개 이관 원고 #19](https://github.com/seungwan-woo/compose-text-lab/issues/19) · [편집용 Draw.io](visuals/issue-19.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
