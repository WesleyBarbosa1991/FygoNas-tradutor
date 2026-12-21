#!/usr/bin/env bash
# FygoNAS PT-BR — instalador interativo v1.2.1-experimental.
# Executar como usuário SSH administrador (sem sudo bash).
set -Eeuo pipefail
umask 077

repo="" ref="" bind="" port=5680 upstream=5666 account="" root=/usr/trim/www
check_only=0 local_package=""
work=""
say() { printf '%s\n' "$*"; }
die() { printf 'ERRO: %s\n' "$*" >&2; exit 1; }
usage() {
  cat <<'EOF'
Uso: bash install.sh [opções]
  --repo URL_HTTPS       Repositório Git confiável (pede se omitido)
  --ref REF              Branch, tag ou commit; padrão HEAD
  --bind IP              IPv4 privado do NAS
  --port PORTA           Porta HTTP do proxy (padrão 5680)
  --upstream-port PORTA  Porta HTTP original (padrão 5666)
  --service-user USUARIO Conta local sem privilégios de root
  --check-only           Valida os arquivos sem instalar nem iniciar o serviço
  --local-package PASTA  Usa uma cópia local, apenas com --check-only
  --root PASTA           Raiz web de teste, apenas com --check-only
  --help                 Mostra ajuda

Uso interativo: bash install.sh
Execute como administrador SSH (não use sudo bash).
O instalador solicita sudo quando precisar instalar/atualizar o serviço.
EOF
}
while (($#)); do
  case "$1" in
    --repo|--ref|--bind|--port|--upstream-port|--service-user|--root|--local-package)
      (($# >= 2)) || die "Falta um valor para $1"
      case "$1" in
        --repo) repo=$2;; --ref) ref=$2;; --bind) bind=$2;;
        --port) port=$2;; --upstream-port) upstream=$2;; --service-user) account=$2;;
        --root) root=$2;; --local-package) local_package=$2;;
      esac
      shift 2;;
    --check-only) check_only=1; shift;;
    --help|-h) usage; exit 0;;
    *) die "Opção desconhecida: $1";;
  esac
done

if ((! check_only)); then
  (( EUID != 0 )) || die "Entre por SSH com um usuário administrador normal e execute bash install.sh, sem sudo."
  [[ $root == /usr/trim/www && -z $local_package ]] || die "--root e --local-package só são permitidos com --check-only."
fi
for tool in python3 git mktemp; do command -v "$tool" >/dev/null || die "Dependência ausente: $tool"; done
if ((! check_only)); then
  for tool in sudo systemctl ip flock install sha256sum readlink stat; do
    command -v "$tool" >/dev/null || die "Dependência ausente: $tool"
  done
  [[ -d /run/systemd/system ]] || die "systemd não está ativo neste ambiente."
  [[ -x /usr/bin/python3 ]] || die "Python 3 do sistema ausente em /usr/bin/python3."
  py=/usr/bin/python3
else
  py=$(command -v python3)
