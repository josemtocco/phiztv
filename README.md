# PhizTV → M3U para SS IPTV

Projeto pronto para enviar a um repositório GitHub. Coleta o catálogo público de https://phiztv.com/, gera uma M3U em UTF-8 com nomes, logotipos e agrupamentos da fonte, testa reprodução por FFmpeg e atualiza automaticamente a cada seis horas.

## Resultado real antes da entrega

A execução de 11/12/2026 percorreu **538 páginas/respostas de paginação em 156 escopos**, inclusive as páginas finais vazias:

- **47 canais cadastrados**, nem todos com transmissão ativa.
- **1.299 conteúdos distintos** na união de vídeos, transmissões, canais e categorias/eventos. Esse número NÃO representa 1.299 canais de TV.
- **16 transmissões marcadas como ao vivo**.
- **13 canais com reprodução de vídeo e áudio confirmada por amostra de oito segundos**, H.264/AAC.
- **Euro News e Play TV:** não reproduziram; a alternativa global respondeu 404 e a outra respondeu 403. Resultado inconclusivo, não prova de indisponibilidade em todas as regiões.
- **High Speed TV:** o catálogo de detalhes informou bloqueio geográfico neste ambiente. Não foi incluído na lista inicial, nem houve tentativa de contornar o bloqueio. Uma sondagem inicial anterior recebeu 403 nas URLs fornecidas.
- **16 testes automatizados aprovados**, incluindo remoção somente na sexta falha, recuperação, preservação em bloqueios, paginação e formato M3U.

**Listas iniciais:** `data/phiztv.m3u` tem 15 entradas (13 confirmadas + 2 inconclusivas preservadas); `data/phiztv_confirmados.m3u` tem apenas as 13 confirmadas.

O projeto foi executado e testado neste ambiente. **Não foi implantado na sua conta GitHub e não foi testado na sua TV.** A amostra comprova decodificação naquele momento, não estabilidade por horas, compatibilidade com todo modelo de TV ou disponibilidade futura.

## Categorias: preservar sem inventar

No site, as transmissões de TV atuais ficam em **Ao vivo**. O menu também contém **NASCAR Cup Series**, **NASCAR O Reilly Auto Parts Series**, **NASCAR Craftsman Truck Series**, **Esportes** e **Counter-Strike 2**, que organizam eventos, não gêneros de todos os canais de TV.

O coletor percorre os cinco agrupamentos e seus 100 eventos. Quando uma transmissão tiver vínculo de evento com uma categoria, a M3U usará exatamente o nome dessa categoria. As 16 transmissões atuais não possuem esse vínculo e ficam em **Ao vivo**, como na página inicial. Não se inventam categorias “Filmes”, “Notícias” etc. a partir do nome do canal.

Gravações encerradas e eventos futuros são inventariados no catálogo, mas não são tratados como canais ao vivo na M3U. Canais sem transmissão atual e sem um link anterior conhecido não recebem URLs inventadas.

## Como a coleta completa funciona

O site carrega os cartões e o botão **Carregar Mais** pela sua API pública. O projeto solicita **as mesmas páginas de dados**, em vez de clicar visualmente no botão, até obter a página final vazia. Essa abordagem não utiliza navegador, login ou interfaces administrativas.

São percorridos:

1. Catálogo completo de canais.
2. Catálogo completo de vídeos.
3. Catálogo completo de transmissões.
4. Todas as páginas de cada canal.
5. Todas as categorias extraídas do menu público.
6. Todas as páginas de cada evento dessas categorias.
7. API complementar de categorias, quando ela oferecer outras categorias.

O servidor limita lotes a 15 itens: o coletor não para por encontrar menos itens do que um tamanho solicitado maior. Confere contagens, detecta repetição de páginas e não declara sucesso se a resposta terminar antes do total informado. A auditoria fica em `data/catalogo.json`, na seção `paginacao`. Se a fonte mudar sua estrutura, a coleta falha de forma conservadora, preservando a M3U anterior.

## Implantar no GitHub

1. Crie um repositório **público**, por exemplo `phiztv-m3u`.
2. Descompacte este pacote e envie **o conteúdo da pasta**, não apenas o ZIP. Inclua `.github/workflows/atualizar.yml`, `gerar_m3u.py`, `tests/`, `requirements.txt` e `data/`.
3. No repositório, abra **Settings → Actions → General → Workflow permissions** e permita **Read and write permissions**.
4. Abra **Settings → Pages → Build and deployment → Source** e selecione **GitHub Actions**.
5. Abra **Actions → Atualizar PhizTV (6 horas) → Run workflow**. Execute na branch padrão do repositório.
6. Aguarde os trabalhos de atualização e publicação terminarem. O endereço-base publicado aparece em **Settings → Pages** e no ambiente `github-pages`.
7. Acrescente `/phiztv.m3u` ao endereço-base do site publicado. Para a lista somente com os confirmados no último teste, acrescente `/phiztv_confirmados.m3u`.

Exemplo, substituindo usuário e repositório:

```text
https://SEU_USUARIO.github.io/SEU_REPOSITORIO/phiztv.m3u
https://SEU_USUARIO.github.io/SEU_REPOSITORIO/phiztv_confirmados.m3u
```

Não há necessidade de colocar senha, cookies ou IP residencial em secrets. O estado é versionado em `data/estado_canais.json`; não o apague em cada rodada.

### Horários

