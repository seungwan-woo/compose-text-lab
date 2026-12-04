---
id: selection-toolbar
title: "텍스트 선택과 플로팅 툴바"
summary: "선택 메뉴와 Magnifier를 비교하고 플랫폼 ActionMode에서 원격 렌더링을 판별하는 기준을 정리합니다."
category: selection
language: ko
last_verified: "2026-12-05"
verification:
  source: true
  build: true
  emulator: true
  samsung_device: false
keywords: ["SelectionContainer", "ActionMode", "Remote Selection Toolbar", "ContextMenu", "Clipboard", "Magnifier", "RemoteFloatingToolbarPopup"]
related: ["text-input", "oem-compatibility", "text-services"]
---

# Text Selection & Floating Toolbar

ANDROID TEXT ENGINEERING · 04 · 2026.11.23

**Compose Text Context Menu vs View ActionMode**

Compose와 View는 기본 선택 메뉴를 제공하지만, 선택 상태를 관리하고 메뉴를 구성하는 API가 다릅니다. 이 앱은 Android 17 · API 37.2에서 화면과 공개 API로 관찰한 결과를 비교합니다. [선택 메뉴 캡처](https://seungwan-woo.github.io/compose-text-lab/lab/#captures)

## API 대응과 구현 범위

| 기능 | Android View | Jetpack Compose | 현재 앱 |
| --- | --- | --- | --- |
| 읽기 전용 선택 | `setTextIsSelectable(true)` | `SelectionContainer` | 둘 다 구현 |
| 편집과 선택 범위 | `EditText.selectionStart` / `selectionEnd` | `BasicTextField`의 `TextFieldValue.selection` 또는 `TextFieldState.selection` | 현재 앱은 `TextFieldValue`를 쓰고 양쪽 편집기의 선택 이벤트를 기록 |
| 클립보드 | `android.content.ClipboardManager` | `LocalClipboard`, `ClipEntry` | 선택 메뉴는 각 엔진에 맡김. 별도 전체 복사 버튼과 선택 복사·붙여넣기 왕복 검증은 없음 |
| 메뉴 항목 확장 | `ActionMode.Callback` | `appendTextContextMenuComponents`, `filterTextContextMenuComponents` | View에서 `Lab: log selection`을 추가하고 콜백을 기록. Compose는 기본 메뉴 사용 |
| 메뉴 Provider | 플랫폼 `ActionMode` | `TextContextMenuProvider` | Compose 커스텀 Provider 없음 |
| 메뉴 앵커 | `ActionMode.Callback2.onGetContentRect()` | Compose 선택 레이아웃과 메뉴 Provider | 두 엔진의 앵커 좌표는 계측하지 않음 |

View의 메뉴 확장은 [SelectionProbes.kt](../app/src/main/java/io/github/seungwanwoo/composetextlab/SelectionProbes.kt)의 `LabActionMode`에서 확인할 수 있습니다. 읽기 전용 Compose `SelectionContainer`의 선택 오프셋은 현재 앱이 로그로 노출하지 않습니다. `Report` 탭의 JSON 복사는 별도 기능이며, 선택 텍스트 복사를 검증하지는 않습니다.

## 처리 경로와 원격 툴바

```mermaid
flowchart TD
    A["길게 누르기 또는 마우스 선택"] --> B["TextView / EditText"]
    A --> C["Compose Text / BasicTextField"]
    B --> D["View 선택 상태와 ActionMode"]
    C --> E["Compose 선택 상태와 Text Context Menu"]
    D --> F["플랫폼 툴바"]
    E -->|플랫폼 브리지 사용 시| F
    E -->|Compose 메뉴 Provider 사용 시| G["Compose 메뉴 UI"]
    F --> H["Framework / OEM 경로"]
    H --> I["로컬 또는 원격 렌더링"]
```

AOSP의 원격 경로는 선택과 메뉴 요청을 앱 쪽에서 처리하고 툴바 렌더링에는 시스템이 참여하는 구조입니다. 위 그림은 가능한 경로를 설명합니다. 메뉴 모양, 항목, 앱의 `ActionMode` 로그만으로 실제 로컬·원격 경로를 판별할 수 없습니다. One UI에서 이를 확인하려면 OS 빌드에 맞는 Framework 로그나 트레이스가 필요합니다.

## 원격 렌더링의 플랫폼 경계

공개 Android 14 AOSP 태그에서 `FloatingToolbar`는 팝업 구현을 선택합니다. 원격 구현인 `RemoteFloatingToolbarPopup`은 `SelectionToolbarManager.showToolbar()`로 정보와 콜백을 넘기고, 콜백이 반환한 `SurfacePackage`를 앱의 `SurfaceView`에 붙입니다. 이 브랜치의 매니저에는 `remote_selection_toolbar_enabled`를 읽는 분기도 있습니다. 이 내용은 공개 Android 14 소스의 구조입니다. Android 17이나 One UI의 실제 정책과 제공 여부는 대상 빌드에서 확인해야 합니다. [Android 14 팝업 구현](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/com/android/internal/widget/floatingtoolbar/RemoteFloatingToolbarPopup.java) · [Android 14 매니저](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/view/selectiontoolbar/SelectionToolbarManager.java)

OEM이 팝업 렌더링 또는 플랫폼의 앵커 배치를 수정하면 그 팝업 경로를 쓰는 기존 APK에도 적용될 수 있습니다. 반면 AndroidX가 직접 구성하는 메뉴, 선택 범위와 핸들, 앱 전용 UI는 각각의 구현 계층에서 확인해야 합니다. `PROCESS_TEXT` 메뉴 유무와 원격 팝업 채택 여부도 별도입니다. 제품 코드에서는 공식 `ActionMode` 및 Compose 메뉴 API만 사용합니다. 내부 서비스와 숨겨진 설정은 배포 앱의 호환성 계약으로 간주할 수 없습니다.

## Magnifier

Magnifier는 선택 핸들 근처의 화면을 확대하는 표시입니다. 메뉴의 렌더링 위치와 배포 경로는 별개입니다. 먼저 문서가 스크롤되는 중에 확대할 위치가 같은 글자로 유지되는지 확인하고, 이후 확대 창의 위치를 비교합니다.

| 항목 | Android View | Jetpack Compose |
| --- | --- | --- |
| 편집기 기본 확대 | 플랫폼 `TextView` / `EditText`가 선택 핸들 제스처를 처리 | `BasicTextField`와 `SelectionContainer`에서 라이브러리의 선택 확대 경로 사용 |
| 수동 확대 | API 28 `android.widget.Magnifier.show(x, y)`, `dismiss()` | Foundation의 `Modifier.magnifier(sourceCenter = { ... })` |
| 좌표 | 원본 View의 로컬 px | `sourceCenter`는 Modifier가 붙은 노드의 로컬 px. 표시 중심은 별도 값 |
| 기기 차이 | `Magnifier.Builder`와 같은 사용자 지정은 API 29 이상 | API 28 미만에서는 이 Modifier가 동작하지 않습니다. 확대율과 크기 등의 사용자 지정은 API 29 이상 |

공개 Modifier는 프로브에서 별도로 지정한 좌표를 확대합니다. 편집기가 기본 확대를 표시하는 조건은 AndroidX 버전이나 위젯 구현을 따릅니다. 기존 앱에 전달할 OEM 변경의 경계를 확인하려면 같은 APK에서 기본 선택 확대와 수동 API 확대를 각각 비교합니다. [Android Magnifier](https://developer.android.com/reference/android/widget/Magnifier) · [Foundation Magnifier API](https://developer.android.com/reference/kotlin/androidx/compose/foundation/package-summary)

아래 코드는 수동 확대를 비교하는 별도 읽기 전용 샘플입니다. `EditText`의 기존 터치 처리를 대체하는 코드와 함께 적용하면 편집기 자체의 확대 루틴을 시험하기 어려워집니다.

**Compose**

```kotlin
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.magnifier
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.pointer.pointerInput

@Composable
fun MagnifierSample() {
    var source by remember { mutableStateOf(Offset.Unspecified) }
    BasicText(
        "돋보기 합성 샘플",
        Modifier.pointerInput(Unit) {
            detectDragGestures(
                onDragStart = { source = it },
                onDragEnd = { source = Offset.Unspecified },
                onDragCancel = { source = Offset.Unspecified },
            ) { change, _ ->
                source = change.position
                change.consume()
            }
        }.magnifier(sourceCenter = { source }),
    )
}
```

**Android View**

```kotlin
import android.annotation.SuppressLint
import android.view.MotionEvent
import android.view.View
import android.widget.Magnifier
import android.widget.TextView
import androidx.annotation.RequiresApi

@RequiresApi(28)
@SuppressLint("ClickableViewAccessibility") // 진단용 드래그 영역. 별도 클릭 동작은 제공하지 않음.
fun installMagnifierProbe(view: TextView) {
    @Suppress("DEPRECATION") // API 28 생성자. Builder는 API 29 이상.
    val magnifier = Magnifier(view)
    view.setOnTouchListener { _, event ->
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_MOVE -> {
                magnifier.show(event.x, event.y)
                true
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                magnifier.dismiss()
                true
            }
            else -> false
        }
    }
    view.addOnAttachStateChangeListener(object : View.OnAttachStateChangeListener {
        override fun onViewAttachedToWindow(v: View) = Unit
        override fun onViewDetachedFromWindow(v: View) = magnifier.dismiss()
    })
}
```

**검증 범위** · 기존 메뉴 노출 캡처에는 Compose UI/Foundation 1.10.0과 API 37.2 에뮬레이터 실행 근거가 있습니다. 이 절에 추가한 Magnifier 코드는 소스 검토 단계입니다. 코드 컴파일, Magnifier 제스처, 원격 툴바 IPC, 실제 One UI 단말은 이번 절의 실행 검증 범위에 포함되지 않았습니다.

## 테스트 범위

| 시나리오 | 확인된 것과 남은 것 |
| --- | --- |
| 터치 길게 누르기 | 양쪽 읽기 전용 프로브에서 `Copy`가 표시되는지 검사하고 툴바와 핸들을 캡처합니다. 핸들 드래그는 별도 검증입니다. |
| 마우스 우클릭·Select all | 양쪽 메뉴에서 `Select all` 노출을 검사합니다. 해당 항목을 눌러 전체가 선택되는지와 메뉴 갱신은 미검증입니다. |
| Copy / Paste | 선택 텍스트의 클립보드 값, MIME type, 붙여넣기 왕복은 미검증입니다. |
| View 커스텀 항목·편집 | 토글과 편집 내용 유지를 확인합니다. 커스텀 항목 클릭은 미검증입니다. |
| Dark Theme / fontScale | 다크 테마와 미리보기 1.6에서 터치 툴바를 캡처합니다. 메뉴 자체의 대비와 fontScale 2.0에서의 앵커는 미검증입니다. |
| 태블릿과 창 크기 | 좁음·중간·넓음에서 배치를 검사하고 넓은 화면을 캡처합니다. 실제 폴더블·멀티윈도우에서 메뉴 앵커와 좌표 변환은 미검증입니다. |
| Translate / Process Text, IME, TalkBack | OEM 메뉴 노출, IME와 툴바 겹침, 접근성 탐색은 별도 테스트가 필요합니다. |

API 26/27에는 `ACTION_PROCESS_TEXT` 메뉴 항목이 누락될 수 있는 플랫폼 문제가 기록되어 있습니다. AndroidX Core `1.15.0`부터 해당 호환 메서드는 deprecated이며, 문서는 `TextView.setCustomSelectionActionModeCallback()`을 직접 사용하도록 안내합니다. 이 변경만으로 구형 OS의 메뉴 구성이 보장되지는 않습니다. [TextViewCompat 문서](https://developer.android.com/reference/androidx/core/widget/TextViewCompat)

## 적용 버전

앱은 Compose UI/Foundation `1.10.0`, AGP `8.13.2`, `minSdk` 26을 사용합니다. `LocalClipboard`는 Compose UI `1.8.0`, `TextContextMenuProvider` 및 메뉴 구성 API는 Foundation `1.9.0`부터 사용할 수 있습니다. [Clipboard API](https://developer.android.com/develop/ui/compose/touch-input/copy-and-paste) · [TextContextMenuProvider](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/contextmenu/provider/TextContextMenuProvider) · [Text Context Menu Data API](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/contextmenu/data/package-summary)

2026년 11월 23일 확인 기준 Compose UI/Foundation `1.13.0`과 Material3 `1.5.0`이 안정 버전입니다. Foundation `1.13.0` 계열의 릴리스 노트에는 창이 포커스를 얻기 전에 `BasicTextField`에 포커스를 요청하면 키보드가 표시되지 않던 문제의 수정이 있습니다. 이 앱은 해당 버전으로 전환하지 않았으며, BOM과 최소 빌드 도구 요구사항은 [AnnotatedString vs Spannable](rich-text.md#8-적용-버전-및-toolchain)에 정리했습니다. [Foundation 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-foundation#1.13.0-beta01) · [Material3 릴리스 노트](https://developer.android.com/jetpack/androidx/releases/compose-material3#1.5.0)
