from contextvars import ContextVar

from database.repositorio import registrar_auditoria
from utils.logs import logger

# Guarda o IP da requisição em andamento, para os eventos não precisarem
# receber o IP em cada rota (será preenchido por um middleware).
ip_da_requisicao = ContextVar("ip_da_requisicao", default=None)

TAMANHO_MAXIMO_DETALHES = 500


def _limpar_texto(texto):
    """Evita quebra de linha e excesso de tamanho em texto vindo de fora."""
    if texto is None:
        return None

    texto = str(texto).replace("\n", " ").replace("\r", " ")

    return texto[:TAMANHO_MAXIMO_DETALHES]


def registrar_evento(
    acao,
    ator_id=None,
    alvo_tipo=None,
    alvo_id=None,
    resultado="SUCESSO",
    detalhes=None,
    ip=None,
):
    """Registra um evento de acesso no arquivo de log e na trilha de auditoria.

    Nunca coloque senhas, tokens ou hashes em `detalhes`.
    Uma falha ao gravar no banco não interrompe a operação: ela é anotada
    no arquivo de log, que continua registrando o evento.
    """
    ip = ip or ip_da_requisicao.get()
    detalhes = _limpar_texto(detalhes)

    mensagem = "%s | Ator_ID=%s | Alvo=%s:%s | Resultado=%s | IP=%s"
    argumentos = (acao, ator_id, alvo_tipo, alvo_id, resultado, ip)

    if resultado == "SUCESSO":
        logger.info(mensagem, *argumentos)
    else:
        logger.warning(mensagem, *argumentos)

    try:
        registrar_auditoria(
            acao=acao,
            ator_id=ator_id,
            alvo_tipo=alvo_tipo,
            alvo_id=alvo_id,
            resultado=resultado,
            ip=ip,
            detalhes=detalhes,
        )
    except Exception:
        logger.error("AUDITORIA_FALHA | Acao=%s | Ator_ID=%s", acao, ator_id)
