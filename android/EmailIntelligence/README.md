# Email Intelligence Android App

Native Android application built with Kotlin and Jetpack Compose for querying Gmail using natural language.

## Features

- ✅ Google Sign-In with OAuth 2.0
- ✅ Chat-style query interface
- ✅ Real-time email summarization
- ✅ Sender analytics
- ✅ Material 3 Design
- ✅ Offline-first session management
- ✅ Secure token handling (server-side only)

## Architecture

### MVVM + Repository Pattern

```
┌──────────────────────────────────┐
│          UI Layer                │
│  (Jetpack Compose + ViewModels)  │
└────────────┬─────────────────────┘
             │
┌────────────▼─────────────────────┐
│       Repository Layer           │
│  (EmailRepository, SessionMgr)   │
└────────────┬─────────────────────┘
             │
┌────────────▼─────────────────────┐
│      Network Layer               │
│  (Retrofit + OkHttp)             │
└──────────────────────────────────┘
```

### Dependency Injection

- **Hilt**: Singleton instances for API service, repositories
- **Scoped**: ViewModels per screen

## Project Structure

```
app/src/main/
├── java/com/email/intelligence/
│   ├── ui/                    # Compose UI
│   │   ├── screens/           # Main screens
│   │   ├── components/        # Reusable components
│   │   ├── theme/             # Material 3 theming
│   │   └── navigation/        # Navigation graph
│   ├── data/                  # Data layer
│   │   ├── models/            # Data classes
│   │   ├── SessionManager.kt  # Session storage
│   │   └── EmailRepository.kt # Data operations
│   ├── network/               # API layer
│   │   ├── ApiService.kt      # Retrofit interface
│   │   └── NetworkModule.kt   # Hilt module
│   ├── auth/                  # Authentication
│   │   └── GoogleAuthManager.kt
│   ├── MainActivity.kt
│   └── EmailIntelligenceApp.kt
├── res/
│   ├── layout/
│   ├── values/
│   │   ├── strings.xml
│   │   ├── colors.xml
│   │   └── themes.xml
│   └── drawable/
└── AndroidManifest.xml
```

## Setup

### Prerequisites

- Android Studio Hedgehog (2023.1.1) or later
- JDK 17
- Android SDK API 26+ (minimum)
- Android SDK API 34 (target)

### Configuration

1. **Clone and open project**
   ```bash
   cd android/EmailIntelligence
   # Open in Android Studio
   ```

2. **Create `local.properties`**
   ```properties
   sdk.dir=/path/to/Android/sdk
   API_BASE_URL=https://your-api-gateway-url.com
   GOOGLE_CLIENT_ID=your-android-client-id.apps.googleusercontent.com
   ```

3. **Get Google Client ID**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create Android OAuth client
   - Use package name: `com.email.intelligence`
   - Get SHA-1 fingerprint:
     ```bash
     keytool -list -v -keystore ~/.android/debug.keystore \
       -alias androiddebugkey -storepass android -keypass android
     ```

4. **Sync Gradle**
   - File > Sync Project with Gradle Files

### Build

```bash
# Debug build
./gradlew assembleDebug

# Release build
./gradlew assembleRelease

# Install on device
./gradlew installDebug
```

## Key Components

### 1. Google Sign-In Flow

```kotlin
// Initialize auth manager (injected by Hilt)
@Inject lateinit var authManager: GoogleAuthManager

// Get sign-in intent
val signInIntent = authManager.getSignInIntent()
launcher.launch(signInIntent)

// Handle result
val result = authManager.handleSignInResult(data)
result.onSuccess { authCode ->
    // Send to backend
    repository.authenticate(authCode)
}
```

### 2. Session Management

```kotlin
// Save session after auth
sessionManager.saveSession(sessionId, userEmail)

// Check auth state
sessionManager.isAuthenticated.collect { isAuth ->
    if (isAuth) {
        // Show main screen
    } else {
        // Show login
    }
}

// Logout
sessionManager.clearSession()
```

### 3. Query Emails

```kotlin
// In ViewModel
viewModelScope.launch {
    _uiState.value = UiState.Loading

    repository.queryEmails(query, timeRangeDays)
        .onSuccess { result ->
            _uiState.value = UiState.Success(result)
        }
        .onFailure { error ->
            _uiState.value = UiState.Error(error.message)
        }
}
```

### 4. Compose UI

```kotlin
@Composable
fun QueryScreen(viewModel: QueryViewModel) {
    val uiState by viewModel.uiState.collectAsState()

    when (uiState) {
        is UiState.Loading -> LoadingIndicator()
        is UiState.Success -> ResultCard(uiState.data)
        is UiState.Error -> ErrorMessage(uiState.message)
        else -> QueryInput()
    }
}
```

## Testing

### Unit Tests

