package com.leafdoc.android.core.common

import kotlinx.coroutines.CancellationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import retrofit2.HttpException
import java.io.IOException

enum class ApiError {
    BAD_REQUEST,
    UNAUTHORIZED,
    FORBIDDEN,
    NOT_FOUND,
    CONFLICT,
    PAYLOAD_TOO_LARGE,
    RATE_LIMITED,
    SERVER_ERROR,
    NETWORK,
    UNKNOWN,
}

sealed interface NetworkResult<out T> {
    data class Success<T>(val data: T) : NetworkResult<T>
    data class Failure(val error: ApiError, val message: String? = null) : NetworkResult<Nothing>
}

@Serializable
private data class ApiErrorBody(val error: String? = null, val message: String? = null)

private val errorJson = Json { ignoreUnknownKeys = true }

/** Maps Retrofit/HTTP exceptions into deliberate, testable UI-facing outcomes. */
suspend fun <T> safeApiCall(block: suspend () -> T): NetworkResult<T> = try {
    NetworkResult.Success(block())
} catch (e: CancellationException) {
    // Coroutine cancellation is control flow, never an API failure.
    throw e
} catch (e: HttpException) {
    val body = e.response()?.errorBody()?.string()?.let { raw ->
        runCatching { errorJson.decodeFromString<ApiErrorBody>(raw) }.getOrNull()
    }
    NetworkResult.Failure(
        error = when (e.code()) {
            400 -> ApiError.BAD_REQUEST
            401 -> ApiError.UNAUTHORIZED
            403 -> ApiError.FORBIDDEN
            404 -> ApiError.NOT_FOUND
            409 -> ApiError.CONFLICT
            413 -> ApiError.PAYLOAD_TOO_LARGE
            429 -> ApiError.RATE_LIMITED
            else -> ApiError.SERVER_ERROR
        },
        message = body?.message ?: body?.error,
    )
} catch (e: IOException) {
    NetworkResult.Failure(ApiError.NETWORK, "Cannot reach the server. Is the backend running?")
} catch (e: Exception) {
    NetworkResult.Failure(ApiError.UNKNOWN, "An unexpected error occurred")
}
