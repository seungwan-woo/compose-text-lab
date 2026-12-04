---
id: clipboard-rich-content
title: "클립보드와 Rich Content 수신"
summary: "일반 복사와 종류가 섞인 콘텐츠 수신, MIME 확인, URI 권한 수명과 소비 규칙을 비교합니다."
category: input
language: ko
created: "2026-12-05"
last_verified: "2026-12-05"
verification:
  source: true
  build: false
  emulator: false
  samsung_device: false
keywords: ["ClipboardManager", "LocalClipboard", "ClipEntry", "ClipData", "ReceiveContentListener", "contentReceiver", "IME commitContent"]
related: ["text-input", "selection-toolbar", "rich-text"]
---

# 클립보드와 Rich Content 수신

일반 복사는 `ClipData`를 시스템 클립보드에 씁니다. 이미지 등 리치 콘텐츠 편집기는 붙여넣기, 드래그, IME를 통해 `content://` URI를 받을 수 있습니다. 컨테이너의 MIME 힌트와 항목별 형식, URI 접근 가능성을 각 단계에서 확인해야 합니다.

```mermaid
flowchart LR
    A["Clipboard · IME · 드래그"] --> B["ClipData 또는 TransferableContent"]
    B --> C["형식과 URI 권한 확인"]
    C --> D["지원 항목 처리"]
    C --> E["남은 항목을 편집기의 기본 경로에 전달"]
```

| 항목 | Compose | Android View |
| --- | --- | --- |
| 시스템 클립보드 쓰기 | `LocalClipboard.current.setClipEntry(ClipEntry(...))` | `ClipboardManager.setPrimaryClip(ClipData)` |
| 리치 수신 | `Modifier.contentReceiver(ReceiveContentListener { … })` | `ViewCompat.setOnReceiveContentListener()`, 플랫폼 `View.setOnReceiveContentListener()` |
| 일부 항목 소비 | `TransferableContent.consume { item -> … }` | `ContentInfoCompat.partition { item -> … }` |
| 편집기로 남은 값 전달 | `consume`이 반환한 남은 `TransferableContent?` 반환 | 처리하지 않은 `ContentInfoCompat?` 반환 |

## Kotlin 예제

복사 버튼의 이벤트에서 Compose는 `LocalClipboard.current`를 얻은 뒤 코루틴에서, View는 시스템 `ClipboardManager`를 얻은 뒤 동기 헬퍼를 호출합니다. 두 예제 모두 고정된 합성 문자열을 사용합니다.

임의 URI를 저장하지 않고, 동기적으로 승인된 수신 핸들러에만 전달합니다. 아래 `acceptImage`가 이미지 형식과 URI를 확인하고 수신을 완료한 경우에만 `true`를 반환하도록 구현합니다. 쿼리나 스트림 처리가 필요한 경우 장시간 I/O를 UI 스레드에서 수행하지 않도록 수신 전략을 별도로 설계합니다.

```kotlin
import android.content.ClipData
import android.net.Uri
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.content.MediaType
import androidx.compose.foundation.content.ReceiveContentListener
import androidx.compose.foundation.content.consume
import androidx.compose.foundation.content.contentReceiver
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.Clipboard
import androidx.compose.ui.platform.ClipEntry

suspend fun copyComposeSample(clipboard: Clipboard) {
    clipboard.setClipEntry(ClipEntry(ClipData.newPlainText("sample", "가나다 123")))
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun composeImageReceiver(acceptImage: (Uri) -> Boolean) {
    val callback = rememberUpdatedState(acceptImage)
    val receiver = remember {
        ReceiveContentListener { content ->
            if (!content.hasMediaType(MediaType.Image)) content
            else content.consume { item ->
                val uri = item.uri
                uri?.scheme == "content" && callback.value(uri)
            }
        }
    }
    BasicTextField(rememberTextFieldState(), Modifier.contentReceiver(receiver))
}
```

```kotlin
import android.content.ClipData
import android.content.ClipboardManager
import android.net.Uri
import android.widget.EditText
import androidx.core.view.ViewCompat

fun copyViewSample(clipboard: ClipboardManager) {
    clipboard.setPrimaryClip(ClipData.newPlainText("sample", "가나다 123"))
}

fun configureViewImageReceiver(view: EditText, acceptImage: (Uri) -> Boolean) {
    ViewCompat.setOnReceiveContentListener(view, arrayOf("image/*")) { _, content ->
        content.partition { item ->
            val uri = item.uri
            uri?.scheme == "content" && acceptImage(uri)
        }.second
    }
}
```

`ViewCompat` 예제는 listener 등록부입니다. 구 API의 IME 및 드래그 경로까지 지원할 때는 편집 컴포넌트 및 호환 입력 연결을 확인하세요. URI 접근은 수신 이벤트마다 부여되는 권한과 provider 정책에 의존합니다. 앱 재실행 후 사용하려는 경우 승인된 데이터를 적시에 앱 저장소로 가져오는 방식과 장기 접근 권한이 허용되는 방식을 별도로 설계해야 합니다.

## 검증과 OEM 범위

- 합성 `ClipData`로 단일 텍스트, 단일 이미지, 텍스트·이미지 혼합 입력을 비교하세요. 열린 URI, 저장된 값과 실사용 클립보드 내용은 로그나 CI 아티팩트에 기록하지 않습니다.
- 클립보드 Android 13 시스템 미리보기에서 민감한 텍스트를 다루는 경우 `ClipDescription.EXTRA_IS_SENSITIVE` 표시 정책을 문서에서 확인하세요. 이 메타데이터는 URI 권한을 부여하거나 외부 읽기를 일반적으로 막는 보안 경계가 아닙니다.
- 시스템 클립보드 미리보기 또는 IME 변경은 플랫폼을 쓰는 기존 APK에 영향을 줄 수 있습니다. 앱의 붙여넣기 메뉴와 지원 형식은 별도 경로입니다. Compose 클립보드 소비자 및 ViewCompat 경로는 APK의 AndroidX 버전과 위젯 종류별로 검증해야 합니다.

플랫폼 리치 수신 listener는 API 31부터 제공됩니다. View 호환 구현은 AndroidX Core 1.7 계열의 수신 API, Compose 예제는 Lab Foundation 1.10의 `contentReceiver`와 상태 기반 필드를 대상으로 합니다. Compose UI `LocalClipboard`는 1.8부터 제공됩니다. 신규 샘플의 독립 빌드·에뮬레이터·실기기 결과는 미검증입니다.

## 공식 출처

- [Compose 복사와 붙여넣기](https://developer.android.com/develop/ui/compose/touch-input/copy-and-paste)
- [Android View에서 리치 콘텐츠 수신](https://developer.android.com/develop/ui/views/receive-rich-content)
- [Compose Foundation content API](https://developer.android.com/reference/kotlin/androidx/compose/foundation/content/package-summary)
- [Android 클립보드 사용과 민감 정보 표시](https://developer.android.com/develop/ui/views/touch-and-input/copy-paste)

## 변경 이력

- 2026-12-05 · Clipboard와 IME·드래그의 리치 수신 파이프라인 및 소비 계약을 정리했습니다.
