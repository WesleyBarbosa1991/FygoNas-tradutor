# FygoOS em Português (Brasil) — documentação técnica pública

[Instalação e README em português](README.md) | [English README](README.en.md)

**Versão documentada:** tradução/proxy v4.0.0-beta.4; instalador v1.2.1 experimental  

## Complemento técnico da Beta 4

Downloads é um aplicativo integrado em `/usr/trim/www/apps/download`, com dois dicionários independentes. A tradução identifica a build por SHA-256, acrescenta `pt-BR` à lista de idiomas do aplicativo e fornece os dois JSON e o bundle modificado em memória. A preferência de idioma é compartilhada com a interface principal. O pacote `apps-ptbr.zip` passa a reunir oito dicionários e o endpoint de status inclui Downloads.

## Complemento técnico da Beta 3

A tradução principal mantém 16 JSON e 18 recursos HTTP modificados. Docker adiciona dois recursos opcionais. `fygo-extra-apps.py` acrescenta os seis dicionários em `app-locales/` e quatro bundles opcionais para Fygo TV, Fotos e Fygo Seek. Os arquivos originais são lidos por meio de `/var/apps/<aplicativo>/target/static`; eles não são gravados. Cada aplicação tem hashes independentes para os assets e dicionários de origem. O proxy só fornece um recurso adicional se a build correspondente estiver íntegra. O endpoint `/__fygo_ptbr_apps` mostra a cobertura ativa. A preferência de idioma é migrada uma vez a partir do locale da interface principal, preservando escolhas posteriores por aplicativo.

O instalador v1.2.0 prepara `apps-ptbr.zip` de forma determinística, valida o pacote, preserva a release anterior e verifica os recursos HTTP ativos após iniciar o serviço. Os aplicativos que não estiverem instalados ou apresentarem uma build diferente são sinalizados como opcionais. As traduções foram produzidas por modelo local de inglês para português brasileiro, reaproveitamento dos dicionários existentes e revisão manual dos principais fluxos. Conteúdo produzido externamente, páginas compartilhadas e traduções automáticas de mensagens incomuns requerem validação adicional.
**Ambiente:** NAS experimental, inicialmente virtualizado  
**Status:** instalação limpa, persistência após logout/login e reinício do NAS com v3, e atualização do instalador v1.0.1 confirmados no ambiente real. A negociação SHA-256 foi confirmada no NAS. A revisão v1.0.2 recebeu validação em laboratório. O proxy v4 foi confirmado em uma porta separada e a atualização integrada com o instalador v1.1.0 foi confirmada no NAS, com serviço ativo e habilitado. Reinício completo com v4, atualização do próprio FygoOS e cobertura de descrições da comunidade e banners seguem pendentes. A Beta 2 corrige os metadados da publicação porque a tag beta.1 apontava para v3; preserva os componentes da v4 já testados.

> Este projeto é uma adaptação local e não oficial da interface web. Não altera o firmware, serviços de armazenamento, permissões dos usuários, mecanismos de autenticação ou idioma global do FygoOS. O proxy monta recursos traduzidos em memória e encaminha as demais requisições ao servidor web original. Para uma instalação ou atualização, use o procedimento do [README.md](README.md). Os testes históricos deste documento descrevem a evolução técnica e não são instruções para modificar o frontend original.

## 1. Objetivo e ambiente de referência

O objetivo foi disponibilizar Português (Brasil), identificado por `pt-BR`, na interface web pessoal de uma instalação FygoOS que não oferecia essa opção originalmente, utilizando os próprios dicionários do frontend como estrutura. A solução precisava preservar variáveis, mensagens dinâmicas, nomes de aplicativos, funcionamento do NAS e a preferência de idioma após logout/login.

| Item | Valor no ambiente de testes |
|---|---|
| Endereço do NAS | IP_DO_NAS |
| Usuário SSH | USUARIO_SSH |
| Usuário do serviço | USUARIO_DO_SERVICO |
| Raiz da interface original | /usr/trim/www |
| Servidor web original | trim_nginx.service |
| HTTP original | http://IP_DO_NAS:5666/ |
| HTTPS original observado na configuração | 5667; o nginx original também escutava 80 e 443 |
| Destino interno do proxy (upstream) | http://127.0.0.1:5666/ |
| Interface web traduzida | http://IP_DO_NAS:5680/ |
| Diretório da solução | /opt/fygo-ptbr-proxy/ |
| Serviço systemd | fygo-ptbr.service |
| Dependência de execução | Python 3, biblioteca padrão; sem pip, Argos ou aiohttp no NAS |
| Arquitetura do ambiente de referência | Linux x86_64 |

A compatibilidade desta tradução é definida principalmente pelos arquivos frontend que foram analisados e seus hashes SHA-256, não pelo nome da máquina.

**Convenções da documentação pública:** substitua `IP_DO_NAS` pelo IPv4 privado real do seu NAS, `USUARIO_SSH` pelo usuário com acesso SSH e `USUARIO_DO_SERVICO` por uma conta local válida, sem privilégios de root, que tenha leitura dos arquivos do proxy. Os exemplos preservam as portas originais do teste (5666 e 5680), que podem ser alteradas conforme o ambiente. Os marcadores são placeholders e não devem ser usados literalmente nos comandos. O endereço original, o nome da conta e os detalhes identificáveis do ambiente foram omitidos.

## 2. Como a internacionalização foi descoberta

Inicialmente buscamos dicionários e bundles de idioma:

```bash
find /usr /opt /var/www -type f \( -iname "en.json" -o -iname "en-US*" -o -iname "es-ES*" -o -iname "*i18n*" -o -iname "*locale*.js" \) 2>/dev/null
ls -lah /usr/trim/www/locales/
find /usr/trim/www -type f -path '*/locales/*'
```

A interface possui dois mecanismos relevantes: dicionários JSON carregados conforme o idioma/namespace e textos/componentes embutidos nos arquivos JavaScript compilados. Apenas criar uma pasta de idioma não é suficiente, porque o código também verifica quais idiomas estão habilitados e monta o menu de seleção.

### 2.1. Diretórios encontrados

Em `/usr/trim/www/locales/` existiam dez locales: de-DE, en-US, es-ES, fr-FR, it-IT, ja-JP, ko-KR, ru-RU, zh-CN e zh-TW. Usamos **en-US como referência estrutural** para construir `pt-BR`.

