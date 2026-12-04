# -*- coding: utf-8 -*-
"""
================================================================================
G3 PLUGINS - PAINEL LATERAL RECOLHIVEL (TQS EAG)
================================================================================
Painel flutuante sem borda acoplado a borda direita da janela do TQS EAG:
  - Recolhido: abinha vertical discreta ("G3") na borda direita do EAG.
  - Expandido: Central completa do G3 Plugins (tema azul claro e branco) com
    navegacao por categorias:
      * Formas (com abas Ferramentas / Tabelas e selecao multipla)
      * Escadas (Desenhar Escada, Armar Escada)
      * Armacao de Laje (Horizontal, Vertical, Capitel, Furos)
      * Armacao de Puncao (Copiar Pilar, Transportar / Colar Pilar)
      * Arredondar Valor Cota (atalho direto)
      * Como Usar (manual interativo)
Usa apenas biblioteca padrao do Python (tkinter + ctypes), sem depender de pywin32.
================================================================================
"""
import os
import sys
import json
import time
import shutil
import ctypes
import traceback
import subprocess
import unicodedata
from ctypes import wintypes

TEMP_DIR = os.environ.get("TEMP", os.path.dirname(os.path.abspath(__file__)))
PID_FILE = os.path.join(TEMP_DIR, "g3_painel_lateral.pid")
STOP_FILE = os.path.join(TEMP_DIR, "g3_painel_lateral.stop")
FILA_FILE = os.path.join(TEMP_DIR, "g3_formas_fila.json")
LOG_FILE = os.path.join(TEMP_DIR, "g3_painel_lateral.log")

# ==============================================================================
# WIN32 HELPERS VIA CTYPES (64-BIT SAFE, ZERO DEPENDENCIA DE PYWIN32)
# ==============================================================================
_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32

_WM_COMMAND = 0x0111
_MF_BYPOSITION = 0x00000400
_GA_ROOTOWNER = 3
_GW_OWNER = 4

_EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_user32.EnumWindows.argtypes = [_EnumWindowsProc, wintypes.LPARAM]
_user32.EnumWindows.restype = wintypes.BOOL
_user32.IsWindow.argtypes = [wintypes.HWND]
_user32.IsWindow.restype = wintypes.BOOL
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsWindowVisible.restype = wintypes.BOOL
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.IsIconic.restype = wintypes.BOOL
_user32.GetForegroundWindow.argtypes = []
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.restype = wintypes.BOOL
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextLengthW.restype = ctypes.c_int
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowTextW.restype = ctypes.c_int
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_user32.GetParent.argtypes = [wintypes.HWND]
_user32.GetParent.restype = wintypes.HWND
_user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
_user32.GetWindow.restype = wintypes.HWND
_user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
_user32.GetAncestor.restype = wintypes.HWND
_user32.GetMenu.argtypes = [wintypes.HWND]
_user32.GetMenu.restype = wintypes.HMENU
_user32.GetMenuItemCount.argtypes = [wintypes.HMENU]
_user32.GetMenuItemCount.restype = ctypes.c_int
_user32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_user32.GetSubMenu.restype = wintypes.HMENU
_user32.GetMenuItemID.argtypes = [wintypes.HMENU, ctypes.c_int]
_user32.GetMenuItemID.restype = wintypes.UINT
_user32.GetMenuStringW.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT]
_user32.GetMenuStringW.restype = ctypes.c_int
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.PostMessageW.restype = wintypes.BOOL


def _log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), msg))
    except Exception:
        pass


def _norm_txt(txt):
    s = (txt or "").replace("&", "").strip().lower()
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _get_window_text(hwnd):
    if not hwnd:
        return ""
    n = _user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    _user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _get_window_rect(hwnd):
    rc = wintypes.RECT()
    if _user32.GetWindowRect(hwnd, ctypes.byref(rc)):
        return (rc.left, rc.top, rc.right, rc.bottom)
    return None


def _get_menu_string(hmenu, pos):
    buf = ctypes.create_unicode_buffer(256)
    _user32.GetMenuStringW(hmenu, pos, buf, 256, _MF_BYPOSITION)
    return buf.value


def _processo_vivo(pid):
    try:
        pid = int(pid)
        if pid <= 0:
            return False
        SYNCHRONIZE = 0x00100000
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = _kernel32.OpenProcess(
            SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid
        )
        if not handle:
            return False
        exit_code = ctypes.c_ulong(0)
        ok = _kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        _kernel32.CloseHandle(handle)
        return bool(ok and exit_code.value == 259)
    except Exception:
        return False


def _localizar_pythonw():
    """Encontra pythonw.exe mesmo quando chamado de dentro do Python embutido do TQS EAG."""
    candidatos = []
    for base in (getattr(sys, "base_prefix", ""), getattr(sys, "exec_prefix", ""), sys.prefix):
        if base:
            candidatos.append(os.path.join(base, "pythonw.exe"))
            candidatos.append(os.path.join(base, "python.exe"))
    if sys.executable and "python" in os.path.basename(sys.executable).lower():
        dir_exe = os.path.dirname(sys.executable)
        candidatos.append(os.path.join(dir_exe, "pythonw.exe"))
        candidatos.append(sys.executable)
    for nome in ("pythonw", "python"):
        w = shutil.which(nome)
        if w and "WindowsApps" not in w:
            candidatos.append(w)
    for c in candidatos:
        if c and os.path.exists(c):
            return c
    return None


def _eh_janela_eag(hwnd):
    if not hwnd or not _user32.IsWindowVisible(hwnd):
        return False
    t_up = _get_window_text(hwnd).upper()
    if not t_up:
        return False
    return (
        t_up.startswith("EAG -")
        or t_up == "EAG"
        or "EDITOR DE APLICA" in t_up
        or ("EAG" in t_up and "[" in t_up and "]" in t_up)
    )


def _buscar_hwnd_eag_ativo():
    """Retorna o HWND da janela principal do TQS EAG (priorizando a em foco)."""
    fg = _user32.GetForegroundWindow()
    if _eh_janela_eag(fg):
        return int(fg)
    if fg:
        root_fg = _user32.GetAncestor(fg, _GA_ROOTOWNER)
        if _eh_janela_eag(root_fg):
            return int(root_fg)

    encontrados = []

    def _cb(hwnd, _lparam):
        if _eh_janela_eag(hwnd):
            encontrados.append(int(hwnd))
        return True

    _user32.EnumWindows(_EnumWindowsProc(_cb), 0)
    return encontrados[0] if encontrados else 0


def cmd_toggle_painel_lateral(eag, tqsjan):
    """Ativa ou desativa o Painel Lateral recolhivel na borda direita do TQS EAG."""
    try:
        if os.path.exists(PID_FILE):
            try:
                with open(PID_FILE, "r", encoding="utf-8") as f:
                    pid_antigo = int((f.read() or "0").strip())
            except Exception:
                pid_antigo = 0

            if _processo_vivo(pid_antigo):
                with open(STOP_FILE, "w", encoding="utf-8") as f:
                    f.write("stop")
                eag.msg.Print("G3 Plugins: Painel Lateral desativado.")
                eag.msg.PrintStatus("Painel Lateral desativado.")
                return
            else:
                try:
                    os.remove(PID_FILE)
                except Exception:
                    pass

        if os.path.exists(STOP_FILE):
            try:
                os.remove(STOP_FILE)
            except Exception:
                pass

        py_exe = _localizar_pythonw()
        if not py_exe:
            eag.msg.Print("G3 Plugins: Nao foi possivel localizar pythonw.exe para abrir o Painel Lateral.")
            return

        script_path = os.path.abspath(__file__)
        hwnd_eag = _buscar_hwnd_eag_ativo()
        cmd = [py_exe, script_path, "--daemon"]
        if hwnd_eag:
            cmd.extend(["--hwnd", str(hwnd_eag)])

        creationflags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
        subprocess.Popen(
            cmd,
            close_fds=True,
            creationflags=creationflags,
            cwd=os.path.dirname(script_path),
        )
        eag.msg.Print("G3 Plugins: Painel Lateral ativado na borda direita!")
        eag.msg.PrintStatus("Painel Lateral G3 ativado!")
    except Exception as e:
        _log("Erro em cmd_toggle_painel_lateral: " + traceback.format_exc())
        try:
            from TQS import TQSUtil
            TQSUtil.ShowException(e)
        except Exception:
            pass


# ==============================================================================
# DISPATCH DE COMANDOS PARA O MENU 'G3 PLUGINS' DO TQS EAG
# ==============================================================================
def _encontrar_menu_id(hwnd_eag, nome_item):
    """Localiza o ID Win32 de qualquer item dentro da arvore do menu 'G3 Plugins'."""
    hmenu = _user32.GetMenu(hwnd_eag)
    if not hmenu:
        return None

    alvo = _norm_txt(nome_item)

    def _buscar_sub(menu_h, em_g3=False):
        cnt = _user32.GetMenuItemCount(menu_h)
        if cnt <= 0:
            return None
        for i in range(cnt):
            s = _norm_txt(_get_menu_string(menu_h, i))
            sub = _user32.GetSubMenu(menu_h, i)
            if sub:
                prox_g3 = em_g3 or ("g3" in s)
                achou = _buscar_sub(sub, em_g3=prox_g3)
                if achou is not None:
                    return achou
            else:
                if em_g3 and s == alvo:
                    mid = _user32.GetMenuItemID(menu_h, i)
                    if mid and mid != 0xFFFFFFFF:
                        return int(mid)
        return None

    return _buscar_sub(hmenu, em_g3=False)


