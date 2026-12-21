# FygoNAS Tradutor — FygoOS em Português (Brasil)

**Português (Brasil)** | [English](README.en.md)

Projeto comunitário independente que disponibiliza o português brasileiro na interface web do FygoOS por meio de um proxy reverso em Python. O servidor web nativo, o firmware, os dados e os arquivos originais do sistema não precisam ser modificados.

**Tradução:** v4.0.0-beta.4 · **Instalador:** v1.2.1 experimental

## Novidade da Beta 4

O aplicativo Downloads agora dispõe de 412 entradas de interface revisadas em português brasileiro, incluindo tarefas, links de download, seleção de arquivos, configurações de transferências, pastas monitoradas e trackers. A tradução é carregada pelo proxy somente para a build compatível do aplicativo.

Na segunda instalação FygoNAS, foram aprovados o modo `--check-only`, os recursos HTTP e a verificação visual da lista de tarefas e das quatro abas de configuração do Downloads. O Docker e a tradução principal permaneceram ativos.

## Novidades da Beta 3

- Docker em português brasileiro, com 640 entradas de interface, incluindo Compose, redes, imagens e contêineres.
- Revisão do português brasileiro da Lixeira e das mensagens de exclusão e restauração.
- Fygo TV (1.086 entradas), Fotos (1.417 entradas) e Fygo Seek (3.913 entradas), com suporte de idioma próprio no proxy.
- Correção do nome Fotos na área de trabalho, inclusive para o identificador `trim.photos.main`.
- O instalador v1.2.0 confere os seis novos dicionários, as versões compatíveis dos aplicativos e os recursos ativados via HTTP.

Os novos dicionários foram gerados com tradução automática local e memória de tradução, com revisão dos principais menus e mensagens. Esta pré-release precisa de testes em ambientes adicionais. Cada aplicativo opcional é traduzido somente quando os arquivos originais coincidem com a build de referência. Se estiver ausente ou incompatível, a interface principal continua disponível. Após instalar um aplicativo compatível, reinicie o serviço `fygo-ptbr` para detectar sua tradução.

Os aplicativos adotam Português (Brasil) da interface principal na primeira abertura pela porta traduzida. Depois disso, a preferência de idioma individual é preservada. O idioma do Fotos é aplicado no navegador; recursos de IA, informações de mídia externas, nomes de arquivos, descrições de imagens do registro Docker e respostas do backend podem continuar em seu idioma original.

Para verificar os aplicativos ativados, abra `http://IP_DO_NAS:5680/__fygo_ptbr_apps` (ajuste o IP e a porta).

Validação na build de referência: o instalador passou em `--check-only` e os recursos HTTP dos quatro aplicativos opcionais foram validados após ativação. A área de trabalho exibiu Fotos, a página inicial e a lixeira do Fotos foram verificadas visualmente em PT-BR, e a tela de entrada do Fygo TV foi verificada em PT-BR. Os fluxos autenticados do Fygo TV e os fluxos visuais do Fygo Seek, além de uma segunda instalação em outro NAS, ainda requerem teste.

## Histórico da v4

Além da interface principal e dos identificadores de aplicativos da área de trabalho, a v4 traduz os rótulos das categorias e fontes da Central de Apps, oito nomes de aplicativos oficiais e as descrições dos 14 aplicativos oficiais coletados. O teste manual do proxy v4 em uma porta separada e a atualização integrada pelo instalador v1.1.0 foram confirmados no NAS experimental.

Os nomes comerciais dos aplicativos da comunidade e do Fygo foram preservados. As descrições da comunidade, banners com textos incorporados e demais áreas não cobertas ainda podem aparecer em inglês. A versão v3 anterior permanece disponível no histórico e nas releases instaladas; a nova instalação continua experimental.

### Correção da Beta 2

A tag beta.1 foi publicada apontando para a versão 3, antes do envio dos arquivos da v4 ao repositório principal. A Beta 2 corrigiu os metadados da publicação mantendo os componentes testados naquela edição.

## Instalação rápida

> Use somente em uma rede local confiável. O proxy experimental utiliza HTTP, não oferece HTTPS próprio e não deve ser publicado diretamente na Internet. Antes de executar código de terceiros, confira o repositório e os arquivos que serão utilizados.

1. Instale e configure normalmente o FygoOS.
2. Ative o SSH e conecte-se com uma conta administrativa normal, que tenha acesso a `sudo`.
3. Copie e cole o bloco abaixo no terminal do NAS:

```bash
WORK=$(mktemp -d /tmp/fygo-install.XXXXXX) && \
git clone --depth 1 https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git "$WORK" && \
bash "$WORK/install.sh" --repo https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git
```