fi
[[ -d "$root/assets" && -d "$root/locales/en-US" ]] || die "Frontend FygoOS não encontrado em $root."
work=$(mktemp -d /tmp/fygo-ptbr-install.XXXXXXXX)
cleanup() { [[ -z $work || $work != /tmp/fygo-ptbr-install.* ]] || rm -rf -- "$work"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

ask() {
  local question=$1 default=$2 answer
  printf '%s' "$question" >&2
  [[ -z $default ]] || printf ' [%s]' "$default" >&2
  printf ': ' >&2
  IFS= read -r answer || die "Entrada encerrada."
  # Colar texto no terminal pode trazer espaços, tabulações ou CR nas bordas.
  # Apenas os extremos são aparados; a validação dos valores continua intacta.
  answer=$("$py" -I -B -c 'import sys; sys.stdout.write(sys.argv[1].strip())' "$answer")
  printf '%s' "${answer:-$default}"
}
confirm() {
  local answer
  answer=$(ask "$1 (s/N)" N)
  [[ $answer == [sS] || $answer == [sS][iI][mM] ]]
}

say "FygoNAS PT-BR | Instalador v1.2.1-experimental"
say "O servidor web original será preservado. Use apenas em uma LAN confiável."

# Ler opções explícitas ou pedir a configuração real, sem fixar IP ou usuário.
if [[ -z $bind ]]; then
  if command -v ip >/dev/null; then
    candidates=$(ip -o -4 addr show scope global | awk '{split($4,a,"/"); print a[1]}')
  else
    candidates=""
  fi
  [[ -z $candidates ]] || printf 'IPv4 disponíveis:\n%s\n' "$candidates"
  suggested=$(printf '%s\n' "$candidates" | head -n1)
  bind=$(ask "IPv4 privado do NAS" "$suggested")
  upstream=$(ask "Porta HTTP original do FygoOS" "$upstream")
  port=$(ask "Porta HTTP do proxy PT-BR" "$port")
fi
if [[ -z $account ]]; then
  if ((check_only)); then account=$(id -un)
  else account=$(ask "Conta local sem privilégios de root para o proxy" "$(id -un)"); fi
fi
[[ $account =~ ^[a-zA-Z_][a-zA-Z0-9_.-]*$ ]] || die "Nome de usuário inválido."
uid=$(id -u "$account" 2>/dev/null) || die "A conta $account não existe."
[[ $uid != 0 ]] || die "O proxy não será executado como root."

# Valida valores destinados à unidade systemd e também a interface de rede.
"$py" -I -B - "$bind" "$port" "$upstream" <<'PY'
import ipaddress, socket, sys
ip, port, up = sys.argv[1:]
try:
    a = ipaddress.IPv4Address(ip)
    if not any(a in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8")):
        raise ValueError("use IPv4 de LAN privada ou loopback")
    if not port.isascii() or not port.isdecimal() or not up.isascii() or not up.isdecimal():
        raise ValueError("portas devem ser números")
    p,u = int(port),int(up)
    if not 1024 <= p <= 65535 or not 1 <= u <= 65535 or p == u:
        raise ValueError("porta do proxy deve ser 1024–65535, diferente da porta original")
    with socket.socket() as s: s.bind((ip, 0))
except (ValueError,OSError) as e:
    sys.exit("ERRO de configuração de rede: "+str(e))
PY
# Normaliza porta decimal, evitando representação alternativa na unidade.
port=$("$py" -I -c 'import sys;print(int(sys.argv[1]))' "$port")
upstream=$("$py" -I -c 'import sys;print(int(sys.argv[1]))' "$upstream")

# HTTP original precisa responder; nunca iniciar/parar o nginx original.
"$py" -I -B - "$bind" "$upstream" <<'PY'
import http.client, sys
try:
    c=http.client.HTTPConnection("127.0.0.1",int(sys.argv[2]),timeout=5)
    try:
        c.request("GET","/",headers={"Host":sys.argv[1]+":"+sys.argv[2]})
        r=c.getresponse()
        if not (200<=r.status<400 or r.status in (401,403)):
            raise ValueError("HTTP "+str(r.status))
        print("OK: servidor HTTP original respondeu.",r.status)
    finally: c.close()
except Exception as e: sys.exit("ERRO: servidor HTTP original indisponível: "+str(e))
PY

say "[1/7] Obtendo pacote"
if [[ -n $local_package ]]; then
  ((check_only)) || die "Pacote local permitido somente para checagem."
  source_dir=$(cd -- "$local_package" && pwd -P)
  commit=local-check
  repo=local-check
  confirm "Confia nos scripts locais que serão executados?" || die "Cancelado."
else
  [[ -n $repo ]] || repo=$(ask "URL HTTPS do repositório Git" "")
  [[ -n $ref ]] || ref=$(ask "Branch, tag ou commit" HEAD)
  "$py" -I -B - "$repo" "$ref" <<'PY'
import sys,re
from urllib.parse import urlsplit
u,ref=sys.argv[1:]
p=urlsplit(u)
try:
    if (p.scheme!="https" or not p.hostname or p.username or p.password or p.query or p.fragment
        or not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]+)?",p.netloc)
        or not re.fullmatch(r"/[A-Za-z0-9._/-]+",p.path)
        or any(x in (".","..") for x in p.path.split("/"))):
        raise ValueError("use uma URL HTTPS sem credenciais nem parâmetros")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}",ref) or ".." in ref or "//" in ref:
        raise ValueError("referência Git inválida")
    if p.port is not None and not 1 <= p.port <= 65535: raise ValueError("porta inválida")
