from dotenv import load_dotenv
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from suvyay.database.core import BaseORM, engine
from suvyay.database.models import *
from suvyay.api import register_routers


# Loading Environment variables
load_dotenv()

APP_NAME = os.getenv("APP_NAME")

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "").split(",")

RATE_LIMITS = [
    f"{os.getenv('RATE_LIMIT_PER_SECOND')}/second",
    f"{os.getenv('RATE_LIMIT_PER_MINUTE')}/minute"
]


# FastAPI app initialization
app = FastAPI(
    title=str(APP_NAME)
)


# Create all tables in the database based on ORM models.
BaseORM.metadata.create_all(bind=engine)


# Initialize rate limiter using client IP address as the key
limiter = Limiter(
    key_func=get_remote_address,
    default_limits = RATE_LIMITS
)

# Attach limiter to app state for global access
app.state.limiter = limiter

# Add middleware to enforce rate limiting on incoming requests
app.add_middleware(SlowAPIMiddleware)


# Allowed origins (frontend domains that can access this API)
# origins = []
origins = ["http://localhost:3000"]

# Attach CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins = CORS_ORIGINS,
    allow_credentials = True,
    allow_methods = ["*"],
    allow_headers = ["Authorization", "Content-Type"]
)


# Custom middleware to add standard security headers to responses
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Process request and get response from downstream handlers
        response = await call_next(request)
        
        # Skip Swagger routes to avoid breaking Swagger/ReDoc UI functionality
        if request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
            return response

        # Security headers to mitigate common web vulnerabilities
        headers = {
            # Prevent MIME type sniffing
            "X-Content-Type-Options": "nosniff",

            # Prevent clickjacking by disallowing iframe embedding
            "X-Frame-Options": "DENY",

            # Enforce HTTPS (only effective when served over HTTPS)
            "Strict-Transport-Security": "max-age=63072000; includeSubDomains",

            # Restrict resource loading to same origin + HTTPS images
            "Content-Security-Policy": "default-src 'self'; img-src 'self' https:;"
        }
        
        # Attach headers to response
        for k, v in headers.items():
            response.headers[k] = v

        return response
    
# Register the custom middleware
app.add_middleware(SecurityHeadersMiddleware)


# Attach all API route modules to the main app
register_routers(app)


# Simple endpoint to verify service is running
@app.get("/")
async def status_check():
    return {
        "status": "healthy"
    }
