package com.leafdoc.android.core.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable

private val LightColors = lightColorScheme(
    primary = GreenDark,
    onPrimary = androidx.compose.ui.graphics.Color.White,
    secondary = GreenMain,
    onSecondary = androidx.compose.ui.graphics.Color.White,
    tertiary = GreenSoft,
    onTertiary = GreenDark,
    background = PageBg,
    onBackground = TextMain,
    surface = androidx.compose.ui.graphics.Color.White,
    onSurface = TextMain,
    surfaceVariant = GreenLight,
    onSurfaceVariant = TextMuted,
    outline = Border,
)

private val DarkColors = darkColorScheme(
    primary = DarkPrimary,
    onPrimary = GreenDark,
    secondary = GreenMain,
    onSecondary = androidx.compose.ui.graphics.Color.White,
    tertiary = GreenDark,
    onTertiary = DarkOnSurface,
    background = DarkBackground,
    onBackground = DarkOnSurface,
    surface = DarkSurface,
    onSurface = DarkOnSurface,
    surfaceVariant = GreenDark,
    onSurfaceVariant = GreenSoft,
    outline = GreenMain,
)

@Composable
fun LeafDocTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    // Dynamic color is intentionally off by default to keep LeafDoc's visual identity
    // consistent with the existing React frontend across devices.
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = LeafDocTypography,
        content = content,
    )
}
