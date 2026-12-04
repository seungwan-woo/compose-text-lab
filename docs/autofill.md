---
id: autofill
title: "Android Autofill과 Compose 가상 필드"
summary: "Compose semantics와 View Autofill hints의 역할을 비교하고, 서비스·OEM·APK별 검증 범위를 구분합니다."
category: autofill
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["Autofill", "ContentType", "AutofillManager", "ViewStructure", "AutofillId", "Credential Manager", "Samsung Pass"]
related: ["text-input", "oem-compatibility"]
---

# Android Autofill과 Compose 가상 필드

Autofill은 앱이 입력 필드의 의미를 전달하면 시스템이 사용자가 선택한 Autofill 서비스와 연동하는 기능입니다. Compose의 `ContentType`과 View의 hints는 기대하는 데이터의 종류를 나타냅니다. 제공자의 데이터셋과 UI는 기기 설정 및 서비스 구현에 따라 달라집니다.

```mermaid
flowchart LR
    A["Compose ContentType semantics"] --> B["Android 호스트의 가상 Autofill 노드"]
    C["EditText autofill hints"] --> D["ViewStructure"]
    B --> E["Android Autofill Framework"]
    D --> E
    E --> F["선택된 Autofill 서비스"]
    F --> E
    E --> G["채우기와 저장 세션"]
```

| 항목 | Compose | Android View |
| --- | --- | --- |
| 사용자 이름 | `Modifier.semantics { contentType = ContentType.Username }` | `setAutofillHints(View.AUTOFILL_HINT_USERNAME)` |
| 새 비밀번호 | `ContentType.NewPassword` | `androidx.autofill.HintConstants.AUTOFILL_HINT_NEW_PASSWORD` |
| 노드 표현 | Compose 호스트의 가상 노드와 semantics | View 구조와 `AutofillId` |
| 세션 제어 | `LocalAutofillManager.current`의 `commit()`, `cancel()` | 시스템 `AutofillManager.commit()`, `cancel()` |

Credential Manager는 로그인 시 자격 증명을 요청하는 별도 API입니다. Autofill의 필드 힌트만 추가해도 자격 증명 요청에 필요한 앱·서버 통합이 구현되는 것은 아닙니다.

## Kotlin 필드 예제

필드에 실제 자격 증명을 넣거나 로그로 내보내는 부분은 생략합니다. 테스트는 합성 계정과 별도 테스트 서비스로 진행합니다.

```kotlin
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.material3.TextField
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.autofill.ContentType
import androidx.compose.ui.semantics.contentType
import androidx.compose.ui.semantics.semantics

@Composable
fun ComposeUsernameField() {
    TextField(
        state = rememberTextFieldState(),
        modifier = Modifier.semantics { contentType = ContentType.Username }
    )
}
```

```kotlin
import android.content.Context
import android.view.View
import android.widget.EditText

fun viewUsernameField(context: Context) = EditText(context).apply {
    setSingleLine(true)
    importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_YES
    setAutofillHints(View.AUTOFILL_HINT_USERNAME)
}
```

## 검증과 OEM 범위

1. 설정에서 테스트 Autofill 서비스를 선택하고 같은 의미를 선언한 필드에 합성 계정을 채웁니다.
2. 리스트 항목 재사용, 회전 및 멀티윈도우에서 실제로 채워진 필드와 제안 UI 앵커를 확인합니다. 입력값 자체는 수집하지 않습니다.
3. 저장은 폼이 커밋되는 경우와 취소되는 경우를 나눠 관찰합니다. 기기별 제안 표시와 저장 정책을 별도로 기록합니다.
4. Autofill Framework나 서비스 변경이 기존 APK에 전달되려면 앱의 필드 구조 및 힌트가 해당 서비스에서 해석 가능해야 합니다. Compose가 생성하는 semantics와 가상 노드는 APK의 AndroidX 구현에 영향을 받습니다. 제공자 변경만으로 앱에 누락된 필드 유형이 일괄 추가된다고 가정할 수 없습니다. 삼성 제공자의 지원 여부는 해당 단말·OS·서비스 버전에서 검증해야 합니다.

플랫폼 Autofill 및 View hints는 API 26부터 제공됩니다. semantics 기반 Compose Autofill 지원은 Compose UI 1.8 계열에서 확인했습니다. `TextField(state = …)`는 사용 중인 Material3 버전의 오버로드와 함께 확인하세요. 예제는 공식 소스를 확인했으며 독립 빌드, 에뮬레이터, 삼성 단말 실행은 미검증입니다.

## 공식 출처

- [Compose Autofill](https://developer.android.com/develop/ui/compose/text/autofill)
- [Compose UI 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-ui)
- [AndroidX Autofill HintConstants](https://developer.android.com/reference/androidx/autofill/HintConstants)
- [View 앱의 Autofill 통합](https://developer.android.com/identity/autofill/autofill-optimize)
- [Credential Manager 개요](https://developer.android.com/identity/sign-in/credential-manager)

## 변경 이력

- 2026-12-05 · 공개 API 기준으로 View 힌트, Compose 가상 필드, 서비스 검증 범위를 정리했습니다.
