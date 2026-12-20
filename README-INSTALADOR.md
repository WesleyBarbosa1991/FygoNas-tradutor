# Instalador automático FygoNAS PT-BR — v1 experimental

Este pacote complementa o repositório da tradução proxy v3. Não contém o
frontend original do FygoOS, dados do NAS, nome de conta particular ou IP do
ambiente de desenvolvimento.

## Preparar o repositório

Extraia este ZIP e copie seus arquivos **para a raiz do repositório Git**, não
para uma subpasta e não como um ZIP externo único. Preserve o README.md e a
licença existentes. O pacote contém:

- `install.sh`: instalador Bash interativo.
- `fygo-pt-br-v2.py`: validador e gerador do patch em memória.
- `fygo-proxy-ptbr-v3.py`: versão do proxy com bind padrão em loopback;
  o Bash passa o IP real do NAS.
- `pt-BR/`: os 16 JSON corrigidos.
- `fygo-ptbr.service`: exemplo genérico, **não** instalar manualmente.
  O Bash gera a unidade final de acordo com os parâmetros locais.
- `release.json`, `SHA256SUMS` e `.gitattributes`: metadados, checksums
  dos 18 componentes e configuração de finais de linha.
- Este guia.

Substitua as versões particulares dos dois scripts, da pasta pt-BR e da
unidade do serviço pelas cópias deste pacote. Os hashes de SHA256SUMS foram
gerados para estes bytes; se alterar as traduções, gere novos hashes somente
depois de validar o pacote. Não inclua dados pessoais, tokens ou ZIP privado do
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
- Git remoto: a estrutura publicada foi conferida na interface do GitHub, mas o
  clone HTTPS direto no ambiente de desenvolvimento apresentou erro de
  certificado. Não foi desativada a validação TLS. O download pelo instalador
  ainda precisa ser testado no NAS real.
- Instalação real em NAS novo e reinicialização completa: pendentes do teste
  experimental. O instalador está em primeira versão, não em release estável.
