package com.email.intelligence

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

/**
 * Application class for Email Intelligence.
 * Initializes Hilt dependency injection.
 */
@HiltAndroidApp
class EmailIntelligenceApp : Application() {
    override fun onCreate() {
        super.onCreate()
        // Additional initialization can be added here
    }
}
