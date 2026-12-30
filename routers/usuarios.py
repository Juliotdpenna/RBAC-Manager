import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from database.repositorio import (
    atualizar_usuario,
    cadastrar_usuario,
    consultar_usuarios,
    desativar_usuario,
    reativar_usuario,
)
from models.usuario import Usuario
from regras import exigir_alvo_menos_privilegiado
from schemas import UsuarioAtualizacao, UsuarioCriacao
from utils.auditoria import registrar_evento
from utils.autenticacao import exigir_permissao
from utils.seguranca import gerar_hash_senha

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get("")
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


@router.get("/{usuario_id}")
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


@router.post("", status_code=201)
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
        registrar_evento(
            "USUARIO_CRIADO",
            ator_id=usuario_autenticado.id,
            alvo_tipo="usuario",
            alvo_id=usuario.id,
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


@router.put("/{usuario_id}")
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

    exigir_alvo_menos_privilegiado(usuario_autenticado, usuario_existente)

    # Só os NOMES dos campos alterados vão para a auditoria, nunca os valores.
    campos_alterados = [
        campo
        for campo, novo_valor in (
            ("nome", dados.nome),
            ("matricula", dados.matricula),
            ("departamento", dados.departamento),
            ("cargo", dados.cargo),
        )
        if getattr(usuario_existente, campo) != novo_valor
    ]

    usuario_existente.nome = dados.nome
    usuario_existente.matricula = dados.matricula
    usuario_existente.departamento = dados.departamento
    usuario_existente.cargo = dados.cargo

    try:
        atualizar_usuario(usuario_existente)
        registrar_evento(
            "USUARIO_ATUALIZADO",
            ator_id=usuario_autenticado.id,
            alvo_tipo="usuario",
            alvo_id=usuario_existente.id,
            detalhes="Campos=" + (",".join(campos_alterados) or "nenhum"),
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


@router.delete("/{usuario_id}")
def excluir_usuario(
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("DESATIVAR_USUARIOS"))
):
    if usuario_id == usuario_autenticado.id:
        raise HTTPException(
            status_code=400,
            detail="Você não pode desativar a própria conta.",
        )

    alvo = next((u for u in consultar_usuarios() if u.id == usuario_id), None)

    if alvo is None:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado ou já desativado.",
        )

    exigir_alvo_menos_privilegiado(usuario_autenticado, alvo)

    try:
        desativar_usuario(usuario_id)
        registrar_evento(
            "USUARIO_DESATIVADO",
            ator_id=usuario_autenticado.id,
            alvo_tipo="usuario",
            alvo_id=usuario_id,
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


@router.patch("/{usuario_id}/reativar")
def reativar_usuario_api(
    usuario_id: int,
    usuario_autenticado=Depends(exigir_permissao("DESATIVAR_USUARIOS"))
):
    alvo = next((u for u in consultar_usuarios() if u.id == usuario_id), None)

    if alvo is None:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado ou já ativo.",
        )

    exigir_alvo_menos_privilegiado(usuario_autenticado, alvo)

    try:
        reativar_usuario(usuario_id)
        registrar_evento(
            "USUARIO_REATIVADO",
            ator_id=usuario_autenticado.id,
            alvo_tipo="usuario",
            alvo_id=usuario_id,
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