def _encontrar_menu_id_global(hwnd_eag, prefixo_item):
    """Localiza o ID Win32 de um item em qualquer menu do EAG (ex: Editar -> Desfazer)."""
    hmenu = _user32.GetMenu(hwnd_eag)
    if not hmenu:
        return None
    alvo = _norm_txt(prefixo_item)

    def _buscar_todos(menu_h):
        cnt = _user32.GetMenuItemCount(menu_h)
        if cnt <= 0:
            return None
        for i in range(cnt):
            s = _norm_txt(_get_menu_string(menu_h, i))
            # Remove atalho apos TAB (ex: "desfazer\tctrl+z" -> "desfazer")
            s_base = s.split("\t", 1)[0].strip()
            sub = _user32.GetSubMenu(menu_h, i)
            if sub:
                achou = _buscar_todos(sub)
                if achou is not None:
                    return achou
            else:
                if s_base == alvo or s_base.startswith(alvo + " "):
                    mid = _user32.GetMenuItemID(menu_h, i)
                    if mid and mid != 0xFFFFFFFF:
                        return int(mid)
        return None

    return _buscar_todos(hmenu)


def _enviar_ctrl_z(hwnd_eag):
    """Foca a janela do EAG e envia o atalho Ctrl+Z via Win32 keybd_event."""
    try:
        _user32.SetForegroundWindow(hwnd_eag)
    except Exception:
        pass
    time.sleep(0.05)
    VK_CONTROL = 0x11
    VK_Z = 0x5A
    KEYEVENTF_KEYUP = 0x0002
    _user32.keybd_event(VK_CONTROL, 0, 0, 0)
    _user32.keybd_event(VK_Z, 0, 0, 0)
    _user32.keybd_event(VK_Z, 0, KEYEVENTF_KEYUP, 0)
    _user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)


def _extrair_nome_desenho(titulo_eag):
    """Extrai o nome do DWG atual a partir do titulo da janela do EAG."""
    if not titulo_eag:
        return "TQS EAG"
    if "[" in titulo_eag and "]" in titulo_eag:
        caminho = titulo_eag.split("[", 1)[1].rsplit("]", 1)[0].strip()
        if caminho:
            return os.path.basename(caminho)
    return titulo_eag


