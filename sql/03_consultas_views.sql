-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT SQL: 03_consultas_views.sql (Views e Consultas Analiticas)
-- Banco de Dados: Oracle Database (19c / 21c / 23ai / 26ai)
-- Equipe: Endrew Gomes (CP1), Iago (CP2), Felipe (Entrega Final)
-- Descricao:
--   Cria as 2 views planejadas (VW_AGENDA_DO_DIA e VW_FATURAMENTO_MENSAL_BARBEIRO)
--   e executa 6 consultas relevantes cobrindo JOIN, LEFT OUTER JOIN, agregacao,
--   subconsultas correlacionadas, NOT EXISTS e operador de conjunto (UNION ALL).
-- ==============================================================================

SET SERVEROUTPUT ON
SET PAGESIZE 100
SET LINESIZE 200
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- ------------------------------------------------------------------------------
-- 1. VIEWS PLANEJADAS
-- ------------------------------------------------------------------------------

-- View 1: VW_AGENDA_DO_DIA
-- Finalidade: Consolidar a agenda de atendimentos com cliente, barbeiro,
-- servicos contratados (LISTAGG), duracao, status e situacao financeira.
CREATE OR REPLACE VIEW VW_AGENDA_DO_DIA AS
SELECT
    a.id_agendamento,
    TRUNC(a.data_hora_inicio)                              AS data_agenda,
    TO_CHAR(a.data_hora_inicio, 'DD/MM/YYYY')              AS data_formatada,
    TO_CHAR(a.data_hora_inicio, 'HH24:MI')                 AS hora_inicio,
    TO_CHAR(a.data_hora_fim, 'HH24:MI')                    AS hora_fim,
    ROUND((a.data_hora_fim - a.data_hora_inicio) * 1440)   AS duracao_minutos,
    a.status,
    c.id_cliente,
    c.nome                                                 AS cliente_nome,
    c.telefone                                             AS cliente_telefone,
    b.id_barbeiro,
    b.nome                                                 AS barbeiro_nome,
    (
        SELECT LISTAGG(s.nome, ' + ') WITHIN GROUP (ORDER BY s.nome)
          FROM TB_ITEM_AGENDAMENTO i
          JOIN TB_SERVICO s ON s.id_servico = i.id_servico
         WHERE i.id_agendamento = a.id_agendamento
    )                                                      AS servicos_resumo,
    NVL((
        SELECT SUM(i.preco_cobrado)
          FROM TB_ITEM_AGENDAMENTO i
         WHERE i.id_agendamento = a.id_agendamento
    ), 0)                                                  AS valor_previsto,
    p.valor_desconto,
    p.valor_pago,
    p.forma_pagamento,
    a.observacoes
FROM TB_AGENDAMENTO a
JOIN TB_CLIENTE c  ON c.id_cliente  = a.id_cliente
JOIN TB_BARBEIRO b ON b.id_barbeiro = a.id_barbeiro
LEFT OUTER JOIN TB_PAGAMENTO p ON p.id_agendamento = a.id_agendamento;

-- View 2: VW_FATURAMENTO_MENSAL_BARBEIRO
-- Finalidade: Consolidar atendimentos concluidos, faturamento bruto, descontos,
-- faturamento liquido e comissao devida por barbeiro e mes/ano.
-- Usa LEFT OUTER JOIN para manter barbeiros ativos mesmo em meses sem receita.
CREATE OR REPLACE VIEW VW_FATURAMENTO_MENSAL_BARBEIRO AS
SELECT
    b.id_barbeiro,
    b.nome                                                 AS barbeiro_nome,
    b.ativo,
    b.percentual_comissao,
    NVL(TO_CHAR(p.data_pagamento, 'YYYY-MM'), 'SEM_MOV')   AS competencia_mes,
    COUNT(p.id_pagamento)                                  AS qtd_atendimentos_pagos,
    NVL(SUM(p.valor_bruto), 0)                             AS total_bruto,
    NVL(SUM(p.valor_desconto), 0)                          AS total_descontos,
    NVL(SUM(p.valor_pago), 0)                              AS total_liquido,
    ROUND(NVL(SUM(p.valor_pago), 0) * (b.percentual_comissao / 100), 2) AS comissao_calculada
FROM TB_BARBEIRO b
LEFT OUTER JOIN TB_AGENDAMENTO a
       ON a.id_barbeiro = b.id_barbeiro
      AND a.status = 'CONCLUIDO'
LEFT OUTER JOIN TB_PAGAMENTO p
       ON p.id_agendamento = a.id_agendamento
GROUP BY
    b.id_barbeiro,
    b.nome,
    b.ativo,
    b.percentual_comissao,
    TO_CHAR(p.data_pagamento, 'YYYY-MM');

-- ------------------------------------------------------------------------------
-- 2. CONSULTAS ANALITICAS RELEVANTES (OBRIGATORIO >= 5 + DESEJAVEIS)
-- ------------------------------------------------------------------------------

PROMPT === CONSULTA 1: Faturamento e ticket medio por barbeiro e forma de pagamento (JOIN + Agregacao + HAVING) ===
SELECT
    b.nome                               AS barbeiro,
    p.forma_pagamento,
    COUNT(p.id_pagamento)                AS qtd_pagamentos,
    SUM(p.valor_bruto)                   AS faturamento_bruto,
    SUM(p.valor_desconto)                AS descontos_concedidos,
    SUM(p.valor_pago)                    AS faturamento_liquido,
    ROUND(AVG(p.valor_pago), 2)          AS ticket_medio
