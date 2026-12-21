"""Optional Portuguese localization for installed Fygo TV, Photos and Fygo Seek.

Each app is activated only on the validated frontend build. Files owned by the
app and the native HTTP services are read-only inputs.
"""
import collections
import hashlib
import json
import re
import zipfile
from pathlib import Path

SPECS = {
    'trim.download-center': {
        'label': 'Downloads', 'prefix': '/apps/download', 'builtin': 'apps/download',
        'assets': {'rw4wIjYoJjojWMjX.js': '1f4036176b26a394e87fabef605695e1dfb4c4f5388306c9c069f1ff76b17412'},
        'locales': {'download.json': 'eb90eb0845af397e46b522f14c5e6d0afac1ff2b89f6b08a6ea65eb4154b180e',
                    'download-setting.json': '6bc0b3fd941d35a2977626fcfd9208ea17512cdd287e1d4a86fbcaa54c1dc644'},
    },
    'trim.media': {
        'label': 'Fygo TV', 'prefix': '/v',
        'assets': {'14a77ac952fc83b785b65592c335e16d-DtJl9fjj.js': 'fdbf1bc37a874cf09916f3aa89d11b1569519e9e669c8b36b5e54c2a2ecee025'},
        'locales': {'international.json': 'f6242e29736ec83e15e310bd7b9a30ea692e501e7555aa27975a5cea5bd1b18a',
                    'media.json': 'e0dd4fccccc1f43825c568bdaae6f304790da3a770bf8a168df685d42e09dbf6'},
    },
    'trim.photos': {
        'label': 'Fotos', 'prefix': '/p',
        'assets': {'CSaaZoO8GCsqB2va.js': '45be73d7a3a7b53ef9bd82b223ab3daa1ae655f7b9541721799cb02af48494a6',
                   'C_VrIff-g-zn6fUc.js': 'acfe3ad1d87c55eb5db45ef5da3d81222313df887325422150bc5c3de6e66c22'},
        'locales': {'photos.json': '8918508b68df11c14b1594a0194766e1e4186e11ca911a2d2e214df2c0e59829'},
    },
    'trim.seek': {
        'label': 'Fygo Seek', 'prefix': '/seek/static',
        'assets': {'main-SKGl_xm7.js': 'c1dd2e8198984103962acb4a99ec764a2506a8742f1ac8fd8240bb519821cd0e'},
        'locales': {'app-web-international.json': '7984efffb5398bd1f784964da72c9c5be99d0153583381c91c25bd09ed79b6b4',
                    'app-web-mainland.json': '9d51831dfdb7619ec1d203a56fa23c9d6c22db16008c957a80a7fdee19ba7fec',
                    'app-web.json': '316a85fafb4871ab63de5cffd1a3954c77b0f1575a48ab7232607b0226b61c4b'},
    },
}

DAYJS = {
    'name':'pt-br',
    'weekdays':['domingo','segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado'],
    'weekdaysShort':['dom','seg','ter','qua','qui','sex','sáb'],
    'weekdaysMin':['do','se','te','qu','qi','se','sá'],
    'months':['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'],
    'monthsShort':['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'],
    'weekStart':0,
    'formats':{'LT':'HH:mm','LTS':'HH:mm:ss','L':'DD/MM/YYYY','LL':'D [de] MMMM [de] YYYY','LLL':'D [de] MMMM [de] YYYY [às] HH:mm','LLLL':'dddd, D [de] MMMM [de] YYYY [às] HH:mm'},
    'relativeTime':{'future':'em %s','past':'há %s','s':'alguns segundos','m':'um minuto','mm':'%d minutos','h':'uma hora','hh':'%d horas','d':'um dia','dd':'%d dias','M':'um mês','MM':'%d meses','y':'um ano','yy':'%d anos'},
}