A automação está agendada para **00:17, 06:17, 12:17 e 18:17 UTC**, nominalmente a cada seis horas. O minuto 17 reduz concorrência no início da hora. No horário de Brasília (UTC−3), isso corresponde a **21:17, 03:17, 09:17 e 15:17**.

GitHub Actions pode atrasar ou perder uma execução agendada; **não garante relógio exato**. Agendamentos funcionam na branch padrão e podem ser desativados após longa inatividade em repositórios públicos; confira a aba Actions. A remoção é por número de atualizações válidas, não por tempo decorrido.

### Falha ao publicar ou ao salvar

Verifique permissões de escrita, configuração de Pages e logs. O envio de commits não faz rebase automático nem resolve conflitos sobrescrevendo alterações. Evite editar `data/` durante a execução: se outro commit chegar antes do envio, o push pode ser rejeitado; o relatório fica disponível como artefato e uma nova execução parte do estado salvo no repositório. Execuções deste workflow não se sobrepõem.

## Usar no SS IPTV

1. Abra **Configurações → Conteúdo → Playlists externas**.
2. Adicione uma playlist chamada **PhizTV**.
3. Informe o endereço HTTPS publicado de `phiztv.m3u`.
4. Salve e recarregue a lista no aplicativo.

A automação atualiza o arquivo remoto, mas a TV precisa recarregá-lo para refletir alterações. Não existe um agendamento universal de recarga automática no aplicativo em todos os modelos.

A lista usa HLS direto, `#EXTINF`, `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP` e `#EXTSIZE:medium`. Não usa páginas de player, proxies, sintaxe de cabeçalho anexada ao URL nem DRM. Os 13 links confirmados reproduziram sem cookies ou cabeçalhos especiais na sondagem inicial; a rodada final também testou vídeo/áudio e codecs. Tags de grupo e logotipos podem variar de apresentação conforme a versão do SS IPTV.

## Regra das seis atualizações

- **Tocando:** mantém/adiciona o canal, atualiza seu URL e zera o contador de falhas.
- **Inativo confirmado:** acrescenta uma falha. As falhas 1 a 5 mantêm o canal e seu último URL; a sexta remove a entrada.
- **Inconclusivo (403, bloqueio, timeout, rede):** mantém o canal e o contador; não troca um URL previamente funcional por um URL não confirmado.
- **Novo inconclusivo com HLS público:** é mantido na lista principal, identificado como inconclusivo no relatório; não entra na lista de confirmados.
- **Sem HLS público permitido:** não cria nova entrada. Um canal previamente conhecido é preservado como inconclusivo.
- **Falha na coleta:** não altera a lista nem os contadores.
- **Falha generalizada:** se a grande maioria dos testes falhar, ou todos os canais ao vivo desaparecerem de um estado já populoso, congela lista e estado para evitar apagão.
- **Retorno da reprodução:** zera o contador. Resultados inconclusivos pausam a contagem, não provam recuperação.

O identificador persistente é o do canal, não o do vídeo, porque um canal pode criar uma nova transmissão. Canais antigos sem transmissão ativa são contados como inativos somente após uma coleta completa. Um canal removido pode ser adicionado novamente quando voltar a tocar.

**Use `phiztv.m3u` para a política de retenção.** A lista auxiliar `phiztv_confirmados.m3u` filtra apenas os confirmados na última rodada; por isso, não aplica a retenção de seis falhas à sua visualização.

## Executar e testar localmente

Requer Python 3.10+ e FFmpeg/FFprobe disponíveis.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python gerar_m3u.py --saida data --workers 4 --segundos 8
```

No Windows, coloque uma instalação portátil de FFmpeg em `ffmpeg/bin/` dentro do projeto, contendo `ffmpeg.exe` e `ffprobe.exe`, ou use uma instalação já existente. Execute `rodar_no_windows.bat`. Ele usa ambiente Python isolado e modifica o PATH somente na janela atual, sem alterar configurações globais de outros aplicativos.

Para um teste local mais longo dos canais atuais, sem repetir toda a coleta imediatamente:

```bash
python gerar_m3u.py --catalogo-local data/catalogo.json --saida teste_local --workers 2 --segundos 300
```

O comando testa até cinco minutos por alternativa. Pode demorar e consumir banda. Catálogo local é uma fotografia antiga; use uma coleta nova para produção. A pasta separada evita alterar o estado de produção.

## Arquivos

- `gerar_m3u.py`: coletor, testes de reprodução, atualização persistente e M3U.
- `.github/workflows/atualizar.yml`: execução e publicação a cada seis horas.
- `tests/test_projeto.py`: 16 testes automatizados.
- `data/phiztv.m3u`: lista principal com retenção.
- `data/phiztv_confirmados.m3u`: somente confirmados no último teste.
- `data/estado_canais.json`: contadores e últimos URLs persistentes.
- `data/relatorio.json`: evidências por canal, alternativas, quadros, codecs e erros.
- `data/catalogo.json`: inventário completo e auditoria da paginação.
- `data/ultima_execucao.json`: situação da execução mais recente.
- `RELATORIO_TESTES.md`: resumo legível das verificações feitas antes da entrega.
- `evidencias/`: logs e sondagem inicial sem cabeçalhos especiais.

Os links pertencem aos emissores/plataforma e podem mudar, expirar ou ter restrições regionais. O código não retransmite nem baixa programas completos. Utilize apenas conteúdo cujo acesso e uso sejam permitidos pela fonte. A licença do código não concede direitos sobre transmissões.
