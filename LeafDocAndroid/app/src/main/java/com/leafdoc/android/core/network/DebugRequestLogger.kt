package com.leafdoc.android.core.network

import android.util.Log
import okhttp3.Interceptor
import okhttp3.Response

/**
 * Debug-only request logger that logs method, path (never query parameters), and status code.
 *
 * Deliberately excludes headers and bodies so passwords, JWTs, cookies, verification tokens,
 * and uploaded image bytes can never reach logcat.
 */
object DebugRequestLogger : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val response = chain.proceed(request)
        Log.d(
            "LeafDocHttp",
            "${request.method} ${request.url.encodedPath} -> ${response.code}",
        )
        return response
    }
}
