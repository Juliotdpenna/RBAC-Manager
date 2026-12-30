import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from database.repositorio import (
    atualizar_permissao,
    cadastrar_permissao,
    consultar_permissoes,
    desativar_permissao,
    reativar_permissao,
)
from models.permissao import Permissao
from regras import PERMISSOES_PROTEGIDAS
from schemas import PermissaoAtualizacao, PermissaoEntrada
from utils.auditoria import registrar_evento
from utils.autenticacao import exigir_permissao

router = APIRouter(prefix="/permissoes", tags=["Permissões"])


@router.get("")
def listar_permissoes(
    usuario_autenticado=Depends(exigir_permissao("VISUALIZAR_PERMISSOES"))
):
    permissoes = consultar_permissoes()

    return [
        {
            "id": permissao.id,
            "nome": permissao.nome,
            "descricao": permissao.descricao,
            "status": permissao.status,
        }
        for permissao in permissoes
    ]


@router.post("", status_code=201)
def criar_permissao(
    dados: PermissaoEntrada,
    usuario_autenticado=Depends(exigir_permissao("GERENCIAR_PERMISSOES"))
):
    permissao = Permissao(
        None,  # ID será gerado automaticamente pelo banco de dados
        dados.nome,
        dados.descricao,
        dados.status,
    )

    try:
        cadastrar_permissao(permissao)
        registrar_evento(
            "PERMISSAO_CRIADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="permissao",
            alvo_id=permissao.id,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="ID ou nome da permissão já cadastrado, ou dados inválidos.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cadastrar permissão.",
        )

    return {
        "mensagem": "Permissão cadastrada com sucesso.",
        "id": permissao.id,
    }


@router.delete("/{permissao_id}")
def excluir_permissao(
    permissao_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_PERMISSOES")
    )
):
    alvo = next(
        (p for p in consultar_permissoes() if p.id == permissao_id),
        None,
    )

    if alvo is not None and alvo.nome in PERMISSOES_PROTEGIDAS:
        raise HTTPException(
            status_code=409,
            detail="Esta permissão é protegida e não pode ser desativada.",
        )

    try:
        desativar_permissao(permissao_id)
        registrar_evento(
            "PERMISSAO_DESATIVADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="permissao",
            alvo_id=permissao_id,
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Permissão não encontrada ou já desativada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao desativar permissão.",
        )

    return {
        "mensagem": "Permissão desativada com sucesso.",
        "id": permissao_id,
    }


@router.put("/{permissao_id}")
def atualizar_permissao_api(
    permissao_id: int,
    dados: PermissaoAtualizacao,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_PERMISSOES")
    )
):
    permissao_existente = next(
        (p for p in consultar_permissoes() if p.id == permissao_id),
        None,
    )

    if permissao_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Permissão não encontrada.",
        )

    if permissao_existente.nome in PERMISSOES_PROTEGIDAS:
        raise HTTPException(
            status_code=409,
            detail="Esta permissão é protegida e não pode ser alterada.",
        )

    # Só os NOMES dos campos alterados vão para a auditoria, nunca os valores.
    campos_alterados = [
        campo
        for campo, novo_valor in (
            ("nome", dados.nome),
            ("descricao", dados.descricao),
        )
        if getattr(permissao_existente, campo) != novo_valor
    ]

    permissao_existente.nome = dados.nome
    permissao_existente.descricao = dados.descricao

    try:
        atualizar_permissao(permissao_existente)
        registrar_evento(
            "PERMISSAO_ATUALIZADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="permissao",
            alvo_id=permissao_id,
            detalhes="Campos=" + (",".join(campos_alterados) or "nenhum"),
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Já existe uma permissão com o nome informado.",
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Permissão não encontrada.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao atualizar permissão.",
        )

    return {
        "mensagem": "Permissão atualizada com sucesso.",
        "id": permissao_id,
    }


@router.patch("/{permissao_id}/reativar")
def reativar_permissao_api(
    permissao_id: int,
    usuario_autenticado=Depends(
        exigir_permissao("GERENCIAR_PERMISSOES")
    )
):
    try:
        reativar_permissao(permissao_id)
        registrar_evento(
            "PERMISSAO_REATIVADA",
            ator_id=usuario_autenticado.id,
            alvo_tipo="permissao",
            alvo_id=permissao_id,
        )

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Permissão não encontrada ou já ativa.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao reativar permissão.",
        )

    return {
        "mensagem": "Permissão reativada com sucesso.",
        "id": permissao_id,
    }