except ValueError as e: sys.exit("ERRO: "+str(e))
PY
  source_dir="$work/repo"
  mkdir -m 700 "$source_dir"
  # Sem hooks, submódulos, protocolos locais ou configuração Git global/injetada.
  git_safe() {
    env -u GIT_SSL_NO_VERIFY -u GIT_CONFIG_COUNT -u GIT_CONFIG_PARAMETERS -u GIT_DIR -u GIT_WORK_TREE -u GIT_DEFAULT_HASH \
      GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null GIT_TERMINAL_PROMPT=0 \
      git -c core.hooksPath=/dev/null -c protocol.ext.allow=never -c protocol.file.allow=never \
      -c http.sslVerify=true -c submodule.recurse=false -C "$source_dir" "$@"
  }
  # O clone negocia o formato de objetos (SHA-1 ou SHA-256) com o remoto.
  # Um git init anterior ao fetch escolheria o formato local e poderia falhar
  # com "mismatched algorithms". A configuração global do Git não é alterada.
  # Não há checkout nem execução de código do projeto durante a negociação.
  git_safe clone --no-checkout --no-tags --depth=1 --no-recurse-submodules -- "$repo" . \
    || die "Não foi possível obter o repositório. Verifique rede e URL; não desative a validação TLS."
  format=$(git_safe rev-parse --show-object-format)
  case "$format" in
    sha1|sha256) say "Formato Git negociado: $format";;
    *) die "Formato de objetos Git não suportado: $format";;
  esac
  if [[ $ref == HEAD ]]; then
    git_safe checkout --detach -q HEAD || die "HEAD remoto não disponível."
  else
    # Branches, tags e commits explícitos continuam aceitos. O fetch agora
    # usa um repositório criado no mesmo formato do servidor.
    git_safe fetch --no-tags --depth=1 -- "$repo" "$ref" \
      || die "Não foi possível obter a referência solicitada. Verifique branch, tag ou commit."
    git_safe checkout --detach -q FETCH_HEAD || die "A referência não aponta para um commit utilizável."
  fi
  commit=$(git_safe rev-parse HEAD)
  case "$format" in
    sha1) [[ $commit =~ ^[0-9a-f]{40}$ ]] || die "Commit SHA-1 inválido.";;
    sha256) [[ $commit =~ ^[0-9a-f]{64}$ ]] || die "Commit SHA-256 inválido.";;
  esac
  say "Repositório: $repo"
  say "Referência: $ref"
  say "Commit: $commit"
  say "ATENÇÃO: esse repositório fornece código Python executável. Hashes do próprio Git verificam integridade, não a confiança do autor."
  confirm "Confia no código dessa origem e autoriza executar a validação?" || die "Cancelado."
fi

say "[2/7] Validando estrutura e preparando o pacote PT-BR"
stage="$work/stage"
mkdir -m 700 "$stage"
"$py" -I -B - "$source_dir" "$stage" <<'PY'
import hashlib, json, pathlib, re, shutil, stat, sys, zipfile
src,dst=map(pathlib.Path,sys.argv[1:])
names=["fygo-pt-br-v2.py","fygo-proxy-ptbr-v4.py"]
expected=set("""apps/account.json
apps/app-center.json
apps/assistance.json
apps/backup-and-sync.json
apps/file-manager-setting.json
apps/file-manager.json
apps/log.json
apps/resource-monitor.json
apps/setting.json
apps/storage.json
dicts/country.json
dicts/timezone.json
os.json
pages/app-auth.json
pages/login.json
pages/system.json""".splitlines())
def fail(msg): raise SystemExit("ERRO: "+msg)
def file(rel,max_size=20*1024*1024):
    p=src
    for part in pathlib.PurePosixPath(rel).parts:
        if part in (".","..","/"): fail("caminho inválido "+rel)
        p=p/part
        if p.is_symlink(): fail("link simbólico no pacote: "+rel)
    if not p.is_file() or not stat.S_ISREG(p.stat().st_mode) or p.stat().st_size>max_size:
        fail("arquivo ausente, irregular ou muito grande: "+rel)
    return p
for n in names: file(n)
manifest=src/"release.json"
components={}
optional_frontends={}
if manifest.exists() or manifest.is_symlink():
    info=json.loads(file("release.json",1024*1024).read_text(encoding="utf-8"))
    if info.get("schema_version")!=1 or info.get("locale")!="pt-BR":
        fail("manifesto da release incompatível")
    if info.get("components",{}).get("validator")!=names[0] or info.get("components",{}).get("proxy")!=names[1]:
        fail("componentes declarados incompatíveis")
    components=info.get("components",{})
    optional_frontends=info.get("optional_app_frontends",{})
    version=info.get("translation_version","")
    if not isinstance(version,str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,80}",version):
        fail("versão declarada inválida")
    print("Release declarada:",version)
extra_expected={"trim.media/media.json","trim.media/international.json","trim.photos/photos.json",
                "trim.seek/app-web.json","trim.seek/app-web-international.json","trim.seek/app-web-mainland.json"}
extra_module=src/"fygo-extra-apps.py"
extra_folder=src/"app-locales"
if ("trim.download-center" in optional_frontends or
    (extra_folder/"trim.download-center").exists() or (extra_folder/"trim.download-center").is_symlink()):
    extra_expected.update({"trim.download-center/download.json","trim.download-center/download-setting.json"})
extra_enabled=bool(components.get("extra_apps") or components.get("extra_locales") or
                   extra_module.exists() or extra_module.is_symlink() or extra_folder.exists() or extra_folder.is_symlink())
extra_data={}
if extra_enabled:
    if components and (components.get("extra_apps")!="fygo-extra-apps.py" or components.get("extra_locales")!="app-locales/"):
        fail("componentes de aplicativos declarados incompatíveis")
    file("fygo-extra-apps.py")
    names.append("fygo-extra-apps.py")
    if not extra_folder.is_dir() or extra_folder.is_symlink(): fail("pasta app-locales inválida")
    actual=set()
    for p in extra_folder.rglob("*"):
        if p.is_symlink(): fail("link simbólico na tradução de aplicativos")
        if p.is_file() and p.suffix==".json": actual.add(p.relative_to(extra_folder).as_posix())
    if actual!=extra_expected: fail("estrutura de aplicativos diferente dos JSON esperados")
    for rel in sorted(extra_expected):
        extra_data[rel]=file("app-locales/"+rel,5*1024*1024).read_bytes()