Os 16 JSON esperados nesta versão são:

```text
pt-BR/
├── os.json
├── apps/
│   ├── account.json
│   ├── app-center.json
│   ├── assistance.json
│   ├── backup-and-sync.json
│   ├── file-manager-setting.json
│   ├── file-manager.json
│   ├── log.json
│   ├── resource-monitor.json
│   ├── setting.json
│   └── storage.json
├── dicts/
│   ├── country.json
│   └── timezone.json
└── pages/
    ├── app-auth.json
    ├── login.json
    └── system.json
```

- `os.json`: textos comuns, nomes de aplicativos, interface geral, mensagens, validadores e outras chaves do sistema web.
- `apps/`: recursos de tradução dos aplicativos.
- `dicts/`: dicionários de países e fusos horários usados pela UI. Traduzem-se os rótulos, não os identificadores técnicos dos países e fusos.
- `pages/`: dicionários de telas específicas, inclusive login, autorização e sistema. A presença de um JSON traduzido neste diretório não garante que todo fluxo inicial utilize o novo idioma.

### 2.2. Bundles analisados

| Arquivo em assets/ | Descoberta |
|---|---|
| index-BRdeLagq.js | Bundle central; define enum, idiomas disponíveis, integração de i18n, componentes, datas e área de trabalho. |
| MyAccount-rf8AwaEs.js | Contém a lista de rótulos de idiomas do painel pessoal. |
| i18n-C4FePMGr.js | Possui recursos próprios em inglês e chinês, carrega `/locales/<idioma>/os.json` e usa integração i18n própria. |
| locale-s_Sygzqw.js | Normalização de idiomas e parâmetro de URL `locale`; enum limitado a zh-CN/en-US nessa build. |
| i18next-cnr7W37Q.js | Biblioteca de internacionalização usada pelo frontend. |
| es-CKhBs1Qj.js | Dependências do bundle; foi inspecionado, não foi modificado. |
| Setting-Dlpn3UeN.js | Configurações analisadas; idioma global não foi modificado. |

Os dois únicos bundles alterados na solução v3 são o índice central e MyAccount. O código separado em `locale-s_…` e `i18n-…` não recebeu um patch específico. Portanto, telas iniciais separadas, componentes de outros aplicativos ou textos vindos do backend podem não estar totalmente traduzidos.

## 3. Preparação da tradução e validação

Foram produzidos os arquivos de origem da tradução a partir dos dicionários em inglês. Durante o processo, a tradução foi preparada com ferramentas de tradução local; também foram preparados utilitários de tradução JSON, inclusive uma interface web. Eles não são necessários no NAS em produção experimental: o proxy consome o ZIP final já traduzido.

O primeiro pacote apresentou erro de sintaxe JSON:

```text
ERRO: Extra data: line 360 column 1 (char 19519)
```

Depois da correção sintática, o validador encontrou incompatibilidades em mensagens complexas. As chaves afetadas incluíam:

- `apps/backup-and-sync.json.compFormWidgets.sizeRangeInput.suffix`
- `apps/file-manager.json.components.footer.item`
- `apps/file-manager.json.handlerFn.upload.namesakeTip`
- `apps/file-manager.json.remoteConnection.service.actionFailed`
- `apps/file-manager.json.remoteConnection.service.actionSuccess`
- `os.json.validator.fileName.nameCannotBe`
- `os.json.validator.fileName.nameContainsSpecialChars`
- `os.json.validator.fileName.nameExceedsLimit`
- `os.json.validator.fileName.pleaseEnterName`

Corrigimos as mensagens e evoluímos o validador para analisar expressões ICU compostas, evitando falsos positivos quando somente o texto de uma opção de plural ou seleção tivesse sido traduzido. O ZIP final ficou conhecido como `pt-BR-corrigido.zip`.

### 3.1. Regras de tradução

O script `fygo-pt-br-v2.py` contém `EXPECTED`, `json_load()`, `signature()`, `icu_sign()`, `validate()` e `validate_source()`. Ele:

1. Exige a mesma lista de 16 arquivos JSON na referência em inglês.
2. Lê apenas os arquivos esperados no ZIP/pasta/tar.gz e rejeita correspondências ambíguas.
3. Valida UTF-8/JSON, chaves duplicadas e constantes inválidas; limita cada JSON a 5 MiB.
4. Compara os tipos de dados, conjunto de chaves dos objetos, tamanho de listas e valores não textuais; não permite alterar números, booleanos ou null.
5. Compara variáveis de interpolação, marcadores estilo printf, expressões ICU, tags e conteúdo vazio incompatível.
6. Nas expressões ICU, preserva nome da variável, tipo plural/select/selectordinal, seletores, offsets, estrutura aninhada, interpolação e ocorrências de `#` relevantes; o texto das opções pode ser traduzido.
7. Emite JSON UTF-8 formatado e validado para servir ao navegador.
8. Oferece `--repair` para restaurar o texto original em entradas incompatíveis, quando solicitado. O proxy não usa esse modo: uma tradução incompatível interrompe sua inicialização.

Exemplo didático de alteração correta: `Hello, {name}!` vira `Olá, {name}!`. A variável `{name}` permanece literalmente a mesma. Não se devem traduzir chaves JSON, seletores ICU, atributos de tags ou identificadores técnicos.

Resultado final confirmado no NAS e revalidado contra a cópia de referência:

```text
JSON: 16 arquivos; 6824 textos; 6486 diferentes do inglês; 0 restaurados ao original.
Verificado: assets/index-BRdeLagq.js
Verificado: assets/MyAccount-rf8AwaEs.js
VERIFICAÇÃO OK. Nenhum arquivo foi modificado.
```

São 338 textos iguais aos originais. Isso não significa necessariamente 338 traduções ausentes: nomes próprios, siglas ou rótulos idênticos podem ser mantidos. A validação estrutural não verifica a qualidade linguística de todas as traduções, nem substitui testes de todos os fluxos da interface.

Verificação manual, somente leitura:

```bash
python3 /opt/fygo-ptbr-proxy/current/fygo-pt-br-v2.py --check /opt/fygo-ptbr-proxy/current/pt-BR-corrigido.zip
```

