import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from utils.logs import logger
from utils.configuracao import configuracao_docs, obter_origens_permitidas
from routers import auth, permissoes, roles
from utils.seguranca import gerar_hash_senha

from utils.autenticacao import exigir_permissao
from database.repositorio import (
    atualizar_usuario,
    cadastrar_usuario,
    consultar_usuarios,
    consultar_roles,
    desativar_usuario,
    reativar_usuario,
    cadastrar_grupo,
    consultar_grupos,
    associar_usuario_grupo,
    associar_role_grupo,
    atualizar_grupo,
    desativar_grupo,
    reativar_grupo,
    desassociar_usuario_grupo,
    desassociar_role_grupo,
)
from schemas import (
    GrupoAtualizacao,
    GrupoEntrada,
    UsuarioAtualizacao,
    UsuarioCriacao,
)
from regras import (
    exigir_posse_das_permissoes,
)
from models.usuario import Usuario
from models.grupo import Grupo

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


@app.get("/grupos")
def listar_grupos(
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_GRUPOS"))
):
    try:
        grupos = consultar_grupos()

        return [
            {
                "id": grupo.id,
                "nome": grupo.nome,
                "descricao": grupo.descricao,
                "status": grupo.status,
                "usuarios": [
                    {
                        "id": usuario.id,
                        "nome": usuario.nome,
                    }
                    for usuario in grupo.usuarios
                ],
                "roles": [
                    {
                        "id": role.id,
                        "nome": role.nome,
                    }
                    for role in grupo.roles
                ],
            }
            for grupo in grupos
        ]

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar grupos.",
        )


@app.post("/grupos", status_code=201)
def criar_grupo(
    dados: GrupoEntrada,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_GRUPOS"))
):
    grupo = Grupo(
        None,  # ID será gerado automaticamente pelo banco de dados
        dados.nome,
        dados.descricao,
        dados.status,
    )

    try:
        cadastrar_grupo(grupo)
        logger.info(
            "GRUPO_CRIADO | Admin_ID=%s | Grupo_ID=%s",
            usuario_autenticado.id,
            grupo.id
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="ID ou nome do grupo já cadastrado, ou dados inválidos.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cadastrar grupo.",
        )

    return {
        "mensagem": "Grupo cadastrado com sucesso.",
        "id": grupo.id,
    }

@app.get("/grupos/{grupo_id}")
def consultar_grupo_por_id(
    grupo_id: int,
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_GRUPOS"))
):
    grupos = consultar_grupos()

    grupo = next(
        (g for g in grupos if g.id == grupo_id),
        None,
    )

    if grupo is None:
        raise HTTPException(
            status_code=404,
            detail="Grupo não encontrado.",
        )

    return {
        "id": grupo.id,
        "nome": grupo.nome,
        "descricao": grupo.descricao,
        "status": grupo.status,
        "usuarios": [
            {"id": usuario.id, "nome": usuario.nome}
            for usuario in grupo.usuarios
        ],
        "roles": [
            {"id": role.id, "nome": role.nome}
            for role in grupo.roles
        ],
    }


@app.put("/grupos/{grupo_id}")
def atualizar_grupo_api(
    grupo_id: int,
    dados: GrupoAtualizacao,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_GRUPOS")
    )
):
    grupo_existente = next(
        (g for g in consultar_grupos() if g.id == grupo_id),
        None,
    )

    if grupo_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Grupo não encontrado.",
        )

    grupo_existente.nome = dados.nome
    grupo_existente.descricao = dados.descricao

    try:
        atualizar_grupo(grupo_existente)
        logger.info(
            "GRUPO_ATUALIZADO | Admin_ID=%s | Grupo_ID=%s",
            usuario_autenticado.id,
            grupo_id
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Já existe um grupo com o nome informado.",
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Grupo não encontrado.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao atualizar grupo.",
        )

    return {
        "mensagem": "Grupo atualizado com sucesso.",
        "id": grupo_id,
    }


@app.delete("/grupos/{grupo_id}")
def desativar_grupo_api(
    grupo_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_GRUPOS")
    )
):
    try:
        desativar_grupo(grupo_id)
        logger.info(
            "GRUPO_DESATIVADO | Admin_ID=%s | Grupo_ID=%s",
            usuario_autenticado.id,
            grupo_id
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Grupo não encontrado ou já desativado.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao desativar grupo.",
        )

    return {
        "mensagem": "Grupo desativado com sucesso.",
        "id": grupo_id,
    }


@app.patch("/grupos/{grupo_id}/reativar")
def reativar_grupo_api(
    grupo_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_GRUPOS")
    )
):
    try:
        reativar_grupo(grupo_id)
        logger.info(
            "GRUPO_REATIVADO | Admin_ID=%s | Grupo_ID=%s",
            usuario_autenticado.id,
            grupo_id
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Grupo não encontrado ou já ativo.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao reativar grupo.",
        )

    return {
        "mensagem": "Grupo reativado com sucesso.",
        "id": grupo_id,
    }


