from fastapi import FastAPI

from app.api.routes.user_routes import router as router_user

app = FastAPI()

@app.get('/health-check')
def health_check():
    return 'Rodando e funcionando - Hello There'

app.include_router(router_user)