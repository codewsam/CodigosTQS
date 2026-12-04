# -*- coding: utf-8 -*-
"""
================================================================================
G3 PLUGINS - MOTOR UNIVERSAL DE UNDO (1 CLIQUE PARA QUALQUER PLUGIN G3)
================================================================================
Persiste em %TEMP%\\g3_formas_undo.json o diff completo (entidades criadas,
apagadas e modificadas) de qualquer execucao de plugin G3 (Formas, Tabelas,
Escadas, Lajes, Capitel, Furos, Puncao e Arredondar Cotas), sobrevivendo ao
reload de modulos feito pelo EAGPpy.py do TQS a cada comando.
================================================================================
"""
import os
import json
from TQS import TQSDwg

UNDO_FILE = os.path.join(
    os.environ.get("TEMP", os.path.dirname(os.path.abspath(__file__))),
    "g3_formas_undo.json",
)


def _carregar():
    if not os.path.exists(UNDO_FILE):
        return {}
    try:
        with open(UNDO_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _salvar(hist):
    try:
        with open(UNDO_FILE, "w", encoding="utf-8") as f:
            json.dump(hist, f)
    except Exception:
        pass


def chave_dwg(dwg, tqsjan):
    for getter in (
        lambda: getattr(dwg.file, "name", ""),
        lambda: getattr(dwg.file, "Name", lambda: "")() if callable(getattr(dwg.file, "Name", None)) else "",
        lambda: getattr(tqsjan, "name", ""),
    ):
        try:
            v = str(getter() or "").strip().lower()
            if v:
                return v
        except Exception:
            pass
    return "__atual__"


def capturar_snapshot(dwg):
    """Captura posicoes e metadados leves de todas as entidades de nivel superior do DWG."""
    snap = {}
    dwg.iterator.Begin()
    while True:
        t = dwg.iterator.Next()
        if t == TQSDwg.DWGTYPE_EOF:
            break
        if dwg.iterator.inBlock != 0:
            continue
        pos = int(dwg.iterator.GetElementReadPosition())
        if t == TQSDwg.DWGTYPE_TEXT:
            snap[pos] = [
                "T",
                int(dwg.iterator.level),
                int(dwg.iterator.color),
                int(dwg.iterator.style),
                float(dwg.iterator.x1),
                float(dwg.iterator.y1),
                float(dwg.iterator.textHeight),
                float(dwg.iterator.textAngle),
                str(dwg.iterator.text or ""),
            ]
        else:
            snap[pos] = [
                "O",
                int(dwg.iterator.level),
                int(dwg.iterator.color),
                int(dwg.iterator.style),
            ]
    return snap


def registrar_diff(dwg, tqsjan, snap_antes, rotulo):
    """Compara snapshot antes/depois da execucao do plugin e salva no historico em disco."""
    if snap_antes is None:
        return
    snap_depois = capturar_snapshot(dwg)
    pos_antes = set(snap_antes.keys())
    pos_depois = set(snap_depois.keys())

    adicionadas = sorted(pos_depois - pos_antes, reverse=True)
    apagadas = sorted(pos_antes - pos_depois)
    modificadas = []
    for pos in (pos_antes & pos_depois):
        if snap_antes[pos] != snap_depois[pos]:
            modificadas.append([pos, snap_antes[pos]])

    if not adicionadas and not apagadas and not modificadas:
        return

    hist = _carregar()
    chave = chave_dwg(dwg, tqsjan)
    pilha = hist.get(chave)
    if not isinstance(pilha, list):
        pilha = []
    pilha.append({
        "rotulo": str(rotulo or "Plugin G3"),
        "adicionadas": adicionadas,
        "apagadas": apagadas,
        "modificadas": modificadas,
    })
    if len(pilha) > 20:
        pilha = pilha[-20:]
    hist[chave] = pilha
    _salvar(hist)


def desfazer_ultimo(eag, tqsjan):
    """Desfaz integralmente tudo o que o ultimo plugin G3 fez neste DWG em 1 clique."""
    dwg = tqsjan.dwg
    hist = _carregar()
    chave = chave_dwg(dwg, tqsjan)
    pilha = hist.get(chave) or []
    if not pilha:
        eag.msg.Print("G3 Plugins [Desfazer]: Nenhuma acao recente de plugin para desfazer neste desenho.")
        return

    item = pilha.pop()
    hist[chave] = pilha
    _salvar(hist)

    n_rem = 0
    n_rec = 0
    for pos in item.get("adicionadas", []):
        try:
            dwg.edit.Erase(int(pos))
            n_rem += 1
        except Exception:
            pass

    for pos in item.get("apagadas", []):
        try:
            dwg.edit.Recover(int(pos))
            n_rec += 1
        except Exception:
            pass

    for par in item.get("modificadas", []):
        try:
            pos, meta = int(par[0]), par[1]
            if meta[0] == "T":
                _, lvl, col, sty, x1, y1, h, ang, txt = meta
                dwg.edit.ModifyText(pos, txt)
                dwg.edit.ModifyLevel(pos, lvl)
                dwg.edit.ModifyColor(pos, col)
                dwg.edit.ModifyStyle(pos, sty)
            else:
                _, lvl, col, sty = meta
                dwg.edit.ModifyLevel(pos, lvl)
                dwg.edit.ModifyColor(pos, col)
                dwg.edit.ModifyStyle(pos, sty)
        except Exception:
            pass

    tqsjan.Regen()
    eag.msg.Print(
        "G3 Plugins [Desfazer]: '%s' desfeito! (%d criada(s) removida(s), %d apagada(s) restaurada(s))"
        % (item.get("rotulo", "Ultimo plugin"), n_rem, n_rec)
    )


def wrap_comando(rotulo, fn):
    """Envolve qualquer comando (eag, tqsjan) para gravar automaticamente no historico de Undo."""
    def _wrapped(eag, tqsjan):
        dwg = getattr(tqsjan, "dwg", None)
        snap = None
        if dwg is not None:
            try:
                snap = capturar_snapshot(dwg)
            except Exception:
                snap = None
        res = fn(eag, tqsjan)
        if dwg is not None and snap is not None:
            try:
                registrar_diff(dwg, tqsjan, snap, rotulo)
            except Exception:
                pass
        return res
    _wrapped.__name__ = getattr(fn, "__name__", "meucmd")
    _wrapped.__doc__ = getattr(fn, "__doc__", "")
    return _wrapped