PLAYER_PT = {
    'LANG':'pt', 'TEXT': {
        'ERROR_TYPES':{
            'network':{'code':1,'msg':'Falha no download do vídeo'},
            'mse':{'code':2,'msg':'Erro ao anexar o fluxo'},
            'parse':{'code':3,'msg':'Erro de análise'},
            'format':{'code':4,'msg':'Formato incorreto'},
            'decoder':{'code':5,'msg':'Erro de decodificação'},
            'runtime':{'code':6,'msg':'Erro de execução'},
            'timeout':{'code':7,'msg':'Tempo limite de reprodução excedido'},
            'other':{'code':8,'msg':'Outro erro'},
        },
        'HAVE_NOTHING':'Ainda não há informações sobre a mídia',
        'HAVE_METADATA':'Os metadados de áudio ou vídeo estão disponíveis',
        'HAVE_CURRENT_DATA':'Há dados da posição atual, mas insuficientes para o próximo quadro',
        'HAVE_FUTURE_DATA':'Os dados atuais e ao menos um quadro adicional estão disponíveis',
        'HAVE_ENOUGH_DATA':'Há dados suficientes para iniciar a reprodução',
        'NETWORK_EMPTY':'Áudio ou vídeo ainda não inicializado', 'NETWORK_IDLE':'A mídia está ativa e a rede está ociosa',
        'NETWORK_LOADING':'O navegador está baixando dados', 'NETWORK_NO_SOURCE':'Nenhuma fonte de áudio ou vídeo encontrada',
        'MEDIA_ERR_ABORTED':'A solicitação foi cancelada pelo usuário', 'MEDIA_ERR_NETWORK':'Erro no download',
        'MEDIA_ERR_DECODE':'Erro de decodificação', 'MEDIA_ERR_SRC_NOT_SUPPORTED':'Áudio ou vídeo incompatível',
        'REPLAY':'Reproduzir novamente', 'ERROR':'Sem conexão com a rede', 'PLAY_TIPS':'Reproduzir', 'PAUSE_TIPS':'Pausar',
        'PLAYNEXT_TIPS':'Reproduzir próximo', 'DOWNLOAD_TIPS':'Baixar', 'ROTATE_TIPS':'Girar', 'RELOAD_TIPS':'Recarregar',
        'FULLSCREEN_TIPS':'Tela cheia', 'EXITFULLSCREEN_TIPS':'Sair da tela cheia', 'CSSFULLSCREEN_TIPS':'Tela cheia',
        'EXITCSSFULLSCREEN_TIPS':'Sair da tela cheia', 'TEXTTRACK':'Legendas', 'PIP':'Imagem sobre imagem',
        'SCREENSHOT':'Capturar tela', 'LIVE':'AO VIVO', 'OFF':'Desativado', 'OPEN':'Abrir',
        'MINI_DRAG':'Clique e segure para arrastar', 'MINISCREEN':'Minirreprodutor', 'REFRESH_TIPS':'Tente novamente',
        'REFRESH':'Atualizar', 'FORWARD':'Avançar', 'LIVE_TIP':'Ao vivo',
    },
}


def as_js(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':'))


def replace_many(text, replacements):
    for old, new in replacements:
        if text.count(old) != 1:
            raise ValueError('Âncora desconhecida: ' + old[:120])
        text = text.replace(old, new, 1)
    return text


def initial_preference(app, storage_key):
    """Migrate an existing browser once, then respect its per-app preference."""
    mark = 'fygo-ptbr-initialized-' + app
    return ('try{if(localStorage.getItem("fygo-ptbr-language")==="pt-BR"&&!localStorage.getItem(' + as_js(mark) + '))'
            '{localStorage.setItem(' + as_js(storage_key) + ',"pt-BR");localStorage.setItem(' + as_js(mark) + ',"1")}}catch{}')


def widget_code(template, shared, semi):
    code = template.replace('const __fygoDockerWidgets={...gy,...gh,',
                            'const __fygoAppWidgetTranslations={...'+shared+',...'+semi+',',1)
    if code == template:
        raise ValueError('Modelo PT-BR de componentes inválido.')
    code = code.replace('...gh.', '...'+semi+'.')
    return (code + 'function __fygoMergeWidgets(base,pt){let out={...base};for(const[k,v]of Object.entries(pt))'
            '{const old=base[k];if(old&&v&&typeof old==="object"&&typeof v==="object"&&!Array.isArray(old)&&!Array.isArray(v))'
            'out[k]=__fygoMergeWidgets(old,v);else if(old===undefined||typeof old===typeof v)out[k]=v}return out}'
            'const __fygoAppWidgets=__fygoMergeWidgets({...'+shared+',...'+semi+'},__fygoAppWidgetTranslations);')


