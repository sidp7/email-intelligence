package com.email.intelligence.auth

import android.content.Context
import android.content.Intent
import com.email.intelligence.BuildConfig
import com.google.android.gms.auth.api.signin.GoogleSignIn
import com.google.android.gms.auth.api.signin.GoogleSignInAccount
import com.google.android.gms.auth.api.signin.GoogleSignInClient
import com.google.android.gms.auth.api.signin.GoogleSignInOptions
import com.google.android.gms.common.api.ApiException
import com.google.android.gms.common.api.Scope
import com.google.android.gms.tasks.Task
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Manages Google OAuth authentication flow.
 * Handles sign-in, sign-out, and authorization code retrieval.
 *
 * SECURITY NOTE: This implementation follows best practices:
 * - Uses authorization code flow (not implicit)
 * - Requests only gmail.readonly scope
 * - Never stores tokens client-side
 * - Sends auth code to backend for token exchange
 */
@Singleton
class GoogleAuthManager @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val googleSignInClient: GoogleSignInClient

    init {
        val gso = GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN)
            .requestEmail()
            .requestServerAuthCode(BuildConfig.GOOGLE_CLIENT_ID)
            .requestScopes(Scope(GMAIL_READONLY_SCOPE))
            .build()

        googleSignInClient = GoogleSignIn.getClient(context, gso)
    }

    /**
     * Get sign-in intent for launching Google Sign-In flow.
     */
    fun getSignInIntent(): Intent {
        return googleSignInClient.signInIntent
    }

    /**
     * Parse sign-in result from activity result.
     *
     * @param data Intent data from onActivityResult
     * @return Authorization code or null if sign-in failed
     */
    suspend fun handleSignInResult(data: Intent?): Result<String> {
        return try {
            val task = GoogleSignIn.getSignedInAccountFromIntent(data)
            val account = task.getResult(ApiException::class.java)

            val authCode = account?.serverAuthCode
            if (authCode != null) {
                Result.success(authCode)
            } else {
                Result.failure(Exception("Failed to get authorization code"))
            }
        } catch (e: ApiException) {
            Result.failure(Exception("Google Sign-In failed: ${e.statusCode}"))
        }
    }

    /**
     * Get currently signed-in Google account.
     */
    fun getSignedInAccount(): GoogleSignInAccount? {
        return GoogleSignIn.getLastSignedInAccount(context)
    }

    /**
     * Sign out from Google account.
     */
    suspend fun signOut(): Result<Unit> {
        return try {
            googleSignInClient.signOut()
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Revoke access to the app (full disconnect).
     */
    suspend fun revokeAccess(): Result<Unit> {
        return try {
            googleSignInClient.revokeAccess()
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    companion object {
        // Gmail read-only scope - the ONLY scope we request
        const val GMAIL_READONLY_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
    }
}
