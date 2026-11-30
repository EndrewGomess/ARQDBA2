# Checkpoint 2 — Protótipo funcional da barbearia

**Liderança:** Iago. **Prazo do edital:** 30/11/2026. Endrew Gomes mantém a liderança do CP1 e Felipe da entrega final (07/12/2026). Atualização: 29/11/2026.

## Escopo e critérios

Entregues carga fictícia, `FNC_CALCULAR_TOTAL_AGENDAMENTO`, `PRC_CRIAR_AGENDAMENTO`, `PRC_CONCLUIR_ATENDIMENTO`, suíte com asserções, verificador de compilação, demonstração em modo script e roteiro concorrente. O mínimo do CP2 é **uma procedure ou function**; duas procedures e uma function são escolha de escopo para demonstrar reserva/quitação. **Validação Oracle real concluída em 29/11/2026:** [resultados e registros](evidencias/checkpoint2/validacao_oracle.md). Vídeo/prints e Moodle permanecem pendentes.

Referência da avaliação: [edital oficial](edital/Projeto%20Final%20%28PJ%29%20%E2%80%93%20Banco%20de%20Dados%202%20%28ARQDBA2%29%20%E2%80%93%20TSI.pdf), seções 3 a 5, páginas 2–4. Nomes e tipos seguem o [DDL efetivo](../sql/01_ddl.sql).

| Rubrica CP2 | Pontos | Implementação | Verificação registrada |
| --- | --- | --- | --- |
| Banco implantado com dados coerentes | 2,0 | [01 DDL](../sql/01_ddl.sql), [02 carga](../sql/02_dados.sql) | Instalação real aprovada; oito tabelas, contagens e consultas de consistência conferidas |
| Procedure/function, regra, parâmetros e cursor/FOR | 3,0 | [04 rotinas](../sql/04_plsql.sql) | [05 testes](../sql/05_testes_plsql.sql): T01–T08; [06 demo](../sql/06_demo_checkpoint2.sql): etapas 1–4 |
| Exceções predefinidas/de usuário e rollback | 2,5 | NO_DATA_FOUND, COLLECTION_IS_NULL, DUP_VAL_ON_INDEX, e_conflito, RAISE_APPLICATION_ERROR, SAVEPOINT | T02/T04/T05/T09: exceções; T06/T10/T11: atomicidade e rollback; SQLCODE conferido |
| Protótipo demonstrável com chamada real | 1,5 | [06 demo](../sql/06_demo_checkpoint2.sql), executado no SQL*Plus existente | Duas demos aprovadas com registros textuais reais; [vídeo/prints](evidencias/checkpoint2/README.md) pendentes |
| Legibilidade e correções CP1 | 1,0 | Cabeçalhos, comentários, [DER/dicionário](der/README.md), [contexto](../CONTEXTO.md) | Conciliação técnica abaixo; **feedback do CP1 não fornecido** |

## Integridade da carga e isolamento dos testes

O DDL mantém as oito tabelas do modelo. A carga exige tabelas vazias e retorna -20803 quando já há dados, impedindo duplicações. Na validação real, o inventário anterior ao DDL estava vazio; nenhum dado preexistente foi apagado.

A suíte cria as constraints CK_CP2_TESTE_ITEM e CK_CP2_TESTE_STATUS e o índice único UK_CP2_TESTE_OBS. Esses objetos provocam falhas reais sem modificar a API. Somente a observação sentinela participa do índice; observações comuns repetidas continuam permitidas. Os dados temporários são posteriores ao SAVEPOINT da suíte e são desfeitos antes da remoção dos objetos de teste. Uma interrupção abrupta pode deixar esses objetos temporários, pois DDL possui confirmação implícita.

A demonstração identifica cliente e serviços por colunas UNIQUE e cria um barbeiro exclusivo por RETURNING. Os sucessos são confirmados e a limpeza permanece limitada aos IDs dessa demonstração, inclusive em falhas tratadas pelo bloco externo.

## Massa de dados

