"use strict";

const BARBER_MEDIA = [
  {
    img: "/static/img/barber_fade_cut.jpg",
    especialidade: "Cortes Degrade & Tesoura",
    nota: "5.0",
    avaliacoes: 142,
  },
  {
    img: "/static/img/barber_beard_trim.jpg",
    especialidade: "Barba Terapia & Navalha",
    nota: "5.0",
    avaliacoes: 98,
  },
  {
    img: "/static/img/barber_portrait_marcos.jpg",
    especialidade: "Visagismo & Hidratacao",
    nota: "4.9",
    avaliacoes: 116,
  },
  {
    img: "/static/img/barber_portrait_pedro.jpg",
    especialidade: "Cortes Classicos",
    nota: "4.8",
    avaliacoes: 64,
  },
];

const SERVICE_IMAGES = {
  "Corte tradicional": "/static/img/barber_classic_cut.jpg",
  "Corte degrade": "/static/img/barber_fade_cut.jpg",
  "Barba completa": "/static/img/barber_beard_trim.jpg",
  "Sobrancelha": "/static/img/barber_grooming_care.jpg",
  "Hidratacao": "/static/img/barber_grooming_care.jpg",
  "Acabamento": "/static/img/barber_tools_heritage.jpg",
  "Coloracao descontinuada": "/static/img/barber_shop_interior.jpg",
};

const QUICK_SLOTS = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00", "17:00", "18:00"];
const MONTH_NAMES = [
  "Janeiro", "Fevereiro", "Marco", "Abril", "Maio", "Junho",
  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
];

const REPORT_QUERIES_META = [
  { id: "q1_faturamento_pagamento", titulo: "1. Faturamento por Barbeiro e Pagamento" },
  { id: "q2_desempenho_servicos", titulo: "2. Desempenho dos Servicos" },
  { id: "q3_clientes_acima_media", titulo: "3. Clientes Acima da Media" },
  { id: "q4_clientes_sem_agenda_futura", titulo: "4. Clientes Sem Agenda Aberta" },
  { id: "q5_receita_realizada_vs_cancelada", titulo: "5. Receita Realizada vs Cancelada" },
];

let APP = {
  oracleOnline: false,
  state: {
    kpis: {},
    agenda: [],
    clientes: [],
    barbeiros: [],
    categorias: [],
    servicos: [],
    faturamento: [],
    pagamentos_por_forma: [],
    logs: [],
    consultas: REPORT_QUERIES_META,
  },
  ui: {
    view: "vitrine",
    category: "TODAS",
    somenteAtivos: false,
    selectedBarberId: null,
    likedBarbers: new Set(),
    expandedBarbers: new Set(),
    concluirId: null,
    currentQueryId: "q1_faturamento_pagamento",
    lastReportResult: { columns: [], rows: [] },
    calYear: 2026,
    calMonth: 11, // Dezembro 2026
    selectedDateIso: "2026-12-08",
  },
};

function getServiceImage(serviceName, categoryName) {
  if (SERVICE_IMAGES[serviceName]) return SERVICE_IMAGES[serviceName];
  if (categoryName === "Barba") return "/static/img/barber_beard_trim.jpg";
  if (categoryName === "Cuidados") return "/static/img/barber_grooming_care.jpg";
  return "/static/img/barber_classic_cut.jpg";
}

function getSessionImage(ag) {
  const resumo = (ag.servicos_resumo || "").toLowerCase();
  if (resumo.includes("barba")) return "/static/img/barber_beard_trim.jpg";
  if (resumo.includes("degrade")) return "/static/img/barber_fade_cut.jpg";
  if (resumo.includes("hidratacao") || resumo.includes("sobrancelha")) return "/static/img/barber_grooming_care.jpg";
  if (resumo.includes("acabamento")) return "/static/img/barber_tools_heritage.jpg";
  if (resumo.includes("corte tradicional")) return "/static/img/barber_classic_cut.jpg";
  const bIdx = Math.max(0, (ag.id_barbeiro || 1) - 1);
  return BARBER_MEDIA[bIdx % BARBER_MEDIA.length].img;
}

