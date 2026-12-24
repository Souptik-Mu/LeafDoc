package com.leafdoc.android.core.security

import androidx.datastore.preferences.core.stringPreferencesKey
import com.leafdoc.android.testing.InMemoryPreferencesDataStore
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class EncryptedCookieStoreTest {
    /** Stands in for AndroidKeystoreCipher on the JVM (which requires AndroidKeyStore). */
    private class ReversibleCipher : CookieCipher {
        override fun encrypt(plaintext: String): String =
            "ENC:" + plaintext.reversed()

        override fun decrypt(ciphertext: String): String =
            ciphertext.removePrefix("ENC:").reversed()
    }

    private val cipher = ReversibleCipher()
    private val cookieCiphertextKey = stringPreferencesKey("auth_cookie_ciphertext")

    private fun createStore(dataStore: InMemoryPreferencesDataStore = InMemoryPreferencesDataStore()) =
        EncryptedCookieStore(cipher, dataStore) to dataStore

    @Test
    fun saveAndRead_roundTripsEncryptedCookie() = runTest {
        val (store, dataStore) = createStore()
        val cookie = StoredAuthCookie(
            name = "accessToken",
            value = "jwt-should-never-be-plaintext",
            domain = "10.0.2.2",
            path = "/",
            expiresAt = 1_900_000_000_000L,
            secure = false,
            httpOnly = true,
        )

        store.save(cookie)
        assertEquals(cookie, store.read())

        val ciphertext = dataStore.data.first()[cookieCiphertextKey]
        assertFalse("Plaintext JWT must never enter preferences", ciphertext!!.contains("jwt-should-never-be-plaintext"))
    }

    @Test
    fun clear_removesStoredCookie() = runTest {
        val (store, dataStore) = createStore()
        store.save(
            StoredAuthCookie("accessToken", "value", "localhost", "/", 1L, false, true),
        )
        store.clear()
        assertNull(store.read())
        assertNull(dataStore.data.first()[cookieCiphertextKey])
    }

    @Test
    fun corruptedCiphertext_isDiscardedInsteadOfCrashing() = runTest {
        val (store, dataStore) = createStore()
        store.save(
            StoredAuthCookie("accessToken", "value", "localhost", "/", 1L, false, true),
        )
        // Overwrite with garbage ciphertext that cannot decrypt/parse.
        dataStore.updateData { current ->
            current.toMutablePreferences().apply {
                this[cookieCiphertextKey] = "NOT_ENCRYPTED_GARBAGE"
            }.toPreferences()
        }
        assertNull(store.read())
    }
}
