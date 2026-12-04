---
id: text-accessibility
title: "텍스트 접근성과 편집 의미 정보"
summary: "TalkBack 같은 서비스에 표시 문자열, 레이블, 편집 및 선택 동작이 전달되는 경로를 확인합니다."
category: accessibility
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["TalkBack", "Semantics", "AccessibilityNodeInfo", "EditableText", "InputText", "ACTION_SET_SELECTION", "ACTION_SET_TEXT", "Text Accessibility"]
related: ["selection-toolbar", "text-input", "measurement", "oem-compatibility"]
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
flowchart LR
    A["TextView 또는 EditText"] --> B["View 접근성 노드"]
    C["Compose Text 또는 TextField"] --> D["Semantics 트리"]
    D --> E["Android 접근성 브리지"]
    E --> F["가상 노드"]
    B --> G["TalkBack 같은 접근성 서비스"]
    F --> G
```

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

1. Compose UI 테스트에서 병합 트리와 `useUnmergedTree = true`의 결과를 각각 확인합니다. 기존 편집 동작이 살아 있는지 확인하고, 마스킹 필드의 실제 입력을 로그에 남기지 않습니다.
2. 접근성 서비스가 받은 노드에서 레이블, 편집 가능 여부, 오류 상태, 탐색 순서를 확인합니다. 선택 텍스트의 시작·끝은 같은 원문으로 비교합니다. ZWJ나 결합 문자에서 화면상의 글자 수로 오프셋을 추정하지 않습니다.
3. TalkBack으로 서비스 탐색, 하드웨어 키보드, 편집과 선택, 확대 글꼴과 좁은 창을 확인합니다. 포커스 이동과 음성은 실제 단말에서 따로 기록합니다.
4. 접근성 서비스나 TTS에서 개선하면 두 툴킷의 앱에 모두 전달될 수 있습니다. 다만 누락된 Compose 의미 속성, 편집 동작, 가상 노드 구조는 해당 APK의 AndroidX와 앱 코드에 의존합니다. Framework `TextView` 쪽에만 추가한 보정은 가상 노드에도 적용되는지 별도로 확인합니다.

## 버전과 출처

플랫폼 `labelFor`는 API 17부터, `AccessibilityAction`은 API 21부터 사용 가능합니다. 이 저장소는 `minSdk` 26과 Compose UI/Foundation 1.10.0 조합을 사용합니다. 이 문서에서는 1.10.0의 텍스트 편집 의미 속성 소스를 확인했습니다. API 도입 버전이 다른 기능을 한꺼번에 적용할 때는 각 속성의 별도 도입 버전을 확인하세요. [Compose 접근성 의미 정보](https://developer.android.com/develop/ui/compose/accessibility/semantics) · [Android View 접근성 원칙](https://developer.android.com/guide/topics/ui/accessibility/principles) · [AccessibilityAction](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo.AccessibilityAction) · [Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar)

**검증 범위** · 공개 자료와 소스를 2026년 12월 5일에 확인했습니다. 이 Kotlin 예제의 컴파일, 에뮬레이터의 접근성 동작, TalkBack 또는 One UI 실기기 안내는 실행하지 않았습니다.