O instalador solicita o IPv4 privado do NAS, a porta original (padrão **5666**), a porta traduzida (padrão **5680**), a conta local para executar o proxy e a referência Git (padrão `HEAD`). Confira os valores apresentados, confirme a origem do código e autorize a instalação. A senha administrativa será solicitada pelo próprio `sudo`, quando necessária.

**Não execute o instalador com `sudo bash` ou como root.** A etapa de instalação eleva privilégios apenas quando necessário. Não é preciso instalar Argos, pip ou aiohttp no NAS.

Ao aparecer `INSTALAÇÃO CONCLUÍDA`, abra o endereço da interface traduzida mostrado no terminal:

- Interface traduzida: `http://IP_DO_NAS:5680/`
- Interface original: `http://IP_DO_NAS:5666/`

Substitua `IP_DO_NAS` pelo endereço real do servidor. Se você escolheu outras portas, utilize os valores informados ao final da instalação.

Pressione **Ctrl+F5** e, se necessário, selecione **Português (Brasil)** nas configurações pessoais (My Account → Language & Time). O idioma é mantido no mesmo navegador e endereço, inclusive após logout/login e reinicialização, desde que os dados do site sejam preservados.

## Requisitos e compatibilidade

- FygoOS com frontend compatível (build de referência conhecida).
- Python 3, Git, Bash, systemd e sudo.
- Rede local IPv4 privada, SSH administrativo e acesso HTTPS ao repositório.
- Porta do proxy disponível e distinta da porta original.

Os testes no NAS utilizaram Python 3.11.2, Git 2.39.5 e Linux x86_64. O instalador verifica dependências, estrutura e hashes da build antes de ativar o serviço. Caso encontre uma versão incompatível, interrompe o procedimento em vez de forçar o patch. Não há suporte garantido a qualquer versão do FygoOS.

## Verificar sem instalar

Se preferir testar a compatibilidade antes de qualquer alteração de serviço ou diretório do sistema:

```bash
WORK=$(mktemp -d /tmp/fygo-check.XXXXXX) && \
git clone --depth 1 https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git "$WORK" && \
bash "$WORK/install.sh" --repo https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git --check-only
```

O modo `--check-only` valida o pacote principal, os checksums, os dois bundles originais, o catálogo e a compatibilidade dos aplicativos opcionais. Ele não inicia o proxy nem altera a instalação vigente. Revise o código antes de autorizar a validação, pois ela executa os scripts Python fornecidos pelo repositório.

## Atualizar uma instalação existente

Execute novamente o bloco de **Instalação rápida**, mantenha o IP, a conta e as portas desejadas e selecione a referência da versão a instalar. Não é necessário desinstalar o proxy.

O instalador mantém as releases em `/opt/fygo-ptbr-proxy/releases/`, troca o link `current`, registra o estado e guarda um backup da configuração anterior em `/opt/fygo-ptbr-proxy/backups/`. Se ocorrer uma falha durante a ativação, tenta restaurar a instalação anterior. Pode haver uma breve interrupção da interface traduzida durante a troca.

Uma atualização **do próprio FygoOS** é diferente de uma atualização do tradutor. Uma nova build pode alterar o frontend e exigir novos patches. Nesse caso, utilize a porta original e aguarde uma versão compatível.

## Recursos e cobertura

| Indicador | Estado |
|---|---|
| Arquivos de idioma | 16 JSON |
| Entradas de texto processadas | 6.824 |
| Entradas diferentes do inglês | 6.486 |
| Identificadores de aplicativos nativos traduzidos (incluindo alias de Fotos) | 20 |
| Entradas dos aplicativos Docker, Downloads, Fygo TV, Fotos e Fygo Seek | 7.468 |
| Recursos HTTP estáticos modificados em memória | 18 (16 JSON + 2 bundles JS) |
| Rotas JSON de leitura da loja | 3 |
| Nomes oficiais traduzidos na loja | 8 |
| Descrições oficiais traduzidas na loja | 14 |
| Persistência do idioma | Navegador (mesma origem) |
| Inicialização automática | Serviço systemd |

A tradução cobre os recursos tratados pela versão atual. Na loja, somente campos de apresentação conhecidos são alterados, e apenas em requisições GET com language=pt-BR. Identificadores, filtros, tags internas, versões, dependências, assinaturas e demais dados de instalação são preservados. Textos não reconhecidos ou alterados na origem permanecem em inglês. Não houve teste de todos os fluxos.

## Como funciona

