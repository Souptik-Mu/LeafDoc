package com.leafdoc.android.core.security

import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import javax.inject.Inject
import javax.inject.Singleton

@Serializable
data class StoredAuthCookie(
    val name: String,
    val value: String,
    val domain: String,
    val path: String,
    val expiresAt: Long,
    val secure: Boolean,
    val httpOnly: Boolean,
    val hostOnly: Boolean = true,
)

/**
 * Persists only the encrypted LeafDoc authentication cookie in DataStore.
 * Plaintext JWT values never touch SharedPreferences or DataStore.
 */
@Singleton
class EncryptedCookieStore @Inject constructor(
    private val cipher: CookieCipher,
    private val dataStore: DataStore<Preferences>,
    private val json: Json = Json,
) {
    suspend fun save(cookie: StoredAuthCookie) {
        val encrypted = cipher.encrypt(json.encodeToString(cookie))
        dataStore.edit { it[COOKIE_CIPHERTEXT_KEY] = encrypted }
    }

    suspend fun read(): StoredAuthCookie? {
        val encrypted = dataStore.data.map { it[COOKIE_CIPHERTEXT_KEY] }.first() ?: return null
        return runCatching {
            json.decodeFromString<StoredAuthCookie>(cipher.decrypt(encrypted))
        }.getOrElse {
            // Corrupted or unreadable ciphertext: discard it rather than crashing startup.
            clear()
            null
        }
    }

    suspend fun clear() {
        dataStore.edit { it.remove(COOKIE_CIPHERTEXT_KEY) }
    }

    private companion object {
        val COOKIE_CIPHERTEXT_KEY = stringPreferencesKey("auth_cookie_ciphertext")
    }
}