## 4. Alterações necessárias no frontend

O JSON é necessário, mas não basta. A build original usa listas de idiomas conhecidas, dicionários internos e um menu de seleção com valores fixos.

### 4.1. Patch base em index-BRdeLagq.js

O manifesto `MANIFEST`, dentro de `fygo-pt-br-v2.py`, contém os pares exatos de texto original e substituição. É a fonte de verdade para o código completo, inclusive os longos dicionários internos. O método `make_patch(root)` lê o arquivo original, verifica o SHA-256, exige que cada âncora apareça exatamente uma vez, aplica as trocas em memória e confere o SHA-256 esperado do resultado base.

Foram feitas seis substituições nesse bundle:

| Nº | Âncora original ou região | Alteração |
|---|---|---|
| 1 | `e.it_IT=…` no enum JO | Adição de `e.pt_BR = pt-BR`. |
| 2 | Final da lista T_e | Adição de `JO.pt_BR` à lista reduzida de idiomas. |
| 3 | Final da lista E_e | Adição de `JO.pt_BR` à lista expandida. |
| 4 | Último `fa.registerMessages` antes de `fa.setFallbackLocale(XO)` | Registro das mensagens internas pt-BR. |
| 5 | Final do mapa Iqe, antes da função OQ | Entrada `[JO.pt_BR]` para a biblioteca de componentes e mensagens internas da UI. |
| 6 | Lista `ui` de locales de data | Registro do locale Day.js `pt-br`, com dias, meses, formatos, mês abreviado, semana e formatos de 12 horas; inclusão na lista de idiomas de data. |

Os textos internos cobrem elementos como datas, mensagens de arquivos e nomes de caminhos, confirmações e componentes de UI. A lista principal continua usando o código `pt-BR`; o locale da biblioteca de datas possui grafia própria, `pt-br`.

O frontend usa um mecanismo de tradução que solicita JSON por caminho e namespace, por exemplo:

```text
/locales/pt-BR/os.json
/locales/pt-BR/apps/account.json
/locales/pt-BR/apps/file-manager.json
```

A configuração de i18n principal mantém o fallback nativo. A solução não força a alteração do idioma do sistema via API.

### 4.2. Patch em MyAccount-rf8AwaEs.js

O menu de **My Account > Language & Time > Personal Interface Language** monta sua lista de opções a partir da lista de valores e dos idiomas disponibilizados pelo bundle central. Acrescentamos ao array de rótulos:

```js
{label:`Português (Brasil)`,value:j.pt_BR}
```

Este foi o segundo arquivo do manifesto. Sem adicionar a opção ao menu e sem habilitar o locale no índice, o usuário não conseguiria escolher PT-BR, mesmo que existisse o JSON.

Selecionar o idioma dispara a mudança do i18n da interface pessoal (`changeLanguage`). O idioma global, associado às operações `getI18nConfig` e `setI18nConfig` da API do sistema, não foi modificado pela solução.

### 4.3. Identificação exata da build

Hashes SHA-256 registrados no manifesto do patch base:

| Arquivo | SHA-256 original |
|---|---|
| assets/index-BRdeLagq.js | ba03d84947feaef57521df95709dcd789ef554fb91ae2182192cadd26a3106b1 |
| assets/MyAccount-rf8AwaEs.js | 208bb678dde30c959edeebd5fafd65f89df5e4ff6974cc3da81cd96783c2711b |

Hashes do resultado **somente do patch base** (antes dos patches adicionais em memória das versões 2 e 3 do proxy):

| Arquivo | SHA-256 após make_patch() |
|---|---|
| assets/index-BRdeLagq.js | 75cab1cd3f2b7788dc7e19855d7744341a602925b59b1f7fbd9116e7f02609e4 |
| assets/MyAccount-rf8AwaEs.js | 24c1ae3afc92e2c7be399e9effd09e8b9f8bee9a6e9e70273a2eb7b8f7cab00a |

Não use esses hashes de saída para comparar diretamente o índice que chega pelo proxy v3, pois ele recebe duas alterações adicionais depois do patch base.

## 5. Por que a instalação direta não funcionou

O primeiro instalador experimental aplicou o patch de fato em `/usr/trim/www/assets/`, adicionou a pasta `/usr/trim/www/locales/pt-BR/` e gerou backups em `/root/fygo-ptbr-backups/`. A checagem inicial dizia que a instalação tinha terminado corretamente. Porém a opção de idioma não aparecia e os arquivos modificados desapareciam.

Verificamos que `/usr/trim/www` estava na raiz ext4 montada com leitura/escrita em `/dev/sda2`, e que o shell com e sem sudo compartilhava o namespace de montagem. Não era simplesmente uma pasta inacessível por permissão nem uma montagem diferente visível apenas ao instalador.

O teste realizado no NAS confirmou:

```text
T+0 s — PT-BR: PRESENTE; 4 ocorrências de pt_BR
T+2 s — PT-BR: REMOVIDO; o arquivo index temporariamente não existia
T+6 s — PT-BR: REMOVIDO; 0 ocorrências de pt_BR
```

No mesmo intervalo, o journal registrou (sufixo da pasta temporária anonimizado):

```text
trim_nginx: nginx will stop serve because some file has been modified: /usr/trim/www/locales/.fygo-ptbr-XXXXXXXX
systemd: Stopping trim_nginx.service
systemd: Stopped trim_nginx.service
systemd: Starting trim_nginx.service
```

Esses resultados demonstraram que modificar a árvore web acionava uma reação de monitoramento e restauração do servidor web original nessa instalação. A pasta traduzida era removida e o bundle original retornava em poucos segundos. Reiniciar a máquina não resolvia.

O serviço `trim_nginx.service`, em `/etc/systemd/system/trim_nginx.service`, chama o executável `/usr/trim/nginx/sbin/nginx` e testa sua configuração antes de iniciar. A configuração do nginx tem `root /usr/trim/www`. Não foi necessário alterar esse serviço, o binário, a verificação de integridade ou o arquivo nginx.conf para obter a tradução funcional.

**Decisão técnica:** abandonar a instalação direta e servir os recursos traduzidos fora da árvore monitorada, pelo proxy reverso. Os modos `--install` e `--restore` continuam presentes no script antigo, mas NÃO são utilizados durante a instalação ou operação do proxy.

