# Correção do envio non-fast-forward

O erro significa que a branch remota recebeu um commit após o checkout da execução. Não indica falha dos links da M3U.

## Aplicar ao repositório existente

Substitua somente estes dois arquivos, mantendo o estado atual do repositório:

1. `.github/workflows/atualizar.yml`
2. `salvar_atualizacao.py` (novo, na raiz)

Não substitua `data/estado_canais.json`, as listas nem os relatórios atuais pelos arquivos antigos deste pacote. Faça o commit dos dois arquivos na branch padrão e execute um NOVO `Run workflow`, usando a versão atualizada. Reexecutar o job antigo pode reutilizar o workflow anterior.

## O que mudou

- Busca o histórico remoto antes do push.
- Integra mudanças externas a `data/` sem sobrescrevê-las.
- Se `data/` mudou, refaz a coleta a partir do estado remoto atualizado, em vez de sobrescrever contadores.
- Até quatro tentativas, buscando novamente a cada rejeição.
- Nenhum force-push.
- Conflitos reais não são resolvidos automaticamente escolhendo um lado.

## Testes desta correção

Foram executados três cenários em repositórios Git locais isolados, todos aprovados:

- Envio normal.
- Commit concorrente no README: alteração remota preservada e atualização enviada.
- Commit concorrente no estado: coleta simulada refeita a partir do contador remoto (4 → 5, e não sobrescrito pelo contador local 1).

A simulação usa um coletor pequeno para testar a sincronização; não é um novo teste de reprodução dos canais. As evidências estão em `evidencias/teste_sincronizacao.json`. Não foi realizada alteração direta na conta GitHub do usuário.
