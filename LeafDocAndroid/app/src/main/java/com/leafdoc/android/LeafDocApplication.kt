package com.leafdoc.android

import android.app.Application
import android.net.Uri
import com.leafdoc.android.core.network.PersistentCookieJar
import dagger.hilt.android.HiltAndroidApp
import kotlinx.coroutines.runBlocking
import javax.inject.Inject

@HiltAndroidApp
class LeafDocApplication : Application() {
    @Inject
    lateinit var cookieJar: PersistentCookieJar

    override fun onCreate() {
        super.onCreate()
        // One DataStore read at startup: restores the encrypted session cookie before
        // any screen can make its first request, avoiding a startup race condition.
        runBlocking { cookieJar.restore(expectedHost = Uri.parse(BuildConfig.BASE_URL).host) }
    }
}
