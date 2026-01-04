package com.email.intelligence.network

import com.email.intelligence.data.models.*
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST

/**
 * Retrofit API service interface.
 * Defines all backend endpoints with type-safe methods.
 */
interface ApiService {

    @POST("auth/callback")
    suspend fun authenticateWithCode(
        @Body request: AuthRequest
    ): Response<ApiResponse<AuthResponse>>

    @POST("query")
    suspend fun queryEmails(
        @Body request: QueryRequest
    ): Response<ApiResponse<QueryResponse>>

    @GET("health")
    suspend fun getHealthStatus(): Response<ApiResponse<Map<String, Any>>>

    companion object {
        const val BASE_URL_KEY = "API_BASE_URL"
    }
}
