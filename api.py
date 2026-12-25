import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from utils.logs import logger
from utils.configuracao import configuracao_docs, obter_origens_permitidas
from routers import auth, permissoes, roles, grupos
from utils.seguranca import gerar_hash_senha

from utils.autenticacao import exigir_permissao
from database.repositorio import (
    atualizar_usuario,
    cadastrar_usuario,
    consultar_usuarios,
    desativar_usuario,
    reativar_usuario,

)
from schemas import (
    UsuarioAtualizacao,
    UsuarioCriacao,
)

from models.usuario import Usuario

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

app.include_router(auth.router)
app.include_router(permissoes.router)
app.include_router(roles.router)
app.include_router(grupos.router)

@app.get("/")
def inicio():
    return {"mensagem": "API RBAC funcionando"}


@app.get("/usuarios")
def listar_usuarios(
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_USUARIOS"))
):
    try:
        usuarios = consultar_usuarios()

        return [
            {
                "id": usuario.id,
                "nome": usuario.nome,
                "matricula": usuario.matricula,
                "departamento": usuario.departamento,
                "cargo": usuario.cargo,
                "status": usuario.status,
                "roles": [
                    {
                        "id": role.id,
                        "nome": role.nome,
                    }
                    for role in usuario.roles_diretas
                ],
            }
            for usuario in usuarios
        ]

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar usuários.",
    )

@app.get("/usuarios/{usuario_id}")
def consultar_usuario_por_id(
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_USUARIOS"))
):
    usuarios = consultar_usuarios()

    for usuario in usuarios:
        if usuario.id == usuario_id:
            return {
                "id": usuario.id,
                "nome": usuario.nome,
                "matricula": usuario.matricula,
                "departamento": usuario.departamento,
                "cargo": usuario.cargo,
                "status": usuario.status,
                "roles": [
                    {
                        "id": role.id,
                        "nome": role.nome,
                    }
                    for role in usuario.roles_diretas
                ],
            }

    raise HTTPException(
        status_code=404,
        detail="Usuário não encontrado.",
    )

@app.post("/usuarios", status_code=201)
def criar_usuario(
    dados: UsuarioCriacao,
    usuario_autenticado=Depends(exigir_permissao("CADASTRAR_USUARIOS"))
):
    usuario = Usuario(
        None,  # ID será gerado automaticamente pelo banco de dados
        dados.nome,
        dados.matricula,
        dados.departamento,
        dados.cargo,
        True,
        None,
    )

    usuario.senha_hash = gerar_hash_senha(dados.senha)

    try:
        cadastrar_usuario(usuario)
        logger.info(
            "USUARIO_CRIADO | Admin_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            usuario.id
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Matrícula já cadastrada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cadastrar usuário.",
        )

    return {
        "mensagem": "Usuário cadastrado com sucesso.",
        "id": usuario.id,
    }

@app.put("/usuarios/{usuario_id}")
def atualizar_usuario_api(
    usuario_id: int,
    dados: UsuarioAtualizacao,
    usuario_autenticado=Depends(exigir_permissao("EDITAR_USUARIOS"))
):
    usuario_existente = next(
        (u for u in consultar_usuarios() if u.id == usuario_id),
        None,
    )

    if usuario_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado.",
        )

    usuario_existente.nome = dados.nome
    usuario_existente.matricula = dados.matricula
    usuario_existente.departamento = dados.departamento
    usuario_existente.cargo = dados.cargo

    try:
        atualizar_usuario(usuario_existente)
        logger.info(
            "USUARIO_ATUALIZADO | Admin_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            usuario_existente.id
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="A matrícula informada já está cadastrada.",
        )
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado.",
        )
       
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao atualizar usuário.",
        )

    return {
        "mensagem": "Usuário atualizado com sucesso.",
        "id": usuario_existente.id,
    }

@app.delete("/usuarios/{usuario_id}")
def excluir_usuario(
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("DESATIVAR_USUARIOS"))
):
    
    if usuario_id == usuario_autenticado.id:
        raise HTTPException(
            status_code=400,
            detail="Você não pode desativar a própria conta.",
        )
    
    try:
        desativar_usuario(usuario_id)
        logger.info(
            "USUARIO_DESATIVADO | Admin_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            usuario_id
        )
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado ou já desativado.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao desativar usuário.",
        )

    return {
        "mensagem": "Usuário desativado com sucesso.",
        "id": usuario_id,
    }

@app.patch("/usuarios/{usuario_id}/reativar")
def reativar_usuario_api(
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("DESATIVAR_USUARIOS"))
):
    try:
        reativar_usuario(usuario_id)
        logger.info(
            "USUARIO_REATIVADO | Admin_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            usuario_id
        )
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado ou já ativo.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao reativar usuário.",
        )

    return {
        "mensagem": "Usuário reativado com sucesso.",
        "id": usuario_id,
    }
