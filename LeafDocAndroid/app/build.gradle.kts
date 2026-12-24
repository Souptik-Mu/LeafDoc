import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.hilt)
    alias(libs.plugins.ksp)
}

// Machine-specific overrides live in local.properties (gitignored):
//   leafdoc.dev.port=8081
//   leafdoc.device.host=192.168.1.50
//   leafdoc.production.baseUrl=https://your-domain/api/
fun localProperty(key: String, default: String): String {
    val properties = Properties()
    rootProject.file("local.properties").takeIf { it.exists() }?.inputStream()?.use {
        properties.load(it)
    }
    return properties.getProperty(key)?.takeIf { it.isNotBlank() } ?: default
}

val devPort = localProperty("leafdoc.dev.port", "8081")
val deviceHost = localProperty("leafdoc.device.host", "127.0.0.1")
val productionBaseUrl = localProperty("leafdoc.production.baseUrl", "https://CHANGE_ME.example.com/api/")

android {
    namespace = "com.leafdoc.android"
    compileSdk {
        version = release(37) {
            minorApiLevel = 1
        }
    }

    defaultConfig {
        applicationId = "com.leafdoc.android"
        minSdk = 33
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    flavorDimensions += "env"
    productFlavors {
        create("emulator") {
            dimension = "env"
            buildConfigField("String", "BASE_URL", "\"http://10.0.2.2:$devPort/api/\"")
            buildConfigField("boolean", "IS_DEV", "true")
        }
        create("device") {
            dimension = "env"
            buildConfigField("String", "BASE_URL", "\"http://$deviceHost:$devPort/api/\"")
            buildConfigField("boolean", "IS_DEV", "true")
        }
        create("production") {
            dimension = "env"
            buildConfigField("String", "BASE_URL", "\"$productionBaseUrl\"")
            buildConfigField("boolean", "IS_DEV", "false")
        }
    }

    buildTypes {
        release {
            optimization {
                enable = false
            }
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.navigation.compose)

    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.hilt.navigation.compose)

    implementation(libs.retrofit)
    implementation(libs.retrofit.kotlinx.serialization)
    implementation(libs.okhttp)
    implementation(libs.kotlinx.serialization.json)
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.androidx.datastore.preferences)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.mockk)
    testImplementation(libs.turbine)
    testImplementation(libs.mockwebserver3)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.junit)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    debugImplementation(libs.androidx.compose.ui.tooling)
}