def patch_media(js, common):
    return replace_many(js, [
        ('li=Qn(pr),ui=', 'li=[...Qn(pr),`pt-BR`],ui='),
        ('"de-DE":{htmlLang:`de-DE`,nativeName:`Deutsch`}},sr=',
         '"de-DE":{htmlLang:`de-DE`,nativeName:`Deutsch`},"pt-BR":{htmlLang:`pt-BR`,nativeName:`Português (Brasil)`}},sr='),
        ('Eo=fi(),Do=', 'Eo=(()=>{'+initial_preference('media','trim.media/language')+';return fi()})(),Do='),
        ('O.registerMessages(`de-DE`,ko),O.setFallbackLocale(I)',
         'O.registerMessages(`de-DE`,ko),O.registerMessages(`pt-BR`,{...Ao,...'+as_js(common)+'}),O.setFallbackLocale(I)'),
        ('"de-DE":`Unbekannte Fehler`},Mc=', '"de-DE":`Unbekannte Fehler`,"pt-BR":`Erro desconhecido`},Mc='),
    ])


def patch_download(js, common, widgets):
    return replace_many(js, [
        ('e.de_DE="de-DE",e))(Jl||{})', 'e.de_DE="de-DE",e.pt_BR="pt-BR",e))(Jl||{})'),
        ('BP=["en-US","ja-JP","de-DE","zh-CN"]', 'BP=["en-US","ja-JP","de-DE","zh-CN","pt-BR"]'),
        ('Ct.registerMessages("de-DE",bz);Ct.setFallbackLocale(Ma)',
         'Ct.registerMessages("de-DE",bz);Ct.registerMessages("pt-BR",{...xz,...'+as_js(common)+'});Ct.setFallbackLocale(Ma)'),
        ('u_={lookupCookie:"language",caches:["cookie"]}',
         'u_={lookupCookie:"language",lookupLocalStorage:"fygo-ptbr-language",'
         'order:["localStorage","querystring","cookie","sessionStorage","navigator","htmlTag"],'
         'caches:["localStorage","cookie"],cookieMinutes:1440*365}'),
        ('$t.on("initialized",()=>{jP()});',
         'const __fygoDownloadLanguage=e=>{Ct.setLocale(e==="pt-BR"?"pt-BR":Ma);'
         'if(typeof document!=="undefined"&&e==="pt-BR"){document.documentElement.lang="pt-BR";'
         'if(document.title==="Download")document.title="Downloads"}};'
         '$t.on("initialized",()=>{jP();__fygoDownloadLanguage($t.language)});'
         '$t.on("languageChanged",__fygoDownloadLanguage);'),
        ('const oU={[Jl.zh_CN]', widget_code(widgets,'tU','N_')+'const oU={[Jl.zh_CN]'),
        ('[Jl.en_US]:{...tU,...N_}},sU=', '[Jl.en_US]:{...tU,...N_},[Jl.pt_BR]:__fygoAppWidgets},sU='),
    ])


def patch_photos_i18n(js, common):
    return replace_many(js, [
        ('e.it_IT=`it-IT`,e}({}),Qi=', 'e.it_IT=`it-IT`,e.pt_BR=`pt-BR`,e}({}),Qi='),
        ('Qi=[`zh-CN`,`en-US`,`ja-JP`,`de-DE`,`fr-FR`,`es-ES`]', 'Qi=[`zh-CN`,`en-US`,`ja-JP`,`de-DE`,`fr-FR`,`es-ES`,`pt-BR`]'),
        ('ta={"zh-CN":', 'ta={"pt-BR":[`pt-BR`,`en-US`],"zh-CN":'),
        ('var ca={[B.zh_CN]', 'ia.default.locale('+as_js(DAYJS)+',null,true);var ca={[B.pt_BR]:`pt-br`,[B.zh_CN]'),
        ('O.registerMessages(`it-IT`,rc),k.use(D)',
         'O.registerMessages(`it-IT`,rc),O.registerMessages(`pt-BR`,{...ec,...'+as_js(common)+'}),k.use('+as_js(PLAYER_PT)+'),k.use(D)'),
        ('var lc={[B.zh_CN]', 'var lc={[B.pt_BR]:`pt`,[B.zh_CN]'),
        ('lookupLocalStorage:`trim.photos/language`},_c=new Qn',
         'lookupLocalStorage:`trim.photos/language`},__fygoPhotosPreference=(()=>{'+initial_preference('photos','trim.photos/language')+'})(),_c=new Qn'),
        ('O.setLocale(fc(t)),typeof document<`u`&&(document.documentElement.lang=typeof e==`string`?e:t)',
         'O.setLocale(fc(t)),typeof document<`u`&&(document.documentElement.lang=typeof e==`string`?e:t,t===`pt-BR`&&document.title===`Photos`?document.title=`Fotos`:t!==`pt-BR`&&document.title===`Fotos`&&(document.title=`Photos`))'),
    ])