## 6. Arquitetura da solução por proxy reverso

```text
Navegador do usuário
  http://IP_DO_NAS:5680/
              |
              v
  fygo-proxy-ptbr-v4.py
  /opt/fygo-ptbr-proxy/
         |             |
         |             +------------------+
         v                                v
  18 recursos locais               Servidor original
  servidos em memória              127.0.0.1:5666
  2 bundles JS modificados           trim_nginx
  16 JSON PT-BR                         |
         ^                              v
         |                        APIs e serviços FygoOS
  ZIP traduzido + originais           autenticação
  lidos sem alteração                 arquivos, apps etc.
```

O navegador continua utilizando a mesma aplicação FygoOS. Não criamos uma cópia independente da interface, um novo gerenciador de arquivos, um sistema de login próprio nem uma tradução por substituições visuais no DOM. O proxy utiliza a interface original para todos os recursos que não sejam especificamente substituídos.

### 6.1. Como o proxy inicia

O código é escrito em Python 3 utilizando a biblioteca padrão. `App.__init__()`:

1. Resolve a raiz original, por padrão `/usr/trim/www`.
2. Importa dinamicamente `fygo-pt-br-v2.py` com `importlib.util`.
3. Executa `make_patch()`, que verifica os hashes e produz dois bundles modificados em memória.
4. Executa `validate_source()` contra os 16 dicionários originais em inglês e o `pt-BR-corrigido.zip`.
5. Aplica `patch_desktop()` e `patch_language_persistence()` ao índice em memória.
6. Constrói um mapa de recursos HTTP: dois caminhos de assets e 16 caminhos `/locales/pt-BR/…`.
7. Registra inode, tamanho e data de modificação dos dois arquivos JS originais para verificar a compatibilidade durante a execução.
8. Escuta no IP/porta configurados com `ThreadingHTTPServer`.

Não executa o modo `--install` do instalador. Não cria `/usr/trim/www/locales/pt-BR` nem grava JavaScript na raiz web. Os 18 recursos existem como respostas do proxy; a pasta PT-BR pode continuar ausente do diretório original e isso é esperado.

### 6.2. Como cada requisição HTTP é tratada

- `Handler.valid_request()`: verifica o Host esperado, o caminho e o enquadramento do corpo HTTP.
- `App.originals_ok()`: compara os metadados dos dois assets. Se mudaram, verifica novamente os SHA-256.
- GET/HEAD de um caminho traduzido: responde com o conteúdo em memória, MIME adequado e `Cache-Control: no-store`.
- Demais caminhos: `forward()` encaminha método, caminho, corpo e cabeçalhos necessários ao nginx original.
- As autenticações, sessões, cookies e permissões permanecem sob responsabilidade do FygoOS original; o proxy repassa as requisições e respostas, não autentica usuários por conta própria.
- A implementação encaminha múltiplos cabeçalhos Set-Cookie, trata redirecionamentos internos conhecidos, remove cabeçalhos hop-by-hop e estabelece os próprios cabeçalhos X-Forwarded.
- Transfere os corpos em blocos de 65.536 bytes, evitando carregar uploads inteiros em memória; há tratamento de requisições chunked.
- `websocket()` encaminha o handshake e o fluxo bidirecional, necessário para funcionalidades em tempo real.
- `/__fygo_ptbr_health` retorna HTTP 200 com `PT-BR ativo` enquanto os assets monitorados forem compatíveis. Esse endpoint verifica o estado da tradução, não a saúde completa do NAS nem a disponibilidade do backend.

O proxy possui timeout padrão de 180 segundos e não cria logs com URLs, consultas, conteúdos ou tokens por padrão. Essa implementação experimental não passou por uma auditoria completa de segurança, performance ou compatibilidade de todos os recursos.

## 7. Evolução das versões do proxy

### Versão 1 — frontend traduzido

O primeiro proxy passou a servir o índice corrigido, o menu pessoal e os JSON traduzidos. Isso resolveu o problema fundamental causado pela restauração automática do nginx. O teste no ambiente experimental confirmou que a interface funcionava, mas os ícones da área de trabalho continuavam com nomes em outros idiomas.

### Versão 2 — nomes dos ícones da área de trabalho

Investigamos o bundle central e encontramos duas chamadas à API: `Z.entry.getEntryList()` e `Z.entry.getUserDesktop()`. Elas recebem o idioma atual e retornam metadados de aplicativos/itens da área de trabalho. Como o servidor original não conhece o novo locale, os nomes retornados podem continuar no idioma antigo.

Em vez de modificar o banco de dados ou a resposta do servidor, foi implementado `patch_desktop()` no proxy. Ele lê os nomes de `os.json.app` e monta um mapa por identificador interno do aplicativo. Usa também os nomes originais dos demais dicionários existentes no NAS para reconhecer rótulos padrão.

Exatamente 19 identificadores foram mapeados:

| Identificador | Chave em os.json.app | Rótulo PT-BR |
|---|---|---|
| trim.account | account | Conta |
| trim.ai | ai | Serviço de IA |
| trim.file-manager.administrators | allFileManager | Arquivos |
| trim.app-center | appStore | Central de Apps |
| trim.assistance | assistance | Assistência Remota |
| trim.backup-and-sync | backupAndSync | Backup |
| trim.docker | docker | Docker |
| trim.download-center | downloadCenter | Downloads |
| trim.file-manager | fileManager | Arquivos |
| trim.file-manager.setting | fileManagerSetting | Configurações de Arquivos |
| trim.log-center | logCenter | Logs |
| trim.media | mediaCenter | Central de Mídia |
| trim.photos | photos | Fotos |
| trim.file-manager.trash | recycleBin | Lixeira |
| trim.resource-manager | resourceManager | Gerenciador de Recursos |
| trim.setting | setting | Configurações do Sistema |
| trim.snapshots | snapshots | Snapshots |
| trim_core | system | Sistema |
| trim.vm | vm | Máquina Virtual |

A função criada no JavaScript, `__fygoPtbrEntryLabel(e,t=e.title)`, atua somente quando `dk.language` é `pt-BR`. Identifica o aplicativo por `entryName || appName`. Se o identificador é conhecido e o nome corresponde ao título recebido da API ou a um rótulo nativo conhecido, retorna o nome traduzido; senão preserva o valor recebido.

