from typing import Annotated

from pydantic import BaseModel, Field, field_validator

Nome = Annotated[str, Field(max_length=100)]
Descricao = Annotated[str, Field(max_length=255)]
Matricula = Annotated[str, Field(max_length=50)]


class UsuarioCriacao(BaseModel):
    nome: Nome
    matricula: Matricula
    departamento: Nome
    cargo: Nome
    senha: str = Field(min_length=12, max_length=128)

    @field_validator("nome", "matricula", "departamento", "cargo")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class UsuarioAtualizacao(BaseModel):
    nome: Nome
    matricula: Matricula
    departamento: Nome
    cargo: Nome

    @field_validator("nome", "matricula", "departamento", "cargo")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class RoleEntrada(BaseModel):
    nome: Nome
    descricao: Descricao

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class RoleAtualizacao(BaseModel):
    nome: Nome
    descricao: Descricao

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class PermissaoEntrada(BaseModel):
    nome: Nome
    descricao: Descricao
    status: bool

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class PermissaoAtualizacao(BaseModel):
    nome: Nome
    descricao: Descricao

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class LoginEntrada(BaseModel):
    matricula: str = Field(min_length=1, max_length=50)
    senha: str = Field(min_length=1, max_length=128)

    @field_validator("matricula")
    @classmethod
    def validar_matricula(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("A matrícula não pode ficar vazia.")

        return valor


class GrupoEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    descricao: str = Field(min_length=1, max_length=255)
    status: bool

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor


class GrupoAtualizacao(BaseModel):
    nome: Nome
    descricao: Descricao

    @field_validator("nome", "descricao")
    @classmethod
    def validar_campos_obrigatorios(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor
