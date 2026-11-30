SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- Massa ficticia CP2. Data-base: DATE '2026-11-30', horarios em hora local.
-- Nao apaga nem duplica cadastros: exige as oito tabelas vazias.
DECLARE
    v_clientes SYS.ODCINUMBERLIST := SYS.ODCINUMBERLIST();
    v_barbeiros SYS.ODCINUMBERLIST := SYS.ODCINUMBERLIST();
    v_servicos SYS.ODCINUMBERLIST := SYS.ODCINUMBERLIST();
    v_categorias SYS.ODCINUMBERLIST := SYS.ODCINUMBERLIST();
    v_nomes SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Ana Lima', 'Bruno Souza', 'Carla Alves', 'Diego Santos', 'Elisa Rocha',
        'Fabio Costa', 'Gabriela Dias', 'Henrique Melo', 'Isabela Luz', 'Joao Reis');
    v_nomes_b SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Rafael Martins', 'Lucas Oliveira', 'Marcos Ribeiro', 'Pedro Ferreira');
    v_id NUMBER;
    v_existentes NUMBER;
    v_iniciou BOOLEAN := FALSE;
    c_base CONSTANT DATE := DATE '2026-11-30';

    PROCEDURE servico(p_categoria NUMBER, p_nome VARCHAR2, p_preco NUMBER,
                      p_minutos NUMBER, p_ativo CHAR DEFAULT 'S') IS
    BEGIN
        INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos, ativo)
        VALUES (v_categorias(p_categoria), p_nome, p_preco, p_minutos, p_ativo)
        RETURNING id_servico INTO v_id;
        v_servicos.EXTEND; v_servicos(v_servicos.COUNT) := v_id;
    END;

    PROCEDURE agenda(p_cliente NUMBER, p_barbeiro NUMBER, p_inicio DATE,
                     p_itens SYS.ODCINUMBERLIST, p_status VARCHAR2,
                     p_desconto NUMBER DEFAULT 0, p_forma VARCHAR2 DEFAULT 'PIX') IS
        -- p_cliente/p_barbeiro/p_itens sao POSICOES nas listas locais de IDs
        -- retornados pelo Oracle, nunca IDs numericos presumidos do banco.
        v_agendamento TB_AGENDAMENTO.id_agendamento%TYPE;
        v_preco TB_SERVICO.preco%TYPE;
        v_duracao TB_SERVICO.duracao_minutos%TYPE;
        v_minutos NUMBER := 0;
        v_total NUMBER := 0;
    BEGIN
        FOR i IN 1 .. p_itens.COUNT LOOP
            SELECT preco, duracao_minutos INTO v_preco, v_duracao FROM TB_SERVICO
             WHERE id_servico = v_servicos(p_itens(i));
            v_total := v_total + v_preco; v_minutos := v_minutos + v_duracao;
        END LOOP;
        INSERT INTO TB_AGENDAMENTO (id_cliente, id_barbeiro, data_hora_inicio,
                                    data_hora_fim, status, observacoes, data_criacao)
        VALUES (v_clientes(p_cliente), v_barbeiros(p_barbeiro), p_inicio,
                p_inicio + v_minutos / 1440, p_status, 'Massa ficticia CP2', c_base - 7)
        RETURNING id_agendamento INTO v_agendamento;
        FOR i IN 1 .. p_itens.COUNT LOOP
            SELECT preco INTO v_preco FROM TB_SERVICO
             WHERE id_servico = v_servicos(p_itens(i));
            INSERT INTO TB_ITEM_AGENDAMENTO (id_agendamento, id_servico, preco_cobrado)
            VALUES (v_agendamento, v_servicos(p_itens(i)), v_preco);
        END LOOP;
        IF p_status = 'CONCLUIDO' THEN
            INSERT INTO TB_PAGAMENTO (id_agendamento, valor_bruto, valor_desconto,
                                      valor_pago, forma_pagamento, data_pagamento)
            VALUES (v_agendamento, v_total, p_desconto, v_total - p_desconto,
                    p_forma, p_inicio + v_minutos / 1440);
        END IF;
    END;
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802, 'Use uma sessao sem transacao pendente para a carga.');
    END IF;
    SELECT (SELECT COUNT(*) FROM TB_CLIENTE) + (SELECT COUNT(*) FROM TB_BARBEIRO)
         + (SELECT COUNT(*) FROM TB_CATEGORIA_SERVICO) + (SELECT COUNT(*) FROM TB_SERVICO)
         + (SELECT COUNT(*) FROM TB_AGENDAMENTO) + (SELECT COUNT(*) FROM TB_ITEM_AGENDAMENTO)
         + (SELECT COUNT(*) FROM TB_PAGAMENTO) + (SELECT COUNT(*) FROM TB_LOG_AUDITORIA)
      INTO v_existentes FROM DUAL;
    IF v_existentes > 0 THEN
        RAISE_APPLICATION_ERROR(-20803, 'Carga recusada: tabelas nao vazias. Consulte o reset academico.');
    END IF;
    SAVEPOINT sp_cp2_carga;
    v_iniciou := TRUE;
    FOR i IN 1 .. v_nomes.COUNT LOOP
        INSERT INTO TB_CLIENTE (nome, telefone, email, data_cadastro)
        VALUES (v_nomes(i), '169900000' || TO_CHAR(i, 'FM00'),
                'cliente' || TO_CHAR(i, 'FM00') || '@cp2.example.invalid', c_base - 7)
        RETURNING id_cliente INTO v_id;
        v_clientes.EXTEND; v_clientes(i) := v_id;
    END LOOP;
    FOR i IN 1 .. v_nomes_b.COUNT LOOP
        INSERT INTO TB_BARBEIRO (nome, telefone, percentual_comissao, ativo)
        VALUES (v_nomes_b(i), '169800000' || TO_CHAR(i, 'FM00'),
                30 + i, CASE WHEN i = 4 THEN 'N' ELSE 'S' END)
        RETURNING id_barbeiro INTO v_id;
        v_barbeiros.EXTEND; v_barbeiros(i) := v_id;
    END LOOP;
    FOR i IN 1 .. 3 LOOP
        INSERT INTO TB_CATEGORIA_SERVICO (nome, descricao)
        VALUES (CASE i WHEN 1 THEN 'Cabelo' WHEN 2 THEN 'Barba' ELSE 'Cuidados' END,
                'Categoria ficticia para o CP2') RETURNING id_categoria INTO v_id;
        v_categorias.EXTEND; v_categorias(i) := v_id;
    END LOOP;
    servico(1, 'Corte tradicional', 40, 30);
    servico(1, 'Corte degrade', 50, 40);
    servico(2, 'Barba completa', 30, 20);
    servico(3, 'Sobrancelha', 15, 10);
    servico(3, 'Hidratacao', 25, 20);
    servico(1, 'Acabamento', 20, 15);
    servico(1, 'Coloracao descontinuada', 80, 60, 'N');

    agenda(1, 1, c_base - 1 + 9/24, SYS.ODCINUMBERLIST(1,3), 'CONCLUIDO', 5, 'PIX');
    agenda(2, 2, c_base - 1 + 10/24, SYS.ODCINUMBERLIST(2,4), 'CONCLUIDO', 0, 'DINHEIRO');
    agenda(3, 3, c_base - 1 + 11/24, SYS.ODCINUMBERLIST(1,5), 'CONCLUIDO', 5, 'CARTAO_DEBITO');
    agenda(4, 1, c_base + 9/24, SYS.ODCINUMBERLIST(2,3), 'EM_ANDAMENTO');
    agenda(5, 1, c_base + 10/24, SYS.ODCINUMBERLIST(1,4), 'AGENDADO');
    agenda(6, 2, c_base + 9/24, SYS.ODCINUMBERLIST(1,3), 'AGENDADO');
    agenda(7, 3, c_base + 14/24, SYS.ODCINUMBERLIST(2), 'CANCELADO');
    agenda(8, 3, c_base + 14/24, SYS.ODCINUMBERLIST(1,4), 'AGENDADO');
    agenda(9, 2, c_base + 11/24, SYS.ODCINUMBERLIST(6), 'CANCELADO');
    agenda(10, 3, c_base + 15/24, SYS.ODCINUMBERLIST(5,6), 'AGENDADO');

    -- Confere a coerencia da massa no proprio Oracle antes de confirma-la.
    SELECT COUNT(*) INTO v_existentes FROM TB_AGENDAMENTO a JOIN TB_AGENDAMENTO b
      ON a.id_barbeiro=b.id_barbeiro AND a.id_agendamento<b.id_agendamento
     WHERE a.status<>'CANCELADO' AND b.status<>'CANCELADO'
       AND a.data_hora_inicio<b.data_hora_fim AND a.data_hora_fim>b.data_hora_inicio;
    IF v_existentes > 0 THEN
        RAISE_APPLICATION_ERROR(-20800, 'Carga inconsistente: sobreposicao de reservas validas.');
    END IF;
    SELECT COUNT(*) INTO v_existentes FROM TB_AGENDAMENTO a
     WHERE NOT EXISTS (SELECT 1 FROM TB_ITEM_AGENDAMENTO i WHERE i.id_agendamento=a.id_agendamento)
        OR a.data_hora_fim <> a.data_hora_inicio +
           (SELECT SUM(s.duracao_minutos) / 1440 FROM TB_ITEM_AGENDAMENTO i
             JOIN TB_SERVICO s ON s.id_servico=i.id_servico WHERE i.id_agendamento=a.id_agendamento)
        OR (a.status='CONCLUIDO' AND NOT EXISTS
            (SELECT 1 FROM TB_PAGAMENTO p WHERE p.id_agendamento=a.id_agendamento));
    IF v_existentes > 0 THEN
        RAISE_APPLICATION_ERROR(-20800, 'Carga inconsistente: itens, duracao ou conclusao sem pagamento.');
    END IF;
    SELECT COUNT(*) INTO v_existentes FROM TB_PAGAMENTO p JOIN TB_AGENDAMENTO a
      ON a.id_agendamento=p.id_agendamento
     WHERE a.status<>'CONCLUIDO' OR p.valor_pago<>p.valor_bruto-p.valor_desconto
        OR p.valor_bruto<>(SELECT SUM(i.preco_cobrado) FROM TB_ITEM_AGENDAMENTO i
                           WHERE i.id_agendamento=p.id_agendamento);
    IF v_existentes > 0 THEN
        RAISE_APPLICATION_ERROR(-20800, 'Carga inconsistente: pagamento ou valores financeiros.');
    END IF;
    COMMIT; -- Este script e o chamador da carga, nao uma API reutilizavel.
    DBMS_OUTPUT.PUT_LINE('Carga confirmada: 10 clientes, 4 barbeiros, 3 categorias, 7 servicos, 10 agendamentos e 3 pagamentos.');
EXCEPTION
    WHEN OTHERS THEN
        IF v_iniciou THEN
            ROLLBACK TO sp_cp2_carga;
        END IF;
        RAISE;
END;
/