// ==================== SIMULADOR LOCAL (QUANDO BANCO OFFLINE) ====================
const DEMO = (() => {
  const clientes = [
    "Ana Lima", "Bruno Souza", "Carla Alves", "Diego Santos", "Elisa Rocha",
    "Fabio Costa", "Gabriela Dias", "Henrique Melo", "Isabela Luz", "Joao Reis",
  ].map((nome, idx) => ({
    id_cliente: idx + 1,
    nome,
    telefone: `169900000${String(idx + 1).padStart(2, "0")}`,
    email: `cliente${String(idx + 1).padStart(2, "0")}@hostbarber.com`,
    cpf: null,
  }));

  const barbeiros = [
    { id_barbeiro: 1, nome: "Rafael Martins", telefone: "16980000001", percentual_comissao: 31, ativo: "S" },
    { id_barbeiro: 2, nome: "Lucas Oliveira", telefone: "16980000002", percentual_comissao: 32, ativo: "S" },
    { id_barbeiro: 3, nome: "Marcos Ribeiro", telefone: "16980000003", percentual_comissao: 33, ativo: "S" },
    { id_barbeiro: 4, nome: "Pedro Ferreira", telefone: "16980000004", percentual_comissao: 34, ativo: "N" },
  ];

  const categorias = [
    { id_categoria: 1, nome: "Cabelo", descricao: "Cortes e acabamentos" },
    { id_categoria: 2, nome: "Barba", descricao: "Modelagem e barboterapia" },
    { id_categoria: 3, nome: "Cuidados", descricao: "Tratamentos e sobrancelha" },
  ];

  const servicos = [
    { id_servico: 1, id_categoria: 1, nome: "Corte tradicional", categoria: "Cabelo", preco: 40, duracao_minutos: 30, ativo: "S" },
    { id_servico: 2, id_categoria: 1, nome: "Corte degrade", categoria: "Cabelo", preco: 50, duracao_minutos: 40, ativo: "S" },
    { id_servico: 3, id_categoria: 2, nome: "Barba completa", categoria: "Barba", preco: 30, duracao_minutos: 20, ativo: "S" },
    { id_servico: 4, id_categoria: 3, nome: "Sobrancelha", categoria: "Cuidados", preco: 15, duracao_minutos: 10, ativo: "S" },
    { id_servico: 5, id_categoria: 3, nome: "Hidratacao", categoria: "Cuidados", preco: 25, duracao_minutos: 20, ativo: "S" },
    { id_servico: 6, id_categoria: 1, nome: "Acabamento", categoria: "Cabelo", preco: 20, duracao_minutos: 15, ativo: "S" },
    { id_servico: 7, id_categoria: 1, nome: "Coloracao descontinuada", categoria: "Cabelo", preco: 80, duracao_minutos: 60, ativo: "N" },
  ];

  const mkDate = (monthIdx, day, hour) => new Date(2026, monthIdx, day, hour, 0, 0);
  const seed = [
    [1, 1, mkDate(10, 29, 9), [1, 3], "CONCLUIDO", 5, "PIX"],
    [2, 2, mkDate(10, 29, 10), [2, 4], "CONCLUIDO", 0, "DINHEIRO"],
    [3, 3, mkDate(10, 29, 11), [1, 5], "CONCLUIDO", 5, "CARTAO_DEBITO"],
    [4, 1, mkDate(10, 30, 9), [2, 3], "EM_ANDAMENTO", 0, null],
    [5, 1, mkDate(10, 30, 10), [1, 4], "AGENDADO", 0, null],
    [6, 2, mkDate(10, 30, 9), [1, 3], "AGENDADO", 0, null],
    [7, 3, mkDate(10, 30, 14), [2], "CANCELADO", 0, null],
    [8, 3, mkDate(10, 30, 14), [1, 4], "AGENDADO", 0, null],
    [9, 2, mkDate(10, 30, 11), [6], "CANCELADO", 0, null],
    [10, 3, mkDate(10, 30, 15), [5, 6], "AGENDADO", 0, null],
    [1, 1, mkDate(11, 8, 10), [2, 3], "AGENDADO", 0, null],
    [3, 2, mkDate(11, 8, 15), [1, 5], "AGENDADO", 0, null],
    [6, 3, mkDate(11, 10, 14), [3, 4], "AGENDADO", 0, null],
    [9, 1, mkDate(11, 12, 11), [1], "AGENDADO", 0, null],
  ];

  const srvMap = Object.fromEntries(servicos.map((s) => [s.id_servico, s]));
  const agendamentos = [];
  const itens = [];
  const pagamentos = [];
  const logs = [];
  let nextAg = 1;
  let nextPag = 1;
  let nextLog = 1;

  for (const [cid, bid, inicio, sids, status, desc, forma] of seed) {
    const mins = sids.reduce((acc, sid) => acc + srvMap[sid].duracao_minutos, 0);
    const total = sids.reduce((acc, sid) => acc + srvMap[sid].preco, 0);
    const fim = new Date(inicio.getTime() + mins * 60000);
    const id_agendamento = nextAg++;
    agendamentos.push({ id_agendamento, id_cliente: cid, id_barbeiro: bid, inicio, fim, status, observacoes: "" });
    for (const sid of sids) {
      itens.push({ id_agendamento, id_servico: sid, preco_cobrado: srvMap[sid].preco });
    }
    if (status === "CONCLUIDO") {
      pagamentos.push({
        id_pagamento: nextPag++,
        id_agendamento,
        valor_bruto: total,
        valor_desconto: desc,
        valor_pago: Number((total - desc).toFixed(2)),
        forma_pagamento: forma,
        data_pagamento: fim,
      });
    }
  }

  const addLog = (tabela, operacao, detalhes) => {
    const id_log = nextLog++;
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    logs.unshift({
      id_log,
      tabela,
      operacao,
      usuario_oracle: "Recepcao",
      data_hora: `${pad(now.getDate())}/${pad(now.getMonth() + 1)}/${now.getFullYear()} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`,
      detalhes: detalhes.slice(0, 500),
    });
    return id_log;
  };

  const fail = (message, origem) => {
    addLog(origem, "ALERTA", message);
    throw { message };
  };

  const fmtDate = (d) => `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}/${d.getFullYear()}`;
  const fmtTime = (d) => `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;

  return {
    getDashboard() {
      const cliMap = Object.fromEntries(clientes.map((c) => [c.id_cliente, c]));
      const barbMap = Object.fromEntries(barbeiros.map((b) => [b.id_barbeiro, b]));
      const pagMap = Object.fromEntries(pagamentos.map((p) => [p.id_agendamento, p]));

      const agenda = [...agendamentos]
        .sort((a, b) => b.inicio - a.inicio || b.id_agendamento - a.id_agendamento)
        .map((ag) => {
          const agItens = itens.filter((i) => i.id_agendamento === ag.id_agendamento);
          const resumo = agItens.map((i) => srvMap[i.id_servico].nome).sort().join(" + ");
          const previsto = agItens.reduce((acc, i) => acc + i.preco_cobrado, 0);
          const pag = pagMap[ag.id_agendamento];
          const c = cliMap[ag.id_cliente];
          const b = barbMap[ag.id_barbeiro];
          return {
            id_agendamento: ag.id_agendamento,
            data_formatada: fmtDate(ag.inicio),
            hora_inicio: fmtTime(ag.inicio),
            hora_fim: fmtTime(ag.fim),
            duracao_minutos: Math.round((ag.fim - ag.inicio) / 60000),
            status: ag.status,
            id_cliente: c.id_cliente,
            cliente_nome: c.nome,
            cliente_telefone: c.telefone,
            id_barbeiro: b.id_barbeiro,
            barbeiro_nome: b.nome,
            servicos_resumo: resumo,
            valor_previsto: previsto,
            valor_desconto: pag ? pag.valor_desconto : null,
            valor_pago: pag ? pag.valor_pago : null,
            forma_pagamento: pag ? pag.forma_pagamento : null,
            observacoes: ag.observacoes,
          };
        });

      const faturamento = barbeiros.flatMap((b) => {
        const conclIds = new Set(
          agendamentos.filter((a) => a.id_barbeiro === b.id_barbeiro && a.status === "CONCLUIDO").map((a) => a.id_agendamento)
        );
        const pags = pagamentos.filter((p) => conclIds.has(p.id_agendamento));
        if (!pags.length) {
          return [{
            id_barbeiro: b.id_barbeiro,
            barbeiro_nome: b.nome,
            ativo: b.ativo,
            percentual_comissao: b.percentual_comissao,
            competencia_mes: "Sem movimento",
            qtd_atendimentos_pagos: 0,
            total_bruto: 0,
            total_descontos: 0,
            total_liquido: 0,
            comissao_calculada: 0,
          }];
        }
        const byComp = {};
        for (const p of pags) {
          const comp = `${p.data_pagamento.getFullYear()}-${String(p.data_pagamento.getMonth() + 1).padStart(2, "0")}`;
          (byComp[comp] = byComp[comp] || []).push(p);
        }
        return Object.entries(byComp).map(([comp, list]) => {
          const bruto = list.reduce((s, p) => s + p.valor_bruto, 0);
          const desc = list.reduce((s, p) => s + p.valor_desconto, 0);
          const liq = list.reduce((s, p) => s + p.valor_pago, 0);
          return {
            id_barbeiro: b.id_barbeiro,
            barbeiro_nome: b.nome,
            ativo: b.ativo,
            percentual_comissao: b.percentual_comissao,
            competencia_mes: comp,
            qtd_atendimentos_pagos: list.length,
            total_bruto: bruto,
            total_descontos: desc,
            total_liquido: liq,
            comissao_calculada: Number((liq * (b.percentual_comissao / 100)).toFixed(2)),
          };
        });
      }).sort((a, b) => b.total_liquido - a.total_liquido || a.barbeiro_nome.localeCompare(b.barbeiro_nome));

      const byForma = {};
      for (const p of pagamentos) {
        const entry = (byForma[p.forma_pagamento] = byForma[p.forma_pagamento] || { forma_pagamento: p.forma_pagamento, qtd: 0, total_pago: 0 });
        entry.qtd += 1;
        entry.total_pago = Number((entry.total_pago + p.valor_pago).toFixed(2));
      }

      return {
        ok: true,
        kpis: {
          total_agendamentos: agendamentos.length,
          agendamentos_abertos: agendamentos.filter((a) => a.status === "AGENDADO" || a.status === "EM_ANDAMENTO").length,
          agendamentos_concluidos: agendamentos.filter((a) => a.status === "CONCLUIDO").length,
          faturamento_liquido: pagamentos.reduce((s, p) => s + p.valor_pago, 0),
          total_logs: logs.length,
        },
        agenda,
        clientes: [...clientes].sort((a, b) => a.nome.localeCompare(b.nome)),
        barbeiros: [...barbeiros],
        categorias: [...categorias],
        servicos: [...servicos].sort((a, b) => a.categoria.localeCompare(b.categoria) || a.nome.localeCompare(b.nome)),
        faturamento,
        pagamentos_por_forma: Object.values(byForma).sort((a, b) => b.total_pago - a.total_pago),
        logs: logs.slice(0, 50),
        consultas: REPORT_QUERIES_META,
      };
    },

    totalAgendamento(id) {
      const ag = agendamentos.find((a) => a.id_agendamento === id);
      if (!ag) fail("Agendamento nao encontrado.", "Agendamento");
      const its = itens.filter((i) => i.id_agendamento === id);
      if (!its.length) fail("Agendamento sem servicos vinculados.", "Agendamento");
      return Number(its.reduce((s, i) => s + i.preco_cobrado, 0).toFixed(2));
    },

    comissao(id_barbeiro, mes, ano) {
      if (mes < 1 || mes > 12) fail("Mes invalido: informe um numero entre 1 e 12.", "Comissao");
      if (ano < 2000 || ano > 2100) fail("Ano invalido: informe um valor entre 2000 e 2100.", "Comissao");
      const b = barbeiros.find((x) => x.id_barbeiro === id_barbeiro);
      if (!b) fail("Barbeiro nao encontrado.", "Comissao");
      const concl = new Set(agendamentos.filter((a) => a.id_barbeiro === id_barbeiro && a.status === "CONCLUIDO").map((a) => a.id_agendamento));
      const tot = pagamentos
        .filter((p) => concl.has(p.id_agendamento) && p.data_pagamento.getMonth() + 1 === mes && p.data_pagamento.getFullYear() === ano)
        .reduce((s, p) => s + p.valor_pago, 0);
      return Number((tot * (b.percentual_comissao / 100)).toFixed(2));
    },

    criarAgendamento({ id_cliente, id_barbeiro, inicio, servicos: sids, observacoes }) {
      if (!id_cliente || !id_barbeiro || !inicio) fail("Informe cliente, barbeiro e horario de inicio.", "Agendamento");
      if (!sids || !sids.length) fail("Selecione ao menos um servico para continuar.", "Agendamento");
      if (!clientes.some((c) => c.id_cliente === id_cliente)) fail("Cliente nao encontrado.", "Agendamento");
      const b = barbeiros.find((x) => x.id_barbeiro === id_barbeiro);
      if (!b) fail("Barbeiro nao encontrado.", "Agendamento");
      if (b.ativo !== "S") fail("Este profissional nao esta disponivel para agendamentos no momento.", "Agendamento");
      if (new Set(sids).size !== sids.length) fail("Servico repetido na selecao.", "Agendamento");
      let mins = 0;
      for (const sid of sids) {
        const s = srvMap[sid];
        if (!s) fail("Servico nao encontrado.", "Agendamento");
        if (s.ativo !== "S") fail(`O servico "${s.nome}" esta indisponivel no momento.`, "Agendamento");
        mins += s.duracao_minutos;
      }
      const startDt = new Date(inicio);
      const endDt = new Date(startDt.getTime() + mins * 60000);
      const conflict = agendamentos.some(
        (a) => a.id_barbeiro === id_barbeiro && a.status !== "CANCELADO" && startDt < a.fim && endDt > a.inicio
      );
      if (conflict) fail("Horario indisponivel para este barbeiro. Escolha outro horario.", "Agendamento");
      const id_agendamento = nextAg++;
      agendamentos.push({
        id_agendamento,
        id_cliente,
        id_barbeiro,
        inicio: startDt,
        fim: endDt,
        status: "AGENDADO",
        observacoes: observacoes || null,
      });
      for (const sid of sids) {
        itens.push({ id_agendamento, id_servico: sid, preco_cobrado: srvMap[sid].preco });
      }
      addLog("Agendamento", "INSERT", `Reserva #${id_agendamento} confirmada para ${fmtDate(startDt)} as ${fmtTime(startDt)}.`);
      const total = this.totalAgendamento(id_agendamento);
      return { ok: true, id_agendamento, total };
    },

    iniciar(id) {
      const ag = agendamentos.find((a) => a.id_agendamento === id);
      if (!ag) fail("Agendamento nao encontrado.", "Atendimento");
      if (ag.status !== "AGENDADO") fail("Somente agendamentos confirmados podem ser iniciados.", "Atendimento");
      ag.status = "EM_ANDAMENTO";
      addLog("Agendamento", "UPDATE", `Atendimento #${id} iniciado (em atendimento).`);
      return { ok: true };
    },

    cancelar(id, motivo) {
      const ag = agendamentos.find((a) => a.id_agendamento === id);
      if (!ag) fail("Agendamento nao encontrado.", "Atendimento");
      if (ag.status !== "AGENDADO" && ag.status !== "EM_ANDAMENTO") {
        fail("Nao e possivel cancelar um atendimento ja concluido ou cancelado.", "Atendimento");
      }
      ag.status = "CANCELADO";
      if (motivo) ag.observacoes = `${ag.observacoes ? ag.observacoes + " | " : ""}Cancelado: ${motivo}`.slice(0, 255);
      addLog("Agendamento", "UPDATE", `Atendimento #${id} cancelado.`);
      return { ok: true };
    },

    concluir(id, desconto, forma) {
      const ag = agendamentos.find((a) => a.id_agendamento === id);
      if (!ag) fail("Agendamento nao encontrado.", "Pagamento");
      if (ag.status !== "AGENDADO" && ag.status !== "EM_ANDAMENTO") fail("Este atendimento nao pode mais ser finalizado.", "Pagamento");
      if (pagamentos.some((p) => p.id_agendamento === id)) fail("Este atendimento ja possui pagamento registrado.", "Pagamento");
      const bruto = this.totalAgendamento(id);
      if (Number.isNaN(desconto) || desconto < 0 || desconto >= bruto) fail("O desconto deve ser nao negativo e menor que o valor total.", "Pagamento");
      const desc = Number(desconto.toFixed(2));
      const pago = Number((bruto - desc).toFixed(2));
      const f = String(forma || "").toUpperCase();
      if (!["PIX", "DINHEIRO", "CARTAO_DEBITO", "CARTAO_CREDITO"].includes(f)) fail("Forma de pagamento invalida.", "Pagamento");
      const pid = nextPag++;
      pagamentos.push({ id_pagamento: pid, id_agendamento: id, valor_bruto: bruto, valor_desconto: desc, valor_pago: pago, forma_pagamento: f, data_pagamento: new Date() });
      ag.status = "CONCLUIDO";
      addLog("Pagamento", "INSERT", `Pagamento #${pid} recebido para atendimento #${id}: ${fmtMoney(pago)} (${f}).`);
      return { ok: true, valor_pago: pago };
    },

    cadastrarCliente({ nome, telefone, email, cpf }) {
      const n = (nome || "").trim();
      const t = (telefone || "").trim();
      const e = (email || "").trim() || null;
      const c = (cpf || "").trim() || null;
      if (!n || !t) fail("Nome e telefone sao obrigatorios.", "Clientes");
      if (clientes.some((x) => x.telefone === t)) fail("Ja existe um cliente cadastrado com este telefone.", "Clientes");
      if (e && clientes.some((x) => x.email === e)) fail("Ja existe um cliente cadastrado com este e-mail.", "Clientes");
      if (c && clientes.some((x) => x.cpf === c)) fail("Ja existe um cliente cadastrado com este CPF.", "Clientes");
      const id_cliente = Math.max(...clientes.map((x) => x.id_cliente)) + 1;
      clientes.push({ id_cliente, nome: n, telefone: t, email: e, cpf: c });
      return { ok: true, id_cliente };
    },

    atualizarCliente({ id_cliente, nome, telefone, email, cpf }) {
      const cli = clientes.find((x) => x.id_cliente === id_cliente);
      if (!cli) fail("Cliente nao encontrado.", "Clientes");
      const n = (nome || "").trim();
      const t = (telefone || "").trim();
      const e = (email || "").trim() || null;
      const c = (cpf || "").trim() || null;
      if (!n || !t) fail("Nome e telefone sao obrigatorios.", "Clientes");
      if (clientes.some((x) => x.id_cliente !== id_cliente && x.telefone === t)) fail("Ja existe outro cliente com este telefone.", "Clientes");
      if (e && clientes.some((x) => x.id_cliente !== id_cliente && x.email === e)) fail("Ja existe outro cliente com este e-mail.", "Clientes");
      if (c && clientes.some((x) => x.id_cliente !== id_cliente && x.cpf === c)) fail("Ja existe outro cliente com este CPF.", "Clientes");
      cli.nome = n;
      cli.telefone = t;
      cli.email = e;
      cli.cpf = c;
      return { ok: true };
    },

    cadastrarBarbeiro({ nome, telefone, percentual_comissao, ativo }) {
      const n = (nome || "").trim();
      const t = (telefone || "").trim();
      const com = Number(percentual_comissao);
      if (!n || !t) fail("Nome e telefone sao obrigatorios.", "Barbeiros");
      if (Number.isNaN(com) || com < 0 || com > 100) fail("Comissao deve ficar entre 0% e 100%.", "Barbeiros");
      const id_barbeiro = Math.max(...barbeiros.map((x) => x.id_barbeiro)) + 1;
      barbeiros.push({ id_barbeiro, nome: n, telefone: t, percentual_comissao: com, ativo: ativo === "N" ? "N" : "S" });
      return { ok: true, id_barbeiro };
    },

    atualizarBarbeiro({ id_barbeiro, percentual_comissao, ativo }) {
      const b = barbeiros.find((x) => x.id_barbeiro === id_barbeiro);
      if (!b) fail("Barbeiro nao encontrado.", "Barbeiros");
      const com = Number(percentual_comissao);
      if (Number.isNaN(com) || com < 0 || com > 100) fail("Comissao deve ficar entre 0% e 100%.", "Barbeiros");
      b.percentual_comissao = com;
      b.ativo = ativo === "N" ? "N" : "S";
      return { ok: true };
    },

    cadastrarServico({ id_categoria, nome, preco, duracao_minutos, ativo }) {
      const cat = categorias.find((c) => c.id_categoria === id_categoria);
      const n = (nome || "").trim();
      const p = Number(preco);
      const d = Number(duracao_minutos);
      if (!cat || !n) fail("Categoria e nome do servico sao obrigatorios.", "Servicos");
      if (servicos.some((s) => s.nome.toLowerCase() === n.toLowerCase())) fail("Ja existe um servico com este nome.", "Servicos");
      if (Number.isNaN(p) || p <= 0) fail("O preco deve ser maior que zero.", "Servicos");
      if (Number.isNaN(d) || d <= 0) fail("A duracao deve ser maior que zero.", "Servicos");
      const id_servico = Math.max(...servicos.map((x) => x.id_servico)) + 1;
      const item = { id_servico, id_categoria, nome: n, categoria: cat.nome, preco: p, duracao_minutos: d, ativo: ativo === "N" ? "N" : "S" };
      servicos.push(item);
      srvMap[id_servico] = item;
      return { ok: true, id_servico };
    },

    atualizarServico({ id_servico, preco, duracao_minutos, ativo }) {
      const s = servicos.find((x) => x.id_servico === id_servico);
      if (!s) fail("Servico nao encontrado.", "Servicos");
      const p = Number(preco);
      const d = Number(duracao_minutos);
      if (Number.isNaN(p) || p <= 0) fail("O preco deve ser maior que zero.", "Servicos");
      if (Number.isNaN(d) || d <= 0) fail("A duracao deve ser maior que zero.", "Servicos");
      s.preco = p;
      s.duracao_minutos = d;
      s.ativo = ativo === "N" ? "N" : "S";
      return { ok: true };
    },

    consulta(qid) {
      const meta = REPORT_QUERIES_META.find((q) => q.id === qid);
      const agMap = Object.fromEntries(agendamentos.map((a) => [a.id_agendamento, a]));
      const barbMap = Object.fromEntries(barbeiros.map((b) => [b.id_barbeiro, b]));
      const cliMap = Object.fromEntries(clientes.map((c) => [c.id_cliente, c]));
      let rows = [];
      if (qid === "q1_faturamento_pagamento") {
        const grp = {};
        for (const p of pagamentos) {
          const ag = agMap[p.id_agendamento];
          if (ag.status !== "CONCLUIDO") continue;
          const k = `${barbMap[ag.id_barbeiro].nome}||${p.forma_pagamento}`;
          (grp[k] = grp[k] || []).push(p);
        }
        rows = Object.entries(grp).map(([k, list]) => {
          const [barbeiro, forma_pagamento] = k.split("||");
          const liq = list.reduce((s, p) => s + p.valor_pago, 0);
          return {
            barbeiro,
            forma_pagamento,
            pagamentos: list.length,
            bruto: fmtMoney(list.reduce((s, p) => s + p.valor_bruto, 0)),
            descontos: fmtMoney(list.reduce((s, p) => s + p.valor_desconto, 0)),
            liquido: fmtMoney(liq),
            ticket_medio: fmtMoney(Number((liq / list.length).toFixed(2))),
          };
        });
      } else if (qid === "q2_desempenho_servicos") {
        rows = servicos.map((s) => {
          const movs = itens.filter((i) => i.id_servico === s.id_servico && agMap[i.id_agendamento].status !== "CANCELADO");
          const rec = movs.reduce((acc, m) => acc + m.preco_cobrado, 0);
          return {
            categoria: s.categoria,
            servico: s.nome,
            disponivel: s.ativo === "S" ? "Sim" : "Nao",
            preco_atual: fmtMoney(s.preco),
            contratacoes: movs.length,
            receita_total: fmtMoney(rec),
          };
        }).sort((a, b) => b.contratacoes - a.contratacoes);
      } else if (qid === "q3_clientes_acima_media") {
        const media = pagamentos.length ? Number((pagamentos.reduce((s, p) => s + p.valor_pago, 0) / pagamentos.length).toFixed(2)) : 0;
        const byCli = {};
        for (const p of pagamentos) {
          const ag = agMap[p.id_agendamento];
          if (ag.status === "CONCLUIDO") (byCli[ag.id_cliente] = byCli[ag.id_cliente] || []).push(p);
        }
        rows = Object.entries(byCli)
          .map(([cid, list]) => {
            const c = cliMap[Number(cid)];
            const tot = list.reduce((s, p) => s + p.valor_pago, 0);
            return { cliente: c.nome, telefone: c.telefone, atendimentos: list.length, total_gasto: fmtMoney(tot), media_geral: fmtMoney(media), _raw: tot };
          })
          .filter((r) => r._raw >= media)
          .sort((a, b) => b._raw - a._raw)
          .map(({ _raw, ...rest }) => rest);
      } else if (qid === "q4_clientes_sem_agenda_futura") {
        rows = clientes
          .filter((c) => !agendamentos.some((a) => a.id_cliente === c.id_cliente && (a.status === "AGENDADO" || a.status === "EM_ANDAMENTO")))
          .map((c) => {
            const ags = agendamentos.filter((a) => a.id_cliente === c.id_cliente);
            const ult = ags.length ? new Date(Math.max(...ags.map((a) => a.inicio))) : null;
            return { cliente: c.nome, telefone: c.telefone, email: c.email, ultimo_atendimento: ult ? `${fmtDate(ult)} ${fmtTime(ult)}` : "-" };
          });
      } else if (qid === "q5_receita_realizada_vs_cancelada") {
        const mapR = {};
        for (const p of pagamentos) {
          const ag = agMap[p.id_agendamento];
          if (ag.status === "CONCLUIDO") {
            const b = barbMap[ag.id_barbeiro].nome;
            (mapR[b] = mapR[b] || []).push(p.valor_pago);
          }
        }
        for (const [barbeiro, vals] of Object.entries(mapR)) {
          rows.push({ tipo: "Receita Realizada", barbeiro, atendimentos: vals.length, valor_total: fmtMoney(vals.reduce((s, v) => s + v, 0)) });
        }
        const mapC = {};
        for (const ag of agendamentos) {
          if (ag.status === "CANCELADO") {
            const b = barbMap[ag.id_barbeiro].nome;
            const val = itens.filter((i) => i.id_agendamento === ag.id_agendamento).reduce((s, i) => s + i.preco_cobrado, 0);
            (mapC[b] = mapC[b] || []).push(val);
          }
        }
        for (const [barbeiro, vals] of Object.entries(mapC)) {
          rows.push({ tipo: "Receita Cancelada", barbeiro, atendimentos: vals.length, valor_total: fmtMoney(vals.reduce((s, v) => s + v, 0)) });
        }
        rows.sort((a, b) => a.barbeiro.localeCompare(b.barbeiro) || a.tipo.localeCompare(b.tipo));
      }
      return { ok: true, titulo: meta.titulo, columns: rows.length ? Object.keys(rows[0]) : [], rows };
    },
  };
})();

