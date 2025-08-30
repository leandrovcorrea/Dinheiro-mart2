"""FastAPI REST API for DinheiroSmart."""
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from config.database import get_db
from services.security_service import security
from services.rate_limiter import rate_limiter
from services.cache_service import cache
import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title="DinheiroSmart API",
    description="Professional Investment Analysis API",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security_scheme = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db)
):
    """Get current authenticated user."""
    token = credentials.credentials
    payload = security.verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    
    return payload

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    client_ip = request.client.host
    path = request.url.path
    
    # Determine rate limit type based on path
    if path.startswith("/api/auth"):
        limit_type = "login"
    elif path.startswith("/api/analysis"):
        limit_type = "analysis"
    else:
        limit_type = "api"
    
    allowed, reset_time = rate_limiter.is_allowed(client_ip, limit_type)
    
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={
                "error": "Rate limit exceeded",
                "reset_in_seconds": reset_time
            }
        )
    
    response = await call_next(request)
    remaining = rate_limiter.get_remaining_requests(client_ip, limit_type)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    
    return response

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "2.0.0"}

@app.get("/api/portfolio/{portfolio_id}/performance")
async def get_portfolio_performance(
    portfolio_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get portfolio performance metrics."""
    # Implementation would go here
    return {"message": "Portfolio performance endpoint"}

@app.post("/api/analysis/valuation")
async def analyze_asset(
    ticker: str,
    current_user: dict = Depends(get_current_user)
):
    """Analyze asset valuation."""
    # Check cache first
    cache_key = f"analysis:{ticker}"
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return cached_result
    
    # Perform analysis (implementation would go here)
    result = {"ticker": ticker, "analysis": "placeholder"}
    
    # Cache result for 1 hour
    cache.set(cache_key, result, 3600)
    
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)