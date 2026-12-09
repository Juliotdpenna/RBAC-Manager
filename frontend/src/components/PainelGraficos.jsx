import { useState } from 'react'
import './PainelGraficos.css'

const LIMITE_BARRAS = 6

const PAINEIS = [
  {
    id: 'usuarios-status',
    titulo: 'Usuários ativos x inativos',
    subtitulo: 'Situação das contas',
    tipo: 'rosca',
    pagina: 'usuarios',
  },
  {
    id: 'permissoes-role',
    titulo: 'Permissões por Role',
    subtitulo: 'Roles com mais permissões',
    tipo: 'barras',
    pagina: 'roles',
  },
  {
    id: 'membros-grupo',
    titulo: 'Membros por grupo',
    subtitulo: 'Grupos com mais usuários',
    tipo: 'barras',
    pagina: 'grupos',
  },
  {
    id: 'usuarios-role',
    titulo: 'Usuários por Role',
    subtitulo: 'Atribuições diretas',
    tipo: 'barras',
    pagina: 'usuarios',
  },
]

function ordenar(itens) {
  return [...itens].sort((a, b) => b.valor - a.valor)
}

function montarItens(painelId, listas) {
  const { usuarios, roles, grupos } = listas

  if (painelId === 'usuarios-status') {
    if (!usuarios) return null

    const ativos = usuarios.filter((usuario) => usuario.status).length

    return [
      { rotulo: 'Ativos', valor: ativos, cor: '#4ade80' },
      { rotulo: 'Inativos', valor: usuarios.length - ativos, cor: '#f87171' },
    ]
  }

  if (painelId === 'permissoes-role') {
    if (!roles) return null

    return roles.map((role) => ({
      rotulo: role.nome,
      valor: role.permissoes.length,
    }))
  }

  if (painelId === 'membros-grupo') {
    if (!grupos) return null

    return grupos.map((grupo) => ({
      rotulo: grupo.nome,
      valor: grupo.usuarios.length,
    }))
  }

  if (painelId === 'usuarios-role') {
    if (!usuarios) return null

    const contagem = new Map()

    usuarios.forEach((usuario) => {
      usuario.roles.forEach((role) => {
        contagem.set(role.nome, (contagem.get(role.nome) ?? 0) + 1)
      })
    })

    return [...contagem.entries()].map(([rotulo, valor]) => ({ rotulo, valor }))
  }

  return null
}

function Rosca({ itens, total, destaque, aoDestacar, aoClicar }) {
  const raio = 70
  const circunferencia = 2 * Math.PI * raio

  const fatias = itens.map((item, indice) => {
    const anteriores = itens
      .slice(0, indice)
      .reduce((soma, anterior) => soma + anterior.valor, 0)

    return {
      ...item,
      tamanho: (item.valor / total) * circunferencia,
      inicio: (anteriores / total) * circunferencia,
    }
  })

  return (
    <div className="rosca-conteudo">
      <svg
        viewBox="0 0 200 200"
        className="rosca"
        role="img"
        aria-label="Gráfico de rosca de usuários ativos e inativos"
      >
        <circle
          cx="100"
          cy="100"
          r={raio}
          fill="none"
          stroke="#0b1424"
          strokeWidth="20"
        />

        <g transform="rotate(-90 100 100)">
          {fatias.map((fatia) => (
            <circle
              key={fatia.rotulo}
              cx="100"
              cy="100"
              r={raio}
              fill="none"
              stroke={fatia.cor}
              strokeWidth={destaque === fatia.rotulo ? 28 : 20}
              strokeDasharray={`${fatia.tamanho} ${circunferencia - fatia.tamanho}`}
              strokeDashoffset={-fatia.inicio}
              className="rosca-fatia"
              onMouseEnter={() => aoDestacar(fatia.rotulo)}
              onMouseLeave={() => aoDestacar(null)}
              onClick={aoClicar}
            />
          ))}
        </g>

        <text x="100" y="104" textAnchor="middle" className="rosca-total">
          {total}
        </text>
        <text x="100" y="124" textAnchor="middle" className="rosca-subtitulo">
          usuários
        </text>
      </svg>

      <div className="rosca-legenda">
        {itens.map((item) => (
          <button
            key={item.rotulo}
            type="button"
            className={`legenda-item ${destaque === item.rotulo ? 'destacada' : ''}`}
            onMouseEnter={() => aoDestacar(item.rotulo)}
            onMouseLeave={() => aoDestacar(null)}
            onFocus={() => aoDestacar(item.rotulo)}
            onBlur={() => aoDestacar(null)}
            onClick={aoClicar}
          >
            <span className="legenda-cor" style={{ background: item.cor }} />
            {item.rotulo}: {item.valor}
          </button>
        ))}
      </div>
    </div>
  )
}