// ==================== CAMADA DE API ====================
function fmtMoney(v) {
  if (v === null || v === undefined) return "-";
  return "R$ " + Number(v).toFixed(2).replace(".", ",");
}

function brDateToIso(brDate) {
  const parts = (brDate || "").split("/");
  if (parts.length !== 3) return "";
  return `${parts[2]}-${parts[1]}-${parts[0]}`;
}

function isoDateToBr(iso) {
  const parts = (iso || "").split("-");
  if (parts.length !== 3) return iso;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

function showToast(ok, msg) {
  const el = document.getElementById("proto-console");
  el.className = "oracle-console visible " + (ok ? "ok" : "err");
  document.getElementById("proto-console-msg").textContent = msg;
}

function hideToast() {
  document.getElementById("proto-console").classList.remove("visible");
}

async function callApi(url, options) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok || !data.ok) {
    throw {
      message: data.error || "Nao foi possivel concluir a operacao.",
    };
  }
  return data;
}

function showErr(err) {
  showToast(false, err.message || "Nao foi possivel concluir a operacao.");
}

async function initApp() {
  try {
    await callApi("/api/health");
    APP.oracleOnline = true;
    document.getElementById("proto-conn-dot").className = "conn-dot";
    document.getElementById("proto-conn-text").textContent = "Conectado";
  } catch (_) {
    APP.oracleOnline = false;
    document.getElementById("proto-conn-dot").className = "conn-dot demo";
    document.getElementById("proto-conn-text").textContent = "HostBarber Online";
  }
  await refreshDashboard();
}

