package com.leafdoc.android.core.network

import kotlinx.coroutines.runBlocking
import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.HttpUrl
import com.leafdoc.android.core.security.EncryptedCookieStore
import com.leafdoc.android.core.security.StoredAuthCookie
import javax.inject.Inject
import javax.inject.Singleton

/**
 * OkHttp CookieJar that preserves the backend's HttpOnly accessToken cookie across restarts.
 *
 * Only the named auth cookie is stored; other cookies are ignored. One DataStore read happens
 * synchronously at app startup via [restore], while writes are short DataStore edits executed on
 * OkHttp's dispatcher thread so the cookie is always persisted before the next request.
 */
@Singleton
class PersistentCookieJar @Inject constructor(
    private val store: EncryptedCookieStore,
) : CookieJar {
    @Volatile
    private var cached: Cookie? = null

    /** [expectedHost] guards against reusing a cookie after switching environment/host. */
    suspend fun restore(expectedHost: String? = null) {
        val stored = store.read() ?: return
        if (expectedHost != null && !stored.domain.equals(expectedHost, ignoreCase = true)) {
            clearAuthCookie()
            return
        }
        val restored = Cookie.Builder()
            .name(stored.name)
            .value(stored.value)
            .apply {
                if (stored.hostOnly) hostOnlyDomain(stored.domain) else domain(stored.domain)
            }
            .path(stored.path)
            .expiresAt(stored.expiresAt)
            .apply {
                if (stored.httpOnly) httpOnly()
                if (stored.secure) secure()
            }
            .build()
        cached = restored.takeIf { it.expiresAt > System.currentTimeMillis() }
    }

    override fun saveFromResponse(url: HttpUrl, cookies: List<Cookie>) {
        val authCookie = cookies.firstOrNull { it.name == AUTH_COOKIE_NAME } ?: return
        val stillValid = authCookie.value.isNotBlank() &&
            authCookie.expiresAt > System.currentTimeMillis()
        cached = authCookie.takeIf { stillValid }

        // runBlocking on OkHttp's dispatcher thread is intentional: a tiny local DataStore write
        // guarantees the encrypted cookie is durable before the next request and avoids a
        // background scope that could outlive the process.
        runBlocking {
            if (stillValid) store.save(authCookie.toStored()) else store.clear()
        }
    }

    override fun loadForRequest(url: HttpUrl): List<Cookie> {
        val cookie = cached ?: return emptyList()
        return if (cookie.matches(url)) listOf(cookie) else emptyList()
    }

    suspend fun clearAuthCookie() {
        cached = null
        store.clear()
    }

    private fun Cookie.toStored() = StoredAuthCookie(
        name = name,
        value = value,
        domain = domain,
        path = path,
        expiresAt = expiresAt,
        secure = secure,
        httpOnly = httpOnly,
        hostOnly = hostOnly,
    )

    private companion object {
        const val AUTH_COOKIE_NAME = "accessToken"
    }
}