Data-base fixa `DATE '2026-11-30'`; horários locais sem fuso, como previsto pelo tipo DATE. Cadastros datados de sete dias antes; concluídos em 29/11 e reservas em 30/11. São 10 clientes fictícios (emails `.invalid`, sem CPF real), três barbeiros ativos e um inativo, três categorias, sete serviços (seis ativos e um inativo), dez agendamentos, 18 itens e três pagamentos. Status: quatro AGENDADO, um EM_ANDAMENTO, três CONCLUIDO e dois CANCELADO. Serviços combinados, reservas adjacentes e uma reserva ocupando horário liberado por cancelamento. Preços e durações correspondem ao catálogo inicial.

Esses números foram **confirmados no Oracle** e estão no [estado final real](evidencias/checkpoint2/09_estado_final_real.json). Antes do COMMIT, a carga confere sobreposições, presença de itens, duração, pagamentos apenas para concluídos e consistência financeira; divergências fazem a carga falhar e desfazer suas inserções.

## Contratos das rotinas

| Rotina | Entradas | Saída | Comportamento |
| --- | --- | --- | --- |
| FNC_CALCULAR_TOTAL_AGENDAMENTO | p_id_agendamento | NUMBER | Confere existência e soma preco_cobrado com cursor FOR; sem itens gera erro |
| PRC_CRIAR_AGENDAMENTO | p_id_cliente, p_id_barbeiro, p_inicio DATE, p_servicos SYS.ODCINUMBERLIST, p_observacoes opcional | p_id_agendamento OUT (antes das observações na assinatura) | Valida, serializa por barbeiro, calcula fim e insere cabeçalho/itens com preços lidos na validação |
| PRC_CONCLUIR_ATENDIMENTO | p_id_agendamento, p_desconto obrigatório e não nulo, p_forma_pagamento | p_valor_pago OUT | Bloqueia agendamento, valida, grava pagamento e status atomicamente |

OUT só é válido **no retorno sem erro**. Observações podem ser omitidas; desconto e forma não podem ser nulos. Forma usa UPPER(TRIM(...)) e aceita apenas PIX, DINHEIRO, CARTAO_DEBITO e CARTAO_CREDITO. Desconto negativo é rejeitado antes do arredondamento. Usa-se ROUND em duas casas e rejeita-se também desconto que arredonde para o bruto. Não há gratuidade: `valor_pago > 0` permanece respeitado.

### Mapa de erros

| SQLCODE | Significado |
| --- | --- |
| -20001 | Conflito de horário (exceção e_conflito, declarada com EXCEPTION e acionada por RAISE) |
| -20002 | Parâmetro obrigatório nulo: cliente/barbeiro/início ou ID do agendamento |
| -20003 | Cliente inexistente (NO_DATA_FOUND) |
| -20004 | Barbeiro inexistente (NO_DATA_FOUND) |
| -20005 | Barbeiro inativo |
| -20006 | Coleção nula (COLLECTION_IS_NULL) ou vazia |
| -20007 | Elemento nulo na coleção |
| -20008 | Serviço inexistente (NO_DATA_FOUND; inclui ID numérico que não corresponda a uma PK) |
| -20009 | Serviço inativo |
| -20010 | Serviço repetido |
| -20011 | Agendamento inexistente (NO_DATA_FOUND) |
| -20012 | Agendamento existente sem itens |
| -20013 | Status que não aceita conclusão: CANCELADO ou CONCLUIDO |
| -20014 | Atendimento ainda aberto que já possui pagamento |
| -20015 | Desconto nulo/negativo/maior ou igual ao bruto, ou líquido arredondado não positivo |
| -20016 | Forma inválida, nula ou só com espaços |
| -20017 | Violação de unicidade tratada como DUP_VAL_ON_INDEX nas procedures |
| -20800 | Asserção da carga, teste/demo ou roteiro concorrente falhou |
| -20801 | Compilação/estado das rotinas inválido |
| -20802 | Script iniciado com trabalho pendente |
| -20803 | Carga recusada porque há dados existentes |

Os códigos -208xx são da infraestrutura, não regras da API. Erros Oracle não mapeados são propagados com SQLCODE original (ex.: -2290 nas falhas por CHECK, -12899 para texto maior que a coluna ou -1438 para estouro de NUMBER(8,2)). Não há WHEN OTHERS THEN NULL. TOO_MANY_ROWS não é provocado artificialmente: validações usam PK; descobertas da demo usam UNIQUE. T09 provoca violação real de UNIQUE na procedure, convertida em -20017.