folder=src/"pt-BR"; archive=src/"pt-BR-corrigido.zip"
required=set(names)
required.update("app-locales/"+rel for rel in extra_data)
data={}
if folder.exists() or folder.is_symlink():
    if not folder.is_dir() or folder.is_symlink(): fail("pasta pt-BR inválida")
    actual=set()
    for p in folder.rglob("*"):
        if p.is_symlink(): fail("link simbólico na tradução")
        if p.is_file() and p.suffix==".json": actual.add(p.relative_to(folder).as_posix())
    if actual!=expected: fail("estrutura PT-BR diferente dos 16 JSON esperados; faltam: "+str(sorted(expected-actual))+"; extras: "+str(sorted(actual-expected)))
    for rel in sorted(expected):
        n="pt-BR/"+rel
        data[rel]=file(n,5*1024*1024).read_bytes()
        required.add(n)
elif archive.exists() or archive.is_symlink():
    required.add(archive.name)
    with zipfile.ZipFile(file(archive.name,30*1024*1024)) as z:
        found={}
        for member in z.infolist():
            if member.is_dir(): continue
            p=pathlib.PurePosixPath(member.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in member.filename or stat.S_ISLNK(member.external_attr>>16):
                fail("entrada insegura no ZIP")
            rel=p.as_posix().removeprefix("pt-BR/") if hasattr(str,"removeprefix") else (p.as_posix()[6:] if p.as_posix().startswith("pt-BR/") else p.as_posix())
            if rel not in expected or rel in found or member.file_size>5*1024*1024: fail("entrada inesperada, duplicada ou muito grande: "+member.filename)
            found[rel]=z.read(member)
        if set(found)!=expected: fail("ZIP sem os 16 JSON esperados")
        data=found
else: fail("repositório sem pasta pt-BR/ nem pt-BR-corrigido.zip")
sums=src/"SHA256SUMS"
if sums.exists() or sums.is_symlink():
    entries={}
    for ln in file("SHA256SUMS",1024*1024).read_text(encoding="utf-8").splitlines():
        if not ln.strip(): continue
        m=re.fullmatch(r"([0-9a-fA-F]{64}) [ *]([A-Za-z0-9_./-]+)",ln)
        if not m or m[2] in entries: fail("linha inválida/duplicada em SHA256SUMS")
        entries[m[2]]=m[1].lower()
    if not required<=entries.keys(): fail("SHA256SUMS não cobre todos os componentes exigidos")
    for name in sorted(required):
        if hashlib.sha256(file(name).read_bytes()).hexdigest()!=entries[name]:
            fail("checksum divergente em "+name)
    print("OK: checksums dos componentes conferidos.")
else:
    print("AVISO: o repositório não possui SHA256SUMS; identidade do commit e validação estrutural continuam obrigatórias.")
for n in names: shutil.copyfile(file(n),dst/n)
# Canonicaliza a disposição do ZIP, preservando os bytes de cada JSON.
# O resultado é determinístico e não depende dos horários do checkout.
with zipfile.ZipFile(dst/"pt-BR-corrigido.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
    for rel,raw in sorted(data.items()):
        json.loads(raw.decode("utf-8-sig"))
        info=zipfile.ZipInfo("pt-BR/"+rel)
        info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o644<<16
        z.writestr(info,raw)
with zipfile.ZipFile(dst/"pt-BR-corrigido.zip") as z:
    if z.testzip() is not None: fail("ZIP gerado incompatível")
print("OK: 16 JSON em pt-BR-corrigido.zip.")
if extra_enabled:
    with zipfile.ZipFile(dst/"apps-ptbr.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
        for rel,raw in sorted(extra_data.items()):
            json.loads(raw.decode("utf-8-sig"))
            info=zipfile.ZipInfo(rel)
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o644<<16
            z.writestr(info,raw)
    with zipfile.ZipFile(dst/"apps-ptbr.zip") as z:
        if z.testzip() is not None: fail("ZIP de aplicativos incompatível")
    print(f"OK: {len(extra_data)} JSON de aplicativos em apps-ptbr.zip.")
PY

say "[3/7] Validando a build original e os patches adicionais"
"$py" -I -B "$stage/fygo-pt-br-v2.py" --root "$root" --check "$stage/pt-BR-corrigido.zip"
# Valida a construção real dos recursos em memória, sem iniciar servidor.
"$py" -I -B - "$stage" "$root" "$bind" "$port" "$upstream" <<'PY'
from pathlib import Path
from types import SimpleNamespace
import runpy,sys,json
s=Path(sys.argv[1]); root,bind,port,up=sys.argv[2:]
m=runpy.run_path(str(s/"fygo-proxy-ptbr-v4.py"))
a=m["App"](SimpleNamespace(root=root,installer=str(s/"fygo-pt-br-v2.py"),
 locale=str(s/"pt-BR-corrigido.zip"),bind=bind,port=int(port),
 upstream_host="127.0.0.1",upstream_port=int(up),public_host=None,timeout=180))
if len(a.static)!=18: sys.exit("ERRO: esperado 18 recursos traduzidos")
idx=a.static["/assets/index-BRdeLagq.js"][0]
if b"pt_BR" not in idx or b"__fygoPtbrEntryLabel" not in idx or b"fygo-ptbr-language" not in idx: sys.exit("ERRO: índices PT-BR incompletos")
if "Português (Brasil)" not in a.static["/assets/MyAccount-rf8AwaEs.js"][0].decode(): sys.exit("ERRO: menu de idioma não traduzido")
assert "app" in json.loads(a.static["/locales/pt-BR/os.json"][0])
assert a.originals_ok()
print("OK: construção dos 18 recursos verificada sem alterar o frontend.")
if getattr(a,"docker_static",None):
    assert len(a.docker_static)==2 and a.docker_ok()
    print("OK: Docker compatível, 640 textos validados.")
if getattr(a,"extra_apps",None):
    for label,status in a.extra_apps.status().items():
        print("Aplicativo opcional:",label,"-", "compatível" if status["active"] else "ausente ou build diferente")
# Exercita os três pontos do catálogo sem autenticação nem chamadas externas.
import gzip,copy
def check_catalog(path,app,payload,expected):
    wire=gzip.compress(json.dumps(payload,ensure_ascii=False).encode("utf-8"))
    result=m["catalog_rewrite"]((path,app),wire,"gzip")
    if result is None or json.loads(result)!=expected:
        sys.exit("ERRO: tradução do catálogo incompatível.")
base={"code":0,"msg":"","data":{"tags":[{"key":"Backup Sync","value":"Backup & Sync"}],
      "sidebars":[{"key":"AI","value":"AI","icon":"https://example.invalid/ai.svg"}],
      "sources":[{"key":"official","value":"Official"}]}}
expected=copy.deepcopy(base)
expected["data"]["tags"][0]["value"]="Backup e sincronização"
expected["data"]["sidebars"][0]["value"]="IA"
expected["data"]["sources"][0]["value"]="Oficial"
check_catalog(m["CATALOG_BASE"],None,base,expected)
record={"source":"official","appName":"trim.fileversion","name":"File Versioning","tags":["Backup Sync"],"versionID":580}
listing={"code":0,"msg":"","data":{"list":[record]}}
expected=copy.deepcopy(listing)
expected["data"]["list"][0]["name"]="Versionamento de arquivos"
check_catalog(m["CATALOG_LIST"],None,listing,expected)
detail={"code":0,"msg":"","data":dict(record,appDetail={"desc":m["CATALOG_DESCRIPTIONS"]["trim.fileversion"][0],"installSize":13166080})}
expected=copy.deepcopy(detail)
expected["data"]["name"]="Versionamento de arquivos"
expected["data"]["appDetail"]["desc"]=m["CATALOG_DESCRIPTIONS"]["trim.fileversion"][1]
check_catalog(m["CATALOG_DETAIL"],"trim.fileversion",detail,expected)
assert len(m["CATALOG_DESCRIPTIONS"])==14
assert m["catalog_target"]("GET",m["CATALOG_LIST"]+"?language=en-US",{}) is None
assert m["catalog_target"]("POST",m["CATALOG_LIST"]+"?language=pt-BR",{}) is None
print("OK: categorias, listagem e detalhes PT-BR validados sem alterar identificadores do catálogo.")
PY

say "Origem: $repo | Commit: $commit"
say "Interface original: http://$bind:$upstream/"
say "Interface PT-BR: http://$bind:$port/"
say "Conta do serviço: $account"
if ((check_only)); then
  say "VERIFICAÇÃO OK. Nenhum serviço ou diretório do sistema foi alterado."
  exit 0
fi

# Validar disponibilidade antes de pedir privilégios. Se o próprio serviço
# estiver ativo, a porta só poderá ser testada definitivamente após pará-lo.
if ! systemctl is-active --quiet fygo-ptbr.service; then
  "$py" -I -B - "$bind" "$port" <<'PY'
import socket,sys
try:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind((sys.argv[1],int(sys.argv[2])))
except OSError as e: sys.exit("ERRO: porta do proxy indisponível: "+str(e))
PY
fi

say "A instalação criará/atualizará /opt/fygo-ptbr-proxy e fygo-ptbr.service."
say "O serviço próprio anterior, se houver, será preservado para rollback."
confirm "Instalar e iniciar automaticamente?" || die "Cancelado."
sudo -v || die "Não foi possível obter autorização administrativa."
components=(fygo-pt-br-v2.py fygo-proxy-ptbr-v4.py pt-BR-corrigido.zip)
if [[ -f $stage/fygo-extra-apps.py || -f $stage/apps-ptbr.zip ]]; then
  [[ -f $stage/fygo-extra-apps.py && -f $stage/apps-ptbr.zip ]] || die "Pacote de aplicativos incompleto."
  components+=(fygo-extra-apps.py apps-ptbr.zip)
fi
digest=$(cd "$stage" && sha256sum "${components[@]}" | sha256sum | awk '{print $1}')
release_id="${commit:0:12}-${digest:0:12}"

# Única etapa privilegiada. O código do repositório roda apenas como a conta
# não privilegiada do serviço. Modelo da unidade é gerado pelo instalador.
sudo bash -s -- "$stage" "$release_id" "$digest" "$repo" "$ref" "$commit" "$bind" "$port" "$upstream" "$account" <<'ROOT_TRANSACTION'
set -Eeuo pipefail
umask 022
stage=$1 release_id=$2 digest=$3 repo=$4 ref=$5 commit=$6 bind=$7 port=$8 upstream=$9 account=${10}
base=/opt/fygo-ptbr-proxy
service=fygo-ptbr.service
unit=/etc/systemd/system/$service
releases=$base/releases
backups=$base/backups
state=$base/install-state.json
current=$base/current
target=$releases/$release_id
py=/usr/bin/python3
die() { printf 'ERRO: %s\n' "$*" >&2; exit 1; }
say() { printf '%s\n' "$*"; }
components=(fygo-pt-br-v2.py fygo-proxy-ptbr-v4.py pt-BR-corrigido.zip)
if [[ -f $stage/fygo-extra-apps.py || -f $stage/apps-ptbr.zip ]]; then
  [[ -f $stage/fygo-extra-apps.py && -f $stage/apps-ptbr.zip ]] || die "Pacote de aplicativos incompleto."
  components+=(fygo-extra-apps.py apps-ptbr.zip)
fi
[[ $release_id =~ ^[0-9a-f]{12}-[0-9a-f]{12}$ && $digest =~ ^[0-9a-f]{64}$ ]] || die "Identificação inválida da release."
[[ $account =~ ^[a-zA-Z_][a-zA-Z0-9_.-]*$ && $(id -u "$account") != 0 ]] || die "Conta inválida."
[[ $bind =~ ^[0-9.]+$ && $port =~ ^[0-9]+$ && $upstream =~ ^[0-9]+$ ]] || die "Configuração de rede inválida."

# Não seguir links simbólicos ou utilizar diretórios graváveis por terceiros.
safe_dir() {
  local d=$1 mode
  if [[ -e $d || -L $d ]]; then
    [[ ! -L $d && -d $d && $(stat -c %u "$d") == 0 ]] || die "Diretório não confiável: $d"
    mode=$(stat -c %a "$d")
    (( (8#$mode & 0022) == 0 )) || die "Diretório gravável por terceiros: $d"
  else
    install -d -m 0755 -o root -g root -- "$d"
  fi
}
command -v runuser >/dev/null || die "Dependência administrativa ausente: runuser."
safe_dir "$base"; safe_dir "$releases"; safe_dir "$backups"
[[ ! -L $base/.install.lock ]] || die "Lock simbólico inválido."
exec 9>"$base/.install.lock"
flock -n 9 || die "Outra instalação está em andamento."

# Preserva instalação anterior, inclusive quando ainda usava arquivos diretos
# na pasta base. Não modifica arquivos de uma versão legada.
old_unit=0 old_current=0 old_state=0 old_enabled=0 old_active=0 old_link=""
if [[ -e $unit || -L $unit ]]; then
  [[ ! -L $unit && -f $unit && $(stat -c %u "$unit") == 0 ]] || die "Unidade anterior não confiável; revise manualmente."
  old_unit=1
  enabled=$(systemctl is-enabled "$service" 2>/dev/null || true)
  case "$enabled" in enabled) old_enabled=1;; disabled) :;; *) die "Estado não suportado da unidade anterior: $enabled";; esac
elif systemctl cat "$service" >/dev/null 2>&1; then
  die "Já existe outra unidade com esse nome fora do caminho previsto."
fi
active=$(systemctl is-active "$service" 2>/dev/null || true)
case "$active" in active) old_active=1;; inactive|failed|unknown|"") :;; *) die "Serviço em transição: $active";; esac
if [[ -e $current || -L $current ]]; then
  [[ -L $current ]] || die "current existente não é um link; revise manualmente."
  old_link=$(readlink "$current")
  [[ $old_link =~ ^releases/[0-9a-f]{12}-[0-9a-f]{12}$ ]] || die "Destino anterior de current inesperado."
  [[ -d $base/$old_link && ! -L $base/$old_link ]] || die "Release anterior ausente; revise manualmente."
  old_current=1