function Barras({ itens, destaque, aoDestacar, aoClicar }) {
  const maior = Math.max(...itens.map((item) => item.valor), 1)

  return (
    <ul className="barras">
      {itens.map((item) => (
        <li key={item.rotulo}>
          <button
            type="button"
            title={`${item.rotulo}: ${item.valor}`}
            className={`barra-linha ${destaque === item.rotulo ? 'destacada' : ''}`}
            onMouseEnter={() => aoDestacar(item.rotulo)}
            onMouseLeave={() => aoDestacar(null)}
            onFocus={() => aoDestacar(item.rotulo)}
            onBlur={() => aoDestacar(null)}
            onClick={aoClicar}
          >
            <span className="barra-rotulo">{item.rotulo}</span>
            <span className="barra-trilho">
              <span
                className="barra-preenchimento"
                style={{ width: `${(item.valor / maior) * 100}%` }}
              />
            </span>
            <span className="barra-valor">{item.valor}</span>
          </button>
        </li>
      ))}
    </ul>
  )
}

function CartaoGrafico({ painel, listas, carregando, onNavigate }) {
  const [destaque, setDestaque] = useState(null)

  const itens = carregando ? null : montarItens(painel.id, listas)
  const total = itens ? itens.reduce((soma, item) => soma + item.valor, 0) : 0

  const ordenados = itens && painel.tipo === 'barras' ? ordenar(itens) : itens
  const visiveis =
    ordenados && painel.tipo === 'barras'
      ? ordenados.slice(0, LIMITE_BARRAS)
      : ordenados
  const restantes = ordenados ? ordenados.length - visiveis.length : 0

  const itemDestacado = visiveis?.find((item) => item.rotulo === destaque)

  function abrirPagina() {
    onNavigate(painel.pagina)
  }

  let conteudo

  if (carregando) {
    conteudo = <p className="grafico-aviso">Carregando dados...</p>
  } else if (!itens) {
    conteudo = (
      <p className="grafico-aviso">
        Não foi possível consultar estes dados. Verifique suas permissões.
      </p>
    )
  } else if (itens.length === 0 || (painel.tipo === 'rosca' && total === 0)) {
    conteudo = <p className="grafico-aviso">Nenhum dado para exibir.</p>
  } else if (painel.tipo === 'rosca') {
    conteudo = (
      <Rosca
        itens={itens}
        total={total}
        destaque={destaque}
        aoDestacar={setDestaque}
        aoClicar={abrirPagina}
      />
    )
  } else {
    conteudo = (
      <Barras
        itens={visiveis}
        destaque={destaque}
        aoDestacar={setDestaque}
        aoClicar={abrirPagina}
      />
    )
  }

  let detalhe = 'Passe o mouse em um item. Clique para abrir a página.'

  if (itemDestacado) {
    detalhe = `${itemDestacado.rotulo}: ${itemDestacado.valor}`

    if (painel.tipo === 'rosca' && total > 0) {
      detalhe += ` (${Math.round((itemDestacado.valor / total) * 100)}% do total)`
    }
  } else if (restantes > 0) {
    detalhe = `Mostrando ${LIMITE_BARRAS} de ${ordenados.length}. Clique para ver todos.`
  }

  return (
    <article className="grafico-card">
      <header className="grafico-cabecalho">
        <h4>{painel.titulo}</h4>
        <p>{painel.subtitulo}</p>
      </header>

      <div className="grafico-area">{conteudo}</div>

      <p className="grafico-detalhe" aria-live="polite">
        {detalhe}
      </p>
    </article>
  )
}

function PainelGraficos({ listas, carregando, onNavigate }) {
  return (
    <div className="paineis-graficos">
      {PAINEIS.map((painel) => (
        <CartaoGrafico
          key={painel.id}
          painel={painel}
          listas={listas}
          carregando={carregando}
          onNavigate={onNavigate}
        />
      ))}
    </div>
  )
}

export default PainelGraficos
