package com.email.intelligence.data

import com.email.intelligence.data.models.*
import com.email.intelligence.network.ApiService
import kotlinx.coroutines.flow.first
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Repository for email-related operations.
 * Handles API communication and data mapping.
 */
@Singleton
class EmailRepository @Inject constructor(
    private val apiService: ApiService,
    private val sessionManager: SessionManager
) {

    /**
     * Authenticate user with authorization code.
     */
    suspend fun authenticate(authCode: String): Result<AuthResponse> {
        return try {
            val request = AuthRequest(code = authCode, platform = "android")
            val response = apiService.authenticateWithCode(request)

            if (response.isSuccessful) {
                val body = response.body()
                if (body?.success == true && body.data != null) {
                    // Save session locally
                    sessionManager.saveSession(body.data.sessionId, body.data.userEmail)
                    Result.success(body.data)
                } else {
                    val errorMsg = body?.error?.message ?: "Authentication failed"
                    Result.failure(Exception(errorMsg))
                }
            } else {
                Result.failure(Exception("Authentication failed: ${response.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Query emails with natural language.
     */
    suspend fun queryEmails(query: String, timeRangeDays: Int = 30): Result<QueryResult> {
        return try {
            val sessionId = sessionManager.sessionId.first()
            val userId = sessionManager.userEmail.first()

            if (sessionId == null || userId == null) {
                return Result.failure(Exception("Not authenticated"))
            }

            val request = QueryRequest(
                sessionId = sessionId,
                userId = userId,
                query = query,
                timeRangeDays = timeRangeDays
            )

            val response = apiService.queryEmails(request)

            if (response.isSuccessful) {
                val body = response.body()
                if (body?.success == true && body.data != null) {
                    val result = QueryResult(
                        summary = body.data.summary,
                        count = body.data.count,
                        senders = body.data.senders,
                        highlights = body.data.highlights,
                        processingTimeMs = body.data.processingTimeMs
                    )
                    Result.success(result)
                } else {
                    val errorMsg = body?.error?.message ?: "Query failed"
                    Result.failure(Exception(errorMsg))
                }
            } else {
                when (response.code()) {
                    401 -> Result.failure(Exception("Session expired. Please sign in again."))
                    429 -> Result.failure(Exception("Rate limit exceeded. Please try again later."))
                    else -> Result.failure(Exception("Query failed: ${response.code()}"))
                }
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Sign out user and clear session.
     */
    suspend fun signOut() {
        sessionManager.clearSession()
    }
}