Dois pontos de renderização foram alterados:

- `TXe`: usa o helper em lugar de `name:e.title`, para a representação/lista de aplicativos.
- `RXe`: na transformação dos itens do tipo `lq.Entry` do desktop, usa `name:__fygoPtbrEntryLabel(i,t.name)`.

Pastas e grupos não passam pelo trecho de tradução de aplicativo. Nomes personalizados diferentes dos rótulos conhecidos são preservados. Se um nome escolhido pelo usuário coincidir exatamente com um rótulo padrão, a função pode tratá-lo como padrão. O conteúdo dos registros da API não é reescrito pelo patch.

O teste no ambiente experimental confirmou que os itens da home ficaram traduzidos na versão 2.

### Versão 3 — idioma persistente após logout/login

Com o proxy v2, o usuário percebeu que precisava configurar Português (Brasil) novamente após encerrar a sessão e entrar outra vez.

No JavaScript original, a opção do detector de idiomas i18next era:

```js
B_e={lookupCookie:`language`,caches:[`cookie`],cookieMinutes:1440*365}
```

O código utilizava apenas o cookie como destino de cache da escolha do idioma. Embora o frontend também tivesse o detector de localStorage, não o usava para persistir essa escolha por configuração. Não foi necessário confirmar qual etapa do login alterava o cookie: o sintoma e a configuração justificaram uma solução isolada que preserva a preferência além do estado do cookie.

A função `patch_language_persistence()` da v3 substitui essa âncora pela configuração:

```js
B_e={
  lookupCookie:`language`,
  lookupLocalStorage:`fygo-ptbr-language`,
  order:[`localStorage`,`querystring`,`cookie`,`sessionStorage`,`navigator`,`htmlTag`],
  caches:[`localStorage`,`cookie`],
  cookieMinutes:1440*365
}
```

Assim o idioma selecionado é gravado também em localStorage e recuperado antes do cookie, do parâmetro de URL e dos demais detectores. A escolha continua podendo ser alterada na interface. O cache em cookie foi mantido para compatibilidade com a UI original.

O dado de localStorage pertence à origem do navegador (protocolo, host e porta). Ao voltar para `http://IP_DO_NAS:5680` no mesmo navegador/perfil, a preferência é recuperada mesmo se o cookie de idioma tiver sido alterado. O reinício completo do NAS foi confirmado em teste real posterior; a preferência continua dependente da conservação dos dados do site no navegador. Em outro navegador, em modo privado, em endereço diferente ou após limpar os dados do site, pode ser necessário escolher o idioma novamente. O cookie original, diferentemente de localStorage, não é isolado por porta; alterações de idioma entre as duas interfaces podem compartilhar esse cookie. Não foi criado um mecanismo de preferência por usuário no backend.

Os testes isolados usaram o detector extraído da própria build; simularam cookie apagado, cookie redefinido, recuperação em nova instância, mudança de idioma e novo navegador. Os testes do proxy também simularam dois arranques com o mesmo frontend original. A sintaxe do bundle final foi validada com Node.js. O teste no ambiente experimental confirmou logout/login bem-sucedido no ambiente experimental real com a versão 3.

### Versão 4 — tradução seletiva da Central de Apps

A interface da loja já enviava language=pt-BR, mas alguns rótulos e as descrições vinham em inglês nas respostas JSON da API. As consultas de leitura permitiram mapear os seguintes endpoints exatos:

| Caminho da API | Campos traduzidos |
|---|---|
| /app-center/v2/config/base-data | data.tags[].value, data.sidebars[].value, data.sources[].value |
| /app-center/v1/app/list | data.list[].name (somente nomes oficiais conhecidos) |
| /app-center/v1/app/detail | data.name e data.appDetail.desc (somente apps oficiais conhecidos) |

O catálogo observado continha 160 aplicativos, sendo 14 oficiais e 146 da comunidade. A v4 reconhece os dez identificadores de categorias (o termo técnico Drivers é preservado), dois rótulos de fonte, oito nomes oficiais e as 14 descrições oficiais coletadas. Marcas e nomes de produtos da comunidade não são traduzidos. As tags HTML e os atributos de links das descrições coletadas são preservados.

A tradução é aplicada apenas a requisições GET com language=pt-BR, sem Range ou corpo. Respostas HTTP 200 do tipo JSON são tratadas de forma limitada: gzip e identity são aceitos, com limites de 2 MiB de entrada compactada e 8 MiB de JSON decodificado. Caso haja formato desconhecido, JSON inválido, texto alterado na origem ou corpo excessivo, os bytes originais são devolvidos. Quando existe alteração, o proxy recalcula Content-Length, remove os metadados de integridade/cache da representação anterior e devolve application/json em UTF-8, sem cache.

Campos key, appName, tags, source, identificadores, versões, flags, assinaturas, dependências e demais metadados operacionais não são alterados. O proxy não traduz nomes de produtos nem intercepta requisições de instalação ou atualizações de aplicativos. Outros idiomas, métodos e endpoints continuam usando o comportamento original.

A v4 foi testada localmente com o catálogo real capturado, exemplos de detalhes dos 14 aplicativos, gzip, identity, chunked, cabeçalhos de cache, respostas malformadas e limites de tamanho. O funcionamento manual no NAS via uma porta experimental foi confirmado pelo usuário. Os banners promocionais com texto incorporado, descrições da comunidade e endpoints não reconhecidos permanecem fora do escopo.

O instalador v1.1.0 adiciona verificações em memória dos três endpoints, sem autenticar no catálogo durante a instalação. A versão v3 mantém seu lugar no histórico e no diretório de releases; a nova implantação escreve somente uma release própria.

## 8. Pacotes funcional e público

O backup histórico `FygoOS-PTBR-v3.zip` foi exportado do NAS, com resultado `Done testing`. Ele contém quatro arquivos: `pt-BR-corrigido.zip`, `fygo-pt-br-v2.py`, `fygo-proxy-ptbr-v3.py` e `fygo-ptbr.service`. Esses arquivos eram mantidos diretamente em `/opt/fygo-ptbr-proxy/` durante o teste inicial. A unidade exportada continha a configuração específica do ambiente.

