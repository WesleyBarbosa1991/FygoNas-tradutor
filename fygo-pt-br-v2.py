#!/usr/bin/env python3
# FygoOS PT-BR — experiment for the exact frontend build provided by the user.
# Only the personal web interface is modified. System-language API untouched.
import argparse
import collections
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tarfile
import tempfile
import zipfile

MANIFEST = {'assets/index-BRdeLagq.js': {'before': 'ba03d84947feaef57521df95709dcd789ef554fb91ae2182192cadd26a3106b1', 'after': '75cab1cd3f2b7788dc7e19855d7744341a602925b59b1f7fbd9116e7f02609e4', 'patches': [['e.it_IT=`it-IT`,e}({}),T_e=', 'e.it_IT=`it-IT`,e.pt_BR=`pt-BR`,e}({}),T_e='], ['JO.fr_FR,JO.es_ES],E_e=', 'JO.fr_FR,JO.es_ES,JO.pt_BR],E_e='], ['JO.zh_TW,JO.ru_RU,JO.it_IT],YO=', 'JO.zh_TW,JO.ru_RU,JO.it_IT,JO.pt_BR],YO='], ['fa.registerMessages(`it-IT`,N_e),fa.setFallbackLocale(XO)', 'fa.registerMessages(`it-IT`,N_e),fa.registerMessages(`pt-BR`,{common:{unknown:"Desconhecido",placeholder:`--`},date:{today:"Hoje",tomorrow:"Amanhã",yesterday:"Ontem",day:"Dia",hour:"Hora",minute:"Minuto",second:"Segundo",days:"Dias",hours:"Horas",minutes:"Minutos",seconds:"Segundos"},file:{pleaseEnterFileName:"Digite o nome do arquivo",pleaseEnterFolderName:"Digite o nome da pasta",fileNameTooLong:"O nome do arquivo excede o limite",folderNameTooLong:"O nome da pasta excede o limite",folderSpecialCharacters:"A pasta contém caracteres especiais: / \\\\ ? * : \\" < > |",fileSpecialCharacters:"O arquivo contém caracteres especiais: / \\\\ ? * : \\" < > |",invalidFolderName:"A pasta não pode se chamar .@#local",invalidFileName:"O arquivo não pode se chamar .@#local",folder:"Pasta"},pathFormatter:{storage:"Volume {id}",myFiles:"Meus arquivos",noUsername:"Usuário {uid}",userFiles:"Arquivos de {username}",teamFiles:"Arquivos da equipe",appShare:"Arquivos de aplicativos",myShare:"Compartilhados por mim",linkShare:"Links compartilhados",otherShare:"Compartilhados comigo",otherShareFiles:"Compartilhamentos de {username}",externalStorage:"Armazenamento externo",remoteMount:"Montagem remota",recycleBin:"Lixeira"},timeFormat:{dayHour:"{day} dias e {hour} horas",hourMinute:"{hour} horas e {minute} minutos",minuteOnly:"{minute} minutos",secondOnly:"{second} segundos"}}),fa.setFallbackLocale(XO)'], ['[JO.it_IT]:{...jqe,...Cqe}},OQ=', '[JO.it_IT]:{...jqe,...Cqe},[JO.pt_BR]:{...j({AdminConfirm:{buttons:{cancel:"Cancelar",confirm:"Confirmar"},form:{confirmPhrase:{label:"Frase de confirmação",placeholder:"Digite \\"{confirmPhrase}\\""},password:{label:"Senha",placeholder:"Digite a senha"},username:{label:"Administrador",placeholder:"Digite o nome do administrador"}}},DirectoryPath:{addPath:"Caminho do arquivo",removePath:"Remover este caminho"},Empty:{disconnect:"Falha na conexão",loadFailed:"Falha ao carregar",noAdvice:"Sem notificações",noData:"Sem dados",noDevice:"Nenhum dispositivo",noFile:"Nenhum arquivo",noHardDisk:"Nenhum disco rígido",noLog:"Sem registros",noPermission:"Sem permissão",noSearchResult:"Nenhum resultado de pesquisa",noSsdCache:"Sem cache SSD",noStorage:"Sem volume"},NewFolder:{cancel:"Cancelar",confirm:"Confirmar",createFolderPlaceholder:"Nova pasta",name:"Nome da pasta",selectStorageFirst:"Selecione o volume",title:"Nova pasta",unknownError:"Erro desconhecido"},OfflineTips:{ApiError:{btnLabel:"Tentar novamente",tips:"Erro no servidor. Tente novamente mais tarde."},NetworkError:{btnLabel:"Atualizar",tips:"Erro de rede. Verifique a conexão e tente novamente."}},PasswordStrength:{cause:{medium:{missingType:"1. A senha deve conter letras maiúsculas, minúsculas, números e símbolos"},weak:{tooShort:"1. A senha deve ter pelo menos 6 caracteres",tooSimple:"2. A senha deve conter pelo menos dois dos seguintes tipos: maiúsculas, minúsculas, números e símbolos"}},medium:"Média",strong:"Forte",weak:"Fraca"},PickFolderDialog:{cancel:"Cancelar",cancelSelection:"Cancelar seleção",createFolderInCurrentNode:"Criar pasta no local atual",creationButtonDisabledReason:"O destino atual não permite criar pastas",emptyState:"Vazio",newFolder:"Nova pasta",pleaseSelectFirst:"Faça uma seleção primeiro",pleaseSelectFirstDefault:"Faça uma seleção primeiro",select:"Selecionar",title:"Selecionar arquivo"},StepWidgets:{cancel:{children:"Cancelar",title:"Sair do processo"},confirm:{children:"Confirmar",title:"Confirmar"},nextStep:{children:"Avançar",title:"Ir para a próxima etapa"},prevStep:{children:"Voltar",title:"Voltar à etapa anterior"}},StorageSelector:{availableLabel:"{sizeLabel} disponível",broken:"Danificado",createStorageLabel:"Crie um volume primeiro",disabledReason:"Este volume está em um estado anormal e não pode ser usado",folderPositionLabel:"Localização da pasta",noStorageLabel:"Sem volume",notReady:"Não está pronto",overQuotaLabel:"Cota excedida: {sizeLabel}",placeholder:"Selecione",readOnly:"Somente leitura",removed:"Removido",storageLabel:"Volume"}}),...{code:"pt-BR",dateFnsLocale:mre,Pagination:{pageSize:"Itens por página: ${pageSize}",total:"Total de páginas: ${total}",jumpTo:"Ir para",page:" página"},Modal:{confirm:"Confirmar",cancel:"Cancelar"},Tabs:{more:"Mais"},TimePicker:{placeholder:{time:"Selecione o horário",timeRange:"Selecione o intervalo de horários"},begin:"Hora inicial",end:"Hora final",hour:``,minute:``,second:``,AM:`AM`,PM:`PM`},DatePicker:{placeholder:{date:"Selecione a data",dateTime:"Selecione a data e a hora",dateRange:["Data inicial","Data final"],dateTimeRange:["Data inicial","Data final"],monthRange:["Mês inicial","Mês final"]},presets:"Predefinições",footer:{confirm:"Confirmar",cancel:"Cancelar"},selectDate:"Selecionar data",selectTime:"Selecionar horário",year:"ano",month:"mês",day:"dia",monthText:"${month} de ${year}",months:{1:"Jan",2:"Fev",3:"Mar",4:"Abr",5:"Mai",6:"Jun",7:"Jul",8:"Ago",9:"Set",10:"Out",11:"Nov",12:"Dez"},fullMonths:{1:"Janeiro",2:"Fevereiro",3:"Março",4:"Abril",5:"Maio",6:"Junho",7:"Julho",8:"Agosto",9:"Setembro",10:"Outubro",11:"Novembro",12:"Dezembro"},weeks:{Mon:"Seg",Tue:"Ter",Wed:"Qua",Thu:"Qui",Fri:"Sex",Sat:"Sáb",Sun:"Dom"},localeFormatToken:{FORMAT_SWITCH_DATE:"dd/MM/yyyy"}},Popconfirm:{confirm:"Confirmar",cancel:"Cancelar"},Navigation:{collapseText:"Recolher barra lateral",expandText:"Expandir barra lateral"},Table:{emptyText:"Sem resultados",pageText:"Mostrando ${currentStart} a ${currentEnd} de ${total}",descend:"Clique para ordenar em ordem decrescente",ascend:"Clique para ordenar em ordem crescente",cancelSort:"Cancelar ordenação"},Select:{emptyText:"Sem resultados",createText:"Criar"},Tree:{emptyText:"Sem resultados",searchPlaceholder:"Pesquisar"},Cascader:{emptyText:"Sem resultados"},List:{emptyText:"Sem resultados"},Calendar:{allDay:"Dia inteiro",AM:"${time} AM",PM:"${time} PM",datestring:``,remaining:"mais ${remained}"},Upload:{mainText:"Clique para enviar o arquivo ou arraste-o até aqui",illegalTips:"Este tipo de arquivo não é suportado",legalTips:"Solte para iniciar o envio",retry:"Tentar novamente",replace:"Substituir arquivo",clear:"Limpar",selectedFiles:"Arquivos selecionados",illegalSize:"Tamanho de arquivo inválido",fail:"Falha no envio"},TreeSelect:{searchPlaceholder:"Pesquisar"},Typography:{copy:"Copiar",copied:"Copiado",expand:"Expandir",collapse:"Recolher"},Transfer:{emptyLeft:"Sem dados",emptySearch:"Nenhum resultado de pesquisa",emptyRight:"Sem conteúdo, selecione itens à esquerda",placeholder:"Pesquisar",clear:"Limpar",selectAll:"Selecionar tudo",clearSelectAll:"Desmarcar tudo",total:"Total de itens: ${total}",selected:"Itens selecionados: ${total}"},Form:{optional:"(opcional)"},Image:{preview:"Visualizar",loading:"Carregando",loadError:"Falha ao carregar",prevTip:"Anterior",nextTip:"Avançar",zoomInTip:"Ampliar",zoomOutTip:"Reduzir",rotateTip:"Girar",downloadTip:"Baixar",adaptiveTip:"Ajustar à página",originTip:"Tamanho original"},Chat:{deleteConfirm:"Tem certeza de que deseja excluir esta sessão?",clearContext:"Contexto limpo",copySuccess:"Copiado com sucesso.",stop:"Parar",copy:"Copiar",copied:"Copiado",dropAreaText:"Solte o arquivo aqui"}}}},OQ='], ['var ui=[`zh-cn`,`en`,`ja`,`de`,`es`,`fr`,`it`,`ko`,`ru`,`zh-tw`]', 'ni.default.locale({"name":"pt-br","weekdays":["domingo","segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado"],"weekdaysShort":["dom","seg","ter","qua","qui","sex","sáb"],"weekdaysMin":["do","se","te","qu","qi","se","sá"],"months":["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"],"monthsShort":["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"],"weekStart":0,"formats":{"LT":"HH:mm","LTS":"HH:mm:ss","L":"DD/MM/YYYY","LL":"D [de] MMMM [de] YYYY","LLL":"D [de] MMMM [de] YYYY [às] HH:mm","LLLL":"dddd, D [de] MMMM [de] YYYY [às] HH:mm"},"relativeTime":{"future":"em %s","past":"há %s","s":"alguns segundos","m":"um minuto","mm":"%d minutos","h":"uma hora","hh":"%d horas","d":"um dia","dd":"%d dias","M":"um mês","MM":"%d meses","y":"um ano","yy":"%d anos"}},null,true);li["pt-br"]={"calendar":{"lastDay":"[Ontem às] LT","sameDay":"[Hoje às] LT","nextDay":"[Amanhã às] LT","lastWeek":"L LT","nextWeek":"L LT","sameElse":"L LT"},"formats":{"twentyFourHour":{"LT":"HH:mm","LTS":"HH:mm:ss","LL":"D [de] MMMM [de] YYYY","LLL":"D [de] MMMM [de] YYYY HH:mm","LLLL":"dddd, D [de] MMMM [de] YYYY HH:mm","ll":"D [de] MMM [de] YYYY","lll":"D [de] MMM [de] YYYY HH:mm","llll":"ddd, D [de] MMM [de] YYYY HH:mm"},"twelveHour":{"LT":"h:mm A","LTS":"h:mm:ss A","LL":"D [de] MMMM [de] YYYY","LLL":"D [de] MMMM [de] YYYY h:mm A","LLLL":"dddd, D [de] MMMM [de] YYYY h:mm A","ll":"D [de] MMM [de] YYYY","lll":"D [de] MMM [de] YYYY h:mm A","llll":"ddd, D [de] MMM [de] YYYY h:mm A"}}};var ui=[`zh-cn`,`en`,`ja`,`de`,`es`,`fr`,`it`,`ko`,`ru`,`zh-tw`,`pt-br`]']]}, 'assets/MyAccount-rf8AwaEs.js': {'before': '208bb678dde30c959edeebd5fafd65f89df5e4ff6974cc3da81cd96783c2711b', 'after': '24c1ae3afc92e2c7be399e9effd09e8b9f8bee9a6e9e70273a2eb7b8f7cab00a', 'patches': [['{label:`Italiano`,value:j.it_IT}],Vt=', '{label:`Italiano`,value:j.it_IT},{label:`Português (Brasil)`,value:j.pt_BR}],Vt=']]}}
EXPECTED = ['apps/account.json', 'apps/app-center.json', 'apps/assistance.json', 'apps/backup-and-sync.json', 'apps/file-manager-setting.json', 'apps/file-manager.json', 'apps/log.json', 'apps/resource-monitor.json', 'apps/setting.json', 'apps/storage.json', 'dicts/country.json', 'dicts/timezone.json', 'os.json', 'pages/app-auth.json', 'pages/login.json', 'pages/system.json']
MAX_JSON = 5 * 1024 * 1024
TOKEN = re.compile(r"\$?\{\{\s*[\w.:-]+\s*\}\}|\$?\{\s*[\w.:-]+\s*\}|%(?:\d+\$)?[sdif]|%\([\w.:-]+\)[sdif]")
TAG = re.compile(r"</?[A-Za-z][\w:.-]*(?:\s+[^<>]*?)?\s*/?>")
ICU = re.compile(r"\{\s*([\w.-]+)\s*,\s*(plural|selectordinal|select|number|date|time)\b")
BRANCH = re.compile(r"(?<![\w.])(?:=\d+|zero|one|two|few|many|other|true|false|skip|overwrite|keep_both|connect|disconnect|folder)\s*\{")
def sha(data):
    return hashlib.sha256(data).hexdigest()
