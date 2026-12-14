import { useState } from 'react'
import './ListaAssociacao.css'

const MINIMO_PARA_FILTRO = 6

function ListaAssociacao({
  titulo,
  itens,
  mensagemVazia,
  rotuloAcao,
  variante,
  estaAlterando,
  aoAcionar,
}) {
  const [busca, setBusca] = useState('')

  const termo = busca.trim().toLowerCase()

  const filtrados = itens.filter(
    (item) =>
      item.nome.toLowerCase().includes(termo) ||
      (item.descricao ?? '').toLowerCase().includes(termo)
  )

  const classeBotao =
    variante === 'remover' ? 'deactivate-user-button' : 'activate-user-button'

  return (
    <div className="lista-assoc">
      <div className="lista-assoc-cabecalho">
        <h4>{titulo}</h4>
        <span className="lista-assoc-contador">{itens.length}</span>
      </div>

      {itens.length > MINIMO_PARA_FILTRO && (
        <input
          type="search"
          className="lista-assoc-busca"
          placeholder="Filtrar..."
          value={busca}
          onChange={(evento) => setBusca(evento.target.value)}
          aria-label={`Filtrar: ${titulo}`}
        />
      )}

      {itens.length === 0 && (
        <p className="lista-assoc-vazio">{mensagemVazia}</p>
      )}

      {itens.length > 0 && filtrados.length === 0 && (
        <p className="lista-assoc-vazio">Nenhum item encontrado.</p>
      )}

      {filtrados.length > 0 && (
        <ul className="lista-assoc-itens">
          {filtrados.map((item) => (
            <li key={item.id} className="linha-assoc">
              <div className="linha-assoc-texto">
                <strong title={item.nome}>{item.nome}</strong>

                {item.descricao && (
                  <span title={item.descricao}>{item.descricao}</span>
                )}
              </div>

              <button
                type="button"
                className={`${classeBotao} linha-assoc-botao`}
                disabled={estaAlterando(item)}
                onClick={() => aoAcionar(item)}
              >
                {estaAlterando(item) ? 'Aguarde...' : rotuloAcao}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default ListaAssociacao
