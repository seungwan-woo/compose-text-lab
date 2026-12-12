package io.github.seungwanwoo.composetextlab

import android.app.Activity
import android.os.Build
import android.util.TypedValue
import android.view.ContextThemeWrapper
import android.widget.TextView
import androidx.appcompat.widget.AppCompatTextView
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.widget.TextViewCompat

@Composable
internal fun LabTheme(choice: ThemeChoice, dark: Boolean, content: @Composable () -> Unit) {
    val context = LocalContext.current
    val colors = if (choice == ThemeChoice.Dynamic && Build.VERSION.SDK_INT >= 31) {
        // Read the wallpaper palette in composition so configuration changes refresh the colors.
        if (dark) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
    } else {
        remember(dark) { if (dark) darkColorScheme() else lightColorScheme() }
    }
    if (context is Activity) {
        SideEffect {
            WindowCompat.getInsetsController(context.window, context.window.decorView).apply {
                isAppearanceLightStatusBars = !dark
                isAppearanceLightNavigationBars = !dark
            }
        }
    }
    MaterialTheme(colorScheme = colors, content = content)
}

@Composable
internal fun ThemeComparison(settings: LabSettings) {
    val context = LocalContext.current
    val density = LocalDensity.current
    val body = MaterialTheme.typography.bodyLarge.copy(
        platformStyle = PlatformTextStyle(includeFontPadding = false),
    )
    val textColor = MaterialTheme.colorScheme.onSurface
    val sizePx = with(density) { body.fontSize.toPx() }
    val spacingEm = with(density) { body.letterSpacing.toPx() } / sizePx
    val lineHeightPx = with(density) { body.lineHeight.roundToPx() }
    val sample = "Typography sets the rhythm.\n한국어 · English · العربية"
    val materialContext = remember(context) {
        val theme = context.resources.newTheme().apply {
            applyStyle(R.style.Theme_ComposeTextLab, true)
        }
        ContextThemeWrapper(context, theme)
    }

    ProbePanel("Shared Material 3 typography", Modifier.fillMaxWidth().testTag("material3-theme-comparison")) {
        Text("Same bodyLarge size, spacing and on-surface color.", style = MaterialTheme.typography.bodySmall)
        ProbePair(settings, compose = {
            ProbePanel("Compose", Modifier.fillMaxWidth()) {
                Text(sample, Modifier.testTag("material3-theme-compose"), color = textColor, style = body)
            }
        }, view = {
            ProbePanel("AppCompat", Modifier.fillMaxWidth()) {
                AndroidView(
                    factory = {
                        AppCompatTextView(materialContext).apply {
                            tag = "material3-theme-view"
                            text = sample
                            includeFontPadding = false
                            setTextAppearance(com.google.android.material.R.style.TextAppearance_Material3_BodyLarge)
                        }
                    },
                    update = { view ->
                        view.setTextColor(textColor.toArgb())
                        view.setTextSize(TypedValue.COMPLEX_UNIT_PX, sizePx)
                        view.letterSpacing = spacingEm
                        TextViewCompat.setLineHeight(view, lineHeightPx)
                    },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        })
    }

    ProbePanel("Platform defaults", Modifier.fillMaxWidth()) {
        Text("Material 3 bodyLarge", style = body)
        AndroidView(
            factory = { ctx ->
                TextView(ctx).apply {
                    text = "Framework default TextView"
                    tag = "theme-default-view"
                }
            },
            modifier = Modifier.fillMaxWidth(),
        )
    }
}