def patch_photos_entry(js, widgets):
    return replace_many(js, [
        ('{label:`Italiano（Italia）`,value:n.it_IT}].filter',
         '{label:`Italiano（Italia）`,value:n.it_IT},{label:`Português (Brasil)`,value:n.pt_BR}].filter'),
        ('il={[n.zh_CN]:`24`', 'il={[n.pt_BR]:`24`,[n.zh_CN]:`24`'),
        ('value:(a==null||(e=a.data)==null?void 0:e.language)??n.zh_CN,options:rl,onChange:async e=>{var t;let n=await s({language:e,timeFormat:il[e]})',
         'value:i.language===`pt-BR`?`pt-BR`:((a==null||(e=a.data)==null?void 0:e.language)??n.zh_CN),options:rl,onChange:async e=>{if(e===`pt-BR`){await i.changeLanguage(e);K.success(r(`globalSettings.saveSuccess`));return}var t;let n=await s({language:e,timeFormat:il[e]})'),
        ('let e=t.data.language;n.language!==e&&n.changeLanguage(e),r.current=!0',
         'let e=t.data.language;try{if(localStorage.getItem(`trim.photos/language`)===`pt-BR`)e=`pt-BR`}catch{}n.language!==e&&n.changeLanguage(e),r.current=!0'),
        ('rg={"zh-CN":{...zr,...Mt}', 'rg={"zh-CN":{...zr,...Mt}'),
        ('"it-IT":{...Qh,...Nt}};document.addEventListener(',
         '"it-IT":{...Qh,...Nt}};'+widget_code(widgets,'Yh','Ft')+'rg["pt-BR"]=__fygoAppWidgets;document.addEventListener('),
    ])


def patch_seek(js, common, widgets):
    migration = ('try{if(localStorage.getItem("fygo-ptbr-language")==="pt-BR"&&!localStorage.getItem("fygo-ptbr-initialized-seek"))'
                 '{localStorage.setItem("fygo-ptbr-initialized-seek","1");return "pt-BR"}}catch{}')
    return replace_many(js, [
        ('Sze();const Y2={', 'Sze();bi.locale('+as_js(DAYJS)+',null,true);const Y2={"pt-BR":{browserExtensionLocale:"en",order:6},'),
        ('_st={"zh-CN":', '_st={"pt-BR":"Português (Brasil)","zh-CN":'),
        ('oH={"zh-CN":', 'oH={"pt-BR":"pt-BR","zh-CN":'),
        ('if(n.startsWith("es"))return"es-ES"}return e};console.log("navigator.language"',
         'if(n.startsWith("es"))return"es-ES";if(n.startsWith("pt"))return"pt-BR"}return e};console.log("navigator.language"'),
        ('const Mze=(e=yh)=>Rze()||kze(e)||e;', 'const Mze=(e=yh)=>{'+migration+'return Rze()||kze(e)||e};'),
        ('eo.registerMessages("de-DE",NG);eo.setFallbackLocale',
         'eo.registerMessages("de-DE",NG);eo.registerMessages("pt-BR",{...MG,...'+as_js(common)+'});eo.setFallbackLocale'),
        ('$Ue={"zh-CN":', '$Ue={"pt-BR":"pt-BR","zh-CN":'),
        ('zee={"zh-CN":', 'zee={"pt-BR":"pt-br","zh-CN":'),
        ('hH={"zh-CN":{...pze,...iw}', 'hH={"zh-CN":{...pze,...iw}'),
        (';Uee($ee);const Tn=', ';'+widget_code(widgets,'ize','Z$e')+'hH["pt-BR"]=__fygoAppWidgets;Uee($ee);const Tn='),
    ])


