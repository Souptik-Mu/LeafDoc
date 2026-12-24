package com.leafdoc.android.core.network

import com.leafdoc.android.core.security.CookieCipher
import com.leafdoc.android.core.security.EncryptedCookieStore
import com.leafdoc.android.data.remote.api.AuthApi
import com.leafdoc.android.data.remote.dto.auth.LoginRequest
import com.leafdoc.android.testing.InMemoryPreferencesDataStore
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.Json
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import okhttp3.Headers.Companion.headersOf
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

class PersistentCookieJarTest {
    /** Stands in for AndroidKeystoreCipher on the JVM (which requires AndroidKeyStore). */
    private class ReversibleCipher : CookieCipher {
        override fun encrypt(plaintext: String) = "ENC:" + plaintext.reversed()
        override fun decrypt(ciphertext: String) = ciphertext.removePrefix("ENC:").reversed()
    }

    // Shared across a single test to simulate an app restart: the jar is recreated,
    // the encrypted store reads the same persisted preferences.
    private val dataStore = InMemoryPreferencesDataStore()

    private fun createJar(): PersistentCookieJar =
        PersistentCookieJar(EncryptedCookieStore(ReversibleCipher(), dataStore, Json))

    private fun createApi(baseUrl: String, jar: PersistentCookieJar): AuthApi {
        val client = OkHttpClient.Builder().cookieJar(jar).build()
        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(client)
            .addConverterFactory(Json.asConverterFactory("application/json".toMediaType()))
            .build()
            .create(AuthApi::class.java)
    }

    private fun response(
        code: Int = 200,
        body: String = "{}",
        setCookie: String? = null,
    ): MockResponse = MockResponse(
        code = code,
        headers = setCookie?.let { headersOf("Set-Cookie", it) } ?: headersOf(),
        body = body,
    )

    @Test
    fun loginCookieIsSentToMeAndRestoredAfterRestart() = runTest {
        val server = MockWebServer()
        server.start()
        val api = createApi(server.url("/api/").toString(), createJar())

        server.enqueue(
            response(
                body = """{"message":"Login successful"}""",
                setCookie = "accessToken=fake-jwt; Path=/; Max-Age=86400; HttpOnly",
            ),
        )
        server.enqueue(response(body = """{"userId":42,"role":"USER","sessionId":"session-1"}"""))

        assertEquals("Login successful", api.login(LoginRequest("a@b.com", "password123")).message)
        assertEquals(42L, api.me().userId)

        assertEquals("/api/auth/login", server.takeRequest().target)
        assertEquals("accessToken=fake-jwt", server.takeRequest().headers["Cookie"])

        // Simulate an app restart using a fresh CookieJar backed by the same encrypted store.
        val restartedJar = createJar()
        restartedJar.restore()
        val restartedApi = createApi(server.url("/api/").toString(), restartedJar)
        server.enqueue(response(body = """{"userId":42,"role":"USER","sessionId":"session-1"}"""))
        assertEquals(42L, restartedApi.me().userId)
        assertEquals("accessToken=fake-jwt", server.takeRequest().headers["Cookie"])
        assertEquals(
            "Host-only auth cookie must not be sent to a different host",
            emptyList<okhttp3.Cookie>(),
            restartedJar.loadForRequest("http://other.example.com/api/auth/me".toHttpUrl()),
        )

        server.close()
    }

    @Test
    fun logoutClearsCookieAndPersistsClearedState() = runTest {
        val server = MockWebServer()
        server.start()
        val jar = createJar()
        val client = OkHttpClient.Builder().cookieJar(jar).build()

        server.enqueue(
            response(setCookie = "accessToken=fake-jwt; Path=/; Max-Age=86400; HttpOnly"),
        )
        client.newCall(Request.Builder().url(server.url("/api/auth/login")).build())
            .execute().use { it.close() }

        server.enqueue(
            response(
                code = 204,
                body = "",
                setCookie = "accessToken=; Path=/; Max-Age=0; HttpOnly",
            ),
        )
        client.newCall(Request.Builder().url(server.url("/api/auth/logout")).build())
            .execute().use { it.close() }

        server.enqueue(response())
        client.newCall(Request.Builder().url(server.url("/api/profile")).build())
            .execute().use { it.close() }

        val restartedJar = createJar()
        restartedJar.restore()
        server.enqueue(response())
        OkHttpClient.Builder().cookieJar(restartedJar).build()
            .newCall(Request.Builder().url(server.url("/api/profile")).build())
            .execute().use { it.close() }

        assertNull("login has no cookie yet", server.takeRequest().headers["Cookie"])
        assertEquals("accessToken=fake-jwt", server.takeRequest().headers["Cookie"])
        assertNull("logout cleared the cookie", server.takeRequest().headers["Cookie"])
        assertNull("cookie stays cleared after restart", server.takeRequest().headers["Cookie"])

        server.close()
    }

    @Test
    fun restore_clearsCookieWhenEnvironmentHostChanged() = runTest {
        val jar = createJar()
        val server = MockWebServer()
        server.start()
        server.enqueue(response(setCookie = "accessToken=fake-jwt; Path=/; Max-Age=86400; HttpOnly"))
        OkHttpClient.Builder().cookieJar(jar).build()
            .newCall(Request.Builder().url(server.url("/api/auth/login")).build())
            .execute().use { it.close() }
        server.close()

        // App is rebuilt against a different backend host: old cookie must be discarded.
        val restartedJar = createJar()
        restartedJar.restore(expectedHost = "production.example.com")
        assertEquals(
            emptyList<okhttp3.Cookie>(),
            restartedJar.loadForRequest(server.url("/api/auth/me")),
        )
    }
}
