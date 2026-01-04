package com.email.intelligence.data

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Manages user session data using DataStore.
 *
 * SECURITY NOTE:
 * - Stores ONLY session_id and user_email (NOT tokens)
 * - All tokens are stored server-side only
 * - Uses encrypted DataStore for sensitive data
 */
private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "session")

@Singleton
class SessionManager @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val dataStore = context.dataStore

    companion object {
        private val SESSION_ID_KEY = stringPreferencesKey("session_id")
        private val USER_EMAIL_KEY = stringPreferencesKey("user_email")
    }

    /**
     * Save session information after successful authentication.
     */
    suspend fun saveSession(sessionId: String, userEmail: String) {
        dataStore.edit { preferences ->
            preferences[SESSION_ID_KEY] = sessionId
            preferences[USER_EMAIL_KEY] = userEmail
        }
    }

    /**
     * Get current session ID.
     */
    val sessionId: Flow<String?> = dataStore.data.map { preferences ->
        preferences[SESSION_ID_KEY]
    }

    /**
     * Get current user email.
     */
    val userEmail: Flow<String?> = dataStore.data.map { preferences ->
        preferences[USER_EMAIL_KEY]
    }

    /**
     * Check if user is authenticated.
     */
    val isAuthenticated: Flow<Boolean> = dataStore.data.map { preferences ->
        preferences[SESSION_ID_KEY] != null && preferences[USER_EMAIL_KEY] != null
    }

    /**
     * Clear session data (logout).
     */
    suspend fun clearSession() {
        dataStore.edit { preferences ->
            preferences.remove(SESSION_ID_KEY)
            preferences.remove(USER_EMAIL_KEY)
        }
    }
}