FROM TB_PAGAMENTO p
JOIN TB_AGENDAMENTO a ON a.id_agendamento = p.id_agendamento
JOIN TB_BARBEIRO b    ON b.id_barbeiro    = a.id_barbeiro
WHERE a.status = 'CONCLUIDO'
GROUP BY b.nome, p.forma_pagamento
HAVING SUM(p.valor_pago) > 0
ORDER BY faturamento_liquido DESC, b.nome;

PROMPT === CONSULTA 2: Desempenho de todos os servicos do catalogo (LEFT OUTER JOIN + Agregacao) ===
SELECT
    cs.nome                              AS categoria,
    s.nome                               AS servico,
    s.ativo,
    s.preco                              AS preco_atual_catalogo,
    COUNT(mov.id_item)                   AS qtd_contratacoes,
    NVL(SUM(mov.preco_cobrado), 0)       AS receita_historica_total,
    NVL(ROUND(AVG(mov.preco_cobrado), 2), 0) AS preco_medio_cobrado
FROM TB_SERVICO s
JOIN TB_CATEGORIA_SERVICO cs ON cs.id_categoria = s.id_categoria
LEFT OUTER JOIN (
    SELECT i.id_item, i.id_servico, i.preco_cobrado
      FROM TB_ITEM_AGENDAMENTO i
      JOIN TB_AGENDAMENTO a ON a.id_agendamento = i.id_agendamento
     WHERE a.status <> 'CANCELADO'
) mov ON mov.id_servico = s.id_servico
GROUP BY cs.nome, s.nome, s.ativo, s.preco
ORDER BY qtd_contratacoes DESC, receita_historica_total DESC, s.nome;

PROMPT === CONSULTA 3: Clientes com gasto acima da media dos pagamentos (JOIN + Subconsulta Escalar) ===
SELECT
    c.id_cliente,
    c.nome                               AS cliente,
    c.telefone,
    COUNT(DISTINCT a.id_agendamento)     AS atendimentos_concluidos,
    SUM(p.valor_pago)                    AS total_gasto,
    ROUND((SELECT AVG(p2.valor_pago) FROM TB_PAGAMENTO p2), 2) AS media_geral_pagamento
FROM TB_CLIENTE c
JOIN TB_AGENDAMENTO a ON a.id_cliente     = c.id_cliente
JOIN TB_PAGAMENTO p   ON p.id_agendamento = a.id_agendamento
WHERE a.status = 'CONCLUIDO'
GROUP BY c.id_cliente, c.nome, c.telefone
HAVING SUM(p.valor_pago) >= (SELECT AVG(p2.valor_pago) FROM TB_PAGAMENTO p2)
ORDER BY total_gasto DESC, c.nome;

PROMPT === CONSULTA 4: Clientes sem agendamentos futuros em aberto (Subconsulta NOT EXISTS) ===
SELECT
    c.id_cliente,
    c.nome                               AS cliente,
    c.telefone,
    c.email,
    (
        SELECT MAX(a_ult.data_hora_inicio)
          FROM TB_AGENDAMENTO a_ult
         WHERE a_ult.id_cliente = c.id_cliente
    )                                    AS ultimo_agendamento
FROM TB_CLIENTE c
WHERE NOT EXISTS (
    SELECT 1
      FROM TB_AGENDAMENTO a
     WHERE a.id_cliente = c.id_cliente
       AND a.status IN ('AGENDADO', 'EM_ANDAMENTO')
)
ORDER BY c.nome;

PROMPT === CONSULTA 5: Receita realizada vs receita cancelada por barbeiro (Operador de Conjunto UNION ALL) ===
SELECT
    'RECEITA_REALIZADA'                  AS tipo_movimento,
    b.nome                               AS barbeiro,
    COUNT(DISTINCT a.id_agendamento)     AS qtd_agendamentos,
    SUM(p.valor_pago)                    AS valor_total
FROM TB_AGENDAMENTO a
JOIN TB_BARBEIRO b  ON b.id_barbeiro    = a.id_barbeiro
JOIN TB_PAGAMENTO p ON p.id_agendamento = a.id_agendamento
WHERE a.status = 'CONCLUIDO'
GROUP BY b.nome
UNION ALL
SELECT
    'RECEITA_CANCELADA_PREVISTA'         AS tipo_movimento,
    b.nome                               AS barbeiro,
    COUNT(DISTINCT a.id_agendamento)     AS qtd_agendamentos,
    SUM(i.preco_cobrado)                 AS valor_total
FROM TB_AGENDAMENTO a
JOIN TB_BARBEIRO b         ON b.id_barbeiro    = a.id_barbeiro
JOIN TB_ITEM_AGENDAMENTO i ON i.id_agendamento = a.id_agendamento
WHERE a.status = 'CANCELADO'
GROUP BY b.nome
ORDER BY barbeiro, tipo_movimento;

PROMPT === CONSULTA 6: Leitura das views VW_AGENDA_DO_DIA e VW_FATURAMENTO_MENSAL_BARBEIRO ===
SELECT
    id_agendamento,
    data_formatada,
    hora_inicio,
    hora_fim,
    status,
    cliente_nome,
    barbeiro_nome,
    servicos_resumo,
    valor_previsto,
    valor_pago
FROM VW_AGENDA_DO_DIA
ORDER BY data_agenda, hora_inicio, id_agendamento;

SELECT
    id_barbeiro,
    barbeiro_nome,
    ativo,
    percentual_comissao,
    competencia_mes,
    qtd_atendimentos_pagos,
    total_bruto,
    total_descontos,
    total_liquido,
    comissao_calculada
FROM VW_FATURAMENTO_MENSAL_BARBEIRO
ORDER BY total_liquido DESC, barbeiro_nome;
