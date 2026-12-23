from fastapi import APIRouter, Depends, HTTPException, Request

from database.repositorio import consultar_usuario_login
from schemas import LoginEntrada
from utils.autenticacao import (
    TEMPO_EXPIRACAO_MINUTOS,
    criar_access_token,
    obter_usuario_atual,
)
from utils.logs import logger
from utils.rate_limiting import registrar_tentativa_falha, verificar_limite
from utils.seguranca import verificar_senha, verificar_senha_falsa

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login")
def realizar_login(dados: LoginEntrada, request: Request):
    ip = request.client.host if request.client else "desconhecido"

    if not verificar_limite(ip, dados.matricula):
        logger.warning(
            "LOGIN_BLOQUEADO | IP=%s",
            ip
        )
        raise HTTPException(
            status_code=429,
            detail="Muitas tentativas de login. Aguarde 1 minuto."
        )

    registro = consultar_usuario_login(dados.matricula)

    if registro is None:
        registrar_tentativa_falha(ip, dados.matricula)
        verificar_senha_falsa(dados.senha)
        logger.warning(
            "LOGIN_FALHA | Motivo=Usuario_nao_encontrado | IP=%s",
            ip
        )
        raise HTTPException(
            status_code=401,
            detail="Matrícula ou senha inválida."
        )

    usuario_id, _, status, senha_hash = registro

    if not status or not senha_hash:
        registrar_tentativa_falha(ip, dados.matricula)
        verificar_senha_falsa(dados.senha)
        logger.warning(
            "LOGIN_FALHA | Usuario_ID=%s | Motivo=Usuario_inativo_ou_sem_hash | IP=%s",
            usuario_id,
            ip
        )
        raise HTTPException(
            status_code=401,
            detail="Matrícula ou senha inválida."
        )

    if not verificar_senha(dados.senha, senha_hash):
        registrar_tentativa_falha(ip, dados.matricula)
        logger.warning(
            "LOGIN_FALHA | Usuario_ID=%s | Motivo=Senha_invalida | IP=%s",
            usuario_id,
            ip
        )
        raise HTTPException(
            status_code=401,
            detail="Matrícula ou senha inválida."
        )

    token = criar_access_token(usuario_id)

    logger.info(
        "LOGIN_SUCESSO | Usuario_ID=%s | IP=%s",
        usuario_id,
        ip
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TEMPO_EXPIRACAO_MINUTOS * 60
    }


@router.get("/me")
def consultar_usuario_autenticado(
    usuario_autenticado=Depends(obter_usuario_atual)
):
    return {
        "id": usuario_autenticado.id,
        "nome": usuario_autenticado.nome,
        "matricula": usuario_autenticado.matricula,
        "departamento": usuario_autenticado.departamento,
        "cargo": usuario_autenticado.cargo,
        "status": usuario_autenticado.status
    }