def die(msg):
    raise RuntimeError(msg)
def safe_root(root):
    root=Path(root).resolve()
    if not (root/"assets").is_dir() or not (root/"locales/en-US").is_dir():
        die("Diretório inválido: esperado assets/ e locales/en-US/")
    return root
def json_load(raw):
    if len(raw)>MAX_JSON:die("JSON maior que 5 MB")
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:die("Chave duplicada: "+k)
            out[k]=v
        return out
    def bad_constant(value):die("Constante JSON inválida: "+value)
    return json.loads(raw.decode("utf-8-sig"),object_pairs_hook=pairs,parse_constant=bad_constant)
def canon_json(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")
COMPOUND = re.compile(r"\{\s*([\w.-]+)\s*,\s*(plural|selectordinal|select)\s*,")
SELECTOR = re.compile(r"(?:=[+-]?\d+(?:\.\d+)?|[\w.-]+)\s*\{")
OFFSET = re.compile(r"offset\s*:\s*([+-]?\d+(?:\.\d+)?)")
FORMATTED = re.compile(r"\{\s*([\w.-]+)\s*,\s*(number|date|time)\b[^{}]*\}")
def brace_end(s,start):
    depth=0
    for i in range(start,len(s)):
        if s[i]=="{":depth+=1
        elif s[i]=="}":
            depth-=1
            if depth==0:return i+1
    return None
def parse_compound(s,match,pound=False):
    end=brace_end(s,match.start())
    if end is None:return None
    i=match.end()
    while i<end-1 and s[i].isspace():i+=1
    offset=None
    off=OFFSET.match(s,i)
    if off:
        offset=off.group(1);i=off.end()
    branches=[]
    selectors=set()
    while i<end-1:
        while i<end-1 and s[i].isspace():i+=1
        if i==end-1:break
        sel=SELECTOR.match(s,i)
        if not sel:return None
        name=sel.group().split("{",1)[0].strip()
        if name in selectors:return None
        selectors.add(name)
        start=sel.end()-1
        body_end=brace_end(s,start)
        if body_end is None or body_end>end-1:return None
        body=s[start+1:body_end-1]
        branches.append((name,icu_sign(body,pound or match.group(2)!="select")))
        i=body_end
    if i!=end-1 or not branches:return None
    # Preserve selectors, hierarchy and interpolation; branch text itself is translatable.
    return end,(match.group(1),match.group(2),offset,tuple(sorted(branches,key=lambda x:x[0])))
def icu_sign(s,pound=False):
    cursor=0
    plain=[]
    compounds=[]
    while True:
        m=COMPOUND.search(s,cursor)
        if not m:
            plain.append(s[cursor:]);break
        parsed=parse_compound(s,m,pound)
        if parsed is None:
            # Fail closed: a malformed ICU expression must be kept byte-for-byte.
            plain.append(s[cursor:m.start()])
            compounds.append(("INVALID",s[m.start():]))
            cursor=len(s);break
        end,shape=parsed
        plain.append(s[cursor:m.start()])
        compounds.append(shape)
        cursor=end
    tokens=collections.Counter(t for fragment in plain for t in TOKEN.findall(fragment))
    formatted=collections.Counter(m.group() for fragment in plain for m in FORMATTED.finditer(fragment))
    tags=tuple(t for fragment in plain for t in TAG.findall(fragment))
    return (tokens,formatted,tags,tuple(compounds),
            sum(f.count("{") for f in plain),
            sum(f.count("}") for f in plain),
            sum(f.count("#") for f in plain) if pound else None)
def signature(s):
    return icu_sign(s)
def validate(orig,translated,path,problems,counts,repair):
    if type(orig)!=type(translated):
        die("Tipo JSON divergente: "+path)
    if isinstance(orig,dict):
        if set(orig)!=set(translated):
            die("Chaves divergentes em "+path+" | ausentes: "+str(sorted(set(orig)-set(translated))[:8])+" | extras: "+str(sorted(set(translated)-set(orig))[:8]))
        return {k:validate(orig[k],translated[k],path+"."+k,problems,counts,repair) for k in orig}
    if isinstance(orig,list):
        if len(orig)!=len(translated):die("Tamanho da lista divergente: "+path)
        return [validate(a,b,path+"."+str(i),problems,counts,repair) for i,(a,b) in enumerate(zip(orig,translated))]
    if isinstance(orig,str):
        counts["strings"]+=1
        invalid=signature(orig)!=signature(translated) or (orig.strip() and not translated.strip())
        if invalid:
            problems.append(path)
            if repair:translated=orig;counts["repaired"]+=1
        counts["changed"]+=orig!=translated
        return translated
    if orig!=translated:die("Valor não textual alterado: "+path)
    return translated

def locate_archive(source, rels):
    """Read only expected JSON members, never extract arbitrary paths."""
    source=Path(source)
    if source.is_dir():
        members=[p for p in source.rglob("*.json") if p.is_file() and not p.is_symlink()]
        names=[p.relative_to(source).as_posix() for p in members]
        def read(i):
            if members[i].stat().st_size>MAX_JSON:die("Arquivo excede o limite")
            return members[i].read_bytes()
        archive=None
    elif zipfile.is_zipfile(source):
        archive=zipfile.ZipFile(source)
        members=[m for m in archive.infolist() if not m.is_dir() and m.filename.lower().endswith(".json")]
        names=[m.filename for m in members]
        def read(i):
            if members[i].file_size>MAX_JSON:die("Arquivo excede o limite")
            return archive.read(members[i])
    elif tarfile.is_tarfile(source):
        archive=tarfile.open(source,"r:*")
        members=[m for m in archive.getmembers() if m.isfile() and m.name.lower().endswith(".json")]
        names=[m.name for m in members]
        def read(i):
            if members[i].size>MAX_JSON:die("Arquivo excede o limite")
            with archive.extractfile(members[i]) as f:return f.read(MAX_JSON+1)
    else:die("Informe uma pasta pt-BR, um ZIP ou um tar.gz válido")
    try:
        result={}
        for rel in rels:
            matches=[]
            for i,n in enumerate(names):
                p=PurePosixPath(n.replace("\\","/"))
                if p.is_absolute() or ".." in p.parts:continue
                relparts=PurePosixPath(rel).parts
                if p.parts[-len(relparts):]==relparts:matches.append(i)
            # Prefer the explicitly named pt-BR tree over another language in an archive.
            preferred=[i for i in matches if "pt-BR" in PurePosixPath(names[i].replace("\\","/")).parts]
            if preferred:matches=preferred
            if len(matches)!=1:die("Esperado um único "+rel+"; encontrado(s): "+str(len(matches)))
            result[rel]=json_load(read(matches[0]))
        return result
    finally:
        if archive:archive.close()
def validate_source(root,source,repair):
    english=root/"locales/en-US"
    rels=sorted(p.relative_to(english).as_posix() for p in english.rglob("*.json") if p.is_file())
    if rels!=EXPECTED:die("A estrutura do idioma inglês não corresponde à versão analisada; interrompido.")
    translated=locate_archive(source,rels)
    counts=collections.Counter()
    problems=[]
    out={}
    for rel in rels:
        original=json_load((english/rel).read_bytes())
        out[rel]=canon_json(validate(original,translated[rel],rel,problems,counts,repair))
    print(f"JSON: {len(rels)} arquivos; {counts['strings']} textos; {counts['changed']} diferentes do inglês; {counts['repaired']} restaurados ao original.")
    if problems:
        print(f"AVISO: {len(problems)} textos com variáveis, tags, plural ou conteúdo vazio incompatível.")
        for x in problems[:25]:print("  -",x)
        if len(problems)>25:print("  ...")
        if not repair:die("Corrija as entradas ou use --repair para preservar os originais nessas chaves.")
    if not counts["changed"]:die("Nenhum texto traduzido foi detectado.")
    return out
def make_patch(root):
    patched={}
    for rel,spec in MANIFEST.items():
        path=root/rel
        if not path.is_file() or path.is_symlink():die("Arquivo ausente ou link simbólico: "+rel)
        original=path.read_bytes()
        if sha(original)!=spec["before"]:
            if sha(original)==spec["after"]:die("Patch já aplicado: "+rel+". Use --restore se precisar reinstalar.")
            die("Versão não reconhecida: "+rel+". Nenhuma alteração aplicada.")
        txt=original.decode("utf-8")
        for old,new in spec["patches"]:
            if txt.count(old)!=1:die("Âncora inválida: "+rel)
            txt=txt.replace(old,new,1)
        data=txt.encode("utf-8")
        if sha(data)!=spec["after"]:die("Falha na verificação do patch: "+rel)
        patched[rel]=data
        print("Verificado:",rel)
    return patched
def atomic_write(path,data,mode=0o644,owner=None):
    fd,tmpname=tempfile.mkstemp(prefix=".fygo-ptbr-",dir=path.parent)
    tmp=Path(tmpname)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,mode)
        if owner is not None and hasattr(os,"chown"):os.chown(tmp,*owner)
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
def restore_file(dst,original):
    st=original.stat()
    atomic_write(dst,original.read_bytes(),stat.S_IMODE(st.st_mode),(st.st_uid,st.st_gid))
