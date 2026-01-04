package com.email.intelligence.data.models

import com.google.gson.annotations.SerializedName

/**
 * Data models for API communication.
 * All models are immutable data classes for thread safety.
 */

// Auth Models
data class AuthRequest(
    @SerializedName("code") val code: String,
    @SerializedName("platform") val platform: String = "android"
)

data class AuthResponse(
    @SerializedName("session_id") val sessionId: String,
    @SerializedName("user_email") val userEmail: String,
    @SerializedName("expires_at") val expiresAt: Long
)

// Query Models
data class QueryRequest(
    @SerializedName("session_id") val sessionId: String,
    @SerializedName("user_id") val userId: String,
    @SerializedName("query") val query: String,
    @SerializedName("time_range_days") val timeRangeDays: Int = 30
)

data class SenderInfo(
    @SerializedName("email") val email: String,
    @SerializedName("count") val count: Int
)

data class QueryResponse(
    @SerializedName("summary") val summary: String,
    @SerializedName("count") val count: Int,
    @SerializedName("senders") val senders: List<SenderInfo>,
    @SerializedName("highlights") val highlights: List<String>,
    @SerializedName("processing_time_ms") val processingTimeMs: Int
)

// API Wrapper Models
data class ApiResponse<T>(
    @SerializedName("success") val success: Boolean,
    @SerializedName("data") val data: T?,
    @SerializedName("error") val error: ApiError?,
    @SerializedName("timestamp") val timestamp: String?
)

data class ApiError(
    @SerializedName("message") val message: String,
    @SerializedName("code") val code: String,
    @SerializedName("details") val details: Map<String, Any>?
)

// UI Models
data class EmailQuery(
    val text: String,
    val timeRangeDays: Int = 30
)

data class QueryResult(
    val summary: String,
    val count: Int,
    val senders: List<SenderInfo>,
    val highlights: List<String>,
    val processingTimeMs: Int
)

sealed class UiState<out T> {
    object Idle : UiState<Nothing>()
    object Loading : UiState<Nothing>()
    data class Success<T>(val data: T) : UiState<T>()
    data class Error(val message: String, val code: String? = null) : UiState<Nothing>()
}