A distribuição pública atual utiliza a pasta `pt-BR/`, os dois scripts Python, o instalador Bash, a unidade systemd de exemplo, `release.json`, `SHA256SUMS` e os documentos. O instalador empacota os 16 JSON em `pt-BR-corrigido.zip` de forma determinística, valida os bytes de cada componente e grava uma release versionada em `/opt/fygo-ptbr-proxy/releases/`. O link `current` aponta para a release ativa.

### 8.1. Exportação privada da release ativa (opcional)

O procedimento abaixo adapta a exportação anterior à estrutura criada pelo instalador. Não é necessário para instalar uma tradução nova.

```bash
sudo python3 -m zipfile -c /tmp/FygoOS-PTBR-v4.zip \
  /opt/fygo-ptbr-proxy/current/pt-BR-corrigido.zip \
  /opt/fygo-ptbr-proxy/current/fygo-pt-br-v2.py \
  /opt/fygo-ptbr-proxy/current/fygo-proxy-ptbr-v4.py \
  /etc/systemd/system/fygo-ptbr.service
sudo python3 -m zipfile -t /tmp/FygoOS-PTBR-v4.zip
```

Guarde uma cópia em outro dispositivo. O diretório /tmp é temporário e pode ser limpo após o reboot.

A unidade do serviço pode conter IP e conta local; não publique a exportação privada sem revisão. O ZIP não é um backup de dados ou firmware do NAS. Não restaure arquivos antigos na árvore web original.

## 9. Instalação automatizada e atualização da tradução