fi
if [[ -e $state || -L $state ]]; then
  [[ -f $state && ! -L $state && $(stat -c %u "$state") == 0 ]] || die "Estado anterior não confiável."
  old_state=1
fi
backup=$(mktemp -d "$backups/backup.XXXXXXXX")
chmod 700 "$backup"
(( ! old_unit )) || cp -p -- "$unit" "$backup/fygo-ptbr.service"
(( ! old_state )) || cp -p -- "$state" "$backup/install-state.json"
printf 'previous_link=%s\nprevious_enabled=%s\nprevious_active=%s\n' "$old_link" "$old_enabled" "$old_active" > "$backup/state.txt"

say "[4/7] Copiando release para diretório próprio"
if [[ -e $target || -L $target ]]; then
  safe_dir "$target"
  for f in "${components[@]}"; do
    [[ -f "$target/$f" && ! -L "$target/$f" && $(stat -c %u "$target/$f") == 0 ]] || die "Arquivo de release inválido: $f"
    mode=$(stat -c %a "$target/$f")
    (( (8#$mode & 0022) == 0 )) || die "Arquivo de release gravável por terceiros: $f"
    cmp -s "$stage/$f" "$target/$f" || die "Release existente diverge do pacote."
  done
else
  newdir=$(mktemp -d "$releases/.staging.XXXXXXXX")
  chmod 755 "$newdir"
  for f in "${components[@]}"; do
    [[ -f "$stage/$f" && ! -L "$stage/$f" ]] || die "Componente inválido: $f"
    install -m 0644 -o root -g root "$stage/$f" "$newdir/$f"
  done
  copied=$(cd "$newdir" && sha256sum "${components[@]}" | sha256sum | awk '{print $1}')
  [[ $copied == "$digest" ]] || die "Cópia privilegiada diverge do pacote validado."
  mv -- "$newdir" "$target"
fi
installed_digest=$(cd "$target" && sha256sum "${components[@]}" | sha256sum | awk '{print $1}')
[[ $installed_digest == "$digest" ]] || die "Release instalada diverge do pacote pré-validado."
# Revalidar permissões e os recursos sob a conta real antes de parar a anterior.
runuser -u "$account" -- "$py" -I -B "$target/fygo-pt-br-v2.py" --check "$target/pt-BR-corrigido.zip"
runuser -u "$account" -- "$py" -I -B - "$target" "$bind" "$port" "$upstream" <<'PY'
from pathlib import Path
from types import SimpleNamespace
import runpy,sys
p=Path(sys.argv[1]); bind,port,up=sys.argv[2:]
m=runpy.run_path(str(p/"fygo-proxy-ptbr-v4.py"))
a=m["App"](SimpleNamespace(root="/usr/trim/www",installer=str(p/"fygo-pt-br-v2.py"),locale=str(p/"pt-BR-corrigido.zip"),
 bind=bind,port=int(port),upstream_host="127.0.0.1",upstream_port=int(up),public_host=None,timeout=180))
assert len(a.static)==18 and a.originals_ok()
PY

tx=0
rollback() {
  local code=$?
  trap - EXIT INT TERM HUP
  if (( code != 0 && tx == 1 )); then
    set +e
    say "Falha durante a ativação. Restaurando configuração anterior."
    ok=1
    if [[ -f $unit ]]; then
      systemctl stop "$service" || ok=0
      systemctl disable "$service" >/dev/null 2>&1 || true
    fi
    if ((old_current)); then
      ln -s -- "$old_link" "$base/.rollback-$$" && mv -Tf -- "$base/.rollback-$$" "$current" || ok=0
    else
      [[ ! -L $current ]] || rm -- "$current" || ok=0
    fi
    if ((old_unit)); then install -m 0644 "$backup/fygo-ptbr.service" "$unit" || ok=0
    else rm -f -- "$unit" || ok=0; fi
    if ((old_state)); then install -m 0600 "$backup/install-state.json" "$state" || ok=0
    else rm -f -- "$state" || ok=0; fi
    systemctl daemon-reload || ok=0
    if ((old_unit && old_enabled)); then systemctl enable "$service" || ok=0; fi
    if ((old_unit && old_active)); then
      systemctl start "$service" && systemctl is-active --quiet "$service" || ok=0
    fi
    if ((ok)); then say "Configuração anterior restaurada. Backup: $backup"
    else say "ATENÇÃO: rollback incompleto; revise o serviço. Backup: $backup"; fi
    say "Use o acesso original do FygoOS durante o diagnóstico."
  fi
  exit "$code"
}
trap rollback EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

say "[5/7] Configurando serviço systemd"
tx=1
if ((old_active)); then systemctl stop "$service"; fi
# Uma porta ocupada por outro processo dispara restauração sem tocar nele.
"$py" -I -B - "$bind" "$port" <<'PY'
import socket,sys
with socket.socket() as s:
    s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    s.bind((sys.argv[1],int(sys.argv[2])))
PY
ln -s -- "releases/$release_id" "$base/.current-$$"
mv -Tf -- "$base/.current-$$" "$current"
unit_tmp=$(mktemp /etc/systemd/system/.fygo-ptbr.XXXXXXXX)
cat > "$unit_tmp" <<EOF
[Unit]
Description=FygoNAS Traducao PT-BR
Wants=network-online.target
After=network-online.target trim_nginx.service

[Service]
Type=simple
User=$account
WorkingDirectory=$current
ExecStart=$py $current/fygo-proxy-ptbr-v4.py --root /usr/trim/www --installer $current/fygo-pt-br-v2.py --locale $current/pt-BR-corrigido.zip --bind $bind --port $port --upstream-host 127.0.0.1 --upstream-port $upstream
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
chmod 0644 "$unit_tmp"
mv -Tf -- "$unit_tmp" "$unit"
systemctl daemon-reload
systemctl enable "$service"
systemctl restart "$service"

say "[6/7] Verificando processo e recursos HTTP"
"$py" -I -B - "$bind" "$port" "$target" <<'PY'
import http.client,json,time,sys
from pathlib import Path
ip,port=sys.argv[1],int(sys.argv[2])
def get(path,limit=8*1024*1024):
    c=http.client.HTTPConnection(ip,port,timeout=4)
    try:
        c.request("GET",path)
        r=c.getresponse()
        body=r.read(limit+1)
        if len(body)>limit: raise RuntimeError("resposta excedeu limite")
        return r.status,body
    finally: c.close()
last=None
for _ in range(24):
    try:
        st,b=get("/__fygo_ptbr_health",4096)
        if st==200 and b==b"PT-BR ativo\n": break
        last=RuntimeError("health HTTP "+str(st))
    except Exception as e: last=e
    time.sleep(0.5)
else: sys.exit("ERRO: proxy não respondeu: "+str(last))
st,b=get("/assets/index-BRdeLagq.js")
assert st==200 and b"__fygoPtbrEntryLabel" in b and b"fygo-ptbr-language" in b
st,b=get("/assets/MyAccount-rf8AwaEs.js")
assert st==200 and "Português (Brasil)" in b.decode()
st,b=get("/locales/pt-BR/os.json")
assert st==200 and "app" in json.loads(b)
st,_=get("/")
if not (200<=st<400 or st in (401,403)): sys.exit("ERRO: encaminhamento ao frontend original HTTP "+str(st))
print("OK: health, bundles PT-BR, dicionário e encaminhamento HTTP.")
if (Path(sys.argv[3])/"apps-ptbr.zip").is_file():
    st,b=get("/__fygo_ptbr_apps")
    assert st==200
    applications=json.loads(b)
    for label,info in applications.items():
        if not info["active"]:
            print("Aplicativo opcional não ativado:",label)
            continue
        for route in info["resources"]:
            st,body=get(route)
            assert st==200
            if route.endswith(".json"): assert isinstance(json.loads(body),dict)
            else: assert b"pt-BR" in body
        print("OK:",label,"-",info["strings"],"textos.")
PY
systemctl is-active --quiet "$service" || die "Serviço não está ativo."
[[ $(systemctl is-enabled "$service") == enabled ]] || die "Serviço não está habilitado."
say "[7/7] Registrando estado da instalação"
state_tmp=$(mktemp "$base/.state.XXXXXXXX")
"$py" -I -B - "$state_tmp" "$repo" "$ref" "$commit" "$release_id" "$bind" "$port" "$upstream" "$account" "$old_link" "$backup" <<'PY'
import datetime,json,sys
from pathlib import Path
p,repo,ref,commit,release,bind,port,up,user,old,backup=sys.argv[1:]
Path(p).write_text(json.dumps(dict(repository=repo,ref=ref,commit=commit,release=release,bind=bind,
 port=int(port),upstream_port=int(up),service_user=user,previous_release=old or None,backup=backup,
 installed_at=datetime.datetime.now(datetime.timezone.utc).isoformat()),ensure_ascii=False,indent=2)+"\n")
PY
chmod 0600 "$state_tmp"
mv -Tf -- "$state_tmp" "$state"
tx=0
say "INSTALAÇÃO CONCLUÍDA"
say "Interface traduzida: http://$bind:$port/"
say "Interface original: http://$bind:$upstream/"
say "Serviço: $service (ativo e habilitado)"
say "Backup da configuração anterior: $backup"
say "No navegador, pressione Ctrl+F5 e selecione Português (Brasil) nas configurações pessoais."
ROOT_TRANSACTION

say "Para verificar: sudo systemctl status fygo-ptbr.service --no-pager"