## Transações e concorrência

Procedures criam SAVEPOINT na entrada; todos os caminhos de erro fazem ROLLBACK TO e propagam a exceção. Os nomes sp_cp2_criar e sp_cp2_concluir pertencem ao controle transacional interno das rotinas. A function é somente leitura. O chamador decide COMMIT/ROLLBACK completo. Essa política substitui o COMMIT interno anteriormente planejado para conclusão e permite reservar, concluir e depois desfazer tudo como uma unidade. T10 verifica preservação de alterações anteriores do chamador; T11 verifica rollback da unidade completa, inclusive uma conclusão válida.

O índice temporário de T09 aplica CASE somente ao texto sentinela; as demais linhas produzem chave NULL e ficam fora desse índice B-tree. Esse mecanismo de unicidade condicional é usado apenas para exercitar DUP_VAL_ON_INDEX, sem impor unicidade permanente às observações.

IDENTITY pode consumir números mesmo em falhas/rollback: lacunas são normais. Nenhuma suposição de início em 1 ou continuidade. A auditoria foi preservada e não é preenchida neste CP2; não há trigger, transação autônoma ou subsistema de log.

Para reservar, o SELECT FOR UPDATE da linha do barbeiro vem **antes** da consulta de conflitos. Em READ COMMITTED, a segunda sessão aguarda a liberação da linha e depois faz nova consulta, vendo o COMMIT anterior. O lock permanece até o chamador confirmar/desfazer. Outro barbeiro tem outra linha. Para concluir, o lock é no agendamento, evitando quitações simultâneas pela API. A regra é `novo_inicio < fim_existente AND novo_fim > inicio_existente`, com status diferente de CANCELADO: adjacentes passam, os demais status bloqueiam.

**Limites:** clientes precisam reservar pela rotina. DML direto pode contornar o lock e regras entre tabelas. Alterações diretas de horários/barbeiro e manutenção concorrente dos itens na conclusão não fazem parte da API CP2. Preços/durações são os lidos durante a validação da reserva, sem versionamento do catálogo. Não há regras adicionais de expediente ou datas passadas.

### Concorrência validada

A validação de 29/11 utilizou duas conexões independentes: B aguardou A nos dois cenários, retornou -20001 após COMMIT e sucesso após ROLLBACK. O [registro real](evidencias/checkpoint2/06_concorrencia_real.json) preserva os resultados. A automação reproduziu as chamadas dos cenários SQL 08/09; as substituições interativas desses arquivos não foram executadas literalmente. Uma sessão única não comprova esse comportamento concorrente.

## Conceitos para a defesa oral

- **%TYPE / %ROWTYPE:** tipos dos parâmetros/variáveis acompanham o DDL; v_servico guarda a linha do catálogo. Isso não substitui validação de NULL/faixas nem limites de persistência.
- **SELECT INTO:** busca exatamente um cadastro por PK; ausência gera NO_DATA_FOUND, convertido em erro de negócio. COUNT sempre retorna uma linha, inclusive zero. A function verifica existência separadamente antes de percorrer itens.
- **Cursor FOR / laços:** a function percorre itens e acumula preco_cobrado; cursor abre e fecha automaticamente. A criação percorre a coleção, detecta repetições e guarda preços. Checagem didática de repetição quadrática, adequada a poucos serviços por visita.
- **DML e SQL%:** INSERT RETURNING recupera a identidade. SQL%ROWCOUNT é consultado imediatamente após UPDATE na conclusão.
- **Exceções:** e_conflito é declarada, acionada por RAISE e convertida para -20001. NO_DATA_FOUND, COLLECTION_IS_NULL e DUP_VAL_ON_INDEX são predefinidas. WHEN OTHERS desfaz e relança, preservando erros específicos.
- **COMMIT / ROLLBACK / SAVEPOINT:** rotinas não encerram transação do chamador. SAVEPOINT delimita operação; ROLLBACK TO desfaz a operação. COMMIT/ROLLBACK completo aparecem nos scripts chamadores. DDL faz confirmação implícita, por isso constraints temporárias são isoladas dos fixtures nos testes.

