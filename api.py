from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, grupos, permissoes, roles, usuarios
from utils.auditoria import ip_da_requisicao
from utils.configuracao import configuracao_docs, obter_origens_permitidas

app = FastAPI(
    title="Plataforma RBAC",
    description="API de gerenciamento de controle de acesso baseado em funções",
    version="0.1.0",
    **configuracao_docs(),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=obter_origens_permitidas(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def guardar_ip_da_requisicao(request: Request, call_next):
    ip = request.client.host if request.client else None
    marcador = ip_da_requisicao.set(ip)

    try:
        return await call_next(request)
    finally:
        ip_da_requisicao.reset(marcador)


app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(permissoes.router)
app.include_router(roles.router)
app.include_router(grupos.router)


@app.get("/")
def inicio():
    return {"mensagem": "API RBAC funcionando"}
