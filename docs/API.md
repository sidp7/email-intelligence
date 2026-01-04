# API Documentation - Email Intelligence

RESTful API for Email Intelligence backend. All endpoints return JSON and require HTTPS.

## Base URL

```
Production: https://{api-id}.execute-api.us-east-1.amazonaws.com/production
Development: https://{api-id}.execute-api.us-east-1.amazonaws.com/development
```

## Authentication

All endpoints (except `/health`) require authentication via session_id obtained from `/auth/callback`.

## Rate Limiting

- **100 requests per hour** per user
- Rate limit headers included in responses:
  ```
  X-RateLimit-Limit: 100
  X-RateLimit-Remaining: 95
  X-RateLimit-Reset: 1234567890
  ```

## Error Responses

All errors follow this format:

```json
{
  "success": false,
  "error": {
    "message": "Human-readable error message",
    "code": "ERROR_CODE",
    "timestamp": "2026-01-04T10:30:00Z",
    "details": {
      // Optional additional context
    }
  }
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Request validation failed |
| `INVALID_JSON` | 400 | Malformed JSON in request body |
| `AUTH_EXCHANGE_FAILED` | 400 | OAuth code exchange failed |
| `MISSING_USER_ID` | 400 | Required user_id parameter missing |
| `INVALID_SESSION` | 401 | Session expired or invalid |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Server error (check CloudWatch logs) |

---

## Endpoints

### GET /health

Health check endpoint for monitoring.

**Authentication:** None required

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "service": "email-intelligence-api",
    "version": "1.0.0",
    "timestamp": "2026-01-04T10:30:00Z",
    "environment": "production"
  },
  "timestamp": "2026-01-04T10:30:00Z"
}
```

**Example:**
```bash
curl -X GET https://api.example.com/health
```

---

### POST /auth/callback

Exchange OAuth authorization code for session credentials.

**Authentication:** None required

**Request Body:**
```json
{
  "code": "4/0AbcDef...",
  "platform": "android"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `code` | string | Yes | OAuth authorization code from Google |
| `platform` | string | Yes | Platform identifier (`android`, `ios`, `web`) |

**Response:**
```json
{
  "success": true,
  "data": {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_email": "user@gmail.com",
    "expires_at": 3600
  },
  "timestamp": "2026-01-04T10:30:00Z"
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string (UUID) | Session identifier for subsequent requests |
| `user_email` | string | Authenticated user's email address |
| `expires_at` | integer | Token expiration in seconds from now |

**Errors:**

- `400 VALIDATION_ERROR`: Invalid code or platform
- `400 AUTH_EXCHANGE_FAILED`: Google rejected authorization code
- `500 INTERNAL_ERROR`: Token storage failed

**Example:**
```bash
curl -X POST https://api.example.com/auth/callback \
  -H "Content-Type: application/json" \
  -d '{
    "code": "4/0AbcDef...",
    "platform": "android"
  }'
```

---

### POST /query

Process natural language email query.

**Authentication:** Required (session_id)

**Request Body:**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user@gmail.com",
  "query": "How many emails about invoices did I get last month?",
  "time_range_days": 30
}
```

**Parameters:**

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `session_id` | string (UUID) | Yes | - | Session ID from /auth/callback |
| `user_id` | string (email) | Yes | - | User's email address |
| `query` | string | Yes | - | Natural language query (max 500 chars) |
| `time_range_days` | integer | No | 30 | Days to search (1-60) |

**Response:**
```json
{
  "success": true,
  "data": {
    "summary": "You received 12 emails about invoices last month.",
    "count": 12,
    "senders": [
      {
        "email": "billing@vendor.com",
        "count": 8
      },
      {
        "email": "invoices@supplier.com",
        "count": 4
      }
    ],
    "highlights": [
      "8 invoices from billing@vendor.com totaling $12,450",
      "4 invoices from supplier requiring payment by end of month",
      "2 overdue payment notices from vendor.com",
      "3 invoices include PDF attachments with detailed breakdowns"
    ],
    "processing_time_ms": 2340
  },
  "timestamp": "2026-01-04T10:30:00Z"
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `summary` | string | AI-generated summary of results |
| `count` | integer | **Deterministic** count of matching emails |
| `senders` | array | List of senders with email counts (sorted by frequency) |
| `highlights` | array | Key insights extracted from emails |
| `processing_time_ms` | integer | Server-side processing time in milliseconds |

**Errors:**

- `400 VALIDATION_ERROR`: Invalid query parameters
- `401 INVALID_SESSION`: Session expired or not found
- `429 RATE_LIMIT_EXCEEDED`: Too many requests
- `500 INTERNAL_ERROR`: Query processing failed

**Query Examples:**

```json
// Count queries
{"query": "How many unread emails do I have?"}
{"query": "Count emails from john@example.com this week"}

// Sender queries
{"query": "Show me all emails from vendor@supplier.com"}
{"query": "Who sent me the most emails last month?"}

// Subject queries
{"query": "Find emails about project deadline"}
{"query": "Summarize all order confirmations"}

// Attachment queries
{"query": "Emails with PDF attachments from finance team"}
{"query": "Summarize invoices including attachments"}

// Date range queries
{"query": "Unread emails from yesterday"}
{"query": "Meeting invites from last week"}

// Complex queries
{"query": "Summarize all emails from vendor X including attachments"}
{"query": "Important emails I might have missed this month"}
```

**Example:**
```bash
curl -X POST https://api.example.com/query \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_id": "user@gmail.com",
    "query": "How many emails about invoices did I get last month?",
    "time_range_days": 30
  }'
```

---

## Data Models

### SenderInfo

```typescript
interface SenderInfo {
  email: string;      // Sender email address
  count: number;      // Number of emails from this sender
}
```

---

## Best Practices

### Request Optimization

1. **Use appropriate time ranges**
   - Shorter ranges = faster responses
   - Default 30 days is recommended
   - Maximum 60 days enforced

2. **Cache session IDs**
   - Reuse session_id for multiple queries
   - Don't re-authenticate for every query

3. **Handle rate limits gracefully**
   - Implement exponential backoff
   - Monitor `X-RateLimit-Remaining` header

### Error Handling

```kotlin
// Example error handling (Kotlin)
try {
    val response = apiService.queryEmails(request)
    if (response.isSuccessful) {
        val result = response.body()?.data
        // Process result
    } else {
        when (response.code()) {
            401 -> // Re-authenticate
            429 -> // Backoff and retry
            else -> // Show error to user
        }
    }
} catch (e: Exception) {
    // Handle network errors
}
```

### Security

1. **Never log tokens or session IDs**
2. **Use HTTPS only** (HTTP requests will fail)
3. **Implement certificate pinning** (production)
4. **Validate SSL certificates** (don't disable verification)

### Performance

1. **Expected latencies:**
   - `/health`: < 100ms
   - `/auth/callback`: 500-1000ms
   - `/query`: 2000-5000ms (depends on email count)

2. **Timeouts:**
   - Connect: 30s
   - Read: 60s
   - Write: 30s

---

## Changelog

### v1.0.0 (2026-01-04)
- Initial release
- OAuth authentication
- Email query endpoint
- Health check endpoint

---

## Support

For API issues:
- **Email**: api-support@example.com
- **Status Page**: https://status.example.com
- **Documentation**: https://docs.example.com

## Rate Limit Increase

Need higher rate limits? Contact sales@example.com for Enterprise plans.
