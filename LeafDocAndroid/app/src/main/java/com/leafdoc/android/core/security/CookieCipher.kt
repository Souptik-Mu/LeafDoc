package com.leafdoc.android.core.security

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.io.encoding.Base64
import kotlin.io.encoding.ExperimentalEncodingApi

/** Abstraction over encryption so cookie storage can be unit-tested on the JVM. */
interface CookieCipher {
    fun encrypt(plaintext: String): String
    fun decrypt(ciphertext: String): String
}

/**
 * AES-256-GCM encryption with a key generated inside AndroidKeyStore.
 * The key never leaves the secure hardware/keystore and is never written to disk.
 * Ciphertext format: Base64(12-byte IV || GCM ciphertext+tag).
 */
@Singleton
class AndroidKeystoreCipher @Inject constructor() : CookieCipher {
    private val keyAlias = "leafdoc_auth_cookie_key"

    private fun loadOrCreateKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (keyStore.getKey(keyAlias, null) as? SecretKey)?.let { return it }

        val spec = KeyGenParameterSpec.Builder(
            keyAlias,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .build()

        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
            .apply { init(spec) }
            .generateKey()
    }

    @OptIn(ExperimentalEncodingApi::class)
    override fun encrypt(plaintext: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.ENCRYPT_MODE, loadOrCreateKey())
        }
        val iv = cipher.iv
        val encrypted = cipher.doFinal(plaintext.toByteArray(Charsets.UTF_8))
        return Base64.encode(iv + encrypted)
    }

    @OptIn(ExperimentalEncodingApi::class)
    override fun decrypt(ciphertext: String): String {
        val raw = Base64.decode(ciphertext)
        require(raw.size > GCM_IV_LENGTH) { "Encrypted cookie is truncated" }
        val iv = raw.copyOfRange(0, GCM_IV_LENGTH)
        val encrypted = raw.copyOfRange(GCM_IV_LENGTH, raw.size)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.DECRYPT_MODE, loadOrCreateKey(), GCMParameterSpec(GCM_TAG_BITS, iv))
        }
        return String(cipher.doFinal(encrypted), Charsets.UTF_8)
    }

    private companion object {
        const val GCM_IV_LENGTH = 12
        const val GCM_TAG_BITS = 128
    }
}
