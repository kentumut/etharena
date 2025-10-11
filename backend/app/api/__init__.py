from .auth import router as auth_router
from .ai import router as ai_router
from .question import router as question_router

routers = [auth_router, ai_router, question_router]