@app.delete("/grupos/{grupo_id}/usuarios/{usuario_id}")
def remover_usuario_do_grupo(
    grupo_id: int,
    usuario_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_GRUPOS")
    )
):
    try:
        desassociar_usuario_grupo(grupo_id, usuario_id)
        logger.info(
            "USUARIO_REMOVIDO_GRUPO | Admin_ID=%s | Grupo_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            grupo_id,
            usuario_id
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Associação entre grupo e usuário não encontrada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao remover usuário do grupo.",
        )

    return {
        "mensagem": "Usuário removido do grupo com sucesso.",
        "grupo_id": grupo_id,
        "usuario_id": usuario_id,
    }


@app.delete("/grupos/{grupo_id}/roles/{role_id}")
def remover_role_do_grupo(
    grupo_id: int,
    role_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_GRUPOS")
    )
):
    try:
        desassociar_role_grupo(grupo_id, role_id)
        logger.info(
            "ROLE_REMOVIDA_GRUPO | Admin_ID=%s | Grupo_ID=%s | Role_ID=%s",
            usuario_autenticado.id,
            grupo_id,
            role_id
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Associação entre grupo e Role não encontrada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao remover Role do grupo.",
        )

    return {
        "mensagem": "Role removida do grupo com sucesso.",
        "grupo_id": grupo_id,
        "role_id": role_id,
    }


@app.post("/grupos/{grupo_id}/usuarios/{usuario_id}")
def adicionar_usuario_ao_grupo(
    grupo_id: int,
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_GRUPOS"))
):
    grupos = consultar_grupos()
    usuarios = consultar_usuarios()

    grupo = next((g for g in grupos if g.id == grupo_id), None)
    usuario_alvo = next((u for u in usuarios if u.id == usuario_id), None)

    if grupo is None:
        raise HTTPException(status_code=404, detail="Grupo não encontrado.")

    if usuario_alvo is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    if not grupo.status:
        raise HTTPException(status_code=409, detail="Grupo desativado.")

    if not usuario_alvo.status:
        raise HTTPException(status_code=409, detail="Usuário desativado.")

    if any(u.id == usuario_id for u in grupo.usuarios):
        raise HTTPException(status_code=409, detail="Usuário já pertence ao grupo.")

    exigir_posse_das_permissoes(
        usuario_autenticado,
        [
            p
            for r in grupo.roles
            if r.status
            for p in r.permissoes
            if p.status
        ],
    )

    try:
        associar_usuario_grupo(grupo_id, usuario_id)
        logger.info(
            "USUARIO_ASSOCIADO_GRUPO | Admin_ID=%s | Grupo_ID=%s | Usuario_ID=%s",
            usuario_autenticado.id,
            grupo_id,
            usuario_id
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Não foi possível realizar a associação.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao associar usuário ao grupo.",
        )

    return {
        "mensagem": "Usuário associado ao grupo com sucesso.",
        "grupo_id": grupo_id,
        "usuario_id": usuario_id,
    }


@app.post("/grupos/{grupo_id}/roles/{role_id}")
def adicionar_role_ao_grupo(
    grupo_id: int,
    role_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_GRUPOS"))
):
    grupos = consultar_grupos()
    roles = consultar_roles()

    grupo = next((g for g in grupos if g.id == grupo_id), None)
    role = next((r for r in roles if r.id == role_id), None)

    if grupo is None:
        raise HTTPException(status_code=404, detail="Grupo não encontrado.")

    if role is None:
        raise HTTPException(status_code=404, detail="Role não encontrada.")

    if not grupo.status:
        raise HTTPException(status_code=409, detail="Grupo desativado.")

    if not role.status:
        raise HTTPException(status_code=409, detail="Role desativada.")

    if any(r.id == role_id for r in grupo.roles):
        raise HTTPException(status_code=409, detail="Role já pertence ao grupo.")

    exigir_posse_das_permissoes(
        usuario_autenticado,
        [p for p in role.permissoes if p.status],
    )

    try:
        associar_role_grupo(grupo_id, role_id)
        logger.info(
            "ROLE_ASSOCIADA_GRUPO | Admin_ID=%s | Grupo_ID=%s | Role_ID=%s",
            usuario_autenticado.id,
            grupo_id,
            role_id
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Não foi possível realizar a associação.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao associar Role ao grupo.",
        )

    return {
        "mensagem": "Role associada ao grupo com sucesso.",
        "grupo_id": grupo_id,
        "role_id": role_id,
    }
