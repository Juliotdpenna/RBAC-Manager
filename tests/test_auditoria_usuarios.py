import pytest
from fastapi.testclient import TestClient

import utils.autenticacao as autenticacao
from api import app
from models.permissao import Permissao
from models.usuario import Usuario
from routers import usuarios as rota_usuarios
from utils.autenticacao import obter_usuario_atual

client = TestClient(app)

PERMISSOES_DO_ADMIN = ["CADASTRAR_USUARIOS", "EDITAR_USUARIOS", "DESATIVAR_USUARIOS"]


@pytest.fixture
def admin(monkeypatch):
    usuario = Usuario(7, "Admin", "M7", "TI", "Cargo", True, None)

    permissoes = [
        Permissao(indice + 1, nome, "descricao", True)
        for indice, nome in enumerate(PERMISSOES_DO_ADMIN)
    ]

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: permissoes)

    usuario.pode_acessar = lambda permissao: True

    yield usuario

    app.dependency_overrides.clear()


def criar_alvo(status=True):
    return Usuario(9, "Nome Antigo", "M9", "TI", "Analista", status, None)


def test_criar_usuario_gera_evento(admin, monkeypatch, eventos_auditoria):
    def cadastrar_falso(usuario):
        usuario.id = 42

    monkeypatch.setattr(rota_usuarios, "cadastrar_usuario", cadastrar_falso)

    resposta = client.post(
        "/usuarios",
        json={
            "nome": "Maria Souza",
            "matricula": "MAT-NOVA-1",
            "departamento": "TI",
            "cargo": "Analista",
            "senha": "senha-bem-longa-123",
        },
    )

    assert resposta.status_code == 201

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "USUARIO_CRIADO"
    assert evento["ator_id"] == 7
    assert evento["alvo_tipo"] == "usuario"
    assert evento["alvo_id"] == 42
    assert "senha-bem-longa-123" not in str(evento)
    assert "Maria Souza" not in str(evento)


def test_atualizar_usuario_registra_so_os_nomes_dos_campos(
    admin, monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(rota_usuarios, "consultar_usuarios", lambda: [criar_alvo()])
    monkeypatch.setattr(rota_usuarios, "atualizar_usuario", lambda usuario: None)

    resposta = client.put(
        "/usuarios/9",
        json={
            "nome": "Nome Novo",
            "matricula": "M9",
            "departamento": "TI",
            "cargo": "Gerente",
        },
    )

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "USUARIO_ATUALIZADO"
    assert evento["alvo_id"] == 9
    assert evento["detalhes"] == "Campos=nome,cargo"
    assert "Nome Novo" not in str(evento)
    assert "Gerente" not in str(evento)


def test_desativar_usuario_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(rota_usuarios, "consultar_usuarios", lambda: [criar_alvo()])
    monkeypatch.setattr(rota_usuarios, "desativar_usuario", lambda usuario_id: None)

    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "USUARIO_DESATIVADO"
    assert evento["ator_id"] == 7
    assert evento["alvo_id"] == 9


def test_reativar_usuario_gera_evento(admin, monkeypatch, eventos_auditoria):
    monkeypatch.setattr(
        rota_usuarios, "consultar_usuarios", lambda: [criar_alvo(status=False)]
    )
    monkeypatch.setattr(rota_usuarios, "reativar_usuario", lambda usuario_id: None)

    resposta = client.patch("/usuarios/9/reativar")

    assert resposta.status_code == 200

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "USUARIO_REATIVADO"
    assert evento["alvo_id"] == 9


def test_operacao_que_falha_nao_gera_evento_de_sucesso(
    admin, monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(rota_usuarios, "consultar_usuarios", lambda: [criar_alvo()])

    def falhar(usuario_id):
        raise ValueError("já desativado")

    monkeypatch.setattr(rota_usuarios, "desativar_usuario", falhar)

    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 404
    assert eventos_auditoria == []