# ==============================================================================
# INTERFACE DO PAINEL LATERAL (HOME G3 PLUGINS + SUB-TELAS)
# ==============================================================================
def executar_daemon(hwnd_inicial=0, modo_preview=False):
    import tkinter as tk

    try:
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except Exception:
        pass

    ORDEM_FORMAS = [
        ("linha_de_corte", "Linha de Corte", "Conecta marcadores de corte",
         "Cria a linha de corte"),
        ("corrigir_vazios", "Corrigir Vazio e Indicador", "Vazios, indicadores de laje e shafts",
         "Corrige as linhas em X de vazios, remove setas de direção de laje e fecha shafts."),
        ("inverter_e_organizar", "Inverter e Organizar", "Bolinhas e anti-sobreposição",
         "Converte bolinhas de viga e laje mantendo a orientação original, puxa seta quando necessário e resolve sobreposições."),
        ("mudanca_secao_pilares", "Mudança de Seção Pilares", "Quadro lateral ampliado 1:25",
         "Detecta pilares com redução de seção, agrupa iguais e desenha o quadro lateral ampliado em escala 1:25."),
        ("pilares_poligonais", "Pilares Poligonais", "Detalhe construtivo e cotas do CG",
         "Detecta pilares poligonais (L, U, T, etc.) com ponto de CG (Nível 242), copia para a lateral em quadro organizado e cota todas as faces."),
        ("detalhe_eixo_pilar", "Detalhe Eixo Pilar", "Excentricidades < 5 cm ao eixo",
         "Detecta pilares com excentricidade menor que 5 cm em relação ao eixo, marca na planta e gera os detalhes circulares ampliados (DET. \"A\", \"B\"...) ao lado."),
        ("criar_cotas", "Criar Cotas", "Geral, pilares, contorno e detalhes",
         "Abre o painel de cotagem para Cota de Pilar, Cota Geral em 3 camadas e Cotar Detalhe."),
    ]

    ORDEM_TABELAS = [
        ("convencao_pilares", "Convenção de Pilares", "NASCE, CONTINUA, MORRE e REDUZ",
         "Desenha a legenda padrão dos pilares no estilo do escritório."),
        ("tabela_caa", "Classe de Agressividade (CAA)", "NBR 6118, cobrimentos, fck e a/c",
         "Lê CAA, cobrimentos e fck direto do EDIFICIO.DAT aplicando a Tabela 7.1."),
        ("resumo_quantitativo", "Resumo de Quantitativo", "Vigas, Pilares, Lajes e Totais",
         "Extrai área de fôrmas e volume de concreto do RESEST.DAT do edifício."),
        ("corte_esquematico", "Corte Esquemático", "Pavimentos, níveis e piso atual",
         "Desenha todos os pavimentos do EDIFICIO.DAT destacando o piso atual."),
    ]

    SUBMENUS_SIMPLES = {
        "escadas": (
            "Escadas",
            [
                ("Desenhar Escada", "Desenhar Escada", "Corte, planta baixa e 1º lance",
                 "Gera a geometria completa da escada em corte, planta baixa com cotas e corte do 1º lance."),
                ("Armar Escada", "Armar Escada", "Armação com ferros inteligentes",
                 "Lança armadura longitudinal e de distribuição com SmartRebar no corte e na planta da escada."),
            ],
        ),
        "lajes": (
            "Armação de Laje",
            [
                ("Armar Laje (Horizontal)", "Armar Laje (Horizontal)", "Faixas horizontais na laje",
                 "Lança automaticamente faixas horizontais de armadura positiva ou negativa na laje."),
                ("Armar Laje (Vertical)", "Armar Laje (Vertical)", "Faixas verticais na laje",
                 "Lança automaticamente faixas verticais de armadura positiva ou negativa na laje."),
                ("Armar Capitel", "Armar Capitel", "Reforço sobre pilares/capitéis",
                 "Gera as malhas de reforço superior e inferior sobre capitéis de lajes lisas ou cogumelo."),
                ("Armar Furos", "Armar Furos", "Reforço de borda em aberturas",
                 "Cria barras diagonais e paralelas de reforço em aberturas e furos de instalações."),
            ],
        ),
        "puncao": (
            "Armação de Punção",
            [
                ("Copiar Pilar da Planta", "Copiar Pilar da Planta", "Captura pilar na fôrma",
                 "Copia a geometria e coordenadas do pilar diretamente da planta de fôrmas."),
                ("Transportar / Colar Pilar", "Transportar / Colar Pilar", "Cola no desenho de punção",
                 "Insere o pilar copiado no desenho de detalhamento com perímetro crítico para conectores."),
            ],
        ),
    }

    # Paleta Azul Claro & Branco
    C_BG_TOP = "#e6f2ff"
    C_BG_TAB_RAIL = "#e2effe"
    C_BG_TAB_OFF = "#d4e7fd"
    C_WHITE = "#ffffff"
    C_CARD = "#f8fbff"
    C_CARD_HOVER = "#eef6ff"
    C_CARD_SEL = "#e6f1ff"
    C_BORDER = "#cfe4fc"
    C_BORDER_SEL = "#3b82f6"
    C_ACCENT = "#2563eb"
    C_ACCENT_DARK = "#1d4ed8"
    C_TEXT = "#0f172a"
    C_MUTED = "#475569"
    C_SUBTLE = "#64748b"

    TAB_W = 36
    TAB_H = 128
    PANEL_W = 352

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=C_BORDER)

    estado = {
        "expandido": True,
        "tela": "home",          # home | formas | escadas | lajes | puncao | pdf
        "aba_formas": "ferramentas",
        "selecionadas": {},
        "selecionadas_tabelas": {},
        "pasta_dat": "",
        "pavimento_dat": "",
        "hwnd_eag": hwnd_inicial,
        "visivel": True,
        "em_dialogo": False,
        "pdf_largura": 520,
        "ultimo_geom": None,
        "ultimo_dwg": "",
        "sem_eag_ticks": 0,
    }

    # Carrega logo_g3.png se existir
    logo_img = None
    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_g3.png")
    if os.path.exists(logo_path):
        try:
            from PIL import Image, ImageTk
            im = Image.open(logo_path).convert("RGBA")
            im.thumbnail((36, 36), Image.LANCZOS)
            logo_img = ImageTk.PhotoImage(im)
        except Exception:
            try:
                raw = tk.PhotoImage(file=logo_path)
                fator = max(1, raw.width() // 36)
                logo_img = raw.subsample(fator, fator)
            except Exception:
                logo_img = None

    # ==========================================================================
    # FRAME 1: ABINHA RECOLHIDA (LATERAL DIREITA)
    # ==========================================================================
    frame_aba = tk.Frame(root, bg=C_ACCENT, cursor="hand2")

    lbl_chev = tk.Label(
        frame_aba, text="‹", bg=C_ACCENT, fg=C_WHITE,
        font=("Segoe UI", 14, "bold"), cursor="hand2"
    )
    lbl_chev.pack(pady=(12, 2))

    lbl_g3 = tk.Label(
        frame_aba, text="G3", bg=C_ACCENT, fg=C_WHITE,
        font=("Segoe UI", 11, "bold"), cursor="hand2"
    )
    lbl_g3.pack(pady=(2, 4))

    lbl_sub_aba = tk.Label(
        frame_aba, text="P\nL\nU\nG\nI\nN", bg=C_ACCENT, fg="#bfdbfe",
        font=("Segoe UI", 7, "bold"), justify="center", cursor="hand2"
    )
    lbl_sub_aba.pack(pady=(0, 8))

    def _hover_aba(entrou):
        cor = C_ACCENT_DARK if entrou else C_ACCENT
        for w in (frame_aba, lbl_chev, lbl_g3, lbl_sub_aba):
            w.configure(bg=cor)

    def _expandir(ev=None):
        estado["expandido"] = True
        estado["ultimo_geom"] = None
        _render_modo()

    for w in (frame_aba, lbl_chev, lbl_g3, lbl_sub_aba):
        w.bind("<Button-1>", _expandir)
        w.bind("<Enter>", lambda e: _hover_aba(True))
        w.bind("<Leave>", lambda e: _hover_aba(False))

    # ==========================================================================
    # FRAME 2: PAINEL EXPANDIDO (AZUL CLARO E BRANCO)
    # ==========================================================================
    frame_painel = tk.Frame(root, bg=C_WHITE, highlightthickness=1, highlightbackground=C_BORDER)

    # --- CABECALHO ---
    hdr = tk.Frame(frame_painel, bg=C_BG_TOP, padx=14, pady=12)
    hdr.pack(fill="x")

    hdr_left = tk.Frame(hdr, bg=C_BG_TOP)
    hdr_left.pack(side="left", fill="x", expand=True)

    if logo_img is not None:
        logo_box = tk.Frame(hdr_left, bg=C_WHITE, padx=3, pady=3, highlightthickness=1, highlightbackground=C_BORDER)
        logo_box.pack(side="left", padx=(0, 10))
        lbl_logo = tk.Label(logo_box, image=logo_img, bg=C_WHITE)
        lbl_logo.image = logo_img
        lbl_logo.pack()
    else:
        lbl_logo = tk.Label(
            hdr_left, text="G3", bg=C_ACCENT, fg=C_WHITE,
            font=("Segoe UI", 11, "bold"), width=3, height=1, pady=5
        )
        lbl_logo.pack(side="left", padx=(0, 10))

    tit_box = tk.Frame(hdr_left, bg=C_BG_TOP)
    tit_box.pack(side="left", fill="x", expand=True)
    tk.Label(
        tit_box, text="G3 Engenharia", bg=C_BG_TOP, fg=C_TEXT,
        font=("Segoe UI", 12, "bold"), anchor="w"
    ).pack(fill="x")
    lbl_dwg = tk.Label(
        tit_box, text="G3 Plugins • TQS EAG", bg=C_BG_TOP, fg=C_ACCENT,
        font=("Segoe UI", 8), anchor="w"
    )
    lbl_dwg.pack(fill="x")

    hdr_btns = tk.Frame(hdr, bg=C_BG_TOP)
    hdr_btns.pack(side="right", anchor="n")

    def _recolher(ev=None):
        estado["expandido"] = False
        estado["ultimo_geom"] = None
        _render_modo()

    def _fechar_total(ev=None):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            if os.path.exists(STOP_FILE):
                os.remove(STOP_FILE)
        except Exception:
            pass
        root.destroy()

    btn_min = tk.Button(
        hdr_btns, text="›", command=_recolher,
        bg=C_WHITE, fg=C_MUTED, activebackground=C_CARD_HOVER, activeforeground=C_ACCENT,
        relief="flat", bd=0, font=("Segoe UI", 12, "bold"), width=2, cursor="hand2"
    )
    btn_min.pack(side="left", padx=(0, 4))

    btn_x = tk.Button(
        hdr_btns, text="✕", command=_fechar_total,
        bg=C_WHITE, fg=C_MUTED, activebackground="#fee2e2", activeforeground="#dc2626",
        relief="flat", bd=0, font=("Segoe UI", 9, "bold"), width=3, pady=2, cursor="hand2"
    )
    btn_x.pack(side="left")

    # --- BARRA DE NAVEGACAO (VOLTAR) VISIVEL NAS SUB-TELAS ---
    nav_bar = tk.Frame(frame_painel, bg=C_BG_TAB_RAIL, padx=12, pady=6)
    btn_voltar = tk.Button(
        nav_bar, text="‹ Voltar", bg=C_WHITE, fg=C_ACCENT,
        activebackground=C_CARD_HOVER, activeforeground=C_ACCENT_DARK,
        relief="flat", bd=0, padx=10, pady=3, font=("Segoe UI", 9, "bold"),
        cursor="hand2", highlightthickness=1, highlightbackground=C_BORDER
    )
    btn_voltar.pack(side="left")
    lbl_nav_titulo = tk.Label(
        nav_bar, text="", bg=C_BG_TAB_RAIL, fg=C_TEXT,
        font=("Segoe UI", 10, "bold"), padx=10
    )
    lbl_nav_titulo.pack(side="left")

    # --- AREA PRINCIPAL DE CONTEUDO (TROCA ENTRE HOME, FORMAS E SUB-TELAS) ---
    # --- RODAPE DO PAINEL (fixado na base para nunca ser tampado) ---
    footer = tk.Frame(frame_painel, bg=C_BG_TOP, padx=14, pady=10)
    footer.pack(side="bottom", fill="x")
    tk.Frame(frame_painel, bg=C_BORDER, height=1).pack(side="bottom", fill="x")

    # --- AREA DE CONTEUDO (TROCA ENTRE HOME E SUB-TELAS) ---
    content_host = tk.Frame(frame_painel, bg=C_WHITE)
    content_host.pack(fill="both", expand=True)

    lbl_status = tk.Label(
        footer, text="Ediglanthio Samuel Araujo Brandão", bg=C_BG_TOP, fg=C_SUBTLE,
        font=("Segoe UI", 8), anchor="w"
    )
    lbl_status.pack(fill="x", pady=(0, 8))

    btn_row = tk.Frame(footer, bg=C_BG_TOP)
    btn_row.pack(fill="x")

    btn_rec = tk.Button(
        btn_row, text="Recolher", command=_recolher,
        bg=C_WHITE, fg=C_MUTED, activebackground=C_CARD_HOVER, activeforeground=C_TEXT,
        relief="flat", bd=0, padx=12, pady=6, font=("Segoe UI", 9, "bold"), cursor="hand2",
        highlightthickness=1, highlightbackground=C_BORDER
    )
    btn_rec.pack(side="left")

    def _desfazer_ultima_acao():
        if modo_preview:
            lbl_status.configure(text="Preview: Desfazer último plugin", fg=C_ACCENT)
            return
        hwnd = estado["hwnd_eag"] or _buscar_hwnd_eag_ativo()
        if not hwnd or not _user32.IsWindow(hwnd):
            lbl_status.configure(text="Abra um desenho no TQS EAG primeiro.", fg="#dc2626")
            return
        menu_id = _encontrar_menu_id(hwnd, "Formas")
        if not menu_id:
            lbl_status.configure(text="Item 'Formas' nao encontrado no menu G3.", fg="#dc2626")
            return
        try:
            with open(FILA_FILE, "w", encoding="utf-8") as f:
                json.dump({"acoes": ["desfazer_ultimo"], "tabelas": [], "ts": time.time()}, f)
            lbl_status.configure(text="Desfazendo último plugin no TQS...", fg=C_ACCENT)
            root.update_idletasks()
            try:
                _user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
            _user32.PostMessageW(hwnd, _WM_COMMAND, menu_id, 0)
        except Exception as e:
            _log("Erro ao desfazer: " + traceback.format_exc())
            lbl_status.configure(text="Erro ao desfazer: %s" % str(e)[:36], fg="#dc2626")

    btn_undo = tk.Button(
        btn_row, text="↶ Desfazer", command=_desfazer_ultima_acao,
        bg=C_WHITE, fg=C_ACCENT, activebackground=C_CARD_HOVER, activeforeground=C_ACCENT_DARK,
        relief="flat", bd=0, padx=11, pady=6, font=("Segoe UI", 9, "bold"), cursor="hand2",
        highlightthickness=1, highlightbackground=C_BORDER
    )
    btn_undo.pack(side="left", padx=(6, 0))

    btn_exec = tk.Button(
        btn_row, text="Executar",
        bg="#cbd5e1", fg="#f8fafc", activebackground=C_ACCENT_DARK, activeforeground=C_WHITE,
        relief="flat", bd=0, padx=18, pady=6, font=("Segoe UI", 9, "bold"), cursor="hand2",
        state="disabled"
    )

    # ==========================================================================
    # FUNCOES DE DISPARO NO EAG
    # ==========================================================================
    def _disparar_item_menu(nome_item, rotulo=None):
        if modo_preview:
            lbl_status.configure(text="Preview: %s" % (rotulo or nome_item), fg=C_ACCENT)
            return

        hwnd = estado["hwnd_eag"] or _buscar_hwnd_eag_ativo()
        if not hwnd or not _user32.IsWindow(hwnd):
            lbl_status.configure(text="Abra um desenho no TQS EAG primeiro.", fg="#dc2626")
            return

        menu_id = _encontrar_menu_id(hwnd, nome_item)
        if not menu_id:
            lbl_status.configure(text="'%s' nao encontrado no menu G3." % nome_item, fg="#dc2626")
            return

        try:
            lbl_status.configure(text="Abrindo %s..." % (rotulo or nome_item), fg=C_ACCENT)
            root.update_idletasks()
            try:
                _user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
            _user32.PostMessageW(hwnd, _WM_COMMAND, menu_id, 0)
        except Exception as e:
            _log("Erro ao disparar item menu: " + traceback.format_exc())
            lbl_status.configure(text="Erro ao disparar: %s" % str(e)[:38], fg="#dc2626")

    def _disparar_acoes_formas(lista_acoes, lista_tabelas=None, pasta_dat="", pavimento_dat=""):
        lista_tabelas = lista_tabelas or []
        if not lista_acoes and not lista_tabelas:
            return
        if modo_preview:
            lbl_status.configure(
                text="Preview Formas: " + ", ".join(lista_acoes + lista_tabelas),
                fg=C_ACCENT
            )
            return

        hwnd = estado["hwnd_eag"] or _buscar_hwnd_eag_ativo()
        if not hwnd or not _user32.IsWindow(hwnd):
            lbl_status.configure(text="Abra um desenho no TQS EAG primeiro.", fg="#dc2626")
            return

        menu_id = _encontrar_menu_id(hwnd, "Formas")
        if not menu_id:
            lbl_status.configure(text="Item 'Formas' nao encontrado no menu G3.", fg="#dc2626")
            return

        try:
            with open(FILA_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "acoes": lista_acoes,
                    "tabelas": lista_tabelas,
                    "pasta_dat": pasta_dat or "",
                    "pavimento": pavimento_dat or "",
                    "ts": time.time(),
                }, f)
            qtd_tot = len(lista_acoes) + len(lista_tabelas)
            msg_exec = "Clique na tela do TQS para inserir tabelas..." if lista_tabelas else ("Executando %d ferramenta(s) no TQS..." % qtd_tot)
            lbl_status.configure(text=msg_exec, fg=C_ACCENT)
            root.update_idletasks()
            try:
                _user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
            _user32.PostMessageW(hwnd, _WM_COMMAND, menu_id, 0)
            for k, _, _, _ in ORDEM_FORMAS:
                estado["selecionadas"][k] = False
                _aplicar_estilo_card_formas(k)
            for kt, _, _, _ in ORDEM_TABELAS:
                estado["selecionadas_tabelas"][kt] = False
                _aplicar_estilo_card_tabela(kt)
            _atualizar_botoes_formas()
        except Exception as e:
            _log("Erro ao disparar Formas: " + traceback.format_exc())
            lbl_status.configure(text="Erro ao disparar: %s" % str(e)[:38], fg="#dc2626")

    # ==========================================================================
    # TELA 0: HOME (TODOS OS MODULOS DO G3 PLUGINS)
    # ==========================================================================
    view_home = tk.Frame(content_host, bg=C_WHITE, padx=14, pady=12)

    tk.Label(
        view_home, text="MÓDULOS G3 PLUGINS", bg=C_WHITE, fg=C_SUBTLE,
        font=("Segoe UI", 8, "bold"), anchor="w"
    ).pack(fill="x", pady=(0, 8))

    ITENS_HOME = [
        ("Fôrmas", "Cortes, cotas, vazios, inversões e pilares", "abrir", "formas"),
        ("Escadas", "Desenhar e armar escadas (SmartRebar)", "abrir", "escadas"),
        ("Armação de Laje", "Horizontal, vertical, capitel e furos", "abrir", "lajes"),
        ("Armação de Punção", "Copiar e transportar pilar da planta", "abrir", "puncao"),
        ("Arredondar Valor Cota", "Padroniza cotas reais em múltiplos de 0.5", "cmd", "Arredondar Valor Cota"),
        ("Como Usar", "Abre o manual completo dos plugins", "cmd", "Como Usar"),
        ("Visualizar PDF", "Fixa um arquivo PDF na lateral do TQS", "abrir", "pdf"),
    ]

    def _criar_card_nav(parent, titulo, sub, on_click, seta="›"):
        card = tk.Frame(
            parent, bg=C_CARD, padx=11, pady=9, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER
        )
        card.pack(fill="x", pady=(0, 7))

        tbox = tk.Frame(card, bg=C_CARD, cursor="hand2")
        tbox.pack(side="left", fill="x", expand=True)

        lt = tk.Label(
            tbox, text=titulo, bg=C_CARD, fg=C_TEXT,
            font=("Segoe UI", 10, "bold"), anchor="w", cursor="hand2"
        )
        lt.pack(fill="x")

        ls = tk.Label(
            tbox, text=sub, bg=C_CARD, fg=C_SUBTLE,
            font=("Segoe UI", 8), anchor="w", cursor="hand2"
        )
        ls.pack(fill="x")

        la = tk.Label(
            card, text=seta, bg=C_CARD, fg=C_ACCENT,
            font=("Segoe UI", 13, "bold"), cursor="hand2", padx=4
        )
        la.pack(side="right")

        def _set_bg(entrou):
            bg = C_CARD_HOVER if entrou else C_CARD
            bd = C_BORDER_SEL if entrou else C_BORDER
            card.configure(bg=bg, highlightbackground=bd)
            tbox.configure(bg=bg)
            lt.configure(bg=bg)
            ls.configure(bg=bg)
            la.configure(bg=bg)

        for w in (card, tbox, lt, ls, la):
            w.bind("<Button-1>", lambda e: on_click())
            w.bind("<Enter>", lambda e: _set_bg(True))
            w.bind("<Leave>", lambda e: _set_bg(False))
        return card

    for tit_h, sub_h, tipo_h, alvo_h in ITENS_HOME:
        if tipo_h == "abrir":
            _criar_card_nav(view_home, tit_h, sub_h, lambda dest=alvo_h: _navegar(dest), seta="›")
        else:
            _criar_card_nav(view_home, tit_h, sub_h, lambda nm=alvo_h, rt=tit_h: _disparar_item_menu(nm, rt), seta="▸")

    # ==========================================================================
    # TELA 1: FORMAS (COM ABAS FERRAMENTAS / TABELAS E SELECAO MULTIPLA)
    # ==========================================================================
    view_formas = tk.Frame(content_host, bg=C_WHITE)

    tab_rail = tk.Frame(view_formas, bg=C_BG_TAB_RAIL, padx=12, pady=0)
    tab_rail.pack(fill="x")
    tk.Frame(tab_rail, bg=C_BG_TAB_RAIL, height=4).pack(fill="x")

    tabs_inner = tk.Frame(tab_rail, bg=C_BG_TAB_RAIL)
    tabs_inner.pack(fill="x")

    btn_tab_f = tk.Button(
        tabs_inner, text="Ferramentas", relief="flat", bd=0,
        font=("Segoe UI", 10, "bold"), padx=14, pady=6, cursor="hand2"
    )
    btn_tab_f.pack(side="left", padx=(0, 4))

    btn_tab_t = tk.Button(
        tabs_inner, text="Tabelas", relief="flat", bd=0,
        font=("Segoe UI", 10, "bold"), padx=14, pady=6, cursor="hand2"
    )
    btn_tab_t.pack(side="left")

    tk.Frame(view_formas, bg=C_BORDER, height=1).pack(fill="x")

    formas_body = tk.Frame(view_formas, bg=C_WHITE)
    formas_body.pack(fill="both", expand=True, padx=14, pady=(10, 8))

    pane_ferr = tk.Frame(formas_body, bg=C_WHITE)
    pane_tabs = tk.Frame(formas_body, bg=C_WHITE)

    top_row = tk.Frame(pane_ferr, bg=C_WHITE)
    top_row.pack(fill="x", pady=(0, 8))
    tk.Label(
        top_row, text="SELECIONE 1 OU MAIS OPÇÕES", bg=C_WHITE, fg=C_SUBTLE,
        font=("Segoe UI", 8, "bold")
    ).pack(side="left")
    btn_all = tk.Button(
        top_row, text="Selecionar tudo", bg=C_WHITE, fg=C_ACCENT,
        activebackground=C_CARD_HOVER, activeforeground=C_ACCENT_DARK,
        relief="flat", bd=0, font=("Segoe UI", 8, "bold"), cursor="hand2"
    )
    btn_all.pack(side="right")

    cards_formas = {}
    cards_tabelas = {}
    btn_all_tab_ref = [None]

    def _atualizar_desc_formas(titulo, desc):
        lbl_desc_titulo.configure(text=titulo)
        lbl_desc_txt.configure(text=desc)

    def _atualizar_botoes_formas():
        nf = sum(1 for k, _, _, _ in ORDEM_FORMAS if estado["selecionadas"].get(k))
        nt = sum(1 for k, _, _, _ in ORDEM_TABELAS if estado["selecionadas_tabelas"].get(k))
        n = nf + nt
        if n == 0:
            btn_exec.configure(text="Executar", bg="#cbd5e1", fg="#f8fafc", state="disabled")
        else:
            btn_exec.configure(text="Executar (%d)" % n, bg=C_ACCENT, fg=C_WHITE, state="normal")
        btn_all.configure(text="Limpar" if nf == len(ORDEM_FORMAS) else "Selecionar tudo")
        if "btn_all_tab" in locals() or btn_all_tab_ref[0] is not None:
            btn_all_tab_ref[0].configure(text="Limpar" if nt == len(ORDEM_TABELAS) else "Selecionar tudo")

    def _aplicar_estilo_card_formas(chave, hover=False):
        sel = bool(estado["selecionadas"].get(chave))
        w = cards_formas[chave]
        bg = C_CARD_SEL if sel else (C_CARD_HOVER if hover else C_CARD)
        bd = C_BORDER_SEL if sel else ("#93c5fd" if hover else C_BORDER)
        w["frame"].configure(bg=bg, highlightbackground=bd)
        w["txt_box"].configure(bg=bg)
        w["lbl_t"].configure(bg=bg)
        w["chk"].configure(
            bg=C_ACCENT if sel else C_WHITE,
            fg=C_WHITE,
            highlightbackground=C_ACCENT if sel else "#cbd5e1",
        )

    def _toggle_card_formas(chave, titulo, desc):
        estado["selecionadas"][chave] = not estado["selecionadas"].get(chave, False)
        _aplicar_estilo_card_formas(chave)
        _atualizar_desc_formas(titulo, desc)
        _atualizar_botoes_formas()

    def _toggle_todas_formas():
        n = sum(1 for k, _, _, _ in ORDEM_FORMAS if estado["selecionadas"].get(k))
        marcar = (n < len(ORDEM_FORMAS))
        for k, _, _, _ in ORDEM_FORMAS:
            estado["selecionadas"][k] = marcar
            _aplicar_estilo_card_formas(k)
        _atualizar_botoes_formas()

    btn_all.configure(command=_toggle_todas_formas)

    for chave, titulo, sub, desc in ORDEM_FORMAS:
        card = tk.Frame(
            pane_ferr, bg=C_CARD, padx=12, pady=9, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER
        )
        card.pack(fill="x", pady=(0, 6))

        txt_box = tk.Frame(card, bg=C_CARD, cursor="hand2")
        txt_box.pack(side="left", fill="x", expand=True)

        lbl_t = tk.Label(
            txt_box, text=titulo, bg=C_CARD, fg=C_TEXT,
            font=("Segoe UI", 10, "bold"), anchor="w", cursor="hand2"
        )
        lbl_t.pack(fill="x")

        chk = tk.Label(
            card, text="✓", bg=C_WHITE, fg=C_WHITE,
            font=("Segoe UI", 9, "bold"), width=2, cursor="hand2",
            highlightthickness=1, highlightbackground="#cbd5e1"
        )
        chk.pack(side="right", padx=(8, 0))

        cards_formas[chave] = {
            "frame": card, "txt_box": txt_box, "lbl_t": lbl_t, "chk": chk
        }

        for wid in (card, txt_box, lbl_t, chk):
            wid.bind("<Button-1>", lambda e, k=chave, t=titulo, d=desc: _toggle_card_formas(k, t, d))
            wid.bind("<Double-Button-1>", lambda e, k=chave: _disparar_acoes_formas([k]))
            wid.bind("<Enter>", lambda e, k=chave, t=titulo, d=desc: (_aplicar_estilo_card_formas(k, hover=True), _atualizar_desc_formas(t, d)))
            wid.bind("<Leave>", lambda e, k=chave: _aplicar_estilo_card_formas(k, hover=False))

    desc_box = tk.Frame(
        pane_ferr, bg=C_BG_TOP, padx=11, pady=8,
        highlightthickness=1, highlightbackground=C_BORDER
    )
    desc_box.pack(fill="x", pady=(4, 0))
    lbl_desc_titulo = tk.Label(
        desc_box, text=ORDEM_FORMAS[0][1], bg=C_BG_TOP, fg=C_TEXT,
        font=("Segoe UI", 9, "bold"), anchor="w"
    )
    lbl_desc_titulo.pack(fill="x")
    lbl_desc_txt = tk.Label(
        desc_box, text=ORDEM_FORMAS[0][3], bg=C_BG_TOP, fg=C_MUTED,
        font=("Segoe UI", 8), anchor="w", justify="left", wraplength=296
    )
    lbl_desc_txt.pack(fill="x", pady=(2, 0))

    # --- ABA TABELAS (4 OPCOES + SELETOR .DAT + TABELA 7.1 COMPACTA) ---
    top_row_t = tk.Frame(pane_tabs, bg=C_WHITE)
    top_row_t.pack(fill="x", pady=(0, 6))
    tk.Label(
        top_row_t, text="SELECIONE AS TABELAS (.DAT)", bg=C_WHITE, fg=C_SUBTLE,
        font=("Segoe UI", 8, "bold")
    ).pack(side="left")
    btn_all_t = tk.Button(
        top_row_t, text="Selecionar tudo", bg=C_WHITE, fg=C_ACCENT,
        activebackground=C_CARD_HOVER, activeforeground=C_ACCENT_DARK,
        relief="flat", bd=0, font=("Segoe UI", 8, "bold"), cursor="hand2"
    )
    btn_all_t.pack(side="right")
    btn_all_tab_ref[0] = btn_all_t

    def _aplicar_estilo_card_tabela(chave, hover=False):
        sel = bool(estado["selecionadas_tabelas"].get(chave))
        w = cards_tabelas[chave]
        bg = C_CARD_SEL if sel else (C_CARD_HOVER if hover else C_CARD)
        bd = C_BORDER_SEL if sel else ("#93c5fd" if hover else C_BORDER)
        w["frame"].configure(bg=bg, highlightbackground=bd)
        w["txt_box"].configure(bg=bg)
        w["lbl_t"].configure(bg=bg)
        w["chk"].configure(
            bg=C_ACCENT if sel else C_WHITE,
            fg=C_WHITE,
            highlightbackground=C_ACCENT if sel else "#cbd5e1",
        )

    def _toggle_card_tabela(chave):
        estado["selecionadas_tabelas"][chave] = not estado["selecionadas_tabelas"].get(chave, False)
        _aplicar_estilo_card_tabela(chave)
        _atualizar_botoes_formas()

    def _toggle_todas_tabelas():
        n = sum(1 for k, _, _, _ in ORDEM_TABELAS if estado["selecionadas_tabelas"].get(k))
        marcar = (n < len(ORDEM_TABELAS))
        for k, _, _, _ in ORDEM_TABELAS:
            estado["selecionadas_tabelas"][k] = marcar
            _aplicar_estilo_card_tabela(k)
        _atualizar_botoes_formas()

    btn_all_t.configure(command=_toggle_todas_tabelas)

    for chave, titulo, sub, desc in ORDEM_TABELAS:
        card = tk.Frame(
            pane_tabs, bg=C_CARD, padx=12, pady=8, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER
        )
        card.pack(fill="x", pady=(0, 6))

        txt_box = tk.Frame(card, bg=C_CARD, cursor="hand2")
        txt_box.pack(side="left", fill="x", expand=True)

        lbl_t = tk.Label(
            txt_box, text=titulo, bg=C_CARD, fg=C_TEXT,
            font=("Segoe UI", 9, "bold"), anchor="w", cursor="hand2"
        )
        lbl_t.pack(fill="x")

        chk = tk.Label(
            card, text="✓", bg=C_WHITE, fg=C_WHITE,
            font=("Segoe UI", 9, "bold"), width=2, cursor="hand2",
            highlightthickness=1, highlightbackground="#cbd5e1"
        )
        chk.pack(side="right", padx=(8, 0))

        cards_tabelas[chave] = {
            "frame": card, "txt_box": txt_box, "lbl_t": lbl_t, "chk": chk
        }

        for wid in (card, txt_box, lbl_t, chk):
            wid.bind("<Button-1>", lambda e, k=chave: _toggle_card_tabela(k))
            wid.bind("<Enter>", lambda e, k=chave: _aplicar_estilo_card_tabela(k, hover=True))
            wid.bind("<Leave>", lambda e, k=chave: _aplicar_estilo_card_tabela(k, hover=False))

    # Tabela 7.1 compacta (NBR 6118)
    nbr_box = tk.Frame(
        pane_tabs, bg=C_WHITE, padx=6, pady=6,
        highlightthickness=1, highlightbackground=C_BORDER
    )
    nbr_box.pack(fill="x", pady=(6, 2))
    tk.Label(
        nbr_box, text="Tabela 7.1 — Qualidade do Concreto (NBR 6118)",
        bg=C_WHITE, fg=C_TEXT, font=("Segoe UI", 8, "bold"), anchor="w"
    ).pack(fill="x", pady=(0, 4))

    nbr_grid = tk.Frame(nbr_box, bg=C_BORDER)
    nbr_grid.pack(fill="x")
    linhas_nbr = [
        ("Concreto", "Tipo", "I", "II", "III", "IV"),
        ("a/c", "CA", "≤0,65", "≤0,60", "≤0,55", "≤0,45"),
        ("a/c", "CP", "≤0,60", "≤0,55", "≤0,50", "≤0,45"),
        ("Classe", "CA", "≥C20", "≥C25", "≥C30", "≥C40"),
        ("Classe", "CP", "≥C25", "≥C30", "≥C35", "≥C40"),
    ]
    for r_i, row_vals in enumerate(linhas_nbr):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg_c = C_BG_TOP if is_hdr else (C_CARD if c_i == 0 else C_WHITE)
            fg_c = C_TEXT if (is_hdr or c_i == 0) else C_MUTED
            fnt = ("Segoe UI", 7, "bold") if (is_hdr or c_i == 0) else ("Segoe UI", 7)
            lbl = tk.Label(nbr_grid, text=val, bg=bg_c, fg=fg_c, font=fnt, padx=2, pady=2)
            lbl.grid(row=r_i, column=c_i, sticky="nsew", padx=(0, 1), pady=(0, 1))
            nbr_grid.grid_columnconfigure(c_i, weight=1)

    def _trocar_aba_formas(aba):
        estado["aba_formas"] = aba
        if aba == "tabelas":
            pane_ferr.pack_forget()
            pane_tabs.pack(fill="both", expand=True)
            btn_tab_f.configure(bg=C_BG_TAB_OFF, fg=C_MUTED)
            btn_tab_t.configure(bg=C_WHITE, fg=C_ACCENT)
        else:
            pane_tabs.pack_forget()
            pane_ferr.pack(fill="both", expand=True)
            btn_tab_f.configure(bg=C_WHITE, fg=C_ACCENT)
            btn_tab_t.configure(bg=C_BG_TAB_OFF, fg=C_MUTED)

    btn_tab_f.configure(command=lambda: _trocar_aba_formas("ferramentas"))
    btn_tab_t.configure(command=lambda: _trocar_aba_formas("tabelas"))
    _trocar_aba_formas("ferramentas")

    def _executar_selecionadas_formas():
        lista_f = [k for k, _, _, _ in ORDEM_FORMAS if estado["selecionadas"].get(k)]
        lista_t = [k for k, _, _, _ in ORDEM_TABELAS if estado["selecionadas_tabelas"].get(k)]
        _disparar_acoes_formas(
            lista_f,
            lista_tabelas=lista_t,
            pasta_dat=estado.get("pasta_dat", ""),
            pavimento_dat=estado.get("pavimento_dat", ""),
        )

    btn_exec.configure(command=_executar_selecionadas_formas)

    # ==========================================================================
    # TELAS 2, 3, 4: ESCADAS, LAJES E PUNCAO
    # ==========================================================================
    views_simples = {}
    for chave_v, (titulo_v, itens_v) in SUBMENUS_SIMPLES.items():
        vf = tk.Frame(content_host, bg=C_WHITE, padx=14, pady=12)
        tk.Label(
            vf, text="CLIQUE PARA EXECUTAR NO TQS", bg=C_WHITE, fg=C_SUBTLE,
            font=("Segoe UI", 8, "bold"), anchor="w"
        ).pack(fill="x", pady=(0, 8))

        dbox = tk.Frame(
            vf, bg=C_BG_TOP, padx=11, pady=9,
            highlightthickness=1, highlightbackground=C_BORDER
        )
        d_tit = tk.Label(
            dbox, text=itens_v[0][1], bg=C_BG_TOP, fg=C_TEXT,
            font=("Segoe UI", 9, "bold"), anchor="w"
        )
        d_tit.pack(fill="x")
        d_txt = tk.Label(
            dbox, text=itens_v[0][3], bg=C_BG_TOP, fg=C_MUTED,
            font=("Segoe UI", 8), anchor="w", justify="left", wraplength=296
        )
        d_txt.pack(fill="x", pady=(2, 0))

        for menu_nm, rot, sub, dsc in itens_v:
            c_w = _criar_card_nav(
                vf, rot, sub,
                lambda nm=menu_nm, rt=rot: _disparar_item_menu(nm, rt),
                seta="▸"
            )
            for child in [c_w] + list(c_w.winfo_children()):
                child.bind(
                    "<Enter>",
                    lambda e, t=rot, d=dsc, lt=d_tit, lx=d_txt: (lt.configure(text=t), lx.configure(text=d)),
                    add="+"
                )

        dbox.pack(fill="x", pady=(10, 0))
        views_simples[chave_v] = (titulo_v, vf)

    # ==========================================================================
    # TELA 5: VISUALIZAR PDF (FIXADO NA LATERAL DO TQS)
    # ==========================================================================
    view_pdf = tk.Frame(content_host, bg=C_WHITE, padx=10, pady=8)

    pdf_state = {
        "doc": None,
        "path": "",
        "page": 0,
        "total": 0,
        "zoom": 1.0,
        "modo": "pagina",        # "pagina" | "rolar"
        "photo": None,
        "photos_lista": [],
        "page_offsets": [],      # [(y_top, y_bot), ...] no modo rolar
        "total_h": 1,
        "img_id": None,
        "drag_x": 0,
        "drag_y": 0,
    }

    # Barra superior do visualizador (arquivo + abrir + alargar)
    pdf_bar1 = tk.Frame(
        view_pdf, bg=C_CARD, padx=8, pady=6,
        highlightthickness=1, highlightbackground=C_BORDER
    )
    pdf_bar1.pack(fill="x", pady=(0, 6))

    lbl_pdf_nome = tk.Label(
        pdf_bar1, text="Nenhum PDF selecionado", bg=C_CARD, fg=C_TEXT,
        font=("Segoe UI", 9, "bold"), anchor="w"
    )
    lbl_pdf_nome.pack(side="left", fill="x", expand=True)

    def _rotulo_largura_pdf(larg):
        if larg >= 680:
            return "↔ Compactar"
        if larg <= 400:
            return "↔ Normal"
        return "↔ Alargar"

    def _alternar_largura_pdf():
        ciclo = [520, 700, 360]
        atual = estado.get("pdf_largura", 520)
        prox = ciclo[(ciclo.index(atual) + 1) % len(ciclo)] if atual in ciclo else 520
        estado["pdf_largura"] = prox
        btn_pdf_larg.configure(text=_rotulo_largura_pdf(prox))
        estado["ultimo_geom"] = None
        root.after(10, lambda: _atualizar_geometria())
        root.after(60, lambda: _render_pagina_pdf(ajustar=True))

    btn_pdf_larg = tk.Button(
        pdf_bar1, text=_rotulo_largura_pdf(estado.get("pdf_largura", 520)), command=_alternar_largura_pdf,
        bg=C_WHITE, fg=C_ACCENT, activebackground=C_CARD_HOVER, activeforeground=C_ACCENT_DARK,
        relief="flat", bd=0, padx=9, pady=3, font=("Segoe UI", 8, "bold"), cursor="hand2",
        highlightthickness=1, highlightbackground=C_BORDER
    )
    btn_pdf_larg.pack(side="right", padx=(6, 0))

    btn_pdf_abrir = tk.Button(
        pdf_bar1, text="Abrir PDF",
        bg=C_ACCENT, fg=C_WHITE, activebackground=C_ACCENT_DARK, activeforeground=C_WHITE,
        relief="flat", bd=0, padx=10, pady=3, font=("Segoe UI", 8, "bold"), cursor="hand2"
    )
    btn_pdf_abrir.pack(side="right")

    # Barra de navegacao, modo (Pagina / Rolar) e zoom
    pdf_bar2 = tk.Frame(view_pdf, bg=C_WHITE)
    pdf_bar2.pack(fill="x", pady=(0, 6))

    def _btn_tool(parent, txt, cmd, padx=7):
        return tk.Button(
            parent, text=txt, command=cmd,
            bg=C_CARD, fg=C_TEXT, activebackground=C_CARD_HOVER, activeforeground=C_ACCENT,
            relief="flat", bd=0, padx=padx, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER
        )

    btn_pg_prev = _btn_tool(pdf_bar2, "◀", lambda: _mudar_pagina_pdf(-1))
    btn_pg_prev.pack(side="left")

    var_pdf_pg = tk.StringVar(value="0")
    ent_pdf_pg = tk.Entry(
        pdf_bar2, textvariable=var_pdf_pg, width=4, justify="center",
        bg=C_WHITE, fg=C_TEXT, relief="flat", bd=0,
        font=("Segoe UI", 8, "bold"),
        highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_ACCENT
    )
    ent_pdf_pg.pack(side="left", padx=(4, 2), ipady=2)

    lbl_pdf_tot = tk.Label(
        pdf_bar2, text="/ 0", bg=C_WHITE, fg=C_MUTED,
        font=("Segoe UI", 8, "bold"), padx=2
    )
    lbl_pdf_tot.pack(side="left", padx=(0, 3))

    btn_pg_next = _btn_tool(pdf_bar2, "▶", lambda: _mudar_pagina_pdf(1))
    btn_pg_next.pack(side="left")

    def _alternar_modo_pdf():
        pdf_state["modo"] = "rolar" if pdf_state["modo"] == "pagina" else "pagina"
        if pdf_state["modo"] == "rolar":
            btn_pdf_modo.configure(
                text="Modo: Rolar", bg=C_CARD_SEL, fg=C_ACCENT, highlightbackground=C_BORDER_SEL
            )
        else:
            btn_pdf_modo.configure(
                text="Modo: Página", bg=C_CARD, fg=C_TEXT, highlightbackground=C_BORDER
            )
        _render_pagina_pdf(ajustar=False)

    btn_pdf_modo = tk.Button(
        pdf_bar2, text="Modo: Página", command=_alternar_modo_pdf,
        bg=C_CARD, fg=C_TEXT, activebackground=C_CARD_HOVER, activeforeground=C_ACCENT,
        relief="flat", bd=0, padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2",
        highlightthickness=1, highlightbackground=C_BORDER
    )
    btn_pdf_modo.pack(side="left", padx=(6, 0))

    btn_z_fit = _btn_tool(pdf_bar2, "Ajustar", lambda: _set_zoom_pdf(1.0, ajustar=True), padx=8)
    btn_z_fit.pack(side="right")

    btn_z_plus = _btn_tool(pdf_bar2, "+", lambda: _mudar_zoom_pdf(1.25))
    btn_z_plus.pack(side="right", padx=(0, 4))

    lbl_pdf_zoom = tk.Label(
        pdf_bar2, text="100%", bg=C_WHITE, fg=C_ACCENT,
        font=("Segoe UI", 8, "bold"), width=5
    )
    lbl_pdf_zoom.pack(side="right", padx=2)

    btn_z_minus = _btn_tool(pdf_bar2, "−", lambda: _mudar_zoom_pdf(0.8))
    btn_z_minus.pack(side="right", padx=(0, 4))

    # Area do canvas com scrollbars discretas + empty state
    pdf_stage = tk.Frame(
        view_pdf, bg="#e2e8f0",
        highlightthickness=1, highlightbackground=C_BORDER
    )
    pdf_stage.pack(fill="both", expand=True)

    pdf_vbar = tk.Scrollbar(pdf_stage, orient="vertical")
    pdf_hbar = tk.Scrollbar(pdf_stage, orient="horizontal")
    pdf_canvas = tk.Canvas(
        pdf_stage, bg="#e2e8f0", highlightthickness=0, bd=0,
        xscrollcommand=pdf_hbar.set, yscrollcommand=pdf_vbar.set,
        cursor="fleur"
    )
    pdf_vbar.config(command=pdf_canvas.yview)
    pdf_hbar.config(command=pdf_canvas.xview)

    pdf_vbar.pack(side="right", fill="y")
    pdf_hbar.pack(side="bottom", fill="x")
    pdf_canvas.pack(side="left", fill="both", expand=True)

    # Empty state centralizado antes de abrir um PDF
    pdf_empty = tk.Frame(pdf_stage, bg=C_CARD, padx=18, pady=24, highlightthickness=1, highlightbackground=C_BORDER)
    tk.Label(pdf_empty, text="PDF", bg=C_BG_TOP, fg=C_ACCENT, font=("Segoe UI", 12, "bold"), padx=10, pady=4).pack(pady=(6, 10))
    tk.Label(pdf_empty, text="Nenhum PDF aberto", bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 10, "bold")).pack()
    tk.Label(
        pdf_empty,
        text="Selecione uma prancha ou arquitetura em PDF para deixar fixa ao lado do TQS.",
        bg=C_CARD, fg=C_SUBTLE, font=("Segoe UI", 8), wraplength=240, justify="center"
    ).pack(pady=(4, 12))
    btn_pdf_empty_open = tk.Button(
        pdf_empty, text="Selecionar arquivo PDF",
        bg=C_ACCENT, fg=C_WHITE, activebackground=C_ACCENT_DARK, activeforeground=C_WHITE,
        relief="flat", bd=0, padx=14, pady=6, font=("Segoe UI", 9, "bold"), cursor="hand2"
    )
    btn_pdf_empty_open.pack()
    pdf_empty.place(relx=0.5, rely=0.5, anchor="center")

    def _garantir_pdfium():
        try:
            import pypdfium2 as pdfium
            from PIL import ImageTk
            return pdfium, ImageTk
        except Exception:
            try:
                lbl_status.configure(text="Instalando leitor de PDF...", fg=C_ACCENT)
                root.update_idletasks()
                subprocess.call([sys.executable, "-m", "pip", "install", "pypdfium2", "pillow", "--quiet"])
                import pypdfium2 as pdfium
                from PIL import ImageTk
                return pdfium, ImageTk
            except Exception as e:
                lbl_status.configure(text="Instale pypdfium2 para visualizar PDF.", fg="#dc2626")
                _log("Erro pypdfium2: " + str(e))
                return None, None

    def _atualizar_pagina_pelo_scroll():
        if pdf_state["modo"] != "rolar" or not pdf_state["page_offsets"]:
            return
        try:
            y_vis = pdf_canvas.canvasy(20)
            for idx_p, (yt, yb) in enumerate(pdf_state["page_offsets"]):
                if yt - 8 <= y_vis <= yb + 8:
                    if pdf_state["page"] != idx_p:
                        pdf_state["page"] = idx_p
                        if root.focus_get() != ent_pdf_pg:
                            var_pdf_pg.set(str(idx_p + 1))
                    break
        except Exception:
            pass

    def _rolar_ate_pagina(idx_p):
        if pdf_state["modo"] != "rolar" or not pdf_state["page_offsets"]:
            return
        if 0 <= idx_p < len(pdf_state["page_offsets"]):
            yt, _ = pdf_state["page_offsets"][idx_p]
            frac = max(0.0, min(1.0, (yt - 6.0) / max(1.0, float(pdf_state["total_h"]))))
            pdf_canvas.yview_moveto(frac)

    def _render_pagina_pdf(ajustar=False):
        doc = pdf_state["doc"]
        if doc is None or pdf_state["total"] <= 0:
            return
        pdfium, ImageTk = _garantir_pdfium()
        if pdfium is None:
            return
        try:
            cw = max(260, pdf_canvas.winfo_width() - 16)
            if ajustar:
                pdf_state["zoom"] = 1.0

            pdf_canvas.delete("all")
            pdf_state["photos_lista"] = []
            pdf_state["page_offsets"] = []

            if pdf_state["modo"] == "rolar":
                # Renderiza paginas empilhadas verticalmente para leitura continua por rolagem
                y_cur = 8
                max_w = cw
                n_tot = pdf_state["total"]
                # Limite de resolucao por pagina mais enxuto quando o PDF tem muitas paginas
                max_side_lim = 2400.0 if n_tot <= 20 else (1600.0 if n_tot <= 60 else 1100.0)
                for idx_p in range(n_tot):
                    page = doc[idx_p]
                    pw_pt, ph_pt = page.get_size()
                    base_scale = cw / max(1.0, float(pw_pt))
                    eff_scale = base_scale * pdf_state["zoom"]
                    max_side = max(pw_pt * eff_scale, ph_pt * eff_scale)
                    if max_side > max_side_lim:
                        eff_scale *= (max_side_lim / max_side)
                    eff_scale = max(0.15, eff_scale)

                    bitmap = page.render(scale=eff_scale)
                    pil_img = bitmap.to_pil()
                    bitmap.close()
                    page.close()

                    photo = ImageTk.PhotoImage(pil_img)
                    pdf_state["photos_lista"].append(photo)
                    pdf_canvas.create_image(8, y_cur, anchor="nw", image=photo)
                    pdf_state["page_offsets"].append((y_cur, y_cur + pil_img.height))
                    max_w = max(max_w, pil_img.width)
                    y_cur += pil_img.height + 12

                pdf_state["total_h"] = max(1, y_cur + 8)
                pdf_canvas.configure(scrollregion=(0, 0, max_w + 16, pdf_state["total_h"]))
                if ajustar:
                    pdf_canvas.xview_moveto(0.0)
                _rolar_ate_pagina(pdf_state["page"])
            else:
                page = doc[pdf_state["page"]]
                pw_pt, ph_pt = page.get_size()
                base_scale = cw / max(1.0, float(pw_pt))
                eff_scale = base_scale * pdf_state["zoom"]
                # Limita resolucao maxima para evitar estouro de RAM em pranchas A0 gigantes
                max_side = max(pw_pt * eff_scale, ph_pt * eff_scale)
                if max_side > 4200.0:
                    eff_scale *= (4200.0 / max_side)
                eff_scale = max(0.15, eff_scale)

                bitmap = page.render(scale=eff_scale)
                pil_img = bitmap.to_pil()
                bitmap.close()
                page.close()

                photo = ImageTk.PhotoImage(pil_img)
                pdf_state["photo"] = photo
                pdf_state["img_id"] = pdf_canvas.create_image(8, 8, anchor="nw", image=photo)
                pdf_state["total_h"] = pil_img.height + 16
                pdf_canvas.configure(scrollregion=(0, 0, pil_img.width + 16, pdf_state["total_h"]))
                if ajustar:
                    pdf_canvas.xview_moveto(0.0)
                    pdf_canvas.yview_moveto(0.0)

            var_pdf_pg.set(str(pdf_state["page"] + 1))
            lbl_pdf_tot.configure(text="/ %d" % pdf_state["total"])
            lbl_pdf_zoom.configure(text="%d%%" % int(round(pdf_state["zoom"] * 100)))
        except Exception as e:
            _log("Erro render PDF: " + traceback.format_exc())
            lbl_status.configure(text="Erro ao renderizar PDF: %s" % str(e)[:34], fg="#dc2626")

    def _ir_para_pagina_pdf(event=None):
        if pdf_state["doc"] is None or pdf_state["total"] <= 0:
            var_pdf_pg.set("0")
            return
        txt = (var_pdf_pg.get() or "").strip()
        try:
            num = int(txt)
        except Exception:
            var_pdf_pg.set(str(pdf_state["page"] + 1))
            return
        alvo = max(1, min(pdf_state["total"], num)) - 1
        var_pdf_pg.set(str(alvo + 1))
        if pdf_state["modo"] == "rolar":
            pdf_state["page"] = alvo
            _rolar_ate_pagina(alvo)
        elif alvo != pdf_state["page"]:
            pdf_state["page"] = alvo
            _render_pagina_pdf(ajustar=True)
        pdf_canvas.focus_set()

    ent_pdf_pg.bind("<Return>", _ir_para_pagina_pdf)
    ent_pdf_pg.bind("<FocusOut>", _ir_para_pagina_pdf)
    ent_pdf_pg.bind("<FocusIn>", lambda e: ent_pdf_pg.select_range(0, "end"))

    def _mudar_pagina_pdf(delta):
        if pdf_state["doc"] is None or pdf_state["total"] <= 0:
            return
        novo = max(0, min(pdf_state["total"] - 1, pdf_state["page"] + delta))
        if novo != pdf_state["page"]:
            pdf_state["page"] = novo
            var_pdf_pg.set(str(novo + 1))
            if pdf_state["modo"] == "rolar":
                _rolar_ate_pagina(novo)
            else:
                _render_pagina_pdf(ajustar=True)

    def _set_zoom_pdf(z, ajustar=False):
        if pdf_state["doc"] is None:
            return
        pdf_state["zoom"] = max(0.35, min(6.0, float(z)))
        _render_pagina_pdf(ajustar=ajustar)

    def _mudar_zoom_pdf(fator):
        if pdf_state["doc"] is None:
            return
        _set_zoom_pdf(pdf_state["zoom"] * fator, ajustar=False)

    def _selecionar_e_abrir_pdf():
        from tkinter import filedialog
        pdfium, _ = _garantir_pdfium()
        if pdfium is None:
            return
        estado["em_dialogo"] = True
        try:
            caminho = filedialog.askopenfilename(
                parent=root,
                title="Selecionar arquivo PDF para fixar na lateral",
                filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")],
            )
        finally:
            estado["em_dialogo"] = False
        if not caminho or not os.path.isfile(caminho):
            return
        try:
            with open(caminho, "rb") as f:
                raw_bytes = f.read()
            if pdf_state["doc"] is not None:
                try:
                    pdf_state["doc"].close()
                except Exception:
                    pass
            doc = pdfium.PdfDocument(raw_bytes)
            pdf_state["doc"] = doc
            pdf_state["path"] = caminho
            pdf_state["page"] = 0
            pdf_state["total"] = len(doc)
            pdf_state["zoom"] = 1.0
            nm = os.path.basename(caminho)
            if len(nm) > 34:
                nm = nm[:31] + "..."
            lbl_pdf_nome.configure(text=nm)
            pdf_empty.place_forget()
            lbl_status.configure(text="PDF fixado: %s (%d pg)" % (nm, len(doc)), fg=C_ACCENT)
            root.after(40, lambda: _render_pagina_pdf(ajustar=True))
        except Exception as e:
            _log("Erro abrir PDF: " + traceback.format_exc())
            lbl_status.configure(text="Nao foi possivel abrir o PDF.", fg="#dc2626")

    btn_pdf_abrir.configure(command=_selecionar_e_abrir_pdf)
    btn_pdf_empty_open.configure(command=_selecionar_e_abrir_pdf)

    # Pan por arraste no canvas + zoom na roda do mouse
    def _pdf_drag_start(event):
        pdf_canvas.scan_mark(event.x, event.y)

    def _pdf_drag_move(event):
        pdf_canvas.scan_dragto(event.x, event.y, gain=1)
        _atualizar_pagina_pelo_scroll()

    def _pdf_mousewheel(event):
        if pdf_state["doc"] is None:
            return
        if event.state & 0x0004:  # Ctrl + scroll -> zoom
            _mudar_zoom_pdf(1.18 if event.delta > 0 else 0.85)
        elif event.state & 0x0001:  # Shift + scroll -> horizontal
            pdf_canvas.xview_scroll(-1 if event.delta > 0 else 1, "units")
        else:
            pdf_canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
            _atualizar_pagina_pelo_scroll()

    pdf_canvas.bind("<ButtonPress-1>", _pdf_drag_start)
    pdf_canvas.bind("<B1-Motion>", _pdf_drag_move)
    pdf_canvas.bind("<MouseWheel>", _pdf_mousewheel)

    # ==========================================================================
    # NAVEGACAO ENTRE TELAS
    # ==========================================================================
    todas_views = {
        "home": ("G3 Plugins", view_home),
        "formas": ("Fôrmas", view_formas),
        "pdf": ("Visualizar PDF", view_pdf),
    }
    todas_views.update(views_simples)

    def _navegar(tela):
        estado["tela"] = tela
        for _, v in todas_views.values():
            v.pack_forget()
        nav_bar.pack_forget()
        btn_exec.pack_forget()

        titulo_t, view_alvo = todas_views[tela]
        if tela != "home":
            lbl_nav_titulo.configure(text=titulo_t)
            nav_bar.pack(fill="x", before=content_host)
        view_alvo.pack(fill="both", expand=True)

        if tela == "formas":
            btn_exec.pack(side="right")
            _atualizar_botoes_formas()

        estado["ultimo_geom"] = None
        root.after(10, lambda: _atualizar_geometria())

        if tela == "pdf" and pdf_state["doc"] is None:
            root.after(120, _selecionar_e_abrir_pdf)
        elif tela == "pdf" and pdf_state["doc"] is not None:
            root.after(60, lambda: _render_pagina_pdf(ajustar=False))

    btn_voltar.configure(command=lambda: _navegar("home"))
    _navegar("home")

    # ==========================================================================
    # CONTROLE DE MODO (ABINHA vs EXPANDIDO) E RASTREAMENTO DO EAG
    # ==========================================================================
    def _render_modo():
        if estado["expandido"]:
            frame_aba.pack_forget()
            frame_painel.pack(fill="both", expand=True)
        else:
            frame_painel.pack_forget()
            frame_aba.pack(fill="both", expand=True)
        _atualizar_geometria()

    def _atualizar_geometria():
        if modo_preview:
            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            if estado["expandido"]:
                w = estado.get("pdf_largura", 520) if estado["tela"] == "pdf" else PANEL_W
                h = min(780, sh - 120)
                x, y = sw - w - 12, (sh - h) // 2
            else:
                w, h = TAB_W, TAB_H
                x, y = sw - w - 2, (sh - h) // 2
            geom = (w, h, x, y)
            if geom != estado["ultimo_geom"]:
                estado["ultimo_geom"] = geom
                root.geometry("%dx%d+%d+%d" % geom)
            return

        hwnd = estado["hwnd_eag"]
        if not hwnd or not _user32.IsWindow(hwnd):
            hwnd = _buscar_hwnd_eag_ativo()
            estado["hwnd_eag"] = hwnd

        if not hwnd or not _user32.IsWindow(hwnd):
            estado["sem_eag_ticks"] += 1
            if estado["sem_eag_ticks"] > 20:
                _fechar_total()
                return
            if estado["visivel"]:
                root.withdraw()
                estado["visivel"] = False
            return

        estado["sem_eag_ticks"] = 0

        minimizado = bool(_user32.IsIconic(hwnd))
        fg = int(_user32.GetForegroundWindow() or 0)
        meu_hwnd = int(root.winfo_id())
        meu_root = int(_user32.GetAncestor(meu_hwnd, _GA_ROOTOWNER) or meu_hwnd)
        fg_root = int(_user32.GetAncestor(fg, _GA_ROOTOWNER) or fg) if fg else 0

        eag_ou_eu_em_foco = (
            fg in (hwnd, meu_hwnd, meu_root)
            or fg_root in (hwnd, meu_hwnd, meu_root)
        )
        if not eag_ou_eu_em_foco and fg:
            owner = int(_user32.GetWindow(fg, _GW_OWNER) or 0)
            if owner == hwnd:
                eag_ou_eu_em_foco = True

        if estado.get("em_dialogo"):
            return

        if minimizado or not eag_ou_eu_em_foco:
            if estado["visivel"]:
                root.withdraw()
                estado["visivel"] = False
            return

        if not estado["visivel"]:
            root.deiconify()
            root.attributes("-topmost", True)
            estado["visivel"] = True

        tit = _get_window_text(hwnd)
        nm_dwg = _extrair_nome_desenho(tit)
        if nm_dwg != estado["ultimo_dwg"]:
            estado["ultimo_dwg"] = nm_dwg
            lbl_dwg.configure(text="G3 Plugins • %s" % nm_dwg)

        rc = _get_window_rect(hwnd)
        if not rc:
            return
        l, t, r, b = rc
        eag_h = max(300, b - t)
        if estado["expandido"]:
            w = estado.get("pdf_largura", 520) if estado["tela"] == "pdf" else PANEL_W
            h = max(560, min(780, eag_h - 150))
            x = r - w - 10
            y = t + 104
        else:
            w = TAB_W
            h = TAB_H
            x = r - w - 8
            y = t + (eag_h - h) // 2

        geom = (w, h, x, y)
        if geom != estado["ultimo_geom"]:
            estado["ultimo_geom"] = geom
            root.geometry("%dx%d+%d+%d" % geom)

    def _tick():
        try:
            if os.path.exists(STOP_FILE):
                _fechar_total()
                return
            _atualizar_geometria()
        except Exception:
            _log("Erro no tick: " + traceback.format_exc())
        root.after(180, _tick)

    _render_modo()
    root.after(180, _tick)
    root.mainloop()


if __name__ == "__main__":
    try:
        hwnd_arg = 0
        preview = ("--daemon" not in sys.argv)
        if "--hwnd" in sys.argv:
            idx = sys.argv.index("--hwnd")
            if idx + 1 < len(sys.argv):
                try:
                    hwnd_arg = int(sys.argv[idx + 1])
                except Exception:
                    hwnd_arg = 0
        executar_daemon(hwnd_inicial=hwnd_arg, modo_preview=preview)
    except Exception:
        _log("Erro fatal: " + traceback.format_exc())
