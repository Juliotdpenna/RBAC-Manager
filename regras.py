from fastapi import HTTPException

from database.repositorio import consultar_roles

PERMISSOES_PROTEGIDAS = {
    "GERENCIAR_PERMISSOES",
    "GERENCIAR_ROLES",
    "GERENCIAR_GRUPOS",
}
ROLE_PROTEGIDA = "ROLE_ADMINISTRADOR"


def bloquear_role_protegida(role_id: int):
    role = next((r for r in consultar_roles() if r.id == role_id), None)

    if role is not None and role.nome == ROLE_PROTEGIDA:
        raise HTTPException(
            status_code=409,
            detail="Esta Role é protegida e não pode ser alterada.",
        )


def exigir_posse_das_permissoes(usuario, permissoes):
    if any(not usuario.pode_acessar(p) for p in permissoes):
        raise HTTPException(
            status_code=403,
            detail="Você não pode conceder permissões que não possui.",
        )


def exigir_alvo_menos_privilegiado(usuario, alvo):
    if any(not usuario.pode_acessar(p) for p in alvo.permissoes_efetivas()):
        raise HTTPException(
            status_code=403,
            detail="Você não pode alterar uma conta com mais privilégios que a sua.",
        )