async function refreshDashboard() {
  if (APP.oracleOnline) {
    try {
      APP.state = await callApi("/api/dashboard");
    } catch (err) {
      showErr(err);
      return;
    }
  } else {
    APP.state = DEMO.getDashboard();
  }
  populateSelects();
  renderVitrine();
  renderPendingCards();
  renderCalendar();
  renderAgendaTable();
  renderPaymentSummary();
  renderFaturamento();
  renderCadastros();
  renderLogs();
  renderSqlButtons();
}

// ==================== NAVEGACAO ====================
function switchView(viewName) {
  APP.ui.view = viewName;
  document.querySelectorAll(".panel-section").forEach((s) => s.classList.remove("active"));
  document.getElementById(`view-${viewName}`).classList.add("active");

  document.querySelectorAll(".nav-link").forEach((btn) => {
    const matches =
      btn.dataset.view === viewName &&
      (viewName !== "vitrine" || btn.dataset.cat === APP.ui.category);
    btn.classList.toggle("active", matches);
  });
}

function selectTopNav(btn) {
  const view = btn.dataset.view;
  if (view === "vitrine") {
    APP.ui.category = btn.dataset.cat || "TODAS";
    syncCategoryPills();
    renderVitrine();
  }
  switchView(view);
}

function setCategoryFilter(cat) {
  APP.ui.category = cat;
  syncCategoryPills();
  renderVitrine();
  switchView("vitrine");
}

function syncCategoryPills() {
  document.querySelectorAll(".cat-pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.cat === APP.ui.category);
  });
}

function toggleSomenteAtivos() {
  APP.ui.somenteAtivos = !APP.ui.somenteAtivos;
  document.getElementById("lbl-somente-ativos").textContent = APP.ui.somenteAtivos
    ? "Filtros: Somente Disponiveis"
    : "Filtros: Todos os Barbeiros";
  renderVitrine();
}

