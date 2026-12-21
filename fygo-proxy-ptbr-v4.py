#!/usr/bin/env python3
"""Experimental, LAN-only FygoOS PT-BR HTTP reverse proxy v4 (experimental app catalog translation).
No changes are made to /usr/trim/www, the original nginx or its service.
Uses only the Python standard library. WebSocket upgrades are relayed as bytes.
"""
import argparse
import gzip
import io
import http.client
import http.server
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import re
import select
import socket
import sys
import time
import urllib.parse
import zlib

HOP={"connection","proxy-connection","keep-alive","te","trailer","transfer-encoding","upgrade","proxy-authorization","proxy-authenticate"}
HOST_PATTERN=re.compile(r"^[A-Za-z0-9.\-]+(?::[0-9]{1,5})?$")
CHUNK=65536

def tokens(headers):
    return {x.strip().lower() for x in (headers.get("Connection","") or "").split(",") if x.strip()}

def say(message):
    print(message,flush=True)

def get_installer(path):
    spec=importlib.util.spec_from_file_location("fygo_ptbr_installer",str(path))
    if spec is None or spec.loader is None:raise RuntimeError("Instalador v2 não encontrado.")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# Localize app metadata returned by the desktop API, only for the PT-BR UI.
DESKTOP_APPS = {
    "trim.account":"account", "trim.ai":"ai",
    "trim.file-manager.administrators":"allFileManager",
    "trim.app-center":"appStore", "trim.assistance":"assistance",
    "trim.backup-and-sync":"backupAndSync", "trim.docker":"docker",
    "trim.download-center":"downloadCenter",
    "trim.file-manager":"fileManager",
    "trim.file-manager.setting":"fileManagerSetting",
    "trim.log-center":"logCenter", "trim.media":"mediaCenter",
    "trim.photos":"photos", "trim.photos.main":"photos", "trim.file-manager.trash":"recycleBin",
    "trim.resource-manager":"resourceManager", "trim.setting":"setting",
    "trim.snapshots":"snapshots", "trim_core":"system", "trim.vm":"vm",
}

def patch_desktop(patch, locale, root):
    rel="assets/index-BRdeLagq.js"
    js=patch[rel].decode("utf-8")
    translations=json.loads(locale["os.json"])["app"]
    # Accept known built-in labels from the original dictionaries, so old
    # default names can also be localized. Leave other custom names intact.
    defaults={key:set() for key in DESKTOP_APPS.values()}
    for path in sorted((root/"locales").glob("*/os.json")):
        if path.parent.name=="pt-BR":
            continue
        try:
            original=json.loads(path.read_text(encoding="utf-8")).get("app",{})
            for key in defaults:
                value=original.get(key)
                if isinstance(value,str):
                    defaults[key].add(value)
        except (OSError,ValueError,AttributeError):
            continue
    data={app:[translations[key], sorted(defaults[key])]
          for app,key in DESKTOP_APPS.items()}
    encoded=json.dumps(data,ensure_ascii=True,separators=(",",":"))
    helper="""var __fygoPtbrDesktopNames="""+encoded+""";function __fygoPtbrEntryLabel(e,t=e.title){if(dk.language!==`pt-BR`)return t;let n=e.entryName||e.appName;if(!Object.prototype.hasOwnProperty.call(__fygoPtbrDesktopNames,n))return t;let r=__fygoPtbrDesktopNames[n];return t===e.title||r[1].includes(t)?r[0]:t}"""
    replacements=[
        ("var TXe=e=>{let t={name:e.title,icon:",
         helper+"var TXe=e=>{let t={name:__fygoPtbrEntryLabel(e),icon:"),
        ("let{appName:a,realAppName:o}=E0(i);return{...t,itemType:lq.Entry,appName:a,",
         "let{appName:a,realAppName:o}=E0(i);return{...t,name:__fygoPtbrEntryLabel(i,t.name),itemType:lq.Entry,appName:a,"),
    ]
    for old,new in replacements:
        if js.count(old)!=1:
            raise RuntimeError("Âncora da tradução da área de trabalho não reconhecida.")
        js=js.replace(old,new,1)
    patch[rel]=js.encode("utf-8")
    say(f"Área de trabalho: tradução de {len(data)} identificadores de aplicativos nativos.")

def patch_language_persistence(patch):
    # Keep the chosen language scoped to the proxy's browser origin.
    # Cookie behavior is retained for compatibility with the original UI.
    rel="assets/index-BRdeLagq.js"
    js=patch[rel].decode("utf-8")
    old='B_e={lookupCookie:`language`,caches:[`cookie`],cookieMinutes:1440*365}'
    new=('B_e={lookupCookie:`language`,lookupLocalStorage:`fygo-ptbr-language`,'
         'order:[`localStorage`,`querystring`,`cookie`,`sessionStorage`,`navigator`,`htmlTag`],'
         'caches:[`localStorage`,`cookie`],cookieMinutes:1440*365}')
    if js.count(old)!=1:
        raise RuntimeError("Âncora da preferência de idioma não reconhecida.")
    patch[rel]=js.replace(old,new,1).encode("utf-8")
    say("Idioma: preferência local persistente habilitada.")


# Store localization is limited to the exact, read-only catalog endpoints
# observed in the FygoOS UI. Internal identifiers, install metadata, links,
# category keys, application brands and unknown/upstream-changed text stay intact.
CATALOG_BASE = "/app-center/v2/config/base-data"
CATALOG_LIST = "/app-center/v1/app/list"
CATALOG_DETAIL = "/app-center/v1/app/detail"
CATALOG_PATHS = {CATALOG_BASE, CATALOG_LIST, CATALOG_DETAIL}
CATALOG_MAX_WIRE = 2 * 1024 * 1024
CATALOG_MAX_JSON = 8 * 1024 * 1024
CATALOG_LABELS = {
    "Audio & Video Entertainment": ("Entertainment", "Entretenimento"),
    "Photography & Video": ("Photography & Video", "Fotografia e vídeo"),
    "Download": ("Download", "Downloads"),
    "Backup Sync": ("Backup & Sync", "Backup e sincronização"),
    "Development Tools": ("Development Tools", "Ferramentas de desenvolvimento"),
    "Practical Efficiency": ("Productivity", "Produtividade"),
    "Lifestyle": ("Lifestyle", "Estilo de vida"),
    "Games": ("Games", "Jogos"),
    "Drive": ("Drivers", "Drivers"),
    "AI": ("AI", "IA"),
}
CATALOG_SOURCES = {
    "official": ("Official", "Oficial"),
    "thirdparty": ("Community", "Comunidade"),
}
CATALOG_NAMES = {'trim.fileversion': ('File Versioning', 'Versionamento de arquivos'),
 'trim.snapshots': ('File Snapshot', 'Instantâneos de arquivos'),
 'trim.docs': ('Office Documents', 'Documentos de escritório'),
 'trim.photos': ('Photos', 'Fotos'),
 'trim.preview': ('Preview', 'Visualização'),
 'trim.text-editor': ('Text Editor', 'Editor de texto'),
 'trim.security': ('Security Center', 'Central de segurança'),
 'trim.vm': ('Virtual Machine', 'Máquina virtual')}
