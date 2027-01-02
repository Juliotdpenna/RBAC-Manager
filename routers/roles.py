import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from database.repositorio import (
    associar_permissao_role,
    atualizar_role,
    cadastrar_role,
    consultar_permissoes,
    consultar_roles,
    desassociar_permissao_role,
    desativar_role,
    reativar_role,
)
from models.role import Role
from regras import bloquear_role_protegida, exigir_posse_das_permissoes
from schemas import RoleAtualizacao, RoleEntrada
from utils.auditoria import registrar_evento
from utils.autenticacao import exigir_permissao

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("")
def listar_roles(
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_ROLES"))
):
    roles = consultar_roles()

    return [
        {
            "id": role.id,
            "nome": role.nome,
            "descricao": role.descricao,
            "status": role.status,
            "permissoes": [
                {
                    "id": permissao.id,
                    "nome": permissao.nome,
                }
                for permissao in role.permissoes
            ],
        }
        for role in roles
    ]


@router.post("", status_code=201)
def criar_role(
    dados: RoleEntrada,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    role = Role(
        None,  # ID será gerado automaticamente pelo banco de dados
        dados.nome,
        dados.descricao,
        True,  # Nova role começa ativa
    )

    try:
        cadastrar_role(role)
        registrar_evento(
            "ROLE_CRIADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role.id,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="ID ou nome da Role já cadastrado, ou dados inválidos.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cadastrar Role.",
        )

    return {
        "mensagem": "Role cadastrada com sucesso.",
        "id": role.id,
    }


@router.post("/{role_id}/permissoes/{permissao_id}")
def associar_permissao_a_role(
    role_id: int,
    permissao_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    permissao = next(
        (p for p in consultar_permissoes() if p.id == permissao_id),
        None,
    )

    if permissao is None:
        raise HTTPException(
            status_code=404,
            detail="Permissão não encontrada.",
        )

    if not permissao.status:
        raise HTTPException(
            status_code=409,
            detail="Permissão desativada.",
        )

    exigir_posse_das_permissoes(usuario_autenticado, [permissao])

    try:
        associar_permissao_role(role_id, permissao_id)
        registrar_evento(
            "PERMISSAO_ASSOCIADA_ROLE",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role_id,
            detalhes=f"Permissao_ID={permissao_id}",
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Associação já existente ou dados inválidos.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao associar permissão à Role.",
        )

    return {
        "mensagem": "Permissão associada à Role com sucesso.",
        "role_id": role_id,
        "permissao_id": permissao_id,
    }


@router.get("/{role_id}/permissoes")
def listar_permissoes_da_role(
    role_id: int,
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_ROLES"))
):
    roles = consultar_roles()

    role = next(
        (r for r in roles if r.id == role_id),
        None,
    )

    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Role não encontrada.",
        )

    return [
        {
            "id": permissao.id,
            "nome": permissao.nome,
            "descricao": permissao.descricao,
            "status": permissao.status,
        }
        for permissao in role.permissoes
    ]


@router.put("/{role_id}")
def atualizar_role_api(
    role_id: int,
    dados: RoleAtualizacao,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    bloquear_role_protegida(role_id)

    role_existente = next(
        (r for r in consultar_roles() if r.id == role_id),
        None,
    )

    if role_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Role não encontrada.",
        )

    # Só os NOMES dos campos alterados vão para a auditoria, nunca os valores.
    campos_alterados = [
        campo
        for campo, novo_valor in (
            ("nome", dados.nome),
            ("descricao", dados.descricao),
        )
        if getattr(role_existente, campo) != novo_valor
    ]

    role_existente.nome = dados.nome
    role_existente.descricao = dados.descricao

    try:
        atualizar_role(role_existente)
        registrar_evento(
            "ROLE_ATUALIZADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role_id,
            detalhes="Campos=" + (",".join(campos_alterados) or "nenhum"),
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Já existe uma Role com os dados informados.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao atualizar Role.",
        )

    return {
        "mensagem": "Role atualizada com sucesso.",
        "id": role_id,
    }


@router.delete("/{role_id}")
def desativar_role_api(
    role_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    bloquear_role_protegida(role_id)

    try:
        desativar_role(role_id)
        registrar_evento(
            "ROLE_DESATIVADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role_id,
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Role não encontrada ou já desativada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao desativar Role.",
        )

    return {
        "mensagem": "Role desativada com sucesso.",
        "id": role_id,
    }


@router.patch("/{role_id}/reativar")
def reativar_role_api(
    role_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    role = next((r for r in consultar_roles() if r.id == role_id), None)

    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Role não encontrada ou já ativa.",
        )

    exigir_posse_das_permissoes(
        usuario_autenticado,
        [p for p in role.permissoes if p.status],
    )

    try:
        reativar_role(role_id)
        registrar_evento(
            "ROLE_REATIVADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role_id,
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Role não encontrada ou já ativa.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao reativar Role.",
        )

    return {
        "mensagem": "Role reativada com sucesso.",
        "id": role_id,
    }


@router.delete("/{role_id}/permissoes/{permissao_id}")
def remover_permissao_da_role(
    role_id: int,
    permissao_id: int,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_ROLES"))
):
    bloquear_role_protegida(role_id)

    try:
        desassociar_permissao_role(role_id, permissao_id)
        registrar_evento(
            "PERMISSAO_REMOVIDA_ROLE",
            ator_id=usuario_autenticado.id,
            alvo_tipo="role",
            alvo_id=role_id,
            detalhes=f"Permissao_ID={permissao_id}",
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Associação entre Role e permissão não encontrada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao remover permissão da Role.",
        )

    return {
        "mensagem": "Permissão removida da Role com sucesso.",
        "role_id": role_id,
        "permissao_id": permissao_id,
    }
