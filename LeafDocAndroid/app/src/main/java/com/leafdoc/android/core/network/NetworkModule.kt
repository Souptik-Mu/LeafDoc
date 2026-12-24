package com.leafdoc.android.core.network

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import com.leafdoc.android.BuildConfig
import com.leafdoc.android.core.config.ApiConfig
import com.leafdoc.android.core.security.AndroidKeystoreCipher
import com.leafdoc.android.core.security.CookieCipher
import com.leafdoc.android.core.security.EncryptedCookieStore
import com.leafdoc.android.data.remote.api.AuthApi
import dagger.Binds
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import kotlinx.serialization.json.Json
import okhttp3.CookieJar
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import java.io.File
import java.util.concurrent.TimeUnit
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
abstract class SecurityBindingsModule {
    @Binds
    @Singleton
    abstract fun bindCookieCipher(impl: AndroidKeystoreCipher): CookieCipher
}

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {
    @Provides
    @Singleton
    fun provideApiConfig(): ApiConfig = ApiConfig(
        baseUrl = BuildConfig.BASE_URL,
        isDev = BuildConfig.IS_DEV,
    )

    @Provides
    @Singleton
    fun provideJson(): Json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        encodeDefaults = false
    }

    @Provides
    @Singleton
    fun provideEncryptedCookieStore(
        cipher: CookieCipher,
        dataStore: DataStore<Preferences>,
        json: Json,
    ): EncryptedCookieStore = EncryptedCookieStore(cipher, dataStore, json)

    @Provides
    @Singleton
    fun provideAuthCookieDataStore(
        @ApplicationContext context: Context,
    ): DataStore<Preferences> = PreferenceDataStoreFactory.create(
        produceFile = { File(context.filesDir, "leafdoc_auth_cookies.preferences_pb") },
    )

    @Provides
    @Singleton
    fun providePersistentCookieJar(store: EncryptedCookieStore): PersistentCookieJar =
        PersistentCookieJar(store)

    @Provides
    @Singleton
    fun provideCookieJar(jar: PersistentCookieJar): CookieJar = jar

    @Provides
    @Singleton
    fun provideOkHttpClient(
        cookieJar: CookieJar,
        apiConfig: ApiConfig,
    ): OkHttpClient = OkHttpClient.Builder()
        .cookieJar(cookieJar)
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS) // ML inference can be slow
        .writeTimeout(30, TimeUnit.SECONDS)
        .apply {
            if (BuildConfig.DEBUG && apiConfig.isDev) {
                addInterceptor(DebugRequestLogger)
            }
        }
        .build()

    @Provides
    @Singleton
    fun provideRetrofit(
        okHttpClient: OkHttpClient,
        json: Json,
        apiConfig: ApiConfig,
    ): Retrofit = Retrofit.Builder()
        .baseUrl(apiConfig.baseUrl)
        .client(okHttpClient)
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()

    @Provides
    @Singleton
    fun provideAuthApi(retrofit: Retrofit): AuthApi = retrofit.create(AuthApi::class.java)
}
