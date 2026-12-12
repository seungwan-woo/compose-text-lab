package io.github.seungwanwoo.composetextlab

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SecondaryTabRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.VerticalDivider
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp

internal typealias ShowComparison = @Composable (
    controls: (@Composable () -> Unit)?,
    details: (@Composable () -> Unit)?,
    preview: @Composable () -> Unit,
) -> Unit

@Composable
internal fun LabWorkspace(
    showSettings: Boolean,
    settings: @Composable ColumnScope.() -> Unit,
    controls: (@Composable () -> Unit)? = null,
    details: (@Composable () -> Unit)? = null,
    summary: (@Composable () -> Unit)? = null,
    pinPreview: Boolean = true,
    content: @Composable ColumnScope.() -> Unit,
) {
    val contentScroll = rememberScrollState()
    val settingsScroll = rememberScrollState()
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val dockSettings = showSettings && maxWidth >= 1100.dp
        val hasOptions = showSettings || controls != null
        val compact = maxWidth < 600.dp || (maxWidth < 1100.dp && maxHeight < 360.dp)
        val options: @Composable ColumnScope.() -> Unit = {
            controls?.invoke()
            if (showSettings) settings()
        }
        if (compact && pinPreview && (hasOptions || details != null)) {
            val resultsScroll = rememberScrollState()
            var tab by rememberSaveable(showSettings) { mutableIntStateOf(0) }
            val hasTabs = hasOptions && details != null
            val showOptions = hasOptions && (!hasTabs || tab == 0)
            Column(Modifier.fillMaxSize()) {
                Surface(color = MaterialTheme.colorScheme.surfaceContainerLow) {
                    // The viewport stays at the top. Only gestures inside it can scroll oversized samples.
                    Column(
                        Modifier.fillMaxWidth().heightIn(max = maxHeight * 0.56f)
                            .testTag("pinned-preview").verticalScroll(contentScroll).padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp),
                        content = content,
                    )
                }
                HorizontalDivider()
                if (hasTabs) {
                    SecondaryTabRow(selectedTabIndex = tab) {
                        Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("Controls") })
                        Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Results") })
                    }
                }
                Column(
                    Modifier.weight(1f).fillMaxWidth()
                        .testTag(if (showOptions) "mobile-controls" else "mobile-results")
                        .verticalScroll(if (showOptions) settingsScroll else resultsScroll).padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp),
                ) {
                    if (showOptions) options()
                    else {
                        summary?.invoke()
                        details?.invoke()
                    }
                }
            }
        } else {
            val controlsBelow = hasOptions && !dockSettings
            val controlsMaxHeight = maxHeight * (if (showSettings) 0.45f else 0.32f)
            Row(Modifier.fillMaxSize()) {
                if (dockSettings) {
                    Column(
                        Modifier.width(320.dp).fillMaxHeight().verticalScroll(settingsScroll)
                            .padding(16.dp).testTag("settings-pane"),
                        verticalArrangement = Arrangement.spacedBy(16.dp),
                        content = options,
                    )
                    VerticalDivider(Modifier.fillMaxHeight())
                }
                Column(Modifier.weight(1f).fillMaxHeight()) {
                    Column(
                        Modifier.weight(1f).fillMaxWidth().verticalScroll(contentScroll)
                            .padding(16.dp).testTag("comparison-pane"),
                        verticalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        summary?.invoke()
                        content()
                        details?.invoke()
                    }
                    if (controlsBelow) {
                        HorizontalDivider()
                        Column(
                            Modifier.fillMaxWidth().heightIn(max = controlsMaxHeight)
                                .verticalScroll(settingsScroll).padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(16.dp),
                            content = options,
                        )
                    }
                }
            }
        }
    }
}
