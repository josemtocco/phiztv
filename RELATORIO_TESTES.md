# Relatório de testes — PhizTV

Data: 11/12/2026. Evidências de execução real; implantação na conta GitHub e reprodução no SS IPTV da TV não realizadas.

## Coleta

- 47 canais cadastrados.
- 1299 conteúdos distintos, incluindo gravações e agendamentos.
- 156 escopos de paginação e 538 páginas/respostas.
- Cinco categorias e seus 100 eventos, além das páginas individuais dos 47 canais.
- Coleta até a página final vazia, conferindo totais e duplicações.
- Catálogo videos/all: 1.278 conteúdos; videos/live: 1.217; união: 1.299. A diferença é da própria fonte.

## Reprodução

Duas sondagens de reprodução por amostras de oito segundos e uma nova verificação com a versão final do coletor. Foram testados os canais marcados ao vivo, não todos os vídeos encerrados.

| Canal | Resultado final | Vídeo / áudio | Quadros decodificados |
|---|---|---|---|
| Bora Filmes | tocando | H.264 / AAC | 239 |
| BR IN TV | tocando | H.264 / AAC | 239 |
| Canal do Criador | tocando | H.264 / AAC | 479 |
| Canal Rural | tocando | H.264 / AAC | 244 |
| Entretendo | tocando | H.264 / AAC | 240 |
| Euro News | inconclusivo | Não confirmado | 0 |
| High Speed TV | inconclusivo | Não confirmado | 0 |
| Leo Lully | tocando | H.264 / AAC | 240 |
| National Sports Channel | tocando | H.264 / AAC | 240 |
| Play TV | inconclusivo | Não confirmado | 0 |
| Rede Mais Família | tocando | H.264 / AAC | 239 |
| So Movies | tocando | H.264 / AAC | 240 |
| So Policial | tocando | H.264 / AAC | 108 |
| So Western | tocando | H.264 / AAC | 239 |
| Travel Plus | tocando | H.264 / AAC | 239 |
| Veja + | tocando | H.264 / AAC | 199 |

**13 reproduziram; três não foram confirmados.** Euro News e Play TV receberam 404/403 nas alternativas. High Speed TV teve bloqueio geográfico declarado pela fonte e foi excluído da lista inicial; não houve contorno.

Lista principal: **15 entradas**, das quais duas inconclusivas mantidas. Lista de confirmados: **13 entradas**.

Todos os canais atuais pertencem ao agrupamento Ao vivo. Categorias de eventos são conservadas para transmissões que possuam associação explícita; nenhuma das 16 atuais tem essa associação.

## Testes automatizados

**16 testes aprovados** (log em evidencias/testes_automatizados.txt): remoção apenas na sexta falha, recuperação, novos canais, preservação em bloqueios/apagão/coleta incompleta, reexecução idempotente, UTF-8 e categorias, paginação exaustiva, detecção de repetição e totais incompletos, exclusão de DRM e URLs alternativas.

A regra das seis atualizações foi testada por simulação do estado, não aguardando seis rodadas reais durante 36 horas.

## Limites

- O teste decodificou vídeo e áudio presentes nos streams; não é apenas HTTP 200.
- Não foi feito teste prolongado de estabilidade, teste em Smart TV, nem implantação no GitHub do usuário.
- O agendamento foi validado estruturalmente; não foi aguardado nem executado dentro da conta do usuário.
- Acesso regional, expiração, mudanças no site e suporte do modelo de TV podem alterar os resultados.
- A coleta usa a paginação pública que alimenta Carregar Mais; não automatiza cliques visuais.
- Detalhes, URLs, codecs e erros encontram-se em data/relatorio.json.
