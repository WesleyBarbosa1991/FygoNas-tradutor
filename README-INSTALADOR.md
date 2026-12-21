# Instalador automático FygoNAS PT-BR — v1.2.1 experimental

Este pacote complementa o repositório da tradução proxy v4 (pré-release 4.0.0-beta.4). Não contém o
frontend original do FygoOS, dados do NAS, nome de conta particular ou IP do
ambiente de desenvolvimento.

## Atualização Beta 4

Adiciona os dois dicionários do Downloads e valida seus 412 textos e o bundle original. Após os testes, publique os arquivos preservando `app-locales/` e crie a tag `v4.0.0-beta.4` no commit correspondente.

## Atualização Beta 3

Extraia o pacote na raiz do repositório existente, substituindo os arquivos correspondentes e mantendo a estrutura `pt-BR/` e `app-locales/`. O instalador valida os checksums e empacota as traduções dos aplicativos opcionais em `apps-ptbr.zip`. As builds incompatíveis são ignoradas individualmente e a tradução principal permanece disponível.

Após revisar e fazer commit de todos os arquivos, crie a tag `v4.0.0-beta.3` apontando para esse commit. Para testar em outro NAS, execute primeiro o instalador com `--check-only`, usando a nova tag quando publicada. Depois da aprovação, execute a instalação normalmente e confira `http://IP_DO_NAS:5680/__fygo_ptbr_apps`.

## Histórico da publicação Beta 2

A tag beta.1 apontava para o código v3. A Beta 2 atualiza somente os metadados e os documentos; não altera os componentes que já funcionam no NAS. Para atualizar um repositório que já contém o proxy v4, copie os cinco arquivos deste pacote para a raiz da branch principal, faça o commit e só então crie a tag `v4.0.0-beta.2` sobre esse commit. Preserve a licença existente. O ZIP de código-fonte gerado pelo GitHub para a nova tag incluirá os componentes completos do repositório.

## Atualização v1.1.0 — integração do proxy v4

Na atualização original para a v4, copie o conteúdo do pacote de atualização v4 para a raiz do repositório existente.
O pacote atualiza o instalador, o manifesto, os checksums, a unidade de exemplo
e os READMEs, e adiciona `fygo-proxy-ptbr-v4.py`. Não remova o arquivo v3 do
repositório ou as releases anteriormente instaladas. A pasta pt-BR e o validador
continuam iguais.

A pré-validação agora verifica exemplos JSON das três rotas do catálogo em
memória, sem acessar endpoints autenticados. A v4 foi testada manualmente no
NAS em uma porta separada; a instalação integrada v1.1.0 foi pré-validada em
laboratório e posteriormente confirmada em atualização real no NAS, com o serviço v4 ativo e habilitado.

## Histórico da atualização v1.0.2

- As respostas interativas agora removem espaços e caracteres de espaço em
  branco apenas nas extremidades (incluindo tabulação, CR e espaços Unicode).
- Endereços com espaços internos, credenciais, parâmetros ou outros caracteres
  inválidos continuam rejeitados. Argumentos explícitos mantêm validação estrita.
- A v1.0.1 teve negociação SHA-256 confirmada no NAS real, seguida por
  atualização bem-sucedida com a URL explícita. A v1.0.2 trata preventivamente
  possíveis caracteres de espaço em branco inseridos na colagem.

## Correção Git da v1.0.1 (incluída na v1.0.2)

Na atualização histórica v1.0.2 para a tradução 3.0.0, apenas os três arquivos do instalador foram substituídos. Para a v4, utilize o pacote de atualização v1.1.0 descrito acima, que inclui o novo manifesto e checksums.

- Corrige o erro `mismatched algorithms: client sha1; server sha256`.
- Negocia o formato do repositório remoto automaticamente por meio de
  `git clone --no-checkout`. Aceita tanto SHA-1 quanto SHA-256.
- Continua permitindo HEAD, branches, tags e commits; não altera a configuração
  global do Git, nem desativa TLS, checksums, validação ou confirmações.
- Não é necessário definir `GIT_DEFAULT_HASH` para executar o instalador.

Para conferir a versão antes de instalar ou atualizar, execute
`bash install.sh --check-only` depois de baixar a nova versão do arquivo.

## Estrutura do repositório (após aplicar o pacote de atualização)

A atualização deve ser extraída na raiz do repositório Git, nunca em uma subpasta ou mantida apenas como ZIP. Preserve a licença e os arquivos de tradução existentes. O repositório deve conter:

- `install.sh`: instalador Bash interativo.
- `fygo-pt-br-v2.py`: validador e gerador do patch em memória.
- `fygo-proxy-ptbr-v4.py`: versão do proxy com bind padrão em loopback;
  o Bash passa o IP real do NAS.
- `pt-BR/`: os 16 JSON corrigidos.
- `fygo-ptbr.service`: exemplo genérico, **não** instalar manualmente.
  O Bash gera a unidade final de acordo com os parâmetros locais.
- `release.json`, `SHA256SUMS` e `.gitattributes`: metadados, checksums
  dos 18 componentes e configuração de finais de linha.