def check_files(loc,expected):
    if not loc.is_dir() or loc.is_symlink():return False
    actual={p.relative_to(loc).as_posix():sha(p.read_bytes()) for p in loc.rglob("*") if p.is_file() and not p.is_symlink()}
    return actual==expected and not any(p.is_symlink() for p in loc.rglob("*"))
def install(root,locale,patched,backup_base):
    loc=root/"locales/pt-BR"
    if loc.exists() or loc.is_symlink():die("locales/pt-BR já existe. Faça backup e mova-o para fora da web antes de instalar.")
    backup_base.mkdir(mode=0o700,parents=True,exist_ok=True)
    if backup_base.is_symlink() or root in backup_base.resolve().parents or backup_base.resolve()==root:die("Backup deve ficar fora da árvore web.")
    backup=Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime("fygo-%Y%m%d-%H%M%S-"),dir=backup_base))
    os.chmod(backup,0o700)
    meta={"root":str(root),"locale":{rel:sha(data) for rel,data in locale.items()},"assets":{rel:{"before":spec["before"],"after":spec["after"]} for rel,spec in MANIFEST.items()}}
    for rel in patched:
        dst=backup/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/rel,dst)
        if sha(dst.read_bytes())!=MANIFEST[rel]["before"]:die("Falha no backup: "+rel)
    (backup/"manifest.json").write_bytes(canon_json(meta))
    stage=Path(tempfile.mkdtemp(prefix=".fygo-ptbr-",dir=root/"locales"))
    os.chmod(stage,0o755)
    applied=[]
    locale_moved=False
    try:
        for rel,data in locale.items():
            p=stage/rel;p.parent.mkdir(mode=0o755,parents=True,exist_ok=True);p.write_bytes(data);p.chmod(0o644)
        if loc.exists():die("Diretório pt-BR apareceu durante a operação.")
        os.rename(stage,loc);locale_moved=True
        for rel,data in patched.items():
            path=root/rel
            if sha(path.read_bytes())!=MANIFEST[rel]["before"]:die("Arquivo mudou durante a instalação: "+rel)
            st=path.stat()
            atomic_write(path,data,stat.S_IMODE(st.st_mode),(st.st_uid,st.st_gid));applied.append(rel)
        for rel in applied:
            if sha((root/rel).read_bytes())!=MANIFEST[rel]["after"]:die("Verificação pós-instalação falhou: "+rel)
        if not check_files(loc,meta["locale"]):die("Verificação dos JSON falhou")
    except BaseException:
        for rel in reversed(applied):restore_file(root/rel,backup/rel)
        if locale_moved and loc.is_dir():shutil.rmtree(loc)
        print("Falha durante instalação: alterações revertidas. Backup:",backup,file=sys.stderr)
        raise
    finally:
        if stage.exists():shutil.rmtree(stage)
    print("\nPT-BR instalado na interface pessoal.")
    print("Backup:",backup)
    print("Atualize a página com Ctrl+F5. Vá a My Account > Language & Time e selecione Português (Brasil).")
    print("Para reverter, selecione English antes e execute:")
    print("sudo python3",Path(__file__).name,"--restore",backup)
