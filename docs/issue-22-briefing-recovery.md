---
id: issue-22-briefing-recovery
title: "입력과 커서 브리핑 25~27회 원본 자료"
summary: "세 회차의 원본 코드와 다이어그램을 모으고 도식과 별도로 브라우저 개념 모델을 제공합니다."
category: briefings
language: ko
created: "2026-12-19"
last_verified: null
verification:
  source: false
  build: false
  emulator: false
  samsung_device: false
keywords: ["CursorAnchorInfo", "Stylus Handwriting", "BringIntoView", "IME"]
related: ["ime-composition", "text-input", "briefings"]
---

[Text Lab 이슈 #22](https://github.com/seungwan-woo/compose-text-lab/issues/22)의 원본 자료입니다. 본문은 회차별 공개 기술 요약이며, 아래 Kotlin과 도식은 원본 브리핑에서 발췌했습니다. 역사적 스니펫은 그대로 보존했으며 최신 API·빌드 호환성 또는 실기기 동작을 보증하지 않습니다. 실제 기술 가이드와 검증 범위는 각 절의 기존 정본을 우선 참고하세요.

기존 ChatGPT 위젯의 구현은 확보하지 못했습니다. 아래 브라우저 실험은 확인한 조작 범위를 바탕으로 **새로 구현한 개념 모델**입니다. 실제 Android 동작이나 측정 결과가 아닙니다.

```issue-22-labs
```

## 25회 CursorAnchorInfo와 IME 좌표

원 브리핑: 2026년 12월 5일 (한국 시간).

커서의 편집기 내부 좌표, 스크롤, 창 위치와 변환 행렬을 분리합니다. `CursorAnchorInfo.getMatrix()`의 좌표계와 Compose `TextLayoutResult`의 로컬 좌표를 혼동하지 않습니다. [기존 정본](ime-composition.md#cursoranchorinfo와-커서의-화면-좌표) · [CursorAnchorInfo](https://developer.android.com/reference/android/view/inputmethod/CursorAnchorInfo) · [InputConnection](https://developer.android.com/reference/android/view/inputmethod/InputConnection)

### 원본 도식 1

```mermaid
flowchart TD
    A["Text layout coordinates"] --> B["Editor content coordinates"]
    B --> C["Padding and scroll offsets"]
    C --> D["Parent layout transforms"]
    D --> E["Window coordinates"]
    E --> F["Screen coordinates"]
    F --> G["CursorAnchorInfo"]
    G --> H["IME"]
```

### 원본 도식 2

```mermaid
sequenceDiagram
    participant I as IME
    participant C as InputConnection
    participant E as Editor
    participant L as Text Layout
    participant M as InputMethodManager

    I->>C: requestCursorUpdates
    C->>E: Register geometry request
    E->>L: Read cursor and character bounds
    L-->>E: Local coordinates
    E->>E: Resolve coordinate transforms
    E->>M: updateCursorAnchorInfo
    M-->>I: CursorAnchorInfo

    Note over E,L: Scroll, selection or layout changes

    E->>M: Updated geometry when monitoring
    M-->>I: Updated CursorAnchorInfo
```

### 원본 Kotlin 예제 1

```kotlin

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.input.TextFieldValue

@Composable
fun ComposeCursorGeometryLab() {
    var value by remember {
        mutableStateOf(
            TextFieldValue("Hello Compose\n안녕하세요")
        )
    }

    var layout by remember {
        mutableStateOf<TextLayoutResult?>(null)
    }

    Column {
        BasicTextField(
            value = value,
            onValueChange = { value = it }
        )

        BasicText(
            text = value.text,
            onTextLayout = { layout = it }
        )

        val result = layout
        val offset = value.selection.end

        if (
            result != null &&
            result.layoutInput.text.text == value.text &&
            offset in 0..value.text.length
        ) {
            val rect = result.getCursorRect(offset)

            BasicText(
                "Offset: $offset\n" +
                "Left: ${rect.left}\n" +
                "Top: ${rect.top}\n" +
                "Bottom: ${rect.bottom}"
            )
        }
    }
}
```

### 원본 Kotlin 예제 2

```kotlin
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.layout.LayoutCoordinates

fun cursorToScreen(
    coordinates: LayoutCoordinates,
    cursorLocal: Offset
): Offset? {
    if (!coordinates.isAttached) return null

    return coordinates.localToScreen(cursorLocal)
}
```

### 원본 Kotlin 예제 3

```kotlin

import android.content.Context
import android.graphics.PointF
import android.widget.EditText

class CursorGeometryEditText(
    context: Context
) : EditText(context) {

    var onGeometryChanged:
        ((PointF) -> Unit)? = null

    override fun onSelectionChanged(
        selStart: Int,
        selEnd: Int
    ) {
        super.onSelectionChanged(selStart, selEnd)

        post {
            reportCursorPosition()
        }
    }

    fun reportCursorPosition() {
        val textLayout = layout ?: return
        val offset = selectionEnd

        if (offset !in 0..text.length) return

        val line = textLayout.getLineForOffset(offset)

        val x =
            textLayout.getPrimaryHorizontal(offset) +
                totalPaddingLeft - scrollX

        val y =
            textLayout.getLineBottom(line).toFloat() +
                totalPaddingTop - scrollY

        onGeometryChanged?.invoke(PointF(x, y))
    }
}
```

### 원본 SVG

![CursorAnchorInfo와 IME 좌표 원본 도식](visuals/issue-22-briefing-25.svg)

### 원본 도식 3

```mermaid
flowchart LR
    A["Compose probe"] --> C["Geometry comparison"]
    B["EditText probe"] --> C
    D["Test IME"] --> C
    E["Screenshot reference"] --> C
    C --> F["Position error"]
    C --> G["Update latency"]
    C --> H["Stale geometry"]
```

## 26회 스타일러스 손글씨와 텍스트 편집

원 브리핑: 2026년 12월 6일 (한국 시간).

필기 영역에서 입력을 시작하는 경로와 IME가 편집 제스처를 전달하는 경로를 분리합니다. IME별 제스처 지원 및 OEM 동작은 별도 확인 대상입니다. [기존 정본](text-input.md#stylus-handwriting-지원-계층) · [Compose 스타일러스 가이드](https://developer.android.com/develop/ui/compose/touch-input/stylus-input/stylus-input-in-text-fields) · [HandwritingGesture](https://developer.android.com/reference/android/view/inputmethod/HandwritingGesture)

### 원본 도식 1

```mermaid
sequenceDiagram
    participant P as Stylus
    participant F as Input Framework
    participant I as IME
    participant C as InputConnection
    participant E as Editor
    participant L as Text Layout

    P->>F: Stylus motion
    F->>I: Start handwriting session
    I->>I: Recognize stroke

    alt Text recognition
        I->>C: commitText
        C->>E: Insert recognized text
    else Editing gesture
        I->>C: performHandwritingGesture
        C->>L: Resolve text geometry
        L-->>C: Text range
        C->>E: Apply editing operation
        C-->>I: Gesture result
    end

    E->>L: Update layout
```

### 원본 Kotlin 예제 1

```kotlin
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

@Composable
fun StylusHandwritingLab() {
    val state = rememberTextFieldState(
        initialText = "Hello World"
    )

    Column(
        modifier = Modifier.padding(16.dp)
    ) {
        BasicText("Stylus handwriting")

        BasicTextField(
            state = state,
            modifier = Modifier
                .fillMaxWidth()
                .border(1.dp, Color.Gray)
                .padding(16.dp)
        )

        BasicText("Text: ${state.text}")
        BasicText("Selection: ${state.selection}")
    }
}
```

### 원본 Kotlin 예제 2

```kotlin
import android.content.Context
import android.os.Build
import android.text.InputType
import android.widget.EditText

fun createStylusEditText(
    context: Context,
    handwritingEnabled: Boolean = true
): EditText {

    return EditText(context).apply {

        setText("Hello World")

        inputType = InputType.TYPE_CLASS_TEXT

        if (Build.VERSION.SDK_INT >= 34) {

            setAutoHandwritingEnabled(
                handwritingEnabled
            )

            val density =
                resources.displayMetrics.density

            setHandwritingBoundsOffsets(
                10f * density,
                40f * density,
                10f * density,
                40f * density
            )
        }
    }
}
```

### 원본 도식 2

```mermaid
flowchart LR
    A["Stylus Motion"] --> B["Handwriting session"]
    B --> C["IME recognition"]
    C --> D["InputConnection"]
    D --> E["Text mutation"]
    E --> F["Layout and Selection"]
    B --> G["Latency trace"]
    D --> G
    F --> G
```

## 27회 TextField 스크롤과 BringIntoView

원 브리핑: 2026년 12월 6일 (한국 시간).

편집기 내부 스크롤, 상위 컨테이너 스크롤, 창의 IME 인셋은 서로 다른 계층입니다. 편집기의 노출과 삽입 커서의 노출도 별도로 확인합니다. [기존 정본](text-input.md#커서가-보이는-영역과-스크롤) · [BringIntoViewRequester](https://developer.android.com/reference/kotlin/androidx/compose/foundation/relocation/BringIntoViewRequester) · [Compose 인셋](https://developer.android.com/develop/ui/compose/system/insets-ui)

### 원본 도식 1

```mermaid
flowchart TD
    A["Text input / Selection change"] --> B["Text layout"]
    B --> C["Resolve cursor rectangle"]
    C --> D{"Cursor visible inside editor?"}
    D -->|No| E["Adjust editor scroll"]
    D -->|Yes| F["Check parent viewport"]
    E --> F
    F --> G{"Requested area visible?"}
    G -->|No| H["Request ancestor scrolling"]
    G -->|Yes| I["Check IME occlusion"]
    H --> I
    I --> J["Update available viewport"]
    J --> K["Visible cursor"]
```

### 원본 Kotlin 예제 1

```kotlin

import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.TextFieldLineLimits
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

@Composable
fun TextFieldScrollLab() {
    val parentScroll = rememberScrollState()
    val editorScroll = rememberScrollState()

    val state = rememberTextFieldState(
        initialText = (1..12).joinToString("\n") {
            "Line $it: Android Text Engineering"
        }
    )

    Column(
        modifier = Modifier
            .imePadding()
            .verticalScroll(parentScroll)
            .padding(16.dp)
    ) {
        BasicText("Parent scroll: ${parentScroll.value}")

        Spacer(Modifier.height(240.dp))

        BasicTextField(
            state = state,
            scrollState = editorScroll,
            lineLimits = TextFieldLineLimits.MultiLine(
                minHeightInLines = 3,
                maxHeightInLines = 4
            ),
            modifier = Modifier
                .fillMaxWidth()
                .border(1.dp, Color.Gray)
                .padding(12.dp)
        )

        BasicText("Editor scroll: ${editorScroll.value}")
        BasicText("Selection: ${state.selection}")

        Spacer(Modifier.height(240.dp))
    }
}
```

### 원본 Kotlin 예제 2

```kotlin

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import kotlinx.coroutines.launch

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun BringIntoViewLab() {
    val requester = remember {
        BringIntoViewRequester()
    }

    val scope = rememberCoroutineScope()

    Column {
        BasicText(
            text = "Bring target into view",
            modifier = Modifier.clickable {
                scope.launch {
                    requester.bringIntoView()
                }
            }
        )

        BasicText(
            text = "Target content",
            modifier = Modifier
                .bringIntoViewRequester(requester)
        )
    }
}
```

### 원본 Kotlin 예제 3

```kotlin

import android.content.Context
import android.graphics.Rect
import android.text.InputType
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

fun createTextScrollLab(
    context: Context
): ScrollView {

    val density = context.resources
        .displayMetrics.density

    val parent = ScrollView(context)

    val column = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
    }

    val editor = EditText(context).apply {
        inputType = InputType.TYPE_CLASS_TEXT or
            InputType.TYPE_TEXT_FLAG_MULTI_LINE

        minLines = 3
        maxLines = 4

        setText(
            (1..12).joinToString("\n") {
                "Line $it: Android Text Engineering"
            }
        )
    }

    val spacer = TextView(context).apply {
        text = "Parent scroll area"
        height = (240 * density).toInt()
    }

    column.addView(spacer)

    column.addView(
        editor,
        LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        )
    )

    val request = TextView(context).apply {
        text = "Show last character"

        setOnClickListener {
            editor.requestFocus()
            editor.setSelection(editor.text.length)

            editor.post {
                editor.bringPointIntoView(
                    editor.selectionEnd
                )

                editor.requestRectangleOnScreen(
                    Rect(
                        0, 0,
                        editor.width,
                        editor.height
                    )
                )
            }
        }
    }

    column.addView(request)
    parent.addView(column)

    return parent
}
```

### 원본 SVG

![TextField 스크롤과 BringIntoView 원본 도식](visuals/issue-22-briefing-27.svg)

### 원본 도식 2

```mermaid
flowchart LR
    A["TextField state"] --> D["Visibility analyzer"]
    B["Editor and parent scroll"] --> D
    C["Window and IME bounds"] --> D
    D --> E["Cursor occlusion"]
    D --> F["Scroll oscillation"]
    D --> G["Recovery latency"]
```