A instalação manual dos primeiros testes foi substituída pelo instalador Bash. Para instalar ou atualizar, execute o bloco da seção de [instalação rápida do README](README.md#instalação-rápida) como conta administrativa normal via SSH. Não use `sudo bash`.

O instalador v1.1.0 aceita uma URL Git HTTPS, uma referência (HEAD, branch, tag ou commit), IPv4 privado, portas e conta de serviço. Ele:

1. Confere dependências e resposta HTTP do servidor original.
2. Clona o repositório sem checkout para negociar SHA-1 ou SHA-256; resolve a referência solicitada e registra o commit. A validação TLS é preservada.
3. Confere a estrutura do pacote, o manifesto, os checksums, as traduções e a build conhecida. Reúne os 18 recursos em memória.
4. Solicita autorização administrativa somente para efetuar a instalação e copia os componentes validados para uma release própria.
5. Preserva a unidade, o link e o estado anteriores; configura e ativa `fygo-ptbr.service` com uma conta não root.
6. Testa a resposta HTTP do proxy, os bundles modificados, o dicionário e o encaminhamento à interface original.
7. Registra o estado da instalação. Em falha durante a ativação, tenta restaurar a configuração anterior.

O modo `--check-only` executa somente as etapas de obtenção, validação e construção dos recursos, sem instalar o serviço. A correção v1.0.1 negociou automaticamente SHA-256 no NAS real, removendo a necessidade de definir GIT_DEFAULT_HASH. A v1.0.2 mantém essa correção e apara espaços em branco nas bordas das respostas interativas; essa mudança foi validada em laboratório. A v1.1.0 acrescenta a validação em memória das categorias, listagem e detalhes da v4.

As traduções, scripts de proxy e hashes dos componentes permanecem iguais às versões testadas. Os modos históricos `--install` e `--restore` do validador Python não são utilizados.

## 10. Serviço systemd e layout da instalação

O instalador gera automaticamente a unidade `/etc/systemd/system/fygo-ptbr.service` para o IP, as portas e a conta escolhidos. O arquivo genérico no repositório é apenas referência e não precisa ser instalado manualmente.

```text
/opt/fygo-ptbr-proxy/
├── current -> releases/<release>
├── releases/
│   └── <release>/
│       ├── fygo-pt-br-v2.py
│       ├── fygo-proxy-ptbr-v4.py
│       └── pt-BR-corrigido.zip
├── backups/
│   └── backup.<identificador>/
└── install-state.json
```

O processo de serviço usa a conta local sem privilégios de root, executa o Python do sistema e acessa os componentes através de `current`. Ele é habilitado para iniciar junto com o NAS. A sessão SSH não precisa permanecer aberta.

```bash
sudo systemctl status fygo-ptbr.service --no-pager
systemctl is-enabled fygo-ptbr.service
sudo journalctl -u fygo-ptbr.service -n 50 --no-pager
```

No teste real, a instalação foi aprovada, o serviço ficou ativo e habilitado, a preferência de idioma permaneceu após logout/login e o proxy retornou após reinicialização. O instalador v1.0.1 também atualizou uma instalação existente. Para atualizar novamente, execute o instalador completo, em vez de editar a unidade ou sobrescrever manualmente os componentes da release ativa.

## 11. Primeiro acesso e testes de aceitação

1. Abra http://IP_DO_NAS:5680/ (porta do proxy).
2. Pressione Ctrl+F5 para forçar atualização dos bundles.
3. Entre normalmente com a conta do FygoOS.
4. Abra My Account > Language & Time e selecione Português (Brasil), se necessário.
5. Verifique nomes de ícones, menus e aplicativo de arquivos.
6. Faça logout e login no mesmo navegador/endereço, sem selecionar novamente o idioma.
7. Feche e reabra o navegador, mantendo os dados do site.
8. Quando não houver transferências ou tarefas críticas, reinicie o NAS de forma normal e verifique o serviço e o idioma.

| Teste | Evidência / status |
|---|---|
| Validação dos 16 JSON e hashes do patch base | Aprovado no NAS e em cópia local. |
| HTTP, POST, cookies múltiplos, resposta chunked, redirect e túnel WS | Aprovado em testes isolados com servidor simulado na evolução do proxy. |
| Índice final v3 e detector de idioma | Sintaxe aprovada por Node; detector real testado em ambiente simulado. |
| Interface principal traduzida | Confirmada pelo usuário. |
| Ícones da home na versão 2 | Confirmados pelo usuário. |
| Versão 3 ativa como serviço | Confirmada pelo status e journal no NAS. |
| Persistência de idioma após logout/login | Confirmada pelo usuário. |
| Reinício da instância do proxy em teste isolado | Aprovado. |
| Reinício completo do NAS (v3) | Confirmado no NAS: proxy e idioma preservados. |
| Instalação limpa automatizada (v1.0.0) | Aprovada no NAS com ajuste temporário SHA-256. |
| Negociação SHA-1/SHA-256 (v1.0.1) | Aprovada em laboratório; SHA-256 confirmada no NAS. |
| Atualização da instalação (v1.0.1) | Aprovada no NAS com URL explícita. |
| Tratamento de espaços nas respostas (v1.0.2) | Aprovado em laboratório; teste no NAS pendente. |
| Catálogo oficial v4 em porta separada | Funcionamento confirmado no NAS pelo usuário; testes locais das 14 descrições e lista de 160 apps aprovados. |
| Instalador integrado v1.1.0 | Pré-validação em laboratório e atualização no NAS confirmadas; serviço v4 ativo e habilitado, ExecStart aponta para fygo-proxy-ptbr-v4.py. |
| Reinício completo do NAS (v4) | Ainda não confirmado. |
| Exportação do ZIP funcional | Criado e validado no NAS, com `Done testing`. |
| Atualização real do FygoOS | Não testada. |
| Todos os aplicativos, arquivos grandes e todos os fluxos | Não houve bateria de testes completa no ambiente real. |

A checagem após reiniciar o NAS pode ser feita por SSH:

```bash
sudo systemctl status fygo-ptbr.service --no-pager
sudo systemctl is-enabled fygo-ptbr.service
```

Com o proxy iniciado, abra http://IP_DO_NAS:5680/__fygo_ptbr_health no navegador ou consulte:

```bash
python3 -c "import urllib.request; print(urllib.request.urlopen('http://IP_DO_NAS:5680/__fygo_ptbr_health', timeout=5).read().decode())"
```

## 12. O que ocorre após atualizações do FygoOS

A versão atual é vinculada aos dois bundles originais conhecidos. Se a atualização mantiver os dois assets byte a byte e a estrutura dos dicionários continuar compatível, o proxy pode continuar funcionando. Outros recursos ou APIs ainda podem mudar e exigir testes adicionais.

- Durante a execução, o proxy verifica inode, tamanho e mtime dos dois bundles. Quando esses dados mudam, recalcula SHA-256. Se os arquivos estiverem ausentes ou diferentes, retorna HTTP 503 e suspende o encaminhamento de novas requisições por segurança.
- Se apenas houver restauração idêntica dos mesmos arquivos, os hashes originais continuam aceitos.
- No próximo arranque, uma estrutura JSON diferente ou hashes/âncoras desconhecidos provocam erro e o proxy não inicia. Como o serviço usa Restart=on-failure, pode tentar novamente a cada cinco segundos. Nesse caso, pare apenas o serviço personalizado até preparar a nova versão.
- Os dicionários originais são validados no arranque. O monitoramento contínuo cobre os dois bundles, não cada dicionário ou dependência da aplicação.
- Uma atualização pode trocar os nomes hash dos arquivos frontend, alterar a linguagem disponível, as APIs, a UI ou os diretórios de instalação. O sistema não possui mecanismo automático de adaptação a uma build nova.
- Não sabemos, sem testar uma atualização real, se ela manterá /opt e a unidade systemd personalizada. O backup externo permite recuperar esses componentes se forem removidos.
- O servidor original permanece na configuração nativa e deve ser o primeiro meio de acesso se o proxy não funcionar. O proxy não muda automaticamente para a interface original na mesma porta quando a build é incompatível.

### 12.1. Procedimento recomendado para uma nova build

1. Exportar e guardar o ZIP funcional antes de atualizar o NAS.
2. Preservar uma cópia separada da referência em inglês da versão antiga. O ZIP funcional contém PT-BR e scripts, não a árvore inglesa original.
3. Após a atualização, conferir se a interface nativa funciona.
4. Identificar os assets atuais, comparar seus hashes e exportar os novos dicionários em inglês.
5. Comparar os JSON antigos e novos por caminho e chave (incluindo índices de listas e tipos). Reutilizar uma tradução somente quando a chave e o texto original de referência corresponderem; revisar chaves novas ou alteradas, remover as obsoletas e validar marcadores ICU e variáveis.
6. Investigar novamente o enum, listas de idiomas, seletor, dicionários internos, mapa de componentes, locale de datas, transformação dos nomes da área de trabalho e detector de idioma. Os nomes minificados e as âncoras podem mudar.
7. Criar um novo manifesto para a versão específica, com hashes originais e hashes após o patch base. Nunca desativar a verificação para "forçar" uma tradução antiga.
8. Testar em uma cópia dos assets (o parâmetro --root permite isso), validar a sintaxe JavaScript e testar o proxy em uma porta separada.
9. Publicar a release compatível e executar o instalador para atualizar a solução apenas depois dos testes; preservar o pacote anterior. Validar novamente a interface real, o login, o acesso aos arquivos e o serviço automático.

A comparação e migração automática de traduções entre versões é uma proposta de evolução; não foi implementada nos scripts atuais.

### 12.2. Exportar os recursos para análise de versão futura

Uma forma de preparar novos arquivos de referência, sem alterar a árvore web, é:

```bash
sudo tar -czf /tmp/fygo-idiomas-nova-versao.tar.gz -C /usr/trim/www locales/en-US
find /usr/trim/www/assets -maxdepth 1 -type f \( -name 'index-*.js' -o -name 'MyAccount-*.js' -o -name 'locale-*.js' -o -name 'i18n-*.js' \) -print
```

Anote os arquivos efetivamente usados pela página. Exporte apenas os arquivos necessários para comparar a nova build; nunca é necessário exportar credenciais, dados de usuários, bancos de dados ou diretórios pessoais para traduzir a interface.

## 13. Diagnóstico e reversão

### O proxy não abre ou não iniciou

```bash
sudo systemctl status fygo-ptbr.service --no-pager
sudo journalctl -u fygo-ptbr.service -n 50 --no-pager
sudo ss -lntp | grep ':5680'
sudo grep ExecStart /etc/systemd/system/fygo-ptbr.service
sudo ls -lh /opt/fygo-ptbr-proxy/
```

Erros comuns:

| Sintoma | Verificação |
|---|---|
| Serviço inactive (dead) / disabled | Confirmar se foi iniciado/habilitado. |
| Processo ainda usando v2 | Verificar ExecStart, daemon-reload e restart. |
| Porta em uso | Conferir se o proxy foi deixado em modo manual ou se há outro serviço. |
| Erro de bind | Conferir IP atual do NAS e argumentos da unidade. |
| Host ou requisição inválidos (400) | Usar o endereço/porta configurados; o Host precisa corresponder ao esperado. |
| Falha upstream (502) | Testar a interface original e conferir porta/destino. |
| Versão incompatível (503) | Conferir os assets e hashes, revisar a build; não forçar o patch. |
| Menu não apresenta Português | Acessar porta 5680; Ctrl+F5; verificar versão do proxy e logs. |
| Idioma não persiste | Confirmar v3 e mesmo endereço/perfil; verificar se o navegador preserva dados do site. |
| Pasta PT-BR ausente em /usr/trim/www/locales | Normal no modelo via proxy; verificar se o ZIP interno está na release ativa em /opt/fygo-ptbr-proxy/current/. |
| Falhas em funções específicas | Testar mesma função na interface original para distinguir falha do proxy e falha do NAS. |

### Parar ou desabilitar a tradução

Se houver algum problema, pare apenas nosso serviço, sem alterar os serviços originais:

```bash
sudo systemctl stop fygo-ptbr.service
```

Para também impedir a inicialização automática:

```bash
sudo systemctl disable fygo-ptbr.service
```

Acesse http://IP_DO_NAS:5666/ para usar o frontend original. Se a escolha de idioma no cookie compartilhado causar estranheza, selecione um idioma nativo na interface original ou limpe apenas a preferência de idioma no navegador; evite apagar dados de autenticação desnecessariamente. Para retornar ao proxy depois: `sudo systemctl enable --now fygo-ptbr.service`.

Para retornar a uma versão anterior, verifique a compatibilidade da build e utilize o instalador indicando um commit/tag conhecido e confiável. A recuperação automática tenta restaurar a configuração anterior em caso de falha durante a ativação; o backup deve ser mantido para diagnóstico. Versões antigas do proxy podem não preservar a preferência de idioma.

Não restaure backups de bundles antigos diretamente na raiz web, especialmente após uma atualização. A restauração feita pelo próprio FygoOS foi justamente o motivo da adoção do proxy, e arquivos antigos podem ser incompatíveis.

## 14. Segurança, limites e decisões do projeto

- **Uso local experimental.** O proxy escuta HTTP, não implementa TLS nem substitui a autenticação do sistema. Restrinja o uso a uma rede local confiável; não redirecione a porta 5680 na internet. A configuração HTTPS e o acesso remoto originais não foram reproduzidos pelo proxy.
- **Backend preservado.** Todos os dados e operações continuam no sistema original. Não alteramos banco de dados, API de idioma global, mecanismo de autenticação ou monitoramento de integridade do nginx.
- **Preferência local.** O idioma é um dado do navegador, não uma configuração persistida por conta no FygoOS. O teste de reboot completo no NAS foi aprovado; a persistência depende de conservar o mesmo endereço e os dados do navegador.
- **Compatibilidade específica.** Bundles minificados e seus hashes são específicos da versão analisada. O proxy bloqueia arquivos incompatíveis; não existe suporte automático a uma build futura.
- **Cobertura parcial possível.** Foram traduzidos 16 dicionários e os trechos selecionados do frontend. Aplicações externas, outros bundles, mensagens produzidas pelo backend ou o aplicativo móvel podem não usar o locale. A v4 trata as categorias, fontes, nomes oficiais selecionados e descrições oficiais conhecidas da loja; descrições da comunidade e banners podem continuar em inglês. Nenhum compromisso de tradução integral de todos os recursos foi verificado.
- **Qualidade linguística.** A comparação de estrutura e marcadores não prova que todas as frases foram traduzidas corretamente. Deve-se revisar especialmente mensagens que envolvam ações destrutivas, armazenamento, RAID, permissões e validações, confrontando-as com o inglês original.
- **Desempenho/compatibilidade.** O proxy usa a biblioteca padrão Python e foi testado em cenários isolados, mas não é um servidor web de produção auditado. Uploads grandes, sessões, HTTPS, integração remota, conexões simultâneas e todos os aplicativos exigem ensaios específicos. Preserve o caminho nativo como alternativa.
- **Portabilidade.** O pacote exportado é completo para o mecanismo de tradução desta build, não um backup integral do NAS. A exportação privada pode conter endereço e usuário de serviço; o instalador público solicita os dados do ambiente de destino.
- **Proteção dos arquivos.** O runtime Python não grava no frontend protegido. Os modos de instalação/restauração direta do script histórico existem apenas como parte do trabalho anterior e não são o procedimento recomendado.

## 15. Referências do próprio projeto

As informações deste documento foram extraídas do histórico de testes, dos arquivos enviados pelo usuário e do código efetivamente entregue:

- `fygo-idiomas.tar.gz`: referência original em inglês.
- `fygo-interface.tar.gz`: bundles iniciais analisados.
- `fygo-configuracoes.tar.gz`: bundles de configurações e conta.
- `pt-BR-corrigido.zip`: dicionários corrigidos e validados.
- `fygo-pt-br-v2.py`: manifesto completo e funções de validação/patch.
- `fygo-proxy-ptbr-v3.py`: versão anterior funcional, utilizada durante os testes de instalação.
- `fygo-proxy-ptbr-v4.py`: nova versão com tradução seletiva das respostas do catálogo.
- `FygoOS-PTBR-v3.zip`: pacote exportado pelo usuário diretamente do NAS.
- Logs de SSH e systemd do ambiente de testes: instalação direta restaurada pelo servidor web, inicialização do proxy, serviço v3 ativo, persistência após logout/login e teste de integridade do ZIP.

**Conclusão:** adicionar PT-BR exigiu localizar e traduzir os dicionários JSON, reconhecer o locale nos bundles centrais, oferecer a opção no menu pessoal, traduzir os nomes nativos recebidos via API e persistir a preferência no navegador. A inovação prática foi entregar essas alterações em memória via proxy reverso, preservando intacta a árvore web monitorada e mantendo o servidor original como backend. A instalação automatizada tornou possível reproduzir a solução numa instalação limpa e atualizar o próprio tradutor sem manipular manualmente o nginx.