```bash
# Run all unit tests
./gradlew test

# With coverage
./gradlew testDebugUnitTest jacocoTestReport
```

### Instrumented Tests

```bash
# Run on connected device/emulator
./gradlew connectedAndroidTest
```

### Test Structure

```
app/src/
├── test/                    # Unit tests
│   ├── data/
│   ├── network/
│   └── auth/
└── androidTest/             # Instrumented tests
    ├── ui/
    └── integration/
```

## Security

### Best Practices Implemented

- ✅ **No token storage on device**: Only session_id and email
- ✅ **HTTPS only**: Cleartext traffic disabled
- ✅ **Certificate validation**: No SSL bypass
- ✅ **ProGuard**: Code obfuscation in release builds
- ✅ **No hardcoded secrets**: Config from build files
- ✅ **Secure storage**: DataStore with encryption

### ProGuard Rules

```proguard
# Retrofit
-keep interface com.email.intelligence.network.ApiService { *; }

# Gson models
-keep class com.email.intelligence.data.models.** { *; }

# Hilt
-keep class dagger.hilt.** { *; }
```

## Release Build

### 1. Create Keystore

```bash
keytool -genkey -v -keystore release.keystore \
  -alias email-intelligence \
  -keyalg RSA -keysize 2048 -validity 10000
```

### 2. Configure Signing

Create `keystore.properties`:
```properties
storePassword=YOUR_STORE_PASSWORD
keyPassword=YOUR_KEY_PASSWORD
keyAlias=email-intelligence
storeFile=/path/to/release.keystore
```

### 3. Build Release APK

```bash
./gradlew assembleRelease

# Output: app/build/outputs/apk/release/app-release.apk
```

### 4. Generate App Bundle (for Play Store)

```bash
./gradlew bundleRelease

# Output: app/build/outputs/bundle/release/app-release.aab
```

## Play Store Submission

### Checklist

- [ ] Version code incremented
- [ ] Version name updated
- [ ] ProGuard enabled
- [ ] Release keystore configured
- [ ] Privacy Policy URL published
- [ ] Terms of Service URL published
- [ ] App screenshots (phone + tablet)
- [ ] Feature graphic (1024x500)
- [ ] App icon (512x512)
- [ ] Short description (< 80 chars)
- [ ] Full description
- [ ] Data Safety form completed

### Data Safety Answers

**Does your app collect or share data?**
- Yes (for authentication and functionality)

**Data types collected:**
- Email address (required for authentication)
- OAuth credentials (stored server-side only)

**Data usage:**
- App functionality (email analysis)
- Not shared with third parties
- Encrypted in transit

## Performance

### Benchmarks

- App startup: < 2s (cold start)
- Query response: 2-5s (depends on email count)
- UI frame rate: 60 FPS on mid-range devices

### Optimization Tips

- Use `remember` for expensive computations
- Implement proper LazyColumn key functions
- Avoid nested scrolling containers
- Profile with Android Studio Profiler

## Troubleshooting

### Google Sign-In Fails

1. **Check SHA-1 fingerprint matches** in Google Console
2. **Verify package name** is `com.email.intelligence`
3. **Ensure OAuth client ID** is for Android (not Web)
4. **Test with test user** added in OAuth consent screen

### Network Errors

1. **Check API_BASE_URL** in local.properties
2. **Verify HTTPS** (no http://)
3. **Test with curl** to verify backend is up
4. **Check device internet** connection

### Build Errors

1. **Invalidate caches**: File > Invalidate Caches > Restart
2. **Clean build**: Build > Clean Project
3. **Update Gradle**: Check for updates
4. **Verify JDK 17**: File > Project Structure > SDK Location

## Dependencies

### Core
- `androidx.core:core-ktx:1.12.0`
- `androidx.lifecycle:lifecycle-runtime-ktx:2.7.0`
- `androidx.activity:activity-compose:1.8.2`

### Compose
- `androidx.compose.ui:ui`
- `androidx.compose.material3:material3`
- `androidx.navigation:navigation-compose:2.7.6`

### Networking
- `com.squareup.retrofit2:retrofit:2.9.0`
- `com.squareup.okhttp3:okhttp:4.12.0`

### Dependency Injection
- `com.google.dagger:hilt-android:2.48`

### Authentication
- `com.google.android.gms:play-services-auth:20.7.0`

## Roadmap

### v1.1 (Q2 2026)
- [ ] Saved queries
- [ ] Query history
- [ ] Dark mode toggle
- [ ] Attachment preview

### v2.0 (Q3 2026)
- [ ] Multi-account support
- [ ] Offline caching
- [ ] Export results to PDF
- [ ] Widget support

## Contributing

1. Fork repository
2. Create feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -m 'Add new feature'`
4. Push to branch: `git push origin feature/new-feature`
5. Submit Pull Request

## License

MIT License - See LICENSE file