function selectBarber(id) {
  APP.ui.selectedBarberId = APP.ui.selectedBarberId === id ? null : id;
  document.getElementById("btn-clear-barber").style.display = APP.ui.selectedBarberId ? "inline-flex" : "none";
  renderVitrine();
  if (APP.ui.selectedBarberId) {
    const el = document.getElementById(`listing-barber-${id}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function clearBarberFilter() {
  APP.ui.selectedBarberId = null;
  document.getElementById("btn-clear-barber").style.display = "none";
  renderVitrine();
}

function toggleLike(ev, id) {
  ev.stopPropagation();
  if (APP.ui.likedBarbers.has(id)) APP.ui.likedBarbers.delete(id);
  else APP.ui.likedBarbers.add(id);
  renderVitrine();
}

function toggleExpandBarber(id) {
  if (APP.ui.expandedBarbers.has(id)) APP.ui.expandedBarbers.delete(id);
  else APP.ui.expandedBarbers.add(id);
  renderVitrine();
}

// ==================== VITRINE HOSTBARBER ====================
function getBarberMedia(index) {
  return BARBER_MEDIA[index % BARBER_MEDIA.length];
}

function renderVitrine() {
  const sortMode = document.getElementById("sort-barbers").value;

  let barbers = APP.state.barbeiros.map((b, idx) => ({ ...b, media: getBarberMedia(idx) }));
  if (APP.ui.somenteAtivos) barbers = barbers.filter((b) => b.ativo === "S");

  if (sortMode === "comissao") {
    barbers.sort((a, b) => b.percentual_comissao - a.percentual_comissao);
  } else if (sortMode === "nome") {
    barbers.sort((a, b) => a.nome.localeCompare(b.nome));
  } else {
    barbers.sort((a, b) => (b.ativo === "S" ? 1 : 0) - (a.ativo === "S" ? 1 : 0) || a.id_barbeiro - b.id_barbeiro);
  }

  document.getElementById("count-barbeiros").textContent = barbers.length;

  document.getElementById("featured-barbers-grid").innerHTML = barbers
    .map((b) => {
      const liked = APP.ui.likedBarbers.has(b.id_barbeiro);
      const selected = APP.ui.selectedBarberId === b.id_barbeiro;
      return `
        <article class="featured-card ${selected ? "selected" : ""}" onclick="selectBarber(${b.id_barbeiro})">
          <div class="thumb-wrap">
            <img src="${b.media.img}" alt="${b.nome} - ${b.media.especialidade}" />
            <span class="badge-promo ${b.ativo === "N" ? "inactive" : ""}">
              ${b.ativo === "S" ? "Disponivel" : "Indisponivel"}
            </span>
            <button class="fav-btn ${liked ? "liked" : ""}" onclick="toggleLike(event, ${b.id_barbeiro})" aria-label="Favoritar ${b.nome}">
              ${liked ? "&#9829;" : "&#9825;"}
            </button>
          </div>
          <div class="featured-info">
            <div class="stars-row">
              <span>${b.media.nota}</span>
              <span class="stars">&#9733;&#9733;&#9733;&#9733;&#9733;</span>
              <span class="rev-count">(${b.media.avaliacoes} avaliacoes)</span>
            </div>
            <div class="featured-name">${b.nome}</div>
            <div class="featured-meta">HostBarber · ${b.media.especialidade}</div>
            <div class="rec-tag">&#128077; Profissional da Casa</div>
          </div>
        </article>
      `;
    })
    .join("");

  const listedBarbers = APP.ui.selectedBarberId
    ? barbers.filter((b) => b.id_barbeiro === APP.ui.selectedBarberId)
    : barbers;

  const filteredServices = APP.state.servicos.filter((s) => {
    if (APP.ui.category !== "TODAS" && s.categoria !== APP.ui.category) return false;
    return true;
  });

  const listingsEl = document.getElementById("barber-listings");
  if (!listedBarbers.length || !filteredServices.length) {
    listingsEl.innerHTML = `<div class="card-box" style="margin-top:16px;">Nenhum profissional ou servico encontrado para os filtros atuais.</div>`;
    return;
  }

  listingsEl.innerHTML = listedBarbers
    .map((b) => {
      const expanded = APP.ui.expandedBarbers.has(b.id_barbeiro);
      const visibleServices = expanded ? filteredServices : filteredServices.slice(0, 4);
      const hasMore = filteredServices.length > 4;

      const srvRows = visibleServices
        .map((s) => {
          const isDisabled = b.ativo === "N" || s.ativo === "N";
          const tag = s.ativo === "N" ? ' <span style="color:var(--red); font-size:11px;">(Indisponivel)</span>' : "";
          const img = getServiceImage(s.nome, s.categoria);
          return `
            <div class="service-row">
              <div class="service-row-left">
                <img class="service-thumb" src="${img}" alt="${s.nome}" />
                <div class="service-row-info">
                  <div class="service-row-name">${s.nome}${tag}</div>
                  <div class="service-row-meta">Categoria: ${s.categoria}</div>
                </div>
              </div>
              <div class="service-row-actions">
                <div class="price-block">
                  <div class="price-val">${fmtMoney(s.preco)}</div>
                  <div class="price-dur">${s.duracao_minutos} min</div>
                </div>
                <button class="btn-reservar ${isDisabled ? "muted-btn" : ""}" onclick="openReservaModal(${b.id_barbeiro}, ${s.id_servico})">
                  Reservar
                </button>
              </div>
            </div>
          `;
        })
        .join("");

      return `
        <article class="listing-card" id="listing-barber-${b.id_barbeiro}">
          <div class="listing-photo">
            <div class="thumb-wrap">
              <img src="${b.media.img}" alt="${b.nome}" />
              <div class="rating-overlay">
                <span class="score">${b.media.nota} &#9733;</span>
                <span class="reviews">${b.media.avaliacoes} aval.</span>
              </div>
            </div>
            <span style="font-size:11px; color:var(--muted);">Tel.: ${b.telefone}</span>
          </div>
          <div class="listing-body">
            <div class="listing-header">
              <div>
                <h2 class="listing-title">${b.nome} ${b.ativo === "N" ? '<span class="status-badge status-CANCELADO">Indisponivel</span>' : ""}</h2>
                <div class="listing-sub">HostBarber · ${b.media.especialidade}</div>
              </div>
            </div>
            <div class="service-list">${srvRows}</div>
            ${
              hasMore
                ? `<button class="expand-services-link" onclick="toggleExpandBarber(${b.id_barbeiro})">
                     ${expanded ? "Mostrar menos servicos" : `Ver mais ${filteredServices.length - 4} servico(s) >`}
                   </button>`
                : ""
            }
          </div>
        </article>
      `;
    })
    .join("");
}

// ==================== SESSOES PENDENTES COM IMAGENS ====================
function buildPendingCardHtml(ag) {
  const img = getSessionImage(ag);
  return `
    <article class="pending-card">
      <div class="pending-card-media">
        <img src="${img}" alt="${ag.servicos_resumo || "Atendimento HostBarber"}" />
        <span class="pending-card-time">${ag.data_formatada} · ${ag.hora_inicio} - ${ag.hora_fim}</span>
        <span class="status-badge status-${ag.status} pending-card-status">${ag.status}</span>
      </div>
      <div class="pending-card-body">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <strong style="font-size:15px;">#${ag.id_agendamento} · ${ag.cliente_nome}</strong>
          <strong style="color:var(--teal); font-size:14px;">${fmtMoney(ag.valor_previsto)}</strong>
        </div>
        <div style="font-size:12px; color:var(--muted);">Barbeiro: <strong style="color:var(--text);">${ag.barbeiro_nome}</strong> · ${ag.duracao_minutos} min</div>
        <div style="font-size:12px; color:var(--text-secondary);">${ag.servicos_resumo || "-"}</div>
        <div class="pending-card-actions">
          ${ag.status === "AGENDADO" ? `<button class="btn-sm" onclick="iniciarOs(${ag.id_agendamento})">Iniciar</button>` : ""}
          <button class="btn-sm primary" onclick="openConcluirModal(${ag.id_agendamento}, '${ag.cliente_nome.replace(/'/g, "")}', ${ag.valor_previsto})">Concluir</button>
          <button class="btn-sm danger" onclick="cancelarOs(${ag.id_agendamento})">Cancelar</button>
        </div>
      </div>
    </article>
  `;
}

function renderPendingCards() {
  const pendentes = APP.state.agenda
    .filter((a) => a.status === "AGENDADO" || a.status === "EM_ANDAMENTO")
    .sort((a, b) => brDateToIso(a.data_formatada).localeCompare(brDateToIso(b.data_formatada)) || a.hora_inicio.localeCompare(b.hora_inicio));

  const html = pendentes.length
    ? pendentes.map(buildPendingCardHtml).join("")
    : '<div class="card-box">Nenhuma sessao pendente no momento.</div>';

  document.getElementById("vitrine-pending-grid").innerHTML = pendentes.slice(0, 6).map(buildPendingCardHtml).join("") || '<div class="card-box">Nenhuma sessao pendente no momento.</div>';
  document.getElementById("agenda-pending-grid").innerHTML = html;
}

// ==================== CALENDARIO INTERATIVO ====================
function changeCalendarMonth(delta) {
  let m = APP.ui.calMonth + delta;
  let y = APP.ui.calYear;
  if (m < 0) {
    m = 11;
    y -= 1;
  } else if (m > 11) {
    m = 0;
    y += 1;
  }
  APP.ui.calYear = y;
  APP.ui.calMonth = m;
  renderCalendar();
}

function goCalendarToday() {
  APP.ui.calYear = 2026;
  APP.ui.calMonth = 11;
  APP.ui.selectedDateIso = "2026-12-07";
  renderCalendar();
}

function selectCalendarDay(iso) {
  APP.ui.selectedDateIso = iso;
  renderCalendar();
}

function renderCalendar() {
  const year = APP.ui.calYear;
  const month = APP.ui.calMonth;
  document.getElementById("cal-month-title").textContent = `${MONTH_NAMES[month]} ${year}`;

  const byDate = {};
  for (const ag of APP.state.agenda) {
    const iso = brDateToIso(ag.data_formatada);
    if (!iso) continue;
    (byDate[iso] = byDate[iso] || []).push(ag);
  }

  const firstWeekday = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const todayIso = "2026-12-07";

  const cells = [];
  for (let i = 0; i < firstWeekday; i++) {
    cells.push('<div class="cal-day empty"></div>');
  }
  for (let day = 1; day <= daysInMonth; day++) {
    const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    const list = (byDate[iso] || []).filter((a) => a.status !== "CANCELADO");
    const pendingCount = list.filter((a) => a.status === "AGENDADO" || a.status === "EM_ANDAMENTO").length;
    const doneCount = list.filter((a) => a.status === "CONCLUIDO").length;

    let badge = "";
    if (pendingCount > 0) {
      badge = `<span class="cal-day-badge">${pendingCount} pend.</span>`;
    } else if (doneCount > 0) {
      badge = `<span class="cal-day-badge done">${doneCount} concl.</span>`;
    }

    const classes = [
      "cal-day",
      iso === todayIso ? "today" : "",
      iso === APP.ui.selectedDateIso ? "selected" : "",
    ].filter(Boolean).join(" ");

    cells.push(`
      <button type="button" class="${classes}" onclick="selectCalendarDay('${iso}')">
        <span class="cal-day-num">${day}</span>
        ${badge}
      </button>
    `);
  }
  document.getElementById("cal-days-grid").innerHTML = cells.join("");

  renderSelectedDayPanel(byDate[APP.ui.selectedDateIso] || []);
}

function renderSelectedDayPanel(dayAppointments) {
  const iso = APP.ui.selectedDateIso;
  const brDate = isoDateToBr(iso);
  document.getElementById("selected-day-title").textContent = `Agenda de ${brDate}`;

  const activeDayList = dayAppointments
    .filter((a) => a.status !== "CANCELADO")
    .sort((a, b) => a.hora_inicio.localeCompare(b.hora_inicio));

  document.getElementById("selected-day-sub").textContent = activeDayList.length
    ? `${activeDayList.length} atendimento(s) marcado(s) para esta data.`
    : "Dia livre! Clique em um horario rapido abaixo para agendar.";

  document.getElementById("day-quick-slots").innerHTML = QUICK_SLOTS.map(
    (hhmm) => `<button type="button" class="slot-chip" onclick="openReservaOnSelectedDay('${hhmm}')">+ ${hhmm}</button>`
  ).join("");

  const container = document.getElementById("selected-day-events");
  if (!dayAppointments.length) {
    container.innerHTML = '<div style="padding:14px; border:1px dashed var(--border-strong); border-radius:10px; font-size:13px; color:var(--muted);">Nenhum atendimento agendado para este dia ainda.</div>';
    return;
  }

  container.innerHTML = dayAppointments
    .sort((a, b) => a.hora_inicio.localeCompare(b.hora_inicio))
    .map((ag) => {
      const img = getSessionImage(ag);
      const aberto = ag.status === "AGENDADO" || ag.status === "EM_ANDAMENTO";
      return `
        <div style="display:flex; gap:12px; align-items:center; padding:10px; border:1px solid var(--border); border-radius:10px; margin-bottom:8px; background:var(--bg-subtle);">
          <img src="${img}" alt="${ag.servicos_resumo}" style="width:68px; height:52px; border-radius:8px; object-fit:cover; flex-shrink:0;" />
          <div style="flex:1; min-width:0;">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <strong style="font-size:13px;">${ag.hora_inicio} - ${ag.hora_fim}</strong>
              <span class="status-badge status-${ag.status}">${ag.status}</span>
            </div>
            <div style="font-size:13px; font-weight:600; margin-top:2px;">${ag.cliente_nome} · ${ag.barbeiro_nome}</div>
            <div style="font-size:12px; color:var(--muted);">${ag.servicos_resumo} · ${fmtMoney(ag.valor_previsto)}</div>
          </div>
          ${aberto ? `<button class="btn-sm primary" onclick="openConcluirModal(${ag.id_agendamento}, '${ag.cliente_nome.replace(/'/g, "")}', ${ag.valor_previsto})">Concluir</button>` : ""}
        </div>
      `;
    })
    .join("");
}

function openReservaOnSelectedDay(timeStr) {
  const firstActiveBarber = APP.state.barbeiros.find((b) => b.ativo === "S") || APP.state.barbeiros[0];
  const firstActiveService = APP.state.servicos.find((s) => s.ativo === "S") || APP.state.servicos[0];
  openReservaModal(
    firstActiveBarber ? firstActiveBarber.id_barbeiro : 1,
    firstActiveService ? firstActiveService.id_servico : 1,
    `${APP.ui.selectedDateIso}T${timeStr}`
  );
}

function openQuickReserva() {
  openReservaOnSelectedDay("14:00");
}

// ==================== MODAL DE RESERVA ====================
function populateSelects() {
  document.getElementById("res-cliente").innerHTML = APP.state.clientes
    .map((c) => `<option value="${c.id_cliente}">${c.nome} (${c.telefone})</option>`)
    .join("");

  document.getElementById("res-barbeiro").innerHTML = APP.state.barbeiros
    .map((b) => `<option value="${b.id_barbeiro}">${b.nome}${b.ativo === "N" ? " (Indisponivel)" : ""}</option>`)
    .join("");

  const fBarb = document.getElementById("agenda-filter-barber");
  const prevF = fBarb.value;
  fBarb.innerHTML =
    '<option value="">Todos os barbeiros</option>' +
    APP.state.barbeiros.map((b) => `<option value="${b.id_barbeiro}">${b.nome}</option>`).join("");
  fBarb.value = prevF;

  document.getElementById("calc-com-barber").innerHTML = APP.state.barbeiros
    .map((b) => `<option value="${b.id_barbeiro}">${b.nome} (${b.percentual_comissao}%)</option>`)
    .join("");

  const cats = APP.state.categorias && APP.state.categorias.length
    ? APP.state.categorias
    : [
        { id_categoria: 1, nome: "Cabelo" },
        { id_categoria: 2, nome: "Barba" },
        { id_categoria: 3, nome: "Cuidados" },
      ];
  document.getElementById("srv-categoria").innerHTML = cats
    .map((c) => `<option value="${c.id_categoria}">${c.nome}</option>`)
    .join("");
}

function openReservaModal(barbeiroId, servicoId, customDateTime) {
  document.getElementById("res-barbeiro").value = String(barbeiroId);
  document.getElementById("res-inicio").value = customDateTime || `${APP.ui.selectedDateIso}T14:00`;
  document.getElementById("res-obs").value = "";

  const b = APP.state.barbeiros.find((x) => x.id_barbeiro === barbeiroId);
  document.getElementById("res-barber-subtitle").textContent = b
    ? `Profissional: ${b.nome} (${b.ativo === "S" ? "Disponivel" : "Indisponivel no momento"})`
    : "";

  document.getElementById("res-servicos-list").innerHTML = APP.state.servicos
    .map((s) => {
      const checked = s.id_servico === servicoId ? "checked" : "";
      return `
        <label class="srv-chk-item">
          <input type="checkbox" class="res-srv-chk" value="${s.id_servico}" data-preco="${s.preco}" data-min="${s.duracao_minutos}" ${checked} onchange="updateReservaSummary()" />
          <div>
            <div style="font-weight:700;">${s.nome} ${s.ativo === "N" ? '<span style="color:var(--red);">(Indisponivel)</span>' : ""}</div>
            <div style="color:var(--muted);">${fmtMoney(s.preco)} · ${s.duracao_minutos} min</div>
          </div>
        </label>
      `;
    })
    .join("");

  renderBusySlots();
  updateReservaSummary();
  document.getElementById("modal-reserva").classList.add("open");
}

function renderBusySlots() {
  const bid = Number(document.getElementById("res-barbeiro").value);
  const ocupados = APP.state.agenda.filter((a) => a.id_barbeiro === bid && a.status !== "CANCELADO");
  const container = document.getElementById("res-busy-slots");
  if (!ocupados.length) {
    container.innerHTML = '<span style="font-size:11px; color:var(--muted);">Nenhum horario ocupado.</span>';
    return;
  }
  container.innerHTML = ocupados
    .slice(0, 6)
    .map((a) => {
      const iso = `${brDateToIso(a.data_formatada)}T${a.hora_inicio}`;
      return `<button type="button" class="busy-slot-btn" onclick="document.getElementById('res-inicio').value='${iso}'">${a.data_formatada} ${a.hora_inicio}-${a.hora_fim}</button>`;
    })
    .join("");
}

function updateReservaSummary() {
  let mins = 0;
  let total = 0;
  document.querySelectorAll(".res-srv-chk:checked").forEach((ch) => {
    mins += Number(ch.dataset.min);
    total += Number(ch.dataset.preco);
  });
  document.getElementById("res-total-min").textContent = `${mins} min`;
  document.getElementById("res-total-val").textContent = fmtMoney(total);
}

async function confirmarReserva() {
  const inicioStr = document.getElementById("res-inicio").value;
  const payload = {
    id_cliente: Number(document.getElementById("res-cliente").value),
    id_barbeiro: Number(document.getElementById("res-barbeiro").value),
    inicio: inicioStr,
    servicos: Array.from(document.querySelectorAll(".res-srv-chk:checked")).map((c) => Number(c.value)),
    observacoes: document.getElementById("res-obs").value,
  };
  try {
    const res = APP.oracleOnline
      ? await callApi("/api/agendamentos", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        })
      : DEMO.criarAgendamento(payload);
    if (inicioStr && inicioStr.includes("T")) {
      const datePart = inicioStr.split("T")[0];
      const [yy, mm] = datePart.split("-").map(Number);
      APP.ui.selectedDateIso = datePart;
      APP.ui.calYear = yy;
      APP.ui.calMonth = mm - 1;
    }
    closeModal("modal-reserva");
    showToast(true, `Reserva #${res.id_agendamento} confirmada! Valor total: ${fmtMoney(res.total)}.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

// ==================== AGENDA & ATENDIMENTOS ====================
function renderAgendaTable() {
  const k = APP.state.kpis;
  document.getElementById("agenda-kpis").innerHTML = `
    <div class="kpi-box"><div class="lbl">Agendamentos</div><div class="val">${k.total_agendamentos ?? 0}</div></div>
    <div class="kpi-box"><div class="lbl">Pendentes</div><div class="val accent">${k.agendamentos_abertos ?? 0}</div></div>
    <div class="kpi-box"><div class="lbl">Concluidos</div><div class="val">${k.agendamentos_concluidos ?? 0}</div></div>
    <div class="kpi-box"><div class="lbl">Faturamento</div><div class="val accent">${fmtMoney(k.faturamento_liquido)}</div></div>
    <div class="kpi-box"><div class="lbl">Movimentacoes</div><div class="val">${k.total_logs ?? 0}</div></div>
  `;

  const st = document.getElementById("agenda-filter-status").value;
  const bb = document.getElementById("agenda-filter-barber").value;
  const term = (document.getElementById("agenda-search-text").value || "").trim().toLowerCase();
  const rows = APP.state.agenda.filter((a) => {
    if (st && a.status !== st) return false;
    if (bb && String(a.id_barbeiro) !== bb) return false;
    if (term) {
      const blob = `${a.cliente_nome} ${a.cliente_telefone} ${a.servicos_resumo || ""} #${a.id_agendamento}`.toLowerCase();
      if (!blob.includes(term)) return false;
    }
    return true;
  });

  document.getElementById("agenda-table-body").innerHTML = rows
    .map((a) => {
      const aberto = a.status === "AGENDADO" || a.status === "EM_ANDAMENTO";
      return `
        <tr>
          <td><strong>#${a.id_agendamento}</strong></td>
          <td>${a.data_formatada}<br><span style="color:var(--muted); font-size:11px;">${a.hora_inicio} - ${a.hora_fim} (${a.duracao_minutos}m)</span></td>
          <td>${a.cliente_nome}<br><span style="color:var(--muted); font-size:11px;">${a.cliente_telefone}</span></td>
          <td>${a.barbeiro_nome}</td>
          <td>${a.servicos_resumo || "-"}</td>
          <td>${fmtMoney(a.valor_previsto)}</td>
          <td>${a.valor_pago !== null ? `<strong>${fmtMoney(a.valor_pago)}</strong><br><span style="color:var(--muted); font-size:11px;">${a.forma_pagamento}</span>` : "-"}</td>
          <td><span class="status-badge status-${a.status}">${a.status}</span></td>
          <td>
            <div class="actions-cell">
              <button class="btn-sm" onclick="verTotalFnc(${a.id_agendamento})">Valor Total</button>
              ${a.status === "AGENDADO" ? `<button class="btn-sm" onclick="iniciarOs(${a.id_agendamento})">Iniciar</button>` : ""}
              ${aberto ? `<button class="btn-sm primary" onclick="openConcluirModal(${a.id_agendamento}, '${a.cliente_nome.replace(/'/g, "")}', ${a.valor_previsto})">Concluir</button>` : ""}
              ${aberto ? `<button class="btn-sm danger" onclick="cancelarOs(${a.id_agendamento})">Cancelar</button>` : ""}
            </div>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function verTotalFnc(id) {
  try {
    let total;
    if (APP.oracleOnline) {
      const d = await callApi(`/api/total-agendamento?id=${id}`);
      total = d.total;
    } else {
      total = DEMO.totalAgendamento(id);
    }
    showToast(true, `Valor total dos servicos do atendimento #${id}: ${fmtMoney(total)}.`);
  } catch (err) {
    showErr(err);
  }
}

async function iniciarOs(id) {
  try {
    if (APP.oracleOnline) {
      await callApi("/api/agendamentos/iniciar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_agendamento: id }),
      });
    } else {
      DEMO.iniciar(id);
    }
    showToast(true, `Atendimento #${id} iniciado.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

async function cancelarOs(id) {
  const motivo = prompt("Motivo do cancelamento (opcional):", "Solicitado pelo cliente");
  if (motivo === null) return;
  try {
    if (APP.oracleOnline) {
      await callApi("/api/agendamentos/cancelar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_agendamento: id, motivo }),
      });
    } else {
      DEMO.cancelar(id, motivo);
    }
    showToast(true, `Atendimento #${id} cancelado.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

function openConcluirModal(id, cliente, previsto) {
  APP.ui.concluirId = id;
  document.getElementById("concl-id").textContent = id;
  document.getElementById("concl-sub").textContent = `Cliente: ${cliente} · Total previsto: ${fmtMoney(previsto)}`;
  document.getElementById("concl-desconto").value = "0";
  document.getElementById("modal-concluir").classList.add("open");
}

async function confirmarConclusao() {
  const id = APP.ui.concluirId;
  const desconto = Number(document.getElementById("concl-desconto").value || 0);
  const forma = document.getElementById("concl-forma").value;
  try {
    const res = APP.oracleOnline
      ? await callApi("/api/agendamentos/concluir", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id_agendamento: id, desconto, forma_pagamento: forma }),
        })
      : DEMO.concluir(id, desconto, forma);
    closeModal("modal-concluir");
    showToast(true, `Atendimento #${id} finalizado! Pagamento confirmado: ${fmtMoney(res.valor_pago)} (${forma}).`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

// ==================== COMISSOES & CAIXA ====================
function renderPaymentSummary() {
  const items = APP.state.pagamentos_por_forma || [];
  const box = document.getElementById("payment-summary-grid");
  if (!items.length) {
    box.innerHTML = "";
    return;
  }
  box.innerHTML = items
    .map(
      (p) => `
      <div class="pay-card">
        <div class="pay-name">${p.forma_pagamento}</div>
        <div class="pay-val">${fmtMoney(p.total_pago)}</div>
        <div class="pay-qty">${p.qtd} pagamento(s) confirmado(s)</div>
      </div>
    `
    )
    .join("");
}

async function calcularComissao() {
  const id_b = Number(document.getElementById("calc-com-barber").value);
  const mes = Number(document.getElementById("calc-com-mes").value);
  const ano = Number(document.getElementById("calc-com-ano").value);
  try {
    let com;
    if (APP.oracleOnline) {
      const d = await callApi(`/api/comissao?id_barbeiro=${id_b}&mes=${mes}&ano=${ano}`);
      com = d.comissao;
    } else {
      com = DEMO.comissao(id_b, mes, ano);
    }
    document.getElementById("calc-com-result").textContent = `Comissao calculada: ${fmtMoney(com)}`;
    showToast(true, `Comissao calculada para ${String(mes).padStart(2, "0")}/${ano}: ${fmtMoney(com)}.`);
  } catch (err) {
    document.getElementById("calc-com-result").textContent = "Nao foi possivel calcular.";
    showErr(err);
    await refreshDashboard();
  }
}

function renderFaturamento() {
  document.getElementById("faturamento-table-body").innerHTML = APP.state.faturamento
    .map(
      (f) => `
      <tr>
        <td><strong>${f.barbeiro_nome}</strong></td>
        <td>${f.ativo === "S" ? "Sim" : "Nao"}</td>
        <td>${f.percentual_comissao}%</td>
        <td>${f.competencia_mes}</td>
        <td>${f.qtd_atendimentos_pagos}</td>
        <td>${fmtMoney(f.total_bruto)}</td>
        <td>${fmtMoney(f.total_descontos)}</td>
        <td><strong>${fmtMoney(f.total_liquido)}</strong></td>
        <td style="color:var(--teal); font-weight:700;">${fmtMoney(f.comissao_calculada)}</td>
      </tr>
    `
    )
    .join("");
}

// ==================== CLIENTES & CATALOGO ====================
function renderCadastros() {
  const term = (document.getElementById("cad-cli-search").value || "").trim().toLowerCase();
  const filteredClientes = APP.state.clientes.filter((c) => {
    if (!term) return true;
    return `${c.nome} ${c.telefone} ${c.email || ""} ${c.cpf || ""}`.toLowerCase().includes(term);
  });

  document.getElementById("cad-cli-count").textContent = APP.state.clientes.length;
  document.getElementById("cad-clientes-body").innerHTML = filteredClientes
    .map(
      (c) => `
      <tr>
        <td>#${c.id_cliente}</td>
        <td><strong>${c.nome}</strong></td>
        <td>${c.telefone}</td>
        <td>${c.email || "-"}</td>
        <td>${c.cpf || "-"}</td>
        <td>
          <button class="btn-sm" onclick="openClienteModal(${c.id_cliente})">Editar</button>
        </td>
      </tr>
    `
    )
    .join("");

  document.getElementById("cad-barbeiros-body").innerHTML = APP.state.barbeiros
    .map(
      (b) => `
      <tr>
        <td><strong>${b.nome}</strong></td>
        <td>${b.telefone}</td>
        <td>${b.percentual_comissao}%</td>
        <td><span class="status-badge ${b.ativo === "S" ? "status-CONCLUIDO" : "status-CANCELADO"}">${b.ativo === "S" ? "Disponivel" : "Indisponivel"}</span></td>
        <td><button class="btn-sm" onclick="openBarbeiroModal(${b.id_barbeiro})">Editar</button></td>
      </tr>
    `
    )
    .join("");

  document.getElementById("cad-servicos-body").innerHTML = APP.state.servicos
    .map(
      (s) => `
      <tr>
        <td>${s.categoria}</td>
        <td><strong>${s.nome}</strong></td>
        <td>${fmtMoney(s.preco)}</td>
        <td>${s.duracao_minutos}m</td>
        <td><span class="status-badge ${s.ativo === "S" ? "status-CONCLUIDO" : "status-CANCELADO"}">${s.ativo === "S" ? "Ativo" : "Inativo"}</span></td>
        <td><button class="btn-sm" onclick="openServicoModal(${s.id_servico})">Editar</button></td>
      </tr>
    `
    )
    .join("");
}

function openClienteModal(editId) {
  const c = editId ? APP.state.clientes.find((x) => x.id_cliente === editId) : null;
  document.getElementById("cli-edit-id").value = c ? String(c.id_cliente) : "";
  document.getElementById("cli-modal-title").textContent = c ? `Editar Cliente #${c.id_cliente}` : "Cadastrar Novo Cliente — HostBarber";
  document.getElementById("cli-nome").value = c ? c.nome : "";
  document.getElementById("cli-tel").value = c ? c.telefone : "";
  document.getElementById("cli-email").value = c && c.email ? c.email : "";
  document.getElementById("cli-cpf").value = c && c.cpf ? c.cpf : "";
  document.getElementById("modal-cliente").classList.add("open");
}

async function salvarCliente() {
  const editId = document.getElementById("cli-edit-id").value;
  const payload = {
    nome: document.getElementById("cli-nome").value,
    telefone: document.getElementById("cli-tel").value,
    email: document.getElementById("cli-email").value,
    cpf: document.getElementById("cli-cpf").value,
  };
  if (editId) payload.id_cliente = Number(editId);

  try {
    if (APP.oracleOnline) {
      await callApi(editId ? "/api/clientes/atualizar" : "/api/clientes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } else {
      if (editId) DEMO.atualizarCliente(payload);
      else DEMO.cadastrarCliente(payload);
    }
    closeModal("modal-cliente");
    showToast(true, editId ? `Cliente "${payload.nome.trim()}" atualizado.` : `Cliente "${payload.nome.trim()}" cadastrado com sucesso.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

function openBarbeiroModal(editId) {
  const b = editId ? APP.state.barbeiros.find((x) => x.id_barbeiro === editId) : null;
  document.getElementById("barb-edit-id").value = b ? String(b.id_barbeiro) : "";
  document.getElementById("barb-modal-title").textContent = b ? `Editar Barbeiro — ${b.nome}` : "Cadastrar Barbeiro — HostBarber";
  document.getElementById("barb-nome").value = b ? b.nome : "";
  document.getElementById("barb-nome").disabled = Boolean(b);
  document.getElementById("barb-tel").value = b ? b.telefone : "";
  document.getElementById("barb-tel").disabled = Boolean(b);
  document.getElementById("barb-comissao").value = b ? String(b.percentual_comissao) : "35";
  document.getElementById("barb-ativo").value = b ? b.ativo : "S";
  document.getElementById("modal-barbeiro").classList.add("open");
}

async function salvarBarbeiro() {
  const editId = document.getElementById("barb-edit-id").value;
  const payload = {
    nome: document.getElementById("barb-nome").value,
    telefone: document.getElementById("barb-tel").value,
    percentual_comissao: Number(document.getElementById("barb-comissao").value),
    ativo: document.getElementById("barb-ativo").value,
  };
  if (editId) payload.id_barbeiro = Number(editId);

  try {
    if (APP.oracleOnline) {
      await callApi(editId ? "/api/barbeiros/atualizar" : "/api/barbeiros", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } else {
      if (editId) DEMO.atualizarBarbeiro(payload);
      else DEMO.cadastrarBarbeiro(payload);
    }
    closeModal("modal-barbeiro");
    showToast(true, editId ? "Barbeiro atualizado com sucesso." : `Barbeiro "${payload.nome.trim()}" cadastrado.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

function openServicoModal(editId) {
  const s = editId ? APP.state.servicos.find((x) => x.id_servico === editId) : null;
  document.getElementById("srv-edit-id").value = s ? String(s.id_servico) : "";
  document.getElementById("srv-modal-title").textContent = s ? `Editar Servico — ${s.nome}` : "Cadastrar Servico — HostBarber";
  document.getElementById("srv-categoria").disabled = Boolean(s);
  if (s && s.id_categoria) document.getElementById("srv-categoria").value = String(s.id_categoria);
  document.getElementById("srv-nome").value = s ? s.nome : "";
  document.getElementById("srv-nome").disabled = Boolean(s);
  document.getElementById("srv-preco").value = s ? String(s.preco) : "45";
  document.getElementById("srv-duracao").value = s ? String(s.duracao_minutos) : "30";
  document.getElementById("srv-ativo").value = s ? s.ativo : "S";
  document.getElementById("modal-servico").classList.add("open");
}

async function salvarServico() {
  const editId = document.getElementById("srv-edit-id").value;
  const payload = {
    id_categoria: Number(document.getElementById("srv-categoria").value),
    nome: document.getElementById("srv-nome").value,
    preco: Number(document.getElementById("srv-preco").value),
    duracao_minutos: Number(document.getElementById("srv-duracao").value),
    ativo: document.getElementById("srv-ativo").value,
  };
  if (editId) payload.id_servico = Number(editId);

  try {
    if (APP.oracleOnline) {
      await callApi(editId ? "/api/servicos/atualizar" : "/api/servicos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } else {
      if (editId) DEMO.atualizarServico(payload);
      else DEMO.cadastrarServico(payload);
    }
    closeModal("modal-servico");
    showToast(true, editId ? "Servico atualizado no catalogo." : `Servico "${payload.nome.trim()}" adicionado ao catalogo.`);
    await refreshDashboard();
  } catch (err) {
    showErr(err);
    await refreshDashboard();
  }
}

// ==================== RELATORIOS & HISTORICO ====================
function renderSqlButtons() {
  const box = document.getElementById("sql-query-buttons");
  if (!box.children.length) {
    box.innerHTML = REPORT_QUERIES_META.map(
      (q) => `<button class="cat-pill ${q.id === APP.ui.currentQueryId ? "active" : ""}" data-qid="${q.id}" onclick="runSqlQuery('${q.id}')">${q.titulo}</button>`
    ).join("");
  }
  runSqlQuery(APP.ui.currentQueryId, true);
}

async function runSqlQuery(qid, silent) {
  APP.ui.currentQueryId = qid;
  document.querySelectorAll("#sql-query-buttons .cat-pill").forEach((b) => {
    b.classList.toggle("active", b.dataset.qid === qid);
  });
  try {
    const d = APP.oracleOnline ? await callApi(`/api/consulta?id=${encodeURIComponent(qid)}`) : DEMO.consulta(qid);
    APP.ui.lastReportResult = { columns: d.columns, rows: d.rows };
    document.getElementById("sql-query-meta").textContent = `${d.titulo} (${d.rows.length} registro(s))`;
    document.getElementById("sql-result-head").innerHTML = "<tr>" + d.columns.map((c) => `<th>${c}</th>`).join("") + "</tr>";
    document.getElementById("sql-result-body").innerHTML = d.rows
      .map((r) => "<tr>" + d.columns.map((c) => `<td>${r[c] === null || r[c] === undefined ? "-" : r[c]}</td>`).join("") + "</tr>")
      .join("");
    if (!silent) showToast(true, `Relatorio atualizado: ${d.titulo}.`);
  } catch (err) {
    showErr(err);
  }
}

function exportReportCsv() {
  const { columns, rows } = APP.ui.lastReportResult;
  if (!columns.length || !rows.length) {
    showToast(false, "Nao ha dados no relatorio atual para exportar.");
    return;
  }
  const csvLines = [
    columns.join(","),
    ...rows.map((r) => columns.map((c) => `"${String(r[c] ?? "").replace(/"/g, '""')}"`).join(",")),
  ];
  const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `${APP.ui.currentQueryId}.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
}

function renderLogs() {
  const tbody = document.getElementById("logs-table-body");
  if (!APP.state.logs.length) {
    tbody.innerHTML = '<tr><td colspan="6" style="color:var(--muted);">Nenhuma movimentacao registrada ainda.</td></tr>';
    return;
  }
  tbody.innerHTML = APP.state.logs
    .map(
      (l) => `
      <tr>
        <td>#${l.id_log}</td>
        <td><strong>${l.tabela}</strong></td>
        <td>${l.operacao}</td>
        <td>${l.usuario_oracle}</td>
        <td>${l.data_hora}</td>
        <td>${l.detalhes || ""}</td>
      </tr>
    `
    )
    .join("");
}

function closeModal(id) {
  document.getElementById(id).classList.remove("open");
}

initApp();
