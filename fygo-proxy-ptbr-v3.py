#!/usr/bin/env python3
"""Experimental, LAN-only FygoOS PT-BR HTTP reverse proxy v3.
No changes are made to /usr/trim/www, the original nginx or its service.
Uses only the Python standard library. WebSocket upgrades are relayed as bytes.
"""
import argparse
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
    "trim.photos":"photos", "trim.file-manager.trash":"recycleBin",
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
        self.up_host=args.upstream_host
        self.up_port=args.upstream_port
        self.external=args.public_host or f"{args.bind}:{args.port}"
        self.expected_hosts={self.external.lower()}
        self.bind=args.bind
        self.port=args.port
        self.timeout=args.timeout
        self.read_only_error=False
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
            self.send_response_only(resp.status,resp.reason)
            dynamic=tokens(resp.headers)
            drop=HOP|dynamic|{"server"}
            if resp.chunked:drop.add("content-length")
            for k,v in resp.getheaders():
                if k.lower() in drop:continue
                if k.lower()=="location":v=self.redirect_location(v)
                self.send_header(k,v)
            self.send_header("Connection","close")
            self.end_headers()
            started=True
            if self.command=="HEAD" or resp.status in (204,304):return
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
        if self.command in ("GET","HEAD") and p in self.app.static:
            content,kind=self.app.static[p]
            self.reply(200,content,kind)
            return
        if self.headers.get("Upgrade","").lower()=="websocket" and "upgrade" in tokens(self.headers):
            self.websocket()
            return
        self.forward()

for method in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","PROPFIND","PROPPATCH","MKCOL","COPY","MOVE","LOCK","UNLOCK","REPORT"):
    setattr(Handler,"do_"+method,Handler.handle_proxy)

def main():
    base=Path(__file__).resolve().parent
    a=argparse.ArgumentParser(description="Proxy PT-BR experimental. Não modifica o sistema FygoOS.")
    a.add_argument("--root",default="/usr/trim/www")
    a.add_argument("--installer",default=str(base/"fygo-pt-br-v2.py"))
    a.add_argument("--locale",default=str(base/"pt-BR-corrigido.zip"))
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
    say(f"Servindo {len(server.app.static)} arquivos modificados, sem gravar no FygoOS.")
    say("Mantenha esta sessão aberta. Ctrl+C encerra o proxy.")
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=="__main__":
    try:main()
    except Exception as exc:
        say("ERRO: "+str(exc));sys.exit(1)
