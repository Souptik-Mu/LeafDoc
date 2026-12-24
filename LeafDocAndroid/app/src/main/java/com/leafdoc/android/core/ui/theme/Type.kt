package com.leafdoc.android.core.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight

// Native typography inspired by the web app's DM Sans (body, Material 3 default sans)
// and Cormorant Garamond italic (brand display headings). Downloadable fonts can be
// added later without changing call sites that use MaterialTheme.typography.
val LeafDocTypography = Typography().let { base ->
    base.copy(
        displayLarge = base.displayLarge.copy(
            fontFamily = FontFamily.Serif,
            fontStyle = FontStyle.Italic,
            fontWeight = FontWeight.Bold,
        ),
        headlineLarge = base.headlineLarge.copy(fontFamily = FontFamily.Serif),
    )
}
