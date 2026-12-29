import pytest
from fastapi.testclient import TestClient

import utils.autenticacao as autenticacao
from api import app
from models.permissao import Permissao
from models.usuario import Usuario
from routers import auth as rota_auth
from utils.autenticacao import obter_usuario_atual
from utils.rate_limiting import LIMITE_POR_IP

client = TestClient(app)

CORPO_LOGIN = {"matricula": "12345", "senha": "senha-ficticia"}


def test_login_com_matricula_inexistente_gera_evento(
    monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(rota_auth, "consultar_usuario_login", lambda matricula: None)
    monkeypatch.setattr(rota_auth, "verificar_senha_falsa", lambda senha: None)

    client.post(
        "/auth/login",
        json={"matricula": "texto-digitado-no-campo-errado", "senha": "senha-ficticia"},
    )

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "LOGIN_FALHA"
    assert evento["resultado"] == "NEGADO"
    assert evento["ator_id"] is None
    assert evento["ip"] == "testclient"
    assert "texto-digitado-no-campo-errado" not in str(evento)


def test_login_com_senha_incorreta_gera_evento_sobre_a_conta(
    monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(
        rota_auth,
        "consultar_usuario_login",
        lambda matricula: (1, "12345", True, "hash-ficticio"),
    )
    monkeypatch.setattr(rota_auth, "verificar_senha", lambda senha, hash_: False)

    client.post("/auth/login", json=CORPO_LOGIN)

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "LOGIN_FALHA"
    assert evento["alvo_tipo"] == "usuario"
    assert evento["alvo_id"] == 1
    assert evento["ator_id"] is None
    assert "senha-ficticia" not in str(evento)


def test_login_com_sucesso_gera_evento(monkeypatch, eventos_auditoria):
    monkeypatch.setattr(
        rota_auth,
        "consultar_usuario_login",
        lambda matricula: (1, "12345", True, "hash-ficticio"),
    )
    monkeypatch.setattr(rota_auth, "verificar_senha", lambda senha, hash_: True)
    monkeypatch.setattr(rota_auth, "criar_access_token", lambda usuario_id: "token")

    client.post("/auth/login", json=CORPO_LOGIN)

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "LOGIN_SUCESSO"
    assert evento["resultado"] == "SUCESSO"
    assert evento["ator_id"] == 1
    assert "token" not in str(evento)


def test_bloqueio_por_excesso_de_tentativas_gera_evento(
    monkeypatch, eventos_auditoria
):
    monkeypatch.setattr(rota_auth, "consultar_usuario_login", lambda matricula: None)
    monkeypatch.setattr(rota_auth, "verificar_senha_falsa", lambda senha: None)

    for _ in range(LIMITE_POR_IP):
        client.post("/auth/login", json=CORPO_LOGIN)

    resposta = client.post("/auth/login", json=CORPO_LOGIN)

    assert resposta.status_code == 429
    assert eventos_auditoria[-1]["acao"] == "LOGIN_BLOQUEADO"
    assert eventos_auditoria[-1]["resultado"] == "NEGADO"


@pytest.fixture
def usuario_sem_permissao(monkeypatch):
    usuario = Usuario(7, "Sem Acesso", "M7", "TI", "Cargo", True, None)
    permissao = Permissao(1, "DESATIVAR_USUARIOS", "descricao", True)

    app.dependency_overrides[obter_usuario_atual] = lambda: usuario
    monkeypatch.setattr(autenticacao, "consultar_permissoes", lambda: [permissao])

    usuario.pode_acessar = lambda permissao_exigida: False

    yield usuario

    app.dependency_overrides.clear()


def test_acesso_negado_gera_evento(usuario_sem_permissao, eventos_auditoria):
    resposta = client.delete("/usuarios/9")

    assert resposta.status_code == 403

    evento = eventos_auditoria[-1]

    assert evento["acao"] == "ACESSO_NEGADO"
    assert evento["resultado"] == "NEGADO"
    assert evento["ator_id"] == 7
    assert "DESATIVAR_USUARIOS" in evento["detalhes"]