def patch_asset(app, filename, data, common, widgets):
    text = data.decode('utf-8')
    if app == 'trim.download-center':
        return patch_download(text, common, widgets).encode('utf-8')
    if app == 'trim.media':
        return patch_media(text, common).encode('utf-8')
    if app == 'trim.photos':
        patch = patch_photos_i18n(text, common) if filename.startswith('CSaa') else patch_photos_entry(text, widgets)
        return patch.encode('utf-8')
    return patch_seek(text, common, widgets).encode('utf-8')


def fingerprint(path):
    stat = path.stat()
    return stat.st_ino, stat.st_size, stat.st_mtime_ns


def read_verified(path, expected):
    before = fingerprint(path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected or before != fingerprint(path):
        raise ValueError('Build diferente da versão de referência: '+path.name)
    return data, before


class ExtraApps:
    def __init__(self, app_root, archive, validator, common, widgets, log, desktop_root='/usr/trim/www'):
        self.static = {}
        self.owner = {}
        self.signatures = {}
        self.counts = {}
        self.log = log
        app_root = Path(app_root)
        expected = {f'{app}/{name}' for app, spec in SPECS.items() for name in spec['locales']}
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            if len(names) != len(expected) or set(names) != expected:
                raise ValueError('Estrutura inválida de apps-ptbr.zip.')
            payload = {}
            for member in z.infolist():
                if member.file_size > 5*1024*1024:
                    raise ValueError('Dicionário de aplicativo excede o limite.')
                payload[member.filename] = validator.json_load(z.read(member))
        for app, spec in SPECS.items():
            try:
                base = Path(desktop_root)/spec['builtin'] if 'builtin' in spec else app_root/app/'target/static'
                signatures = {}
                resources = {}
                counts = collections.Counter()
                for filename, expected_hash in spec['assets'].items():
                    path = base/'assets'/filename
                    data, stat = read_verified(path, expected_hash)
                    signatures[path] = (stat, expected_hash)
                    resources[spec['prefix']+'/assets/'+filename] = (patch_asset(app,filename,data,common,widgets), 'text/javascript; charset=utf-8')
                for filename, expected_hash in spec['locales'].items():
                    path = base/'locales/en-US'/filename
                    data, stat = read_verified(path, expected_hash)
                    signatures[path] = (stat, expected_hash)
                    problems = []
                    dictionary = validator.validate(validator.json_load(data), payload[app+'/'+filename], filename, problems, counts, False)
                    if problems:
                        raise ValueError('Parâmetros divergentes em '+', '.join(problems[:3]))
                    resources[spec['prefix']+'/locales/pt-BR/'+filename] = (validator.canon_json(dictionary), 'application/json; charset=utf-8')
                self.static.update(resources)
                self.owner.update({route: app for route in resources})
                self.signatures[app] = signatures
                self.counts[app] = dict(counts)
                log(f"{spec['label']}: {counts['strings']} textos, {len(resources)} recursos PT-BR habilitados.")
            except (OSError, ValueError, UnicodeError, SystemExit) as error:
                log(f"{spec['label']}: tradução opcional indisponível ({error}).")

    def originals_ok(self, app):
        for path, (previous, expected) in self.signatures.get(app, {}).items():
            try:
                current = fingerprint(path)
                if current != previous:
                    _, verified = read_verified(path, expected)
                    self.signatures[app][path] = (verified, expected)
            except (OSError, ValueError):
                return False
        return app in self.signatures

    def get(self, path):
        app = self.owner.get(path)
        return self.static[path] if app is not None and self.originals_ok(app) else None

    def status(self):
        return {spec['label']: {'active': self.originals_ok(app), 'strings': self.counts.get(app,{}).get('strings',0),
                                'resources': sorted(route for route, owner in self.owner.items() if owner == app)}
                for app, spec in SPECS.items()}