CATALOG_DESCRIPTIONS = {'trim.fileversion': ('File Versioning management keeps historical versions for personal and team files, with '
                      'browsing, restore, copy, and retention policy controls.',
                      'O gerenciamento de versões de arquivos mantém o histórico de arquivos pessoais e de equipe, '
                      'permitindo consultar, restaurar, copiar e controlar as políticas de retenção.'),
 'trim.snapshots': ('Snapshots record the state of stored data at a specific point in time and support fast '
                    'restoration, reducing the risk of data loss caused by accidental deletion, viruses, and other '
                    'unexpected events.<br/>1. Built on the snapshot capabilities of Btrfs and ZFS file systems, with '
                    'low space usage and fast restoration.<br/>2. Supports manual creation and scheduled automatic '
                    'creation of snapshots. You can customize the retention policy to avoid running out of storage '
                    'space.<br/>3. Supports restoring an entire volume or restoring selected files by copying them, '
                    'flexibly meeting different needs.',
                    'Os instantâneos registram o estado dos dados armazenados em um momento específico e permitem uma '
                    'restauração rápida, reduzindo o risco de perda de dados causada por exclusão acidental, vírus e '
                    'outros imprevistos.<br/>1. Baseado na capacidade de criação de instantâneos dos sistemas de '
                    'arquivos Btrfs e ZFS, ocupa pouco espaço e permite uma restauração rápida.<br/>2. Permite criar '
                    'instantâneos manualmente ou de forma automática e agendada. Você pode personalizar a política de '
                    'retenção para evitar a falta de espaço de armazenamento.<br/>3. Permite restaurar um volume '
                    'inteiro ou recuperar arquivos específicos copiando-os, atendendo com flexibilidade a diferentes '
                    'necessidades.'),
 'trim.ai-runtime-amd-vitisai': ('The runtime environment required to run Fygo AI models on AMD NPUs.',
                                 'Ambiente de execução necessário para rodar os modelos de IA do Fygo em NPUs AMD.'),
 'trim.ai-runtime-amd-migraphx': ('The runtime environment required to run Fygo AI models on AMD devices.',
                                  'Ambiente de execução necessário para rodar os modelos de IA do Fygo em dispositivos '
                                  'AMD.'),
 'trim.seek': ('Fygo Seek is a local media asset management and review platform for teams.<br><br>1. Local Storage: '
               'Manage assets locally on your NAS. Expand storage with your hardware without being limited by cloud '
               'capacity, and keep your media secure and available.<br>2. Professional Asset Management: Preview a '
               'wide range of media formats, including videos using professional codecs. Organize assets with tags, '
               'statuses, ratings, and custom layouts, with support for folders and multiple versions.<br>3. '
               'Intelligent Search: Use filters, Collections, and AI Search to find assets quickly. Search by visual '
               'descriptions, tags, statuses, and other criteria even when you do not remember the file name.<br>4. '
               'Team Collaboration: Give each team member an independent account. Multiple people can access, preview, '
               'filter, and collaborate on assets at the same time, reducing repeated file transfers.<br>5. '
               'Frame-Accurate Review and Comments: Add text comments, Anchored Comments, Drawing Annotations, '
               'Timecode comments, and Time Range comments. Feedback syncs in real time and can be exported for '
               'delivery.<br>6. Review and Delivery with Share Links: Share files from different folders with external '
               'reviewers through Share Links. Configure download, commenting, and version visibility permissions for '
               'secure delivery.<br><br><strong>Each device includes a 30-day trial when Fygo Seek is installed for '
               'the first time. After the trial, choose the Pro, Team, Business, or Enterprise plan that fits your '
               "team. See <a href='https://fygonas.com/seek-price' target='_blank'>Plans and Pricing</a> for "
               'details.</strong>',
               'O Fygo Seek é uma plataforma local de gerenciamento e revisão de arquivos de mídia para '
               'equipes.<br><br>1. Armazenamento local: gerencie seus arquivos diretamente no NAS. Expanda o '
               'armazenamento com seu próprio hardware, sem depender da capacidade da nuvem, e mantenha a mídia segura '
               'e disponível.<br>2. Gerenciamento profissional de mídia: visualize diversos formatos, incluindo vídeos '
               'com codecs profissionais. Organize os arquivos com etiquetas, estados, avaliações e layouts '
               'personalizados, com suporte a pastas e múltiplas versões.<br>3. Pesquisa inteligente: encontre '
               'arquivos rapidamente usando filtros, coleções e pesquisa por IA. Pesquise por descrições visuais, '
               'etiquetas, estados e outros critérios, mesmo quando não lembrar o nome do arquivo.<br>4. Colaboração '
               'em equipe: atribua uma conta independente a cada membro. Várias pessoas podem acessar, visualizar, '
               'filtrar e colaborar nos arquivos simultaneamente, reduzindo transferências repetidas.<br>5. Revisão '
               'com precisão de quadro e comentários: adicione comentários de texto, comentários ancorados, anotações '
               'em desenhos, comentários por código de tempo e por intervalo de tempo. O feedback é sincronizado em '
               'tempo real e pode ser exportado para entrega.<br>6. Revisão e entrega por links de compartilhamento: '
               'compartilhe arquivos de pastas diferentes com revisores externos por meio de links de '
               'compartilhamento. Configure permissões de download, comentários e visibilidade de versões para uma '
               'entrega segura.<br><br><strong>Cada dispositivo inclui um período de teste de 30 dias na primeira '
               'instalação do Fygo Seek. Após o teste, escolha o plano Pro, Team, Business ou Enterprise mais adequado '
               "à sua equipe. Consulte <a href='https://fygonas.com/seek-price' target='_blank'>Planos e preços</a> "
               'para mais detalhes.</strong>'),
 'trim.sync_server': ('Official software from FygoOS, designed to boost your productivity.</br>Flexible Sync Modes: '
                      'Supports Two-way Sync, Upload Only, and Download Only to meet all your professional '
                      'needs.</br>On-Demand Sync: Access your files without taking up local storage, effectively '
                      'saving disk space on your PC.',
                      'Software oficial do FygoOS, desenvolvido para aumentar sua produtividade.</br>Modos de '
                      'sincronização flexíveis: oferece sincronização bidirecional, somente envio e somente download '
                      'para atender às suas necessidades profissionais.</br>Sincronização sob demanda: acesse seus '
                      'arquivos sem ocupar armazenamento local, economizando espaço em disco no seu computador.'),
 'trim.media': ('Officially from Fygo. Building your ultimate home cinema with the perfect Poster Wall has never been '
                'easier.<br/> · Bring together videos from your NAS, cloud storage, and remote devices. They are '
                'automatically categorized and organized, so filters and search make it easy to find what to '
                'watch.<br/> · Automatic scraping reaches a 99% movie matching rate, eliminating the need to rename '
                'files manually. It recognizes local NFO files and posters, and downloads subtitles '
                'automatically.<br/> · Watch across mobile, TV, and web. Enjoy smooth 4K and Dolby playback, including '
                'original Blu-ray disc images, with intelligent tuning of GPU transcoding parameters.<br/> · Supports '
                'two login methods: a Fygo TV standalone account and one-click login with a NAS account, making '
                'sharing with family and friends easy and secure.',
                'Aplicativo oficial do Fygo. Nunca foi tão fácil montar seu cinema em casa ideal com uma parede de '
                'pôsteres perfeita.<br/> · Reúna vídeos do seu NAS, armazenamento em nuvem e dispositivos remotos. '
                'Eles são categorizados e organizados automaticamente; os filtros e a pesquisa facilitam encontrar o '
                'que assistir.<br/> · A busca automática de metadados atinge uma taxa de correspondência de filmes de '
                '99%, eliminando a necessidade de renomear arquivos manualmente. Reconhece arquivos NFO e pôsteres '
                'locais e baixa legendas automaticamente.<br/> · Assista pelo celular, pela TV ou pela web. Desfrute '
                'de reprodução fluida em 4K e Dolby, incluindo imagens originais de discos Blu-ray, com ajuste '
                'inteligente dos parâmetros de transcodificação por GPU.<br/> · Oferece dois métodos de login: uma '
                'conta independente do Fygo TV ou login em um clique com uma conta do NAS, facilitando o '
                'compartilhamento seguro com familiares e amigos.'),
 'trim.iscsi': ('iSCSI is a TCP/IP-based protocol that provides remote block storage access. Use storage space as if '
                'it were a local disk.',
                'O iSCSI é um protocolo baseado em TCP/IP que permite acessar remotamente armazenamento em nível de '
                'bloco. Use o espaço de armazenamento como se fosse um disco local.'),
 'trim.docs': ('Office Documents is an online Office file preview and editing tool built on OnlyOffice. After '
               'installation, you can open Office files on your NAS directly in the Web [Files] app. It supports '
               'online preview and editing for common formats such as Word, Excel, and PPT, with a maximum file size '
               'of 500 MB per file.',
               'O aplicativo Documentos de escritório permite visualizar e editar arquivos do Office on-line e é '
               'baseado no OnlyOffice. Após a instalação, você pode abrir os arquivos do Office armazenados no NAS '
               'diretamente no aplicativo Arquivos da versão web. Oferece visualização e edição on-line de formatos '
               'comuns, como Word, Excel e PPT, com tamanho máximo de 500 MB por arquivo.'),
 'trim.photos': ('Official Fygo product, Photos album stores beautiful moments.<br>1. App photo backup, original photo '
                 'backup, supports preview of Live Photos and various RAW format photos;<br>2. Rich and flexible album '
                 'management, including tags, favorites, adding descriptions, rotation, download;<br>3. Adaptive photo '
                 'wall feature, timeline quick scrolling to specific moments;<br>4. Automatic aggregation of tags and '
                 'locations, supports fuzzy search to find photos;<br>5. Device user sharing, family sharing album '
                 'memories.',
                 'Produto oficial do Fygo, o álbum Fotos guarda momentos especiais.<br>1. Backup das fotos do '
                 'aplicativo e das fotos originais, com suporte à visualização de Live Photos e fotos em diversos '
                 'formatos RAW;<br>2. Gerenciamento completo e flexível de álbuns, incluindo etiquetas, favoritos, '
                 'descrições, rotação e download;<br>3. Painel de fotos adaptável, com navegação rápida pela linha do '
                 'tempo até momentos específicos;<br>4. Agrupamento automático de etiquetas e locais, com suporte à '
                 'pesquisa aproximada para encontrar fotos;<br>5. Compartilhamento entre usuários do dispositivo e '
                 'compartilhamento de memórias em álbuns familiares.'),
 'trim.preview': ('Preview is an app for quickly previewing files in multiple formats. After installation, select a '
                  'file in the web version of Files and press the spacebar to preview images, videos, PDFs, code, and '
                  'design files directly, without opening another app.',
                  'O aplicativo Visualização permite visualizar rapidamente arquivos em vários formatos. Após a '
                  'instalação, selecione um arquivo na versão web do gerenciador de arquivos e pressione a barra de '
                  'espaço para visualizar imagens, vídeos, PDFs, código e arquivos de design diretamente, sem abrir '
                  'outro aplicativo.'),
 'trim.text-editor': ('Text Editor is a tool for editing plain text files. Once installed, you can open text files in '
                      'formats such as txt, yml, log, html, js, md, and nfo from the Files app. It supports switching '
                      'code languages with corresponding syntax highlighting, and can be used from both Web and App.',
                      'O Editor de texto é uma ferramenta para editar arquivos de texto simples. Após a instalação, '
                      'você pode abrir arquivos nos formatos txt, yml, log, html, js, md e nfo no aplicativo Arquivos. '
                      'Permite alternar entre linguagens de programação com realce de sintaxe correspondente e pode '
                      'ser usado tanto na versão web quanto no aplicativo.'),
 'trim.security': ('This app is built to protect your NAS security. Powered by the open-source ClamAV engine, it '
                   'provides reliable virus scanning to help defend against malware threats. To run scans properly, '
                   'make sure your system has more than 1 GB of available memory.',
                   'Este aplicativo foi desenvolvido para proteger a segurança do seu NAS. Com o mecanismo de código '
                   'aberto ClamAV, oferece verificação de vírus para ajudar a proteger contra ameaças de malware. Para '
                   'executar as verificações corretamente, certifique-se de que o sistema tenha mais de 1 GB de '
                   'memória disponível.'),
 'trim.vm': ('Official Fygo product, easily deploy virtual machines with various operating systems.<br>1. Supports '
             'multiple operating systems including Windows, Linux, etc.;<br>2. Convenient snapshot management to '
             'protect virtual machine instances and data security;<br>3. Flexible choice between paravirtualization '
             'and full virtualization, compatible with most devices;<br>4. Hardware passthrough for virtual machines, '
             'experience near-native high performance and low latency.',
             'Produto oficial do Fygo, permite implantar máquinas virtuais com diversos sistemas operacionais de forma '
             'simples.<br>1. Suporta vários sistemas operacionais, incluindo Windows e Linux;<br>2. Gerenciamento '
             'prático de instantâneos para proteger as instâncias de máquinas virtuais e a segurança dos dados;<br>3. '
             'Escolha flexível entre paravirtualização e virtualização completa, compatível com a maioria dos '
             'dispositivos;<br>4. Atribuição direta de hardware às máquinas virtuais, com desempenho próximo ao nativo '
             'e baixa latência.')}


def catalog_target(method, path, headers):
    """An exact PT-BR GET, with no ranges or request body."""
    if method != "GET" or headers.get("Range") is not None or headers.get("Transfer-Encoding"):
        return None
    if headers.get("Content-Length") not in (None, "0"):
        return None
    u = urllib.parse.urlsplit(path)
    if u.path not in CATALOG_PATHS:
        return None
    try:
        q = urllib.parse.parse_qs(u.query, keep_blank_values=True,
                                  max_num_fields=64, encoding="utf-8", errors="strict")
    except (ValueError, UnicodeError):
        return None
    if q.get("language") != ["pt-BR"]:
        return None
    if u.path == CATALOG_DETAIL:
        keys = q.get("appName", [])
        if len(keys) != 1 or not keys[0]:
            return None
        return u.path, keys[0]
    return u.path, None


def catalog_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("JSON com chave duplicada")
        out[key] = value
    return out


def catalog_invalid_constant(_value):
    raise ValueError("Constante JSON inválida")


def catalog_replace(record, field, pair):
    if isinstance(record, dict) and pair is not None and record.get(field) == pair[0]:
        record[field] = pair[1]
        return pair[0] != pair[1]
    return False


def catalog_localize(target, data):
    """Return whether fields changed; never synthesize a catalog or change IDs."""
    if not isinstance(data, dict) or type(data.get("code")) is not int or data["code"] != 0:
        return False
    content = data.get("data")
    if not isinstance(content, dict):
        return False
    path, app_name = target
    changed = False
    if path == CATALOG_BASE:
        for group, mapping in (("tags", CATALOG_LABELS), ("sidebars", CATALOG_LABELS),
                               ("sources", CATALOG_SOURCES)):
            records = content.get(group)
            if not isinstance(records, list):
                continue
            for rec in records:
                if isinstance(rec, dict) and isinstance(rec.get("key"), str):
                    changed = catalog_replace(rec, "value", mapping.get(rec["key"])) or changed
    elif path == CATALOG_LIST:
        records = content.get("list")
        if not isinstance(records, list):
            return False
        for rec in records:
            if isinstance(rec, dict) and rec.get("source") == "official" and isinstance(rec.get("appName"), str):
                changed = catalog_replace(rec, "name", CATALOG_NAMES.get(rec["appName"])) or changed
    elif path == CATALOG_DETAIL:
        if content.get("source") != "official" or content.get("appName") != app_name:
            return False
        changed = catalog_replace(content, "name", CATALOG_NAMES.get(app_name))
        changed = catalog_replace(content.get("appDetail"), "desc",
                                  CATALOG_DESCRIPTIONS.get(app_name)) or changed
    return changed