def restore(root,backup):
    backup=Path(backup).resolve();meta=json_load((backup/"manifest.json").read_bytes())
    if meta["root"]!=str(root):die("Backup pertence a outro diretório.")
    # Do not overwrite files belonging to a newer firmware.
    for rel,spec in MANIFEST.items():
        if meta["assets"].get(rel)!={"before":spec["before"],"after":spec["after"]}:die("Manifesto de backup incompatível.")
        if sha((backup/rel).read_bytes())!=spec["before"]:die("Backup corrompido: "+rel)
        if sha((root/rel).read_bytes())!=spec["after"]:die("Arquivo instalado foi alterado: "+rel+". Não restaurado para proteger uma possível atualização.")
    loc=root/"locales/pt-BR"
    if not check_files(loc,meta["locale"]):die("Dicionário PT-BR foi modificado. Faça cópia e confira antes de reverter.")
    # The original asset may be restored one at a time; the verified backup remains available.
    for rel in MANIFEST:restore_file(root/rel,backup/rel)
    shutil.rmtree(loc)
    print("Arquivos originais restaurados. Faça Ctrl+F5 e, se necessário, apague o cookie language do FygoOS.")
def main():
    parser=argparse.ArgumentParser(description="Instalador experimental da interface pessoal FygoOS PT-BR.")
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check",metavar="ZIP_OU_PASTA",help="verifica sem alterar")
    modes.add_argument("--install",metavar="ZIP_OU_PASTA",help="instala após validar e fazer backup")
    modes.add_argument("--restore",metavar="BACKUP",help="restaura arquivos da versão reconhecida")
    parser.add_argument("--repair",action="store_true",help="preserva o inglês em textos com placeholders inválidos")
    parser.add_argument("--root",default="/usr/trim/www",help="raiz do frontend (para testes)")
    parser.add_argument("--backup-dir",default="/root/fygo-ptbr-backups")
    args=parser.parse_args()
    root=safe_root(args.root)
    if (args.install or args.restore) and os.geteuid()!=0 and str(root)=="/usr/trim/www":
        die("Execute com sudo.")
    if args.restore:
        restore(root,args.restore);return
    locale=validate_source(root,args.install or args.check,args.repair)
    patch=make_patch(root)
    if (root/"locales/pt-BR").exists():die("pt-BR já existe. Não será sobrescrito.")
    if args.check:
        print("VERIFICAÇÃO OK. Nenhum arquivo foi modificado.");return
    install(root,locale,patch,Path(args.backup_dir).resolve())
if __name__=="__main__":
    try:main()
    except (Exception,KeyboardInterrupt) as exc:
        print("ERRO:",exc,file=sys.stderr);sys.exit(1)