```text
Navegador
   |
   +-- porta original (5666) --> trim_nginx / FygoOS
   |
   +-- porta traduzida (5680) --> proxy PT-BR
                                  |-- 18 recursos traduzidos em memória
                                  +-- 3 rotas JSON da loja: tradução seletiva das respostas
                                  +-- demais requisições --> 127.0.0.1:5666
```

Nos primeiros testes, alterações diretas em `/usr/trim/www` eram revertidas pelo mecanismo de recuperação do servidor web. A solução por proxy preserva a árvore monitorada, sem desativar serviços de integridade e sem substituir a autenticação original.

A documentação detalhada sobre a descoberta dos dicionários, as adaptações no JavaScript, a persistência de idioma e o mecanismo de instalação está em [DOCUMENTACAO-TECNICA.md](DOCUMENTACAO-TECNICA.md). Consulte também [README-INSTALADOR.md](README-INSTALADOR.md) para opções do instalador.

## Testes realizados

| Teste | Resultado |
|---|---|
| Instalação limpa v1.0.0 (com ajuste temporário SHA-256) | Aprovado no NAS |
| Logout/login mantendo PT-BR (v3) | Aprovado no NAS |
| Reinício do NAS e inicialização do proxy (v3) | Aprovado no NAS |
| Negociação Git SHA-1/SHA-256 | Aprovada em laboratório; SHA-256 confirmado no NAS na v1.0.1 |
| Atualização sobre instalação existente v1.0.1 | Aprovada no NAS com URL explícita |
| v1.0.2: tratamento de espaços nas respostas interativas | Aprovado em laboratório; confirmação no NAS pendente |
| Atualização do firmware/FygoOS para nova build | Ainda não testada |
| v4 em porta experimental: Central de Apps | Funcionamento confirmado no NAS pelo usuário |
| Instalador integrado v1.1.0 | Pré-validação em laboratório e atualização no NAS confirmadas; serviço v4 ativo e habilitado |
| Reinício completo do NAS com v4 | Ainda não confirmado |
| Descrições da comunidade e banners | Fora da cobertura atual |

### Histórico do instalador

- **v1.0.0:** instalação guiada, validação, serviço, checagem HTTP e tentativa de recuperação da configuração anterior. Instalação real aprovada com um ajuste temporário do hash do Git.
- **v1.0.1:** negociação automática do formato SHA-1/SHA-256; não precisa mais definir `GIT_DEFAULT_HASH`. Verificação e atualização confirmadas no NAS.
- **v1.0.2:** remoção preventiva de espaços em branco nas extremidades das respostas interativas, mantendo a rejeição de credenciais, espaços internos e URLs inválidas. Validação em laboratório aprovada.
- **v1.1.0:** integração do proxy v4 e validação adicional dos três endpoints JSON do catálogo. Atualização integrada confirmada no NAS; serviço v4 ativo e habilitado.

## Diagnóstico e acesso original

```bash
sudo systemctl status fygo-ptbr.service --no-pager
sudo journalctl -u fygo-ptbr.service -n 50 --no-pager
systemctl is-enabled fygo-ptbr.service
```

O endereço `http://IP_DO_NAS:5680/__fygo_ptbr_health` deve responder com `PT-BR ativo` quando o proxy reconhecer os arquivos originais. Isso verifica o estado da tradução, não a saúde de todo o NAS.

Se houver qualquer problema, use a interface nativa e pare somente o serviço personalizado:

```bash
sudo systemctl disable --now fygo-ptbr.service
```

Isso desativa a inicialização automática da tradução; não remove seus arquivos nem os dados do NAS. Para reativá-la após verificar a compatibilidade:

```bash
sudo systemctl enable --now fygo-ptbr.service
```

O instalador não deve ser usado para modificar os arquivos originais do FygoOS nem para ignorar os hashes de compatibilidade.

## Próximas etapas e contribuições

- Investigar traduções das descrições da comunidade, dos banners e de outros textos remanescentes da loja.
- Melhorar a revisão linguística e a cobertura de outros componentes da interface.
- Preparar testes para novas builds e um processo de migração de traduções.
- Facilitar a adaptação do mecanismo para outros idiomas.
- Ampliar os testes de funcionalidades, desempenho e segurança.

São bem-vindos relatos de problemas, correções de tradução e contribuições. Ao compartilhar capturas, logs ou configurações, oculte credenciais, IPs pessoais, identificadores e dados do NAS.

Este projeto foi desenvolvido com ferramentas de tradução e assistência de IA, acompanhado de experimentação e testes no ambiente real. Não é uma tradução oficial nem um projeto afiliado ao fabricante. Consulte a [licença do repositório](LICENSE); direitos sobre o FygoOS e seus recursos originais permanecem com seus respectivos titulares.

**Feito no Brasil para a comunidade self-hosted. 🇧🇷**