def catalog_rewrite(target, wire, encoding):
    """Bounded gzip/identity decoding; malformed/new responses pass untouched."""
    if len(wire) > CATALOG_MAX_WIRE:
        return None
    try:
        if encoding in ("gzip", "x-gzip"):
            with gzip.GzipFile(fileobj=io.BytesIO(wire)) as f:
                raw = f.read(CATALOG_MAX_JSON + 1)
        elif not encoding or encoding == "identity":
            raw = wire
        else:
            return None
        if len(raw) > CATALOG_MAX_JSON:
            return None
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=catalog_pairs,
                          parse_constant=catalog_invalid_constant)
        if not catalog_localize(target, data):
            return None
        rewritten = json.dumps(data, ensure_ascii=False, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")
        return rewritten if len(rewritten) <= CATALOG_MAX_JSON else None
    except (ValueError, OSError, EOFError, UnicodeError, RecursionError, RuntimeError, zlib.error):
        return None


# Docker uses its own i18next/Tolgee configuration and independent locale tree.
# Keep its patch optional: a new or missing Docker build must not suspend the
# translated FygoOS desktop. The original Docker assets remain untouched.
DOCKER_INDEX = "apps/docker/assets/index-BCkU14oN.js"
DOCKER_EN = "apps/docker/locales/en-US/translation.json"
DOCKER_PT = "/apps/docker/locales/pt-BR/translation.json"
DOCKER_HASHES = {
    DOCKER_INDEX: "9b517f50de316384615fb4fa2f2e06e1067b69def3ff3d13c82a6a496f815dd4",
    DOCKER_EN: "c10af4efb15c0bc6d160b2a53db10ae76c36f11e2355424a89ba5964bd145f03",
}


def docker_digest(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def docker_signature(path):
    stat = path.stat()
    return (stat.st_ino, stat.st_size, stat.st_mtime_ns)


def docker_originals_ok(root, signatures):
    for relative, previous in signatures.items():
        path = root / relative
        try:
            current = docker_signature(path)
            if current != previous:
                if docker_digest(path.read_bytes()) != DOCKER_HASHES[relative]:
                    return False
                signatures[relative] = current
        except OSError:
            return False
    return True


def docker_validate_translation(original, translated):
    if isinstance(original, dict):
        if not isinstance(translated, dict) or original.keys() != translated.keys():
            raise ValueError("Chaves do dicionário Docker incompatíveis.")
        return sum(docker_validate_translation(original[key], translated[key]) for key in original)
    if not isinstance(translated, str) or not translated.strip():
        raise ValueError("Texto Docker vazio ou inválido.")
    placeholders = r"\{[^{}]+\}"
    if sorted(re.findall(placeholders, original)) != sorted(re.findall(placeholders, translated)):
        raise ValueError("Parâmetros do dicionário Docker incompatíveis.")
    return 1


def build_docker_patch(root):
    try:
        files = {}
        signatures = {}
        for relative, digest in DOCKER_HASHES.items():
            path = root / relative
            signatures[relative] = docker_signature(path)
            data = path.read_bytes()
            if docker_digest(data) != digest or docker_signature(path) != signatures[relative]:
                raise ValueError("Build Docker diferente da versão de referência.")
            files[relative] = data

        count = docker_validate_translation(json.loads(files[DOCKER_EN]), DOCKER_TRANSLATION)
        js = files[DOCKER_INDEX].decode("utf-8")
        common = json.dumps(DOCKER_COMMON, ensure_ascii=True, separators=(",", ":"))
        replacements = [
            ('e.de_DE="de-DE",e))(ai||{})', 'e.de_DE="de-DE",e.pt_BR="pt-BR",e))(ai||{})'),
            ('const dh=["zh-CN","en-US","ja-JP","de-DE"]',
             'const dh=["zh-CN","en-US","ja-JP","de-DE","pt-BR"]'),
            ('ze.registerMessages("de-DE",ry);',
             'ze.registerMessages("de-DE",ry);ze.registerMessages("pt-BR",' + common + ');'),
            ('hh={lookupCookie:"language",caches:["cookie"]}',
             'hh={lookupCookie:"language",lookupLocalStorage:"fygo-ptbr-language",'
             'order:["localStorage","querystring","cookie","sessionStorage","navigator","htmlTag"],'
             'caches:["localStorage","cookie"],cookieMinutes:1440*365}'),
            ('yt.on("initialized",()=>{fh()});',
             'yt.on("initialized",()=>{fh();ze.setLocale(yt.language==="pt-BR"?"pt-BR":pi)});'
             'yt.on("languageChanged",e=>ze.setLocale(e==="pt-BR"?"pt-BR":pi));'),
            ('const yy={[ai.zh_CN]', DOCKER_WIDGETS + 'const yy={[ai.zh_CN]'),
            ('[ai.en_US]:{...gy,...gh}},by=', '[ai.en_US]:{...gy,...gh},[ai.pt_BR]:__fygoDockerWidgets},by='),
            ('children:K2(r).mode',
             'children:yt.language==="pt-BR"&&K2(r).mode==="Basic"?"Básico":K2(r).mode'),
        ]
        for old, new in replacements:
            if js.count(old) != 1:
                raise ValueError("Âncora da tradução Docker não reconhecida.")
            js = js.replace(old, new, 1)
        resources = {
            "/" + DOCKER_INDEX: (js.encode("utf-8"), "text/javascript; charset=utf-8"),
            DOCKER_PT: (json.dumps(DOCKER_TRANSLATION, ensure_ascii=False).encode("utf-8"),
                        "application/json; charset=utf-8"),
        }
        say(f"Docker: {count} textos PT-BR e componentes de interface habilitados.")
        return resources, signatures
    except (OSError, ValueError, UnicodeError) as error:
        say(f"Docker: tradução indisponível ({error}).")
        return {}, {}



DOCKER_TRANSLATION = {
  "action": {
    "acceleratorSetting": "Configurações de aceleração",
    "add": "Adicionar",
    "addAccelerator": "Adicionar acelerador",
    "addContainer": "Adicionar contêiner",
    "addDownloadLink": "Adicionar por URL",
    "addFromNasFile": "Adicionar a partir de um arquivo do NAS",
    "addFromUrl": "Adicionar por URL",
    "addImage": "Adicionar imagem",
    "addNetwork": "Adicionar rede",
    "addPath": "Adicionar caminho",
    "addPort": "Adicionar porta",
    "addProject": "Adicionar projeto",
    "addVariable": "Adicionar variável",
    "build": "Compilar",
    "cancel": "Cancelar",
    "cancelDownload": "Cancelar download",
    "cancelUpdate": "Cancelar atualização",
    "clear": "Limpar",
    "confirm": "Confirmar informações",
    "connect": "Conectar",
    "copy": "Copiar",
    "copyContainer": "Copiar contêiner",
    "createContainer": "Criar contêiner",
    "createProject": "Criar projeto",
    "delete": "Excluir",
    "deleteImage": "Excluir imagem",
    "deleteNetwork": "Excluir rede",
    "deleteUnusedImages": "Excluir imagens não utilizadas",
    "details": "Detalhes",
    "disconnect": "Desconectar",
    "dontSave": "Não salvar",
    "downloadImage": "Baixar imagem",
    "edit": "Editar",
    "exportContainer": "Exportar contêiner",
    "exportImage": "Exportar imagem",
    "importContainerConfig": "Importar configuração de contêiner",
    "jump": "Ir para",
    "manageContainers": "Gerenciar contêineres",
    "more": "Mais",
    "next": "Avançar",
    "ok": "Confirmar",
    "overview": "Visão geral das informações",
    "prev": "Voltar",
    "proxySetting": "Configurações de proxy",
    "quickAccess": "Acesso rápido",
    "refresh": "Atualizar",
    "reset": "Redefinir",
    "restart": "Reiniciar",
    "retry": "Tentar novamente",
    "run": "Executar",
    "runLogs": "Logs de execução",
    "save": "Salvar",
    "saveAndRestartDocker": "Salvar e reiniciar o Docker",
    "search": "Pesquisar",
    "selectPath": "Selecionar caminho",
    "selectStorage": "Selecionar volume",
    "selectTag": "Selecionar tag",
    "setting": "Configurações",
    "start": "Iniciar",
    "stop": "Parar",
    "stopBuilding": "Interromper compilação",
    "terminal": "Terminal",
    "terminalWindow": "Terminal",
    "update": "Atualizar",
    "viewLogs": "Ver logs"
  },
  "capabilities": {
    "comment": "Capacidades que podem ser adicionadas"
  },
  "comments": {
    "addEnv": "Adicionar variável de ambiente",
    "addNetwork": "Adicionar rede",
    "addStorage": "Adicionar armazenamento",
    "advancedSettings": "Configurações avançadas",
    "basicSettings": "Configurações básicas",
    "capabilityConfig": "Capacidade",
    "commandConfig": "Comando",
    "copyContainer": "A operação de cópia do contêiner não define o estado",
    "createAfterStart": "Iniciar após a criação",
    "deleteEnv": "Excluir variável de ambiente",
    "deleteNetwork": "Excluir rede",
    "deleteStorage": "Excluir armazenamento",
    "enableResourceLimit": "Habilitar ou não os limites de recursos",
    "envConfig": "Variável de ambiente",
    "networkConfig": "Rede",
    "networkNoConvert": "A rede não é convertida para letras minúsculas",
    "portConfig": "Configurações de portas",
    "selectedNetwork": "Rede selecionada",
    "setCommand": "Definir comando",
    "setEnv": "Definir variável de ambiente",
    "setNetwork": "Definir rede",
    "setStorage": "Definir armazenamento",
    "storageConfig": "Local do armazenamento",
    "unitConvert": "Conversão de unidades"
  },
  "common": {
    "cancel": "Cancelar",
    "confirm": "Confirmar",
    "containerUnit": " contêineres",
    "containers": "contêineres",
    "cpu": "CPU",
    "createTime": "Data de criação",
    "imageUnit": " imagens",
    "loadFailed": "Falha ao carregar",
    "loading": "Carregando",
    "memory": "Memória",
    "more": "Mais",
    "network": "Rede",
    "networkError": "Erro de rede. Verifique a conexão e tente novamente",
    "no": "Não",
    "noCompose": "Nenhum projeto Compose",
    "noContainers": "Nenhum contêiner",
    "noData": "Nenhum dado",
    "noImages": "Nenhuma imagem",
    "noLogs": "Nenhum log",
    "noProjects": "Nenhum projeto em execução",
    "noSearchResults": "Nenhum resultado encontrado",
    "noStatus": "Nenhum status",
    "readOnly": "Somente leitura",
    "readWrite": "Leitura e escrita",
    "reopen": "Reabrir",
    "search": "Pesquisar",
    "startTime": "Data de início",
    "total": "Itens: {count}",
    "totalContainers": "Contêineres: {count}",
    "totalImages": "Imagens: {count}",
    "underDevelopment": "Recurso em desenvolvimento...",
    "unknown": "Desconhecido",
    "update": "Atualizar",
    "yes": "Sim"
  },
  "compose": {
    "addProject": "Adicionar projeto",
    "buildFailed": "Falha na compilação",
    "building": "Compilando",
    "clearConfirm": "Os dados do projeto serão apagados. Após a limpeza, todos os contêineres retornarão ao estado inicial. Deseja continuar?",
    "clearing": "Limpando",
    "containers": "Contêineres",
    "createProject": "Criar projeto",
    "createdTime": "Data de criação",
    "deleteConfirm": "O projeto será excluído e todos os seus dados serão perdidos. Deseja continuar?",
    "deleting": "Excluindo",
    "logs": "Logs",
    "notBuilt": "Não compilado",
    "partialRunning": "Em execução parcial",
    "path": "Caminho",
    "pathCopied": "Copiado com sucesso",
    "restarting": "Reiniciando",
    "running": "Em execução",
    "showLogs": "Exibir logs",
    "starting": "Iniciando",
    "stopBuilding": "Interromper compilação",
    "stopped": "Parado",
    "stopping": "Parando"
  },
  "disable": "Desabilitar",
  "enable": "Habilitar",
  "error": {
    "checkYamlFileFailed": "Falha ao verificar o arquivo YAML",
    "cmd": {
      "containersJson": "Erro ao consultar a lista de contêineres",
      "imagesJson": "Erro ao consultar a lista de imagens",
      "network": "Erro ao consultar o status da rede",
      "rename": "Erro ao renomear",
      "reset": "Erro ao redefinir o contêiner",
      "stop": "Erro ao parar o contêiner"
    },
    "codes": {
      "0x03200000": "Erro no processamento do Docker. Verifique se o serviço está funcionando",
      "0x03200002": "Erro na execução do comando",
      "0x03200003": "Erro de parâmetro",
      "0x03200004": "Erro ao processar o arquivo",
      "0x03200005": "Erro ao excluir a imagem. Há contêineres usando-a ou ela não existe mais",
      "0x03200006": "O nome do contêiner já existe",
      "0x03200007": "O intervalo de IP da rede está sobreposto. Ajuste a sub-rede e o gateway",
      "0x03200008": "A configuração de rede já existe",
      "0x03200009": "O endereço da fonte de aceleração é inválido",
      "0x0320000a": "Conflito de porta. Altere a configuração de rede",
      "0x0320000b": "Falha ao obter a lista de tags da imagem. Tente novamente mais tarde",
      "0x0320000c": "Falha ao obter a lista de imagens. Verifique a rede e tente novamente",
      "0x0320000d": "A imagem não existe e não pode ser modificada",
      "0x0320000e": "O contêiner não existe ou foi alterado",
      "0x0320000f": "O contêiner está sendo processado por outra tarefa. Tente novamente mais tarde",
      "0x03200010": "A imagem especificada já está na versão mais recente. Tente novamente mais tarde",
      "0x03200011": "A imagem especificada já está sendo atualizada. Não é possível repetir a operação",
      "0x03200012": "A imagem especificada já está sendo baixada. Não é possível repetir a operação",
      "0x03200013": "Falha ao baixar a imagem. Tente novamente mais tarde",
      "0x03200014": "Falha ao atualizar o contêiner. Tente novamente mais tarde",
      "0x03200015": "O contêiner está reiniciando. Tente novamente mais tarde",
      "0x03200016": "A imagem já existe. Não é necessário baixá-la novamente",
      "0x03200017": "Falha na conexão. Verifique se o contêiner está em execução",
      "0x03200022": "A interface de rede principal já está sendo utilizada por uma bridge OVS",
      "0x03200023": "Caminho de exportação ou nome de arquivo inválido para a imagem",
      "0x03200024": "Sem permissão de gravação no diretório de exportação da imagem",
      "0x03200025": "Espaço insuficiente para exportar a imagem ou limite de tamanho do arquivo excedido",
      "0x03200026": "Arquivo de importação inválido ou incompatível com o formato TAR de imagem Docker",
      "0x03200027": "O endereço IP já está em uso. Altere as configurações de rede do contêiner e tente novamente",
      "0x03200100": "Erro ao invocar o comando Compose",
      "0x03200101": "Erro no resultado da execução do Compose",
      "0x03200102": "O arquivo de configuração não existe",
      "0x03200103": "O projeto não existe",
      "0x03200104": "O nome do projeto já existe",
      "0x03200105": "O diretório já está em uso",
      "0x03200106": "O diretório não existe",
      "0x03200107": "O diretório pai já contém um projeto Compose",
      "0x03210000": "Sistema ocupado, não foi possível responder à operação atual"
    },
    "composeManagedUpgrade": "Este contêiner é gerenciado por um projeto Compose. Recrie-o pelo projeto correspondente",
    "connectorNotInitialized": "Conector não inicializado",
    "containerQueryFailed": "Falha ao consultar o contêiner",
    "downloadFailed": "Falha no download",
    "downloadImageFailed": "Falha ao baixar a imagem",
    "getImageVersionFailed": "Falha ao obter a versão da imagem",
    "hostPortNotFound": "Porta do host não encontrada",
    "networkParentUsedByOvs": "Esta interface de rede já está sendo usada pela bridge OVS {bridge}. Selecione essa bridge OVS ou outra disponível",
    "osConnectorNotAvailable": "Conector do sistema indisponível",
    "params": {
      "command": "Comando de execução do contêiner",
      "container": "Nome do contêiner",
      "containerId": "ID do contêiner",
      "fromImage": "Imagem de origem a especificar no download",
      "fromSrc": "URL de origem a especificar no download",
      "gateway": "Gateway",
      "image": "Imagem",
      "imageId": "ID da imagem",
      "ipRange": "Intervalo de IP",
      "ipv4": "Endereço IPv4",
      "ipv6": "Endereço IPv6",
      "mount": "Local de armazenamento do contêiner",
      "name": "Nome",
      "network": "Rede",
      "networkId": "ID da rede",
      "repo": "Endereço da imagem",
      "subNet": "Sub-rede",
      "tag": "Tag da imagem"
    },
    "updateFailed": "Falha na atualização",
    "updateImageFailed": "Falha ao atualizar a imagem",
    "userCancelledSelection": "Seleção de pasta cancelada pelo usuário"
  },
  "form": {
    "account": "Conta",
    "accountPlaceholder": "Opcional",
    "addCapability": "Adicionar capacidade",
    "bridgeDriver": "Bridge",
    "bridgeMode": "Bridge",
    "capability": "Capacidade",
    "checkYml": "Verifique a sintaxe do YAML",
    "command": "Digitar comando",
    "containerName": "Nome do contêiner",
    "containerNameMax": "O nome do contêiner não pode exceder 64 caracteres",
    "containerNameMin": "O nome do contêiner deve ter pelo menos 2 caracteres",
    "containerNameRule": "O nome do contêiner aceita somente letras, números, sublinhados, pontos e hífens",
    "containerPort": "Porta do contêiner",
    "createDockerCompose": "Criar docker-compose.yml",
    "customInput": "Entrada personalizada",
    "defaultAllocation": "Alocação padrão",
    "enableIPv6": "Habilitar IPv6",
    "enterFolderPath": "Digite o caminho da pasta:",
    "environmentVariable": "Variável de ambiente",
    "example": "Ex.: /volume1/docker",
    "gateway": "Gateway",
    "gatewayMustBeInSubnet": "O gateway deve estar dentro do intervalo da sub-rede",
    "highestPrivilege": "Privilégio máximo",
    "image": "Imagem",
    "imageName": "Nome da imagem",
    "imageTag": "Tag da imagem",
    "inputContainerName": "Digite o nome do contêiner",
    "inputGateway": "Digite o gateway",
    "inputImage": "Digite a imagem",
    "inputImageName": "Digite o nome da imagem",
    "inputImageTag": "Digite a tag da imagem",
    "inputImageUrl": "Digite a URL da página do Hub ou do repositório, ou o nome da imagem",
    "inputIpRange": "Digite o intervalo de IP",
    "inputIpv6Gateway": "Digite o gateway IPv6",
    "inputIpv6Subnet": "Digite a sub-rede IPv6",
    "inputNetworkName": "Digite o nome da rede",
    "inputProjectName": "Digite o nome do projeto",
    "inputRemark": "Digite uma observação",
    "inputSubnet": "Digite a sub-rede",
    "inputUrl": "Digite a URL",
    "inputYml": "Defina o arquivo de configuração YAML",
    "invalidCidr": "Endereço de rede CIDR inválido. Use o formato CIDR, como 172.17.0.0/16",
    "invalidDomainOrIp": "Domínio ou endereço IP inválido",
    "invalidIpv4": "Endereço de rede IPv4 inválido. Ex.: 127.17.0.0",
    "invalidIpv6": "Endereço de rede IPv6 inválido. Ex.: fd00::1",
    "invalidIpv6Cidr": "Endereço de rede CIDR IPv6 inválido. Use o formato CIDR, como fd00::/64",
    "ipRange": "Intervalo de IP",
    "ipRangeMustBeInSubnet": "O conjunto de endereços IP deve estar contido no intervalo da sub-rede",
    "ipv6Gateway": "Gateway IPv6",
    "ipv6Subnet": "Sub-rede IPv6",
    "ipvlanDriver": "IPvlan",
    "l2Mode": "Modo L2",
    "l3Mode": "Modo L3",
    "localPort": "Porta do host",
    "macvlanDriver": "Macvlan",
    "mountPath": "Caminho de montagem no contêiner",
    "nasPath": "Caminho de montagem no host",
    "network": "Rede",
    "networkConnection": "Conexão de rede",
    "networkDriver": "Driver de rede",
    "networkIpRangeOverlap": "O intervalo de IP da rede está sobreposto. Ajuste a sub-rede e o gateway",
    "networkMode": "Modo de rede",
    "networkName": "Nome da rede",
    "networkNameMaxLength": "O nome da rede não pode exceder 100 caracteres",
    "noProxyDomains": "Domínios sem proxy",
    "noProxyPlaceholder": "Opcional, um por linha",
    "none": "Nenhum",
    "ovsParentUsed": "Esta conexão OVS já está sendo usada pela rede {driver} \"{network}\"",
    "passthruMode": "Passthru",
    "password": "Senha",
    "passwordPlaceholder": "Opcional",
    "path": "Caminho",
    "pleaseSelect": "Selecione",
    "port": "Porta",
    "privateMode": "Privado",
    "projectName": "Nome do projeto",
    "projectNameRule": "Somente letras minúsculas \"a-z\", números \"0-9\", hífens \"-\" e sublinhados \"_\" são permitidos. O nome não pode começar com hífen ou sublinhado",
    "proxyServer": "O endereço do servidor proxy é obrigatório",
    "remark": "Observação",
    "removeCapability": "Remover capacidade",
    "selectNetworkMode": "Selecione o modo de rede",
    "selectOvsNetworkConnection": "Selecione uma conexão de rede OVS associada",
    "selectPath": "Selecione o caminho",
    "selectPermission": "Permissão",
    "selectProtocol": "Protocolo",
    "serverAddress": "O endereço do servidor deve começar com http ou https",
    "serverPlaceholder": "Ex.: http://proxy.example.com:3128",
    "source": "Origem",
    "sourceMode": "Origem",
    "startCommand": "Comando de inicialização",
    "storage": "Armazenamento",
    "subnet": "Sub-rede",
    "tagMaxLength": "A tag não pode exceder 128 caracteres",
    "tagRule": "A tag aceita somente letras, números, pontos (.), sublinhados (_), hífens (-), dois-pontos (:) e sinais de adição (+)",
    "uploadDockerCompose": "Enviar docker-compose.yml",
    "url": "URL",
    "urlFormatError": "Formato de URL incorreto. Digite um endereço válido de registro Docker",
    "username": "Usuário",
    "value": "Valor",
    "variableName": "Nome da variável",
    "vepaMode": "VEPA"
  },
  "header": {
    "containerManagement": "Contêineres",
    "dockerService": "Serviço Docker",
    "imageManagement": "Gerenciamento de imagens",
    "imageRegistry": "Registro de imagens",
    "localImages": "Imagens locais",
    "networkManagement": "Redes",
    "projectManagement": "Gerenciamento de projetos",
    "summary": "Visão geral"
  },
  "imageInfo": {
    "createdTime": "Data de criação",
    "size": "Tamanho",
    "tag": "Tag"
  },
  "imageStatus": {
    "accountError": "Falha na autenticação",
    "downloading": "Baixando ou atualizando",
    "fail": "Falhou",
    "hasNewVersion": "Nova versão disponível",
    "noUpdates": "Nenhuma atualização encontrada",
    "unused": "Não utilizada",
    "used": "Em uso"
  },
  "imageUpgrade": {
    "configChanged": "A configuração atual difere da configuração original do contêiner. O contêiner foi mantido",
    "configUnverified": "Não foi possível verificar a configuração original do projeto. O contêiner foi mantido",
    "environmentUnavailable": "O arquivo de ambiente original está ausente ou ilegível. O contêiner foi mantido",
    "fileUnavailable": "O arquivo Compose original está ausente ou ilegível. O contêiner foi mantido",
    "imageMismatch": "O projeto referencia uma imagem diferente. O contêiner foi mantido",
    "partialDescription": "Os contêineres abaixo não foram atualizados por completo. Resolva os problemas informados, depois verifique a configuração e o estado do contêiner no projeto Compose correspondente antes de recompilar.",
    "partialTitle": "Imagem baixada. Alguns contêineres não foram atualizados",
    "recreateFailed": "A recriação não foi concluída. Alguns recursos podem ter sido alterados. Verifique o estado e os logs do projeto.",
    "stateChanged": "O estado do contêiner ou o número de réplicas mudou. A recriação automática foi interrompida.",
    "unchanged": "A imagem já está atualizada"
  },
  "loading": {
    "creating": "Criando contêiner",
    "gettingLogs": "Obtendo logs",
    "imageDataLoading": "Carregando dados da imagem",
    "loading": "Carregando",
    "removing": "Removendo",
    "resetting": "Redefinindo",
    "restarting": "Reiniciando contêiner",
    "setting": "Configurando",
    "starting": "Iniciando contêiner",
    "stopping": "Parando contêiner",
    "stoppingDockerService": "Parando o serviço Docker",
    "switching": "Alterando"
  },
  "message": {
    "addFailed": "Falha ao adicionar",
    "addSuccess": "Adicionado com sucesso",
    "cancelFailed": "Falha ao cancelar",
    "cancelSuccess": "Cancelado com sucesso",
    "checkConfig": "Verifique a configuração",
    "commandError": "Erro na execução do comando",
    "configEditNotice": "Observação: as alterações no arquivo de configuração exigem uma nova compilação para surtir efeito",
    "configReadOnly": "Observação: a configuração é somente leitura enquanto o projeto está em execução",
    "containerCreatedStartFailed": "O contêiner foi criado, mas falhou ao iniciar. Consulte os logs de execução para obter detalhes",
    "containerIdRequired": "Informe o ID do contêiner",
    "containerUpgrading": "O contêiner está sendo atualizado. Tente novamente mais tarde",
    "copySuccess": "Copiado com sucesso",
    "createFailed": "Falha ao criar",
    "createSuccess": "Criado com sucesso",
    "deleteFailed": "Falha ao excluir",
    "deleteSuccess": "Excluído com sucesso",
    "downloadTaskCreated": "Tarefa de download criada com sucesso",
    "enableDockerService": "Habilite o serviço Docker",
    "enableFailed": "Falha ao habilitar",
    "envVariableError": "Verifique se as variáveis de ambiente estão corretas",
    "executionFailed": "Falha na execução",
    "exportContainerFailed": "Falha ao exportar contêiner",
    "exportContainerSuccess": "Contêiner {name} exportado com sucesso",
    "exportImageFailed": "Falha ao exportar imagem",
    "exportImageSuccess": "Imagem {name} exportada com sucesso",
    "exportingContainer": "Exportando contêiner {name} ...",
    "exportingImage": "Exportando {name} ...",
    "hasNewVersion": "Há uma nova versão",
    "imageAlreadyLatest": "A imagem já está atualizada. Nenhuma atualização é necessária.",
    "imageDownloadSuccess": "Imagem baixada com sucesso",
    "imageUpdateSuccess": "Imagem atualizada com sucesso",
    "importImageFailed": "Falha ao importar imagem",
    "importImageSuccess": "Imagem {name} importada com sucesso",
    "importedBasicNameAndImageValidationError": "Resolva o conflito de nome do contêiner importado e o problema da imagem não encontrada antes de continuar",
    "importedBasicValidationError": "Resolva o conflito de nome do contêiner importado antes de continuar",
    "importedImageValidationError": "Resolva o problema da imagem importada não encontrada antes de continuar",
    "importedPortAndStaticIpValidationError": "Resolva os conflitos de porta do host e endereço IPv4 estático importados antes de continuar",
    "importedPortValidationError": "Resolva o conflito de porta do host importada antes de continuar",
    "importedStaticIpValidationError": "Resolva o conflito de endereço IPv4 estático importado antes de continuar",
    "importingImage": "Importando {name}",
    "inputCommand": "Digite um comando",
    "mountPathError": "Verifique se os caminhos de montagem estão corretos",
    "networkRequiredError": "Selecione pelo menos uma rede",
    "operationFailed": "Falha na operação",
    "operationSuccess": "Operação concluída com sucesso",
    "paramError": "Erro de parâmetro",
    "portConflict": "Conflito na porta ({port}). Altere a configuração de rede",
    "portSettingError": "Verifique se as configurações de portas estão corretas",
    "projectNotBuilt": "Projeto não compilado",
    "refreshSuccess": "Atualizado com sucesso",
    "remarkDuplicate": "Observação duplicada",
    "resetSuccess": "Redefinido com sucesso",
    "restartSuccess": "Reiniciado com sucesso",
    "saveFailed": "Falha ao salvar",
    "saveSuccess": "Salvo com sucesso",
    "settingFailed": "Falha ao configurar",
    "settingSuccess": "Configurado com sucesso",
    "startFailed": "Falha ao iniciar",
    "startSuccess": "Iniciado com sucesso",
    "stopFailed": "Falha ao parar",
    "stopSuccess": "Parado com sucesso",
    "switchFailed": "Falha ao alterar",
    "switchSuccess": "Alterado com sucesso",
    "unknownError": "Erro desconhecido",
    "unrecognizedContainerConfig": "Não foi possível reconhecer esta configuração de contêiner",
    "updateSuccess": "Atualizado com sucesso",
    "uploadCancelled": "Cancelar tarefa",
    "uploadCapacityInsufficient": "Capacidade insuficiente",
    "uploadFailed": "Falha no envio",
    "uploadNoPermission": "Sem permissão no volume",
    "uploadQuotaExceeded": "Limite de cota excedido",
    "uploadStorageInsufficient": "Capacidade insuficiente no volume",
    "uploadTimeout": "Tempo limite da solicitação excedido",
    "urlDuplicate": "URL duplicada"
  },
  "modal": {
    "acceleratorSetting": "Configurações de aceleração",
    "addAccelerator": "Adicionar acelerador",
    "addFromUrl": "Adicionar por URL",
    "addImageFailed": "Falha ao adicionar imagem",
    "addNetwork": "Adicionar rede",
    "cancelText": "Cancelar",
    "closeContainerFirst": "Pare os contêineres a seguir antes de atualizar:",
    "configType": "Configuração",
    "containers": "Contêineres",
    "createProject": "Criar projeto",
    "deleteContainer": "Excluir {name}",
    "deleteContainerContent": "O contêiner será excluído e todos os dados nele serão perdidos. Deseja continuar?",
    "deleteContainerFirst": "Exclua os contêineres a seguir antes de excluir:",
    "deleteFailed": "Falha ao excluir",
    "deleteImage": "Excluir imagem",
    "deleteImageConfirm": "Deseja excluir a imagem {name}?",
    "deleteImageFailed": "Falha ao excluir imagem",
    "deleteNetwork": "Excluir rede",
    "deleteSuccess": "Excluído com sucesso",
    "deleteUnusedImagesConfirmTitle": "Excluir todas as imagens que não estão em uso? Esta ação não pode ser desfeita.",
    "disable": "Desabilitar",
    "dragToReorder": "Arraste para reordenar e alterar a prioridade dos aceleradores",
    "enable": "Habilitar",
    "enableProxy": "Habilitar proxy",
    "enterExportContainerName": "Digite o nome para exportação do contêiner",
    "enterExportImageName": "Digite o nome para exportação da imagem",
    "existingFileContent": "Deseja usar o arquivo de configuração docker-compose existente para criar este projeto?",
    "existingFileTitle": "O caminho selecionado já contém um arquivo de configuração docker-compose",
    "exportAction": "Exportar",
    "exportContainerConfigDescription": "Exporta a configuração do contêiner, incluindo mapeamentos de portas, configurações de montagem e variáveis de ambiente. O arquivo tem cerca de 1 KB e pode ser importado ao criar um contêiner para agilizar a configuração.",
    "exportContainerImageDescription": "Exporta todo o conteúdo do contêiner, exceto os dados montados externamente. Pode ser importado como imagem local para criar contêineres.",
    "exportContainerWithName": "Exportar {name}",
    "exportImage": "Exportar imagem",
    "exportName": "Nome da exportação",
    "exportNameInvalidCharacters": "O nome da exportação não pode conter caracteres especiais: / \\ ? * : \" < > |",
    "exportNameMaxLength": "O nome da exportação não pode exceder {max} caracteres",
    "exportTo": "Exportar para",
    "exportType": "Tipo",
    "hint": "Aviso",
    "imageType": "Imagem",
    "networkConfigWithName": "Configurar {name}",
    "okText": "Confirmar",
    "projectDetail": "Detalhes do projeto",
    "proxyDescription": "O proxy será utilizado em operações com registros Docker, como o download de imagens.",
    "proxySetting": "Configurações de proxy",
    "selectContainerConfigFile": "Selecione o arquivo JSON de configuração do contêiner",
    "selectExportDirectory": "Selecione o diretório de exportação",
    "selectExportPath": "Selecionar caminho de exportação",
    "selectImportImage": "Selecionar imagem para importar",
    "selectOtherPath": "Selecionar outro caminho",
    "selectTag": "Selecionar tag",
    "server": "Servidor",
    "setDockerPath": "Defina o caminho do Docker para garantir seu funcionamento.",
    "settingsChanged": "As configurações foram alteradas. Deseja salvá-las?",
    "startAfterCreate": "Iniciar imediatamente após criar o projeto",
    "unsavedChanges": "Suas alterações ainda não foram salvas",
    "updateFailed": "Falha na atualização",
    "updateHint": "Aviso de atualização",
    "updateImageDescription": "A atualização baixará a imagem mais recente e recriará todos os contêineres que a utilizam. Confirme:",
    "updateImageStep1": "1. Todos os contêineres que usam a imagem foram parados.",
    "updateImageStep2": "2. Os dados utilizados pelo contêiner original podem ser perdidos. Confirme que o local de armazenamento foi configurado corretamente.",
    "updateImageStep3": "3. Use a fonte de aceleração correta. Algumas fontes podem impedir a atualização para a versão mais recente.",
    "updateImageStep4": "4. O processo de atualização não pode ser pausado ou cancelado.",
    "updateImageStep5": "Obs.: se a atualização falhar, você poderá atualizar manualmente. Deseja continuar?",
    "upgrade": "Atualizar imagem",
    "upgradeConfirm": "Deseja atualizar esta imagem? Isso baixará a versão mais recente e pode afetar contêineres em execução.",
    "yamlConfig": "Configuração YAML"
  },
  "monitor": {
    "cpuUsage": "Uso da CPU (%)",
    "cpuUsageShort": "CPU",
    "download": "Download: ",
    "downloadSpeed": "Velocidade de download",
    "memoryUsage": "Uso da memória (%)",
    "memoryUsageShort": "RAM",
    "networkStatus": "Status da rede em tempo real",
    "project": "Compose",
    "title": "Monitoramento de informações",
    "upload": "Upload: ",
    "uploadSpeed": "Velocidade de upload",
    "usage": "Uso"
  },
  "network": {
    "containers": "Contêineres",
    "custom": "Personalizado",
    "deleteNetworkConfirm": "Excluir rede",
    "disable": "Desabilitar",
    "disabled": "Não habilitado",
    "driver": "Driver",
    "enable": "Habilitar",
    "enabled": "Habilitado",
    "gateway": "Gateway",
    "host": "Host",
    "interface": "Interface de rede",
    "interfaceNotFound": "A interface de rede não existe. Verifique",
    "interfaceNotFoundWithName": "A interface de rede {name} não existe. Verifique",
    "ipv4Column": "IPv4",
    "ipv6": "IPv6",
    "ipv6Column": "IPv6",
    "ipv6Gateway": "Gateway IPv6:",
    "ipv6Subnet": "Sub-rede IPv6:",
    "mode": "Modo",
    "networkHasContainers": "A rede {name} possui contêineres associados e não pode ser excluída",
    "networkName": "Nome da rede",
    "none": "Nenhum",
    "operation": "Operação",
    "relatedContainers": "Número de contêineres associados",
    "selectNetwork": "Selecione a rede associada ao contêiner",
    "subnet": "Sub-rede",
    "subnetGateway": "Sub-rede {subnet}, gateway {gateway}"
  },
  "note": {
    "editConfigNeedRebuild": "Observação: as alterações no arquivo de configuração exigem nova compilação para surtir efeito",
    "readOnlyWhenRunning": "Observação: a configuração é somente leitura enquanto o projeto está em execução"
  },
  "page": {
    "containerLogs": "Logs do contêiner"
  },
  "placeholder": {
    "search": "Pesquisar"
  },
  "project": {
    "projectStatus": "Projetos: {all} | Em execução: {running} | Com problemas: {error}"
  },
  "resource": {
    "cpu": "CPU: ",
    "memory": "Memória: "
  },
  "search": {
    "keyword": "Palavra-chave da pesquisa"
  },
  "service": {
    "clear": "Limpar",
    "closeServiceOnly": "Parar somente o serviço",
    "dockerService": "Serviço Docker",
    "dockerServiceDesc": "Iniciar e parar o Docker Engine",
    "stopDockerServiceContent": "Foram detectados contêineres em execução. Deseja parar esses contêineres também?",
    "stopDockerServiceTitle": "Parar o serviço Docker?",
    "storageWarning": "Após trocar o espaço de armazenamento, contêineres, imagens e outros serviços do volume original {oldPath} ficarão indisponíveis. Deseja continuar?"
  },
  "settings": {
    "auto": "Automático",
    "autoStart": "Iniciar automaticamente com o sistema",
    "basicSettings": "Configurações básicas",
    "capabilityConfig": "Configuração de capacidades",
    "capabilityDescription": "Configure as capacidades do contêiner. Consulte ",
    "capabilityMoreInfo": " para obter mais informações sobre cada capacidade.",
    "cpuWeight": "Peso da CPU",
    "envDescription": "Você pode adicionar variáveis de ambiente para aplicar ao contêiner",
    "gpuSupport": "Habilitar suporte a GPU",
    "gpuSupportDescription": "Permite ao contêiner usar a GPU do host. GPUs NVIDIA e AMD exigem que o Container Toolkit correspondente seja instalado primeiro pela Loja de aplicativos.",
    "high": "(Alto)",
    "low": "(Baixo)",
    "medium": "(Médio)",
    "memoryLimit": "Limite de memória",
    "mountDescription": "Mapear o volume do contêiner para pastas do NAS",
    "noStoragePath": "Nenhum caminho de armazenamento definido",
    "portMapping": "Digite portas disponíveis no campo de porta local para mapeá-las às portas do contêiner. As portas listadas aqui são as portas externas do contêiner.",
    "resourceLimit": "Limite de recursos",
    "storageLocation": "Local do armazenamento",
    "thisArticle": "Este artigo",
    "useHighPrivilege": "Executar o contêiner com privilégios elevados"
  },
  "status": {
    "abnormal": "Com problemas",
    "allServicesHealthy": "Todos os serviços em execução estão saudáveis",
    "container": {
      "created": "Criado",
      "dead": "Inativo",
      "error": "Contêiner encerrado com erro",
      "exited": "Encerrado",
      "paused": "Pausado",
      "removing": "Removendo",
      "restarting": "Reiniciando",
      "running": "Em execução",
      "starting": "Iniciando contêiner",
      "stopping": "Parando contêiner",
      "upgrading": "Atualizando contêiner"
    },
    "containerTag": {
      "error": "Erro"
    },
    "disabled": "Desabilitado",
    "error": "Erro",
    "healthy": "Saudável",
    "idle": "Ocioso",
    "noContainerRunning": "Nenhum contêiner em execução",
    "pausing": "Pausando",
    "removing": "Removendo",
    "restarting": "Reiniciando",
    "running": "Em execução",
    "serviceNotStarted": "Serviço não iniciado",
    "someServicesAbnormal": "Alguns serviços apresentam problemas",
    "stopped": "Parado",
    "unused": "Não utilizado"
  },
  "storage": {
    "dockerAppWarning": "Verifique se há aplicativos com o logotipo do Docker instalados na Loja de aplicativos. Nesse caso, não é recomendado alterar o local de armazenamento do Docker, pois esses aplicativos ficarão indisponíveis. Se for necessário mudar o local, recomenda-se desinstalar primeiro os aplicativos Docker pela Loja de aplicativos, alterar o local e reinstalá-los.",
    "folderLocation": "Local do armazenamento",
    "pleaseNote": "Observação:",
    "selectFolderLocation": "Selecione o local da pasta",
    "selectStorageSpace": "Selecionar volume",
    "storageSpace": "Volume {id}"
  },
  "summary": {
    "containerStatus": "Contêineres: {all} ({status})",
    "containerStatusItem": "{label}: {count}",
    "imageStatus": "Imagens: {all} ({imgStatus})",
    "imageStatusItem": "{label}: {count}"
  },
  "terminal": {
    "commandLabel": "Comando:",
    "description": "Serviço de terminal, atualmente disponível apenas por conexão na rede local",
    "environment": "Ambiente:",
    "waitingConnection": "Aguardando conexão"
  },
  "types": {
    "readOnly": "Somente leitura",
    "readWrite": "Leitura e escrita"
  },
  "validation": {
    "addressWithinSubnet": "O endereço deve estar na sub-rede {subnet} e não pode ser igual ao gateway",
    "containerNameMax": "O nome do contêiner não pode exceder 64 caracteres",
    "containerNameMin": "O nome do contêiner deve ter pelo menos 2 caracteres",
    "containerNameRule": "O nome do contêiner aceita somente letras, números, sublinhados, pontos e hífens",
    "duplicateGatewayIpv4Address": "O endereço IPv4 não pode ser igual ao gateway",
    "duplicateGatewayIpv6Address": "O endereço IPv6 não pode ser igual ao gateway",
    "importedContainerNameConflict": "O nome do contêiner já existe",
    "importedHostPortConflict": "A porta do host já está em uso",
    "importedImageNotExist": "A imagem não existe. Selecione outra imagem",
    "importedStaticIpConflict": "O endereço IPv4 estático precisa ser atualizado",
    "inputContainerName": "Digite o nome do contêiner",
    "inputImage": "Digite a imagem",
    "inputIpv4Address": "Digite o endereço IPv4 do contêiner",
    "inputIpv6Address": "Digite o endereço IPv6 do contêiner",
    "invalidIpv4Address": "Digite um endereço IPv4 válido",
    "invalidIpv6Address": "Digite um endereço IPv6 válido",
    "pathMustStartWithSlash": "O caminho deve começar com /"
  }
}

DOCKER_WIDGETS = r'''const __fygoDockerWidgets={...gy,...gh,code:"pt-BR",currency:"BRL",
DirectoryPath:{removePath:"Remover este caminho",addPath:"Caminho do arquivo"},
Empty:{noData:"Nenhum dado",noFile:"Nenhum arquivo",noHardDisk:"Nenhum disco rígido",noDevice:"Nenhum dispositivo",noSearchResult:"Nenhum resultado",noStorage:"Nenhum espaço de armazenamento",loadFailed:"Falha ao carregar",noAdvice:"Nenhuma notificação",noSsdCache:"Nenhum cache SSD",noPermission:"Sem permissão"},
OfflineTips:{NetworkError:{tips:"Erro de rede. Verifique e tente novamente",btnLabel:"Atualizar"},ApiError:{tips:"Erro do servidor. Tente novamente mais tarde",btnLabel:"Tentar novamente"}},
PickFolderDialog:{title:"Selecionar arquivo",newFolder:"Nova pasta",createFolderInCurrentNode:"Criar pasta no local atual",creationButtonDisabledReason:"O local atual não permite criar pastas",select:"Selecionar",cancel:"Cancelar",pleaseSelectFirst:"Selecione primeiro",cancelSelection:"Cancelar seleção",pleaseSelectFirstDefault:"Selecione primeiro",emptyState:"Vazio"},
NewFolder:{title:"Nova pasta",name:"Nome da pasta",createFolderPlaceholder:"Nova pasta",confirm:"Confirmar",cancel:"Cancelar"},
StorageSelector:{folderPositionLabel:"Local da pasta",placeholder:"Selecione",noStorageLabel:"Nenhum volume",storageLabel:"Volume",createStorageLabel:"Crie um espaço de armazenamento",disabledReason:"O volume atual apresenta problemas e não pode ser utilizado",readOnly:"Somente leitura",broken:"Danificado",removed:"Removido",notReady:"Indisponível",getOverQuotaLabel:e=>`Cota excedida: ${e}`,getAvailableLabel:e=>`${e} disponível`},
StepWidgets:{cancel:{title:"Sair do processo",children:"Cancelar"},confirm:{title:"Confirmar",children:"Confirmar"},prevStep:{title:"Voltar à etapa anterior",children:"Voltar"},nextStep:{title:"Ir para a próxima etapa",children:"Avançar"}},
AdminConfirm:{form:{username:{label:"Administrador",placeholder:"Digite o usuário administrador"},password:{label:"Senha",placeholder:"Digite a senha"},confirmPhrase:{label:"Frase de confirmação",getPlaceholder:e=>`Digite "${e}"`}},buttons:{cancel:"Cancelar",confirm:"Confirmar"}},
PasswordStrength:{weak:"Fraca",medium:"Média",strong:"Forte",cause:{weak:["1. A senha deve ter pelo menos 6 caracteres","2. A senha deve conter pelo menos dois tipos entre letras maiúsculas, minúsculas, números e símbolos"],medium:["1. A senha deve conter letras maiúsculas, minúsculas, números e símbolos"]}},
Pagination:{pageSize:"Itens por página: ${pageSize}",total:"Total de páginas: ${total}",jumpTo:"Ir para",page:" página"},Modal:{confirm:"Confirmar",cancel:"Cancelar"},Tabs:{more:"Mais"},
TimePicker:{...gh.TimePicker,placeholder:{time:"Selecionar hora",timeRange:"Selecionar intervalo de horas"},begin:"Hora inicial",end:"Hora final"},
DatePicker:{...gh.DatePicker,placeholder:{date:"Selecionar data",dateTime:"Selecionar data e hora",dateRange:["Data inicial","Data final"],dateTimeRange:["Início","Fim"],monthRange:["Mês inicial","Mês final"]},presets:"Predefinições",footer:{confirm:"Confirmar",cancel:"Cancelar"},selectDate:"Selecionar data",selectTime:"Selecionar hora",year:"ano",month:"mês",day:"dia",monthText:"${month} de ${year}",months:{1:"Jan",2:"Fev",3:"Mar",4:"Abr",5:"Mai",6:"Jun",7:"Jul",8:"Ago",9:"Set",10:"Out",11:"Nov",12:"Dez"},fullMonths:{1:"Janeiro",2:"Fevereiro",3:"Março",4:"Abril",5:"Maio",6:"Junho",7:"Julho",8:"Agosto",9:"Setembro",10:"Outubro",11:"Novembro",12:"Dezembro"},weeks:{Mon:"Seg",Tue:"Ter",Wed:"Qua",Thu:"Qui",Fri:"Sex",Sat:"Sáb",Sun:"Dom"},localeFormatToken:{FORMAT_SWITCH_DATE:"dd/MM/yyyy"}},
Popconfirm:{confirm:"Confirmar",cancel:"Cancelar"},Navigation:{collapseText:"Recolher barra lateral",expandText:"Expandir barra lateral"},Table:{emptyText:"Nenhum resultado",pageText:"Exibindo ${currentStart} a ${currentEnd} de ${total}",descend:"Clique para ordenar de forma decrescente",ascend:"Clique para ordenar de forma crescente",cancelSort:"Cancelar ordenação"},Select:{emptyText:"Nenhum resultado",createText:"Criar"},Tree:{emptyText:"Nenhum resultado",searchPlaceholder:"Pesquisar"},Cascader:{emptyText:"Nenhum resultado"},List:{emptyText:"Nenhum resultado"},
Calendar:{...gh.Calendar,allDay:"Dia inteiro",remaining:"Mais ${remained}"},Upload:{mainText:"Clique para enviar ou arraste o arquivo para cá",illegalTips:"Este tipo de arquivo não é compatível",legalTips:"Solte para iniciar o envio",retry:"Tentar novamente",replace:"Substituir arquivo",clear:"Limpar",selectedFiles:"Arquivos selecionados",illegalSize:"Tamanho de arquivo inválido",fail:"Falha no envio"},TreeSelect:{searchPlaceholder:"Pesquisar"},Typography:{copy:"Copiar",copied:"Copiado",expand:"Expandir",collapse:"Recolher"},Transfer:{emptyLeft:"Nenhum dado",emptySearch:"Nenhum resultado",emptyRight:"Nenhum conteúdo, selecione à esquerda",placeholder:"Pesquisar",clear:"Limpar",selectAll:"Selecionar tudo",clearSelectAll:"Desmarcar tudo",total:"Total de itens: ${total}",selected:"Itens selecionados: ${total}"},Form:{optional:"(opcional)"},Image:{preview:"Visualizar",loading:"Carregando",loadError:"Falha ao carregar",prevTip:"Anterior",nextTip:"Próximo",zoomInTip:"Ampliar",zoomOutTip:"Reduzir",rotateTip:"Girar",downloadTip:"Baixar",adaptiveTip:"Ajustar à página",originTip:"Tamanho original"},
Chat:{deleteConfirm:"Deseja excluir esta sessão?",clearContext:"Contexto limpo",copySuccess:"Copiado com sucesso.",stop:"Parar",copy:"Copiar",copied:"Copiado",dropAreaText:"Solte o arquivo aqui"},UserGuide:{skip:"Pular",next:"Avançar",prev:"Voltar",finish:"Concluir"},JsonViewer:{search:"Pesquisar",replace:"Substituir",replaceAll:"Substituir tudo"},VideoPlayer:{rateChange:"Alterar velocidade para ${rate}",qualityChange:"Alterar qualidade para ${quality}",routeChange:"Alterar rota para ${route}",mirror:"Espelhar",cancelMirror:"Cancelar espelhamento",loading:"Carregando...",stall:"Falha ao carregar",noResource:"Nenhum recurso",videoError:"Erro ao carregar vídeo"},AIChatDialogue:{delete:"Excluir",deleteConfirm:"Deseja excluir esta mensagem?",deleteContent:"Esta mensagem será excluída permanentemente e não poderá ser recuperada.",copySuccess:"Copiado com sucesso.",loading:"Carregando...",reasoning:{completed:"Raciocínio concluído",thinking:"Pensando..."},annotationText:"informações"},Feedback:{submit:"Enviar",cancel:"Cancelar"},AIChatInput:{template:"Modelo",configure:"Configurar",selected:"${count} itens selecionados"}};'''

DOCKER_COMMON = {
  "common": {"unknown": "Desconhecido", "placeholder": "--"},
  "date": {"today": "Hoje", "tomorrow": "Amanhã", "yesterday": "Ontem", "day": "Dia", "hour": "Hora", "minute": "Minuto", "second": "Segundo", "days": "Dias", "hours": "Horas", "minutes": "Minutos", "seconds": "Segundos"},
  "file": {"pleaseEnterFileName": "Digite o nome do arquivo", "pleaseEnterFolderName": "Digite o nome da pasta", "fileNameTooLong": "O nome do arquivo excede o limite", "folderNameTooLong": "O nome da pasta excede o limite", "folderSpecialCharacters": "O nome da pasta contém caracteres especiais inválidos", "fileSpecialCharacters": "O nome do arquivo contém caracteres especiais inválidos", "invalidFolderName": "A pasta não pode ser .@#local", "invalidFileName": "O arquivo não pode ser .@#local", "folder": "Pasta"},
  "pathFormatter": {"storage": "Volume {id}", "myFiles": "Meus arquivos", "noUsername": "Usuário {uid}", "userFiles": "Arquivos de {username}", "teamFiles": "Arquivos da equipe", "appShare": "Arquivos de aplicativos", "myShare": "Meus compartilhamentos", "linkShare": "Compartilhamento por link", "otherShare": "Compartilhados comigo", "otherShareFiles": "Compartilhamentos de {username}", "externalStorage": "Armazenamento externo", "remoteMount": "Montagem remota", "recycleBin": "Lixeira"},
  "timeFormat": {"dayHour": "{day} dias {hour} horas", "hourMinute": "{hour} horas {minute} minutos", "minuteOnly": "{minute} minutos", "secondOnly": "{second} segundos"}
}

class App:
    def __init__(self,args):
        self.root=Path(args.root).resolve()
        self.installer=get_installer(Path(args.installer).resolve())
        # v2's functions only validate/read the original application files.
        self.original_signatures={}
        patch=self.installer.make_patch(self.root)
        locale=self.installer.validate_source(self.root,Path(args.locale),False)
        patch_desktop(patch,locale,self.root)
        patch_language_persistence(patch)
        self.static={"/"+k:(v,"text/javascript; charset=utf-8") for k,v in patch.items()}
        self.static.update({"/locales/pt-BR/"+k:(v,"application/json; charset=utf-8") for k,v in locale.items()})
        for rel in patch:
            st=(self.root/rel).stat()
            self.original_signatures[rel]=(st.st_ino,st.st_size,st.st_mtime_ns)
        self.docker_static, self.docker_signatures = build_docker_patch(self.root)
        self.extra_apps = None
        base = Path(__file__).resolve().parent
        module_path = base / "fygo-extra-apps.py"
        locale_path = base / "apps-ptbr.zip"
        if module_path.is_file() != locale_path.is_file():
            raise RuntimeError("Pacote de aplicativos PT-BR incompleto.")
        if module_path.is_file():
            extra = get_installer(module_path)
            self.extra_apps = extra.ExtraApps(getattr(args, "apps_root", "/var/apps"), locale_path,
                                               self.installer, DOCKER_COMMON, DOCKER_WIDGETS, say, self.root)
        self.up_host=args.upstream_host
        self.up_port=args.upstream_port
        self.external=args.public_host or f"{args.bind}:{args.port}"
        self.expected_hosts={self.external.lower()}
        self.bind=args.bind
        self.port=args.port
        self.timeout=args.timeout
        self.read_only_error=False
        say("Loja de aplicativos: tradução de categorias, 8 nomes e 14 descrições oficiais habilitada.")
    def docker_ok(self):
        return docker_originals_ok(self.root, self.docker_signatures)

    def originals_ok(self):
        for rel,expected in self.original_signatures.items():
            try:
                st=(self.root/rel).stat()
                found=(st.st_ino,st.st_size,st.st_mtime_ns)
            except OSError:return False
            if found!=expected:
                # If nginx merely reinstalled an identical asset, hash-check before continuing.
                try:
                    if self.installer.sha((self.root/rel).read_bytes())!=self.installer.MANIFEST[rel]["before"]:
                        return False
                    self.original_signatures[rel]=found
                except OSError:return False
        return True

class ProxyServer(http.server.ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    request_queue_size=64

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    server_version="FygoProxy/1.0"
    sys_version=""
    @property
    def app(self):return self.server.app
    def setup(self):
        super().setup()
        self.connection.settimeout(self.app.timeout)
    def log_message(self,*args):
        # Do not log URLs, query strings, session tokens, passwords or contents.
        return
    def log_error(self,*args):
        return
    def handle_expect_100(self):
        # Acknowledge only after checking the request's host and framing.
        if self.valid_request():
            self.send_response_only(100);self.end_headers();return True
        self.reply(400,b"Requisicao invalida\n");return False
    def reply(self,status,body,kind="text/plain; charset=utf-8"):
        self.close_connection=True
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Connection","close")
        self.end_headers()
        if self.command!="HEAD":
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def valid_request(self):
        h=self.headers.get_all("Host",[])
        if len(h)!=1 or not HOST_PATTERN.fullmatch(h[0]) or h[0].lower() not in self.app.expected_hosts:
            return False
        if not self.path.startswith("/") or self.path.startswith("//") or "\r" in self.path or "\n" in self.path:
            return False
        lengths=self.headers.get_all("Content-Length",[])
        transfers=self.headers.get_all("Transfer-Encoding",[])
        if len(lengths)>1 or len(transfers)>1 or (lengths and transfers):
            return False
        if lengths and (not re.fullmatch(r"[0-9]+",lengths[0])):
            return False
        if transfers and transfers[0].strip().lower()!="chunked":
            return False
        return True
    def request_headers(self,websocket=False):
        dynamic=tokens(self.headers)
        drop=HOP|dynamic|{"host","expect","x-forwarded-for","x-forwarded-host","x-forwarded-port","x-forwarded-proto","forwarded"}
        # Transfer-Encoding is handled explicitly for streaming chunked requests.
        out=[(k,v) for k,v in self.headers.items() if k.lower() not in drop]
        out += [("Host",self.app.external),("X-Forwarded-For",self.client_address[0]),("X-Forwarded-Host",self.app.external),("X-Forwarded-Port",str(self.app.port)),("X-Forwarded-Proto","http")]
        if websocket:
            out.extend([("Connection","Upgrade"),("Upgrade","websocket")])
        else:
            out.append(("Connection","close"))
            if self.headers.get("Transfer-Encoding"):out.append(("Transfer-Encoding","chunked"))
        return out
    def stream_request(self,conn):
        if self.headers.get("Transfer-Encoding"):
            # Forward chunk framing exactly; never read a multi-GB upload into memory.
            while True:
                line=self.rfile.readline(8193)
                if not line.endswith(b"\r\n") or len(line)>8192:raise ValueError("Chunk inválido.")
                size_text=line.split(b";",1)[0].strip()
                if not re.fullmatch(rb"[0-9a-fA-F]+",size_text):raise ValueError("Chunk inválido.")
                n=int(size_text,16)
                conn.send(line)
                if n==0:
                    while True:
                        t=self.rfile.readline(8193)
                        if not t.endswith(b"\r\n") or len(t)>8192:raise ValueError("Trailer inválido.")
                        conn.send(t)
                        if t==b"\r\n":return
                self.relay_body(conn,n)
                end=self.rfile.read(2)
                if end!=b"\r\n":raise ValueError("Fim de chunk inválido.")
                conn.send(end)
        elif self.headers.get("Content-Length"):
            self.relay_body(conn,int(self.headers["Content-Length"]))
    def relay_body(self,conn,length):
        while length:
            data=self.rfile.read(min(CHUNK,length))
            if not data:raise EOFError("Upload interrompido.")
            conn.send(data)
            length-=len(data)
    def redirect_location(self,v):
        try:
            p=urllib.parse.urlsplit(v)
            if p.scheme in ("http","https") and p.port==self.app.up_port and p.hostname in {self.app.up_host,self.app.bind,"127.0.0.1","localhost"}:
                return urllib.parse.urlunsplit(("http",self.app.external,p.path,p.query,p.fragment))
        except ValueError:pass
        return v
    def forward(self):
        conn=http.client.HTTPConnection(self.app.up_host,self.app.up_port,timeout=self.app.timeout)
        started=False
        try:
            conn.putrequest(self.command,self.path,skip_host=True,skip_accept_encoding=True)
            for k,v in self.request_headers():conn.putheader(k,v)
            conn.endheaders()
            self.stream_request(conn)
            resp=conn.getresponse()
            self.close_connection=True
            # Only buffer bounded JSON responses for the observed PT-BR catalog.
            # Large/unknown/invalid responses retain their original bytes and headers.
            target=catalog_target(self.command,self.path,self.headers)
            prefix=b""
            rewritten=None
            encoding=(resp.headers.get("Content-Encoding","") or "").strip().lower()
            content_type=(resp.headers.get("Content-Type","") or "").split(";",1)[0].strip().lower()
            if (target is not None and resp.status==200 and content_type=="application/json"
                and resp.headers.get("Content-Range") is None
                and encoding in ("","identity","gzip","x-gzip")
                and len(resp.headers.get_all("Content-Encoding",[]))<=1
                and len(resp.headers.get_all("Content-Type",[]))==1
                and (resp.length is None or resp.length<=CATALOG_MAX_WIRE)):
                prefix=resp.read(CATALOG_MAX_WIRE+1)
                if len(prefix)<=CATALOG_MAX_WIRE:
                    rewritten=catalog_rewrite(target,prefix,encoding)
            self.send_response_only(resp.status,resp.reason)
            dynamic=tokens(resp.headers)
            drop=HOP|dynamic|{"server"}
            if resp.chunked:drop.add("content-length")
            if rewritten is not None:
                drop.update({"content-type","content-encoding","content-length","etag","last-modified",
                             "content-md5","digest","content-digest","repr-digest","accept-ranges",
                             "content-range","cache-control","expires","age","pragma"})
            for k,v in resp.getheaders():
                if k.lower() in drop:continue
                if k.lower()=="location":v=self.redirect_location(v)
                self.send_header(k,v)
            if rewritten is not None:
                self.send_header("Content-Type","application/json; charset=utf-8")
                self.send_header("Content-Length",str(len(rewritten)))
                self.send_header("Cache-Control","no-store")
            self.send_header("Connection","close")
            self.end_headers()
            started=True
            if self.command=="HEAD" or resp.status in (204,304):return
            if rewritten is not None:
                self.wfile.write(rewritten)
                return
            if prefix:
                self.wfile.write(prefix)
                self.wfile.flush()
            while True:
                data=resp.read1(CHUNK)
                if not data:break
                self.wfile.write(data)
                self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception as exc:
            say("Falha HTTP upstream: "+type(exc).__name__)
            if not started:
                try:self.reply(502,b"Falha de comunicacao com o FygoOS original.\n")
                except OSError:pass
        finally:
            conn.close()
            self.close_connection=True
    def websocket(self):
        self.close_connection=True
        upstream=None
        started=False
        try:
            upstream=socket.create_connection((self.app.up_host,self.app.up_port),timeout=self.app.timeout)
            request=f"{self.command} {self.path} HTTP/1.1\r\n".encode("ascii")
            for k,v in self.request_headers(True):
                request+=f"{k}: {v}\r\n".encode("latin-1")
            upstream.sendall(request+b"\r\n")
            response=b""
            while b"\r\n\r\n" not in response:
                block=upstream.recv(CHUNK)
                if not block:raise ConnectionError("Handshake encerrado")
                response+=block
                if len(response)>131072:raise ValueError("Handshake excedeu o limite")
            head,initial=response.split(b"\r\n\r\n",1)
            # The complete WebSocket handshake is forwarded unchanged.
            # A non-101 response is relayed until upstream closes or times out.
            self.connection.sendall(head+b"\r\n\r\n"+initial)
            started=True
            upgrade=bool(re.match(rb"HTTP/1\.[01] 101(?: |\r)",head))
            if not upgrade:
                upstream.settimeout(3)
                try:
                    while True:
                        block=upstream.recv(CHUNK)
                        if not block:break
                        self.connection.sendall(block)
                except (OSError,socket.timeout):pass
                return
            upstream.settimeout(self.app.timeout)
            self.connection.settimeout(self.app.timeout)
            endpoints=[self.connection,upstream]
            while True:
                ready,_,err=select.select(endpoints,[],endpoints,60)
                if err:return
                for src in ready:
                    dst=upstream if src is self.connection else self.connection
                    data=src.recv(CHUNK)
                    if not data:return
                    dst.sendall(data)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
        except Exception as exc:
            say("Falha WebSocket upstream: "+type(exc).__name__)
            if not started:
                try:self.reply(502,b"Falha na conexao WebSocket com o FygoOS.\n")
                except OSError:pass
        finally:
            if upstream is not None:upstream.close()
    def handle_proxy(self):
        if not self.valid_request():
            self.reply(400,b"Host ou requisicao invalida. Acesse pelo endereco informado no terminal.\n");return
        p=urllib.parse.urlsplit(self.path).path
        if p=="/__fygo_ptbr_health" and self.command in ("GET","HEAD"):
            ok=self.app.originals_ok()
            self.reply(200 if ok else 503,b"PT-BR ativo\n" if ok else b"Versao do FygoOS alterada: reinicie/verifique o proxy.\n")
            return
        if not self.app.originals_ok():
            if not self.app.read_only_error:
                say("ATENCAO: versao dos assets mudou. Proxy suspenso; original continua funcionando.")
                self.app.read_only_error=True
            self.reply(503,b"Versao do FygoOS alterada. Verifique o pacote de traducao.\n");return
        if p=="/__fygo_ptbr_apps" and self.command in ("GET", "HEAD"):
            status = {"Docker": {"active": bool(self.app.docker_static) and self.app.docker_ok(),
                                 "strings": 640 if self.app.docker_static else 0,
                                 "resources": sorted(self.app.docker_static)}}
            if self.app.extra_apps is not None:
                status.update(self.app.extra_apps.status())
            self.reply(200, json.dumps(status, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
            return
        if self.command in ("GET","HEAD") and p in self.app.static:
            content,kind=self.app.static[p]
            self.reply(200,content,kind)
            return
        if self.command in ("GET", "HEAD") and p in self.app.docker_static and self.app.docker_ok():
            content, kind = self.app.docker_static[p]
            self.reply(200, content, kind)
            return
        if self.command in ("GET", "HEAD") and self.app.extra_apps is not None:
            resource = self.app.extra_apps.get(p)
            if resource is not None:
                self.reply(200, *resource)
                return
        if self.headers.get("Upgrade","").lower()=="websocket" and "upgrade" in tokens(self.headers):
            self.websocket()
            return
        self.forward()

for method in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","PROPFIND","PROPPATCH","MKCOL","COPY","MOVE","LOCK","UNLOCK","REPORT"):
    setattr(Handler,"do_"+method,Handler.handle_proxy)

def main():
    base=Path(__file__).resolve().parent
    a=argparse.ArgumentParser(description="Proxy PT-BR v4 experimental, com tradução do catálogo oficial. Não modifica o sistema FygoOS.")
    a.add_argument("--root",default="/usr/trim/www")
    a.add_argument("--installer",default=str(base/"fygo-pt-br-v2.py"))
    a.add_argument("--locale",default=str(base/"pt-BR-corrigido.zip"))
    a.add_argument("--apps-root",default="/var/apps",help="Raiz dos aplicativos instalados no NAS")
    a.add_argument("--bind",default="127.0.0.1",help="IPv4 privado do NAS (informe explicitamente para acesso pela LAN)")
    a.add_argument("--port",default=5680,type=int)
    a.add_argument("--public-host",help="Host:porta externo, quando diferente do bind")
    a.add_argument("--upstream-host",default="127.0.0.1")
    a.add_argument("--upstream-port",default=5666,type=int)
    a.add_argument("--timeout",default=180,type=int)
    args=a.parse_args()
    ip=ipaddress.ip_address(args.bind)
    if not (ip.is_private or ip.is_loopback) or ip.is_unspecified or ip.version!=4:
        raise RuntimeError("Use um IPv4 privado ou de loopback específico; não exponha este proxy à internet.")
    if args.port==args.upstream_port and args.upstream_host in (args.bind,"127.0.0.1","localhost"):
        raise RuntimeError("Use uma porta do proxy diferente da porta do FygoOS original para evitar loop.")
    server=ProxyServer((args.bind,args.port),Handler)
    server.app=App(args)
    say(f"Proxy PT-BR: http://{server.app.external}/")
    say(f"Upstream original: http://{args.upstream_host}:{args.upstream_port}/")
    extra_count = len(server.app.extra_apps.static) if server.app.extra_apps is not None else 0
    say(f"Servindo {len(server.app.static) + len(server.app.docker_static) + extra_count} arquivos modificados, sem gravar no FygoOS.")
    say("Mantenha esta sessão aberta. Ctrl+C encerra o proxy.")
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=="__main__":
    try:main()
    except Exception as exc:
        say("ERRO: "+str(exc));sys.exit(1)
