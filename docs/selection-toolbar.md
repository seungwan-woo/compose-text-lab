---
id: selection-toolbar
title: "텍스트 선택과 플로팅 툴바"
summary: "선택 메뉴와 Magnifier를 비교하고 플랫폼 ActionMode에서 원격 렌더링을 판별하는 기준을 정리합니다."
category: selection
language: ko
last_verified: "2026-12-09"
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
    subgraph APP["앱 프로세스 · APK 및 Framework"]
        V["APK · AppCompatEditText"]
        C["APK · BasicTextField"]
        V --> E["OS · TextView / Editor"]
        E --> P["OS · SelectionActionModeHelper와 메뉴 정책"]
        C --> S["APK · Compose 선택·메뉴 정책"]
        S --> Q["APK · Compose 드롭다운"]
        S --> A["APK · Android 툴바 Provider 사용 시"]
        P --> M["OS · Floating ActionMode"]
        A --> M
        M --> F["OS · FloatingToolbar 팝업 분기"]
        F --> L["OS · LocalFloatingToolbarPopup"]
        L --> W["앱 안의 PopupWindow"]
        F -.-> R["OS · RemoteFloatingToolbarPopup · 과거"]
    end
    subgraph SYSTEM["system_server · 과거"]
        X["SelectionToolbarManagerService"]
    end
    subgraph RENDER["별도 렌더링 서비스 프로세스 · 과거"]
        Y["SelectionToolbarRenderService"]
        Z["RemoteSelectionToolbar"]
        Y --> Z
    end
    R -.-> X
    X -.-> Y
    Z -.-> R
    classDef apk fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef view fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef shared fill:#dcfce7,stroke:#16a34a,color:#052e16
    class V,C,S,A,Q apk
    class E,P view
    class M,F,L,R,W,X,Y,Z shared
```

선택 범위와 메뉴 구성은 앱 또는 위젯에 남고, 로컬·원격 차이는 툴바의 렌더링 위치에 생깁니다. Compose Foundation 1.10.0의 Android 구현에는 드롭다운 Provider와 플랫폼 툴바 Provider가 함께 있습니다. 후자는 API 23 이상에서 `ActionMode.TYPE_FLOATING`을 요청할 수 있습니다. 메뉴 종류와 배포 APK의 AndroidX 버전·설정을 함께 확인해야 하며, 순수 Compose가 View 전용 `Editor` 정책을 자동으로 거치는 구조는 아닙니다. [Foundation 1.10.0 소스](https://dl.google.com/dl/android/maven2/androidx/compose/foundation/foundation-android/1.10.0/foundation-android-1.10.0-sources.jar) · [공개 ActionMode API](https://developer.android.com/reference/android/view/ActionMode)

## 원격 렌더링의 플랫폼 경계

공개 AOSP `android-14.0.0_r1` 소스에는 `remote_selection_toolbar_enabled`를 확인하는 팝업 분기가 있습니다. 역사적 원격 구현은 `SelectionToolbarManager`에서 Binder로 `SelectionToolbarManagerService`에 요청하고, 바인딩된 렌더링 서비스가 `RemoteSelectionToolbar`를 구성합니다. 콜백의 `SurfacePackage`를 앱 쪽 `SurfaceView`에 붙입니다. 이후 AOSP 변경에서 이 원격 기능의 빌드 및 서비스 기동 코드가 제거됐습니다. 태그에 소스가 남아 있는 사실만으로 현재 Android 또는 특정 One UI 빌드의 활성화 여부를 판단할 수 없습니다. [팝업 분기](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/com/android/internal/widget/floatingtoolbar/FloatingToolbarPopup.java) · [system_server 서비스](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/services/selectiontoolbar/java/com/android/server/selectiontoolbar/SelectionToolbarManagerService.java) · [렌더링 서비스](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/service/selectiontoolbar/DefaultSelectionToolbarRenderService.java) · [제거 커밋](https://android.googlesource.com/platform/frameworks/base/+/ba6c85d5dce64daff990bc5e99ba06926dd75d6d)

| 책임 | 로컬 팝업 | 역사적 원격 팝업 |
| --- | --- | --- |
| 선택 범위와 메뉴 정책 | 앱·위젯 | 앱·위젯 |
| 툴바 렌더링 | 앱 프로세스의 팝업 | 별도 렌더링 서비스의 결과를 앱에 연결 |
| 해당 렌더링의 프로세스 간 통신 | 원격 툴바 Binder 연결 없음 | Binder 요청과 콜백, `SurfacePackage` 교환 |
| `Editor` 전용 OEM 정책 | 해당 위젯이 사용하는 경우 적용 | 앱이 해당 위젯에서 메뉴를 구성하는 경우 적용 |

OEM이 팝업 렌더링이나 플랫폼 앵커 배치를 수정하면 그 경로를 사용하는 기존 APK에도 영향을 줄 수 있습니다. 메뉴 캡처와 `ActionMode` 로그만으로 렌더링 프로세스를 단정할 수 없습니다. 동일 APK의 SHA-256을 고정하고 읽기 전용·편집 가능한 텍스트에서 Copy/Paste, `PROCESS_TEXT`, Smart Selection, 핸들, 메뉴 순서·스타일을 따로 비교합니다. 원격 렌더링 여부를 검증할 때는 대상 OS 소스의 분기와 실제 서비스·프로세스 호출 증거를 함께 확인합니다. 제품 코드는 공개 `ActionMode`와 Compose 메뉴 API를 사용합니다.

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

## 변경 이력

- 2026-12-09 · 원격 툴바의 역사적 프로세스 경계, 빌드 제거 변경, Foundation 1.10.0의 메뉴 Provider를 소스로 대조했습니다. 신규 실행 검증은 수행하지 않았습니다.

## 브리핑 시각 자료

[공개 이관 원고 #17](https://github.com/seungwan-woo/compose-text-lab/issues/17) · [편집용 Draw.io](visuals/issue-17.drawio) · [도식과 브라우저 실험 모음](briefing-visuals.md)
