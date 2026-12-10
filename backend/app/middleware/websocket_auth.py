from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.config import settings
from app.models.user import User
from urllib.parse import parse_qs
import logging

logger = logging.getLogger(__name__)

class WebSocketAuthASGIMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Only process WebSocket connections
        if scope.get("type") != "websocket":
            await self.app(scope, receive, send)
            return

        # Parse query string to get token
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        token = query_params.get("token", [None])[0]

        if not token:
            # Close WebSocket with authentication error
            await send({"type": "websocket.close", "code": 1008})
            return

        try:
            # Decode JWT token
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            email: str = payload.get("sub")
            if email is None:
                await send({"type": "websocket.close", "code": 1008})
                return

            # Load user from database
            db = SessionLocal()
            try:
                user = db.query(User).filter(User.email == email).first()
                if user is None:
                    await send({"type": "websocket.close", "code": 1008})
                    return

                # Attach user to scope state
                scope.setdefault("state", {})["user"] = user

            finally:
                db.close()

        except (JWTError, Exception) as e:
            logger.error(f"WebSocket authentication error: {e}")
            await send({"type": "websocket.close", "code": 1008})
            return

        # Forward to downstream app
        await self.app(scope, receive, send)