Foram lidos os 64 slides de **Slides Aula.pdf**. Os conceitos foram aplicados à barbearia. O PDF não foi adicionado ao repositório e não contém as rotinas completas deste projeto. Nenhum script opera em hr.*.

## Evidências, decisões e pendências

Na validação real, o SQL*Plus processou os scripts e a demonstração consultou itens, total, status e pagamento no Oracle duas vezes. Os [registros reais](evidencias/checkpoint2/README.md) preservam as saídas observadas.

A versão verificada foi Oracle AI Database 26ai Free 23.26.4.0.0. A validação registrada não comprova execução nas versões 19c, 21c ou 23ai consideradas no planejamento original.

A demonstração mostrou 16:00–16:50, bruto 70, desconto 5 e pago 65, com IDs diferentes nas duas rodadas. Vídeo/prints acadêmicos permanecem pendentes.

Revisão técnica CP1: nomes financeiros/auditoria corrigidos no acompanhamento; pagamento → agendamento esclarecido na proposta; links absolutos substituídos por relativos; nome da constraint dos itens no DBML conciliado com DDL. Nenhuma alteração estrutural necessária. Auditoria permanece reservada. **Feedback do CP1 não fornecido**: não há correções atribuídas à docente.

**Verificações realmente realizadas neste ambiente:** leitura dos arquivos/PDFs, conciliação com o DDL e revisão estática de rotinas/casos/transações. Uma checagem estática em Python conferiu 54 links locais, as colunas referenciadas em %TYPE e 23 comandos INSERT contra as oito tabelas do DDL, ausência de IDs explícitos/COMMIT nas rotinas, ordem do bloqueio e leitura da função. Conferiu também a aritmética dos sete serviços/dez agendamentos/18 itens e a ausência de sobreposição válida na massa. A checagem de diferenças passou. São verificações dos arquivos, não compilação ou execução de PL/SQL.

Na primeira revisão, ainda não havia conexão Oracle disponível. **Estado atual:** instalação, compilação, duas rodadas de 91 verificações, duas demos, recusa de carga duplicada e concorrência passaram no Oracle local em 29/11/2026, entre 17:35 e 17:38 BRT. As três rotinas estão VALID; USER_ERRORS vazio; nenhuma sobreposição válida/incoerência financeira/fixture ou constraint/índice temporário residual. [Relatório da execução](evidencias/checkpoint2/validacao_oracle.md). Não foi usado outro SGBD nem foram fabricadas saídas/prints.

**Falhas/correções:** nenhuma falha inesperada foi encontrada nos scripts SQL/PLSQL; não foi necessário alterar regras, assinaturas, DDL ou dados. Foram acrescentados auxiliares de validação e registros, e corrigido o estado desatualizado da documentação. A infraestrutura foi preservada; seus testes anteriores não foram repetidos.

**Pendências CP2:** revisão/compreensão pela equipe, vídeo/prints exigidos pelo edital e envio Moodle (não realizado). A instalação do zero foi executada uma vez; reexecução real cobriu testes/demo e a recusa segura da carga repetida, sem segundo reset destrutivo. Entrega final: segunda function FNC_CALCULAR_COMISSAO_BARBEIRO, cinco consultas, duas views, aplicação integrada, usuário/role com privilégios mínimos, relatório técnico, slides, defesa oral e avaliações. Trigger e package são **desejáveis**. Aplicação completa, autenticação, deploy e material final não foram antecipados.

### Declaração de uso de IA

**Codex (OpenAI)** foi utilizado como apoio à implementação, revisão, execução dos testes reais Oracle, documentação e preparação dos roteiros CP2. A [declaração original do Antigravity/CP1](proposta_checkpoint1.md#8-declaração-de-uso-de-ferramentas-de-inteligência-artificial) foi preservada. A validação técnica registrada não afirma que todos os integrantes já executaram ou compreenderam o CP2; a revisão em equipe e a preparação para a defesa individual permanecem pendentes.