- Este guia.

O pacote de atualização preserva o validador e a pasta pt-BR existentes. Os hashes de SHA256SUMS foram gerados para estes componentes; se alterar as traduções, gere novos hashes somente depois de validar o pacote. Não inclua dados pessoais, tokens ou ZIP privado do
NAS no repositório. Substituir arquivos em um repositório público não remove
informações que já constam de commits antigos.

A publicação da tradução e dos trechos de código deve respeitar a autorização e
a licença aplicáveis aos recursos. O pacote não modifica a licença do projeto.

## Executar no NAS novo

1. Instale/inicialize o FygoOS normalmente, crie uma conta administrativa e
   configure o SSH.
2. Confirme que o frontend original abre e que a sessão SSH administrativa
   dispõe de Python 3, Git, Bash, systemd e sudo.
3. Obtenha `install.sh` do seu repositório confiável (por exemplo, copie o
   arquivo para /tmp pelo SCP ou baixe o arquivo raw depois de publicá-lo).
4. Execute como usuário SSH administrador **normal**, não como root:

```bash
bash /tmp/install.sh
```

O Bash pergunta o IP do NAS, porta HTTP original, porta para a tradução, usuário
local, URL HTTPS e referência Git. Para a primeira release sem tags, aceite HEAD
ou informe main. Confirme a origem do código depois de conferir a URL e commit.
Uma segunda confirmação precede a instalação: o próprio sudo solicitará sua
senha administrativa.

A aplicação já instalada não precisa ser desligada em instalações futuras; o
novo fluxo detecta o próprio serviço e preserva a versão anterior para
recuperação. No primeiro teste, recomendamos uma instância experimental nova.

Para só verificar compatibilidade, sem gravar nem iniciar serviços:

```bash
bash /tmp/install.sh --check-only
```

A instalação não executa o modo --install do validador histórico nem modifica
/usr/trim/www. Se os hashes originais divergirem, o programa interrompe.

## Depois de instalar

Acesse a URL exibida pelo Bash e pressione Ctrl+F5. Se necessário, abra as
configurações pessoais e selecione Português (Brasil). O serviço fica ativado
para inicialização automática. Veja:

```bash
sudo systemctl status fygo-ptbr.service --no-pager
sudo journalctl -u fygo-ptbr.service -n 50 --no-pager
```

Use somente em LAN confiável. O proxy ainda é HTTP experimental: não deve ser
exposto diretamente à internet.

## Atualizar ou recuperar

Repita o instalador e selecione o novo commit/tag. As versões ficam separadas em
/opt/fygo-ptbr-proxy/releases e current aponta para a versão ativa. O instalador
faz um backup da configuração anterior e, ao detectar erro durante a troca,
tenta reativá-la. Se a recuperação não puder ser confirmada, consulta aos logs
e recuperação manual serão necessárias.

Para parar e desabilitar apenas nossa tradução:

```bash
sudo systemctl disable --now fygo-ptbr.service
```

A interface original permanece disponível em sua própria porta. O código não
modifica os mecanismos de integridade do FygoOS.

## Testes realizados e pendências

- Bash: análise de sintaxe bem-sucedida.
- Pré-validação em cópia da build conhecida: pasta pt-BR e formato ZIP aprovados,
  16 JSON, dois bundles e montagem de 18 recursos.
- Rejeição de checksum divergente e frontend incompatível: aprovada.
- Transação de implantação em ambiente isolado com systemd simulado e proxy
  real: primeira instalação, repetição com a mesma release, falha de ativação e
  restauração do proxy anterior aprovadas.
- Instalação real da v1.0.0 em FygoOS limpo: aprovada após usar temporariamente
  GIT_DEFAULT_HASH=sha256. Proxy iniciado, verificações HTTP aprovadas,
  persistência de idioma após logout/login e reinicialização confirmadas.
- v1.0.1: validação completa (--check-only) em laboratório com Git 2.47.3 e
  repositórios HTTPS locais SHA-1 e SHA-256, para HEAD, branch, tag e commit:
  oito testes aprovados. A configuração global não foi modificada. Referência
  inexistente rejeitada e arquivos originais da build de teste preservados.
- A negociação automática v1.0.1 foi confirmada no NAS com Git 2.39.5,
  seguida de atualização sobre uma instalação existente. O instalador segue experimental.
- v1.0.2: oito testes de Git repetidos e aprovados. Entrada interativa com
  espaços, tabulação, CR e NBSP nas bordas aprovada; URLs com credenciais,
  parâmetros ou espaços internos rejeitadas. Resta testar no NAS real.

- v1.1.0: oito pré-validações HTTPS locais dos formatos/ref do Git aprovadas, incluindo a validação do catálogo, entrada interativa e rejeição de referência inválida. O proxy v4 isolado foi confirmado no NAS. A atualização integrada também foi confirmada no NAS: serviço ativo, habilitado e executando fygo-proxy-ptbr-v4.py. O reinício completo do NAS com v4 permanece pendente.
