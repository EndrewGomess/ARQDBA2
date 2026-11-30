# Sistema de Barbearia — Banco de Dados 2 (ARQDBA2)

Sistema de Agendamento e Ordens de Serviço para Barbearia, com Oracle Database e PL/SQL. Projeto do curso de Tecnologia em Sistemas para Internet — IFSP Câmpus Araraquara, 2º semestre de 2026. **Docente:** Profª Renata Maria Porto Vanni. **Peso:** 30% da média semestral, dividido igualmente entre as três etapas.

## Equipe

| Integrante | Liderança | Prazo | Foco |
| --- | --- | --- | --- |
| Endrew Gomes | Checkpoint 1 | 16/11/2026 | Proposta, DER em 3FN e DDL Oracle |
| Iago | Checkpoint 2 | 30/11/2026 | Carga, PL/SQL, exceções, testes e protótipo |
| Felipe | Entrega final | 07/12/2026 | Aplicação cliente, relatório, slides e defesa oral |

## Estado das entregas

| Etapa | Estado | Arquivos |
| --- | --- | --- |
| CP1 | Implementação existente preservada; feedback do CP1 não fornecido | [Proposta](docs/proposta_checkpoint1.md), [DBML](docs/der/barbearia.dbml), [DER/dicionário](docs/der/README.md), [DDL](sql/01_ddl.sql) |
| CP2 | **Validado no Oracle local em 29/11/2026:** 91 verificações aprovadas em cada uma de duas execuções, demo repetida e concorrência aprovada; vídeo/prints e Moodle pendentes | [Escopo e rubrica](docs/checkpoint2.md), [relatório real](docs/evidencias/checkpoint2/validacao_oracle.md), [registros](docs/evidencias/checkpoint2/README.md) |
| Final | Planejada | [Contexto, papéis e pendências](CONTEXTO.md) |

O CP2 entrega duas procedures e uma function. O edital pede ao menos uma rotina nesta etapa. Segunda function, cinco consultas, duas views, aplicação completa e segurança ficam para a entrega final. Trigger e package são desejáveis no edital.

## Validação técnica

A implementação foi validada em **Oracle AI Database 26ai Free 23.26.4.0.0**. A suíte aprovou 91 verificações em cada uma de duas rodadas; a demonstração foi aprovada duas vezes e a concorrência foi verificada com duas conexões independentes. As três rotinas terminaram VALID e USER_ERRORS permaneceu vazio.

Os testes incluem duas constraints e um índice temporários para provocar falhas após escritas. As verificações conferem SQLCODE, atomicidade e preservação do estado anterior. A demonstração confirma os sucessos e remove seus registros exclusivos. A massa original foi preservada, sem resíduos dos testes.

## Arquivos

```text
CONTEXTO.md                              Acompanhamento e planejamento
docs/proposta_checkpoint1.md              Proposta e declaração de IA original
docs/edital/                             PDF oficial da avaliação
docs/der/                                DBML, Mermaid e dicionário
docs/checkpoint2.md                       Escopo, contratos, erros e decisões técnicas
docs/evidencias/checkpoint2/README.md      Índice dos registros reais; vídeo/prints pendentes
docs/evidencias/checkpoint2/validacao_oracle.md  Resultados reais da validação
tools/validar_oracle_local.py             Executor SQL*Plus e inspeção segura
tools/testar_concorrencia_oracle.py       Duas conexões Oracle independentes
sql/00_reset_instalar_checkpoint2.sql     Instalador com reset explícito
sql/01_ddl.sql                           Oito tabelas, constraints e índices
sql/02_dados.sql                         Massa fictícia, data-base 30/11/2026
sql/04_plsql.sql                         Function e duas procedures
sql/05_testes_plsql.sql                   Testes com asserções e rollback
sql/06_demo_checkpoint2.sql               Protótipo de agendamento e conclusão
sql/07_verificar_objetos.sql              USER_ERRORS e USER_OBJECTS
sql/08_concorrencia_sessao_a.sql           Cenário concorrente: sessão A
sql/09_concorrencia_sessao_b.sql           Cenário concorrente: sessão B
```

A numeração 03 fica reservada às consultas planejadas. O DER está representado em [barbearia.dbml](docs/der/barbearia.dbml).

Codex (OpenAI) foi usado como apoio à implementação, revisão, execução dos testes Oracle e documentação do CP2. A [declaração anterior de uso do Antigravity](docs/proposta_checkpoint1.md#8-declaração-de-uso-de-ferramentas-de-inteligência-artificial) permanece registrada. A validação técnica está registrada; compreensão/revisão pela equipe, vídeo/prints e envio Moodle permanecem pendentes.
