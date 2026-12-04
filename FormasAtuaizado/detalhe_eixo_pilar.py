# -*- coding: utf-8 -*-
"""
================================================================================
G3 PLUGINS - DETALHE EIXO PILAR (TQS EAG)
================================================================================
Detecta automaticamente pilares cujo eixo (CG / centro) possui excentricidade
menor que 5 cm (0.1 <= |dist| < 4.95 cm) em relacao a algum eixo estrutural
(nivel 205), marca o local na planta com circulo pontilhado + DET"A".. e gera
na lateral direita os detalhes circulares ampliados (DET. "A", DET. "B", ...)
em grade de 3 colunas, exatamente no padrao do escritorio.
================================================================================
"""
import re
import math
import importlib
from TQS import TQSUtil, TQSDwg
import cotas_helper


def _letra_detalhe(idx):
    """0 -> 'A', 1 -> 'B', ..., 25 -> 'Z', 26 -> 'AA', ..."""
    res = ""
    n = idx
    while True:
        res = chr(ord("A") + (n % 26)) + res
        n = n // 26 - 1
        if n < 0:
            break
    return res


def _formatar_cm(val):
    """Formata distancia real em cm: 3.0 -> '3', 2.5 -> '2.5', 2.49 -> '2.5'."""
    v = round(abs(float(val)), 1)
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def _ponto_em_bbox(px, py, bx, margem=1.5):
    return (bx[0] - margem) <= px <= (bx[2] + margem) and (bx[1] - margem) <= py <= (bx[3] + margem)


def _apagar_detalhes_anteriores(dwg):
    """Apaga apenas os circulos ampliados anteriores DET. "A".. na lateral (nunca mexe na planta)."""
    circs_lat = []
    dwg.iterator.Begin()
    while True:
        t = dwg.iterator.Next()
        if t == TQSDwg.DWGTYPE_EOF:
            break
        if dwg.iterator.inBlock != 0:
            continue
        if t == TQSDwg.DWGTYPE_CIRCLE and dwg.iterator.level == 210 and dwg.iterator.style == 2:
            r = dwg.iterator.radius
            if 105.0 <= r <= 155.0:
                circs_lat.append((dwg.iterator.x1, dwg.iterator.y1, r))

    # Confirma que existem textos DET. "..." perto dos circulos laterais antes de apagar
    tem_det_lat = False
    if circs_lat:
        dwg.iterator.Begin()
        while True:
            t = dwg.iterator.Next()
            if t == TQSDwg.DWGTYPE_EOF:
                break
            if t == TQSDwg.DWGTYPE_TEXT and re.match(r'^DET\.?\s*"[A-Z]+"$', (dwg.iterator.text or "").strip().upper()):
                for cx, cy, r in circs_lat:
                    if math.hypot(dwg.iterator.x1 - cx, dwg.iterator.y1 - cy) <= r + 75.0:
                        tem_det_lat = True
                        break
            if tem_det_lat:
                break

    if not tem_det_lat:
        return

    enderecos = []
    dwg.iterator.Begin()
    while True:
        t = dwg.iterator.Next()
        if t == TQSDwg.DWGTYPE_EOF:
            break
        if dwg.iterator.inBlock != 0:
            continue

        px = py = None
        if t in (TQSDwg.DWGTYPE_TEXT, TQSDwg.DWGTYPE_CIRCLE, TQSDwg.DWGTYPE_ARC):
            px, py = dwg.iterator.x1, dwg.iterator.y1
        elif t == TQSDwg.DWGTYPE_LINE:
            px, py = 0.5 * (dwg.iterator.x1 + dwg.iterator.x2), 0.5 * (dwg.iterator.y1 + dwg.iterator.y2)
        elif t == TQSDwg.DWGTYPE_POLYLINE:
            pts = [dwg.iterator.GetPolylinePt(i) for i in range(dwg.iterator.xySize)]
            if pts:
                px = sum(p[0] for p in pts) / len(pts)
                py = sum(p[1] for p in pts) / len(pts)

        if px is None:
            continue

        apagar = False
        for cx, cy, r in circs_lat:
            if math.hypot(px - cx, py - cy) <= r + 10.0:
                apagar = True
                break
            if t == TQSDwg.DWGTYPE_TEXT and abs(px - cx) <= r + 20.0 and (cy + r - 10.0) <= py <= (cy + r + 55.0):
                if re.match(r'^DET\.?\s*"[A-Z]+"$', (dwg.iterator.text or "").strip().upper()):
                    apagar = True
                    break

        if apagar:
            enderecos.append(dwg.iterator.GetElementReadPosition())

    for end in reversed(enderecos):
        try:
            dwg.edit.Erase(end)
        except Exception:
            pass


def _desenhar_seta_pequena(dwg, x_ponta, y_ponta, dx_dir, dy_dir, lvl=216, col=3, comp=12.0, abertura=3.5):
    """Desenha ponta de seta fina apontando para (x_ponta, y_ponta) a partir da direcao (dx_dir, dy_dir)."""
    L = math.hypot(dx_dir, dy_dir)
    if L < 1e-6:
        return
    ux, uy = dx_dir / L, dy_dir / L
    px, py = -uy, ux
    bx, by = x_ponta + ux * comp, y_ponta + uy * comp
    dwg.draw.level = lvl
    dwg.draw.color = col
    dwg.draw.style = 0
    dwg.draw.Line(x_ponta, y_ponta, bx + px * abertura, by + py * abertura)
    dwg.draw.Line(x_ponta, y_ponta, bx - px * abertura, by - py * abertura)


def _desenhar_chamada_planta(dwg, px, py, letra, orient, dist):
    """
    Desenha na planta o circulo pontilhado (r=44) + seta verde com sublinhado + DET"X",
    exatamente como nas imagens de referencia (P5A DET"A" e P13A DET"B").
    """
    r_p = 44.0
    dwg.draw.level = 210
    dwg.draw.color = 7
    dwg.draw.style = 2
    dwg.draw.Circle(px, py, r_p)

    # Seta apontando para o topo-esquerdo do circulo + linha horizontal com DET"X" em cima
    ang = math.radians(105.0)
    x_tip = px + r_p * math.cos(ang)
    y_tip = py + r_p * math.sin(ang)
    x_elbow = x_tip - 10.0
    y_elbow = y_tip + 36.0
    x_end = x_elbow - 105.0

    dwg.draw.level = 216
    dwg.draw.color = 3
    dwg.draw.style = 0
    dwg.draw.Line(x_tip, y_tip, x_elbow, y_elbow)
    dwg.draw.Line(x_elbow, y_elbow, x_end, y_elbow)
    _desenhar_seta_pequena(dwg, x_tip, y_tip, x_elbow - x_tip, y_elbow - y_tip, lvl=216, col=3, comp=16.0, abertura=4.0)
    dwg.draw.Text(x_end + 4.0, y_elbow + 5.0, 15.0, 0.0, 'DET"%s"' % letra)


def _chave_num_pilar(nome):
    nums = re.findall(r"\d+", nome or "")
    return (int(nums[0]) if nums else 999999, nome or "")


def _desenhar_detalhe_circular(dwg, cx, cy, letra, item, r_ext=130.0):
    """
    Replica literalmente o padrao visual de DET. "A" (eixo H) e DET. "B" (eixo V) do DWG de referencia:
      - Titulo DET. "X" acima (nivel 243, cor 9, h=20)
      - Circulo pontilhado externo (nivel 210, cor 7, estilo 2, r=130)
      - Eixo principal (nivel 205, estilo 4) + bolha ciano (nivel 28, cor 4, r=25) + texto branco (nivel 29, cor 7, h=15)
      - Eixo do pilar paralelo deslocado 10.0 no lado exato da excentricidade (+ ou -)
      - Cota ampliada com ticks a 45 graus (nivel 221, cor 11) + numero real h=20 horizontal (nivel 216, cor 3)
      - Seta/chamada verde (nivel 216, cor 3) indicando EIXO PILAR e (Pxx) — empilhando multiplos pilares quando agrupados
    """
    orient = item["orient"]
    nome_eixo = item["eixo"]
    pilares_lista = item.get("pilares") or [item["pilar"]]
    dist = item["dist"]  # sinal real: + cima/direita, - baixo/esquerda
    txt_val = item.get("txt_val") or _formatar_cm(dist)
    sinal = 1.0 if dist >= 0.0 else -1.0
    gap = 10.0 * sinal  # exata separacao visual de 10.0 do DWG de referencia mantendo a orientacao real!
    r_bolha = 25.0

    # 1. Titulo DET. "X" acima do circulo
    titulo = 'DET. "%s"' % letra
    dwg.draw.level = 243
    dwg.draw.color = 9
    dwg.draw.style = 0
    dwg.draw.Text(cx - 0.5 * len(titulo) * 20.0 * 0.92, cy + r_ext + 16.0, 20.0, 0.0, titulo)

    # 2. Circulo externo pontilhado
    dwg.draw.level = 210
    dwg.draw.color = 7
    dwg.draw.style = 2
    dwg.draw.Circle(cx, cy, r_ext)

    if orient == "H":
        # --- EIXO PRINCIPAL HORIZONTAL (ex: DET. "A", Eixo E) ---
        y_eixo = cy + (5.0 if sinal < 0 else -5.0)
        y_pil = y_eixo + gap
        bx = cx - 87.0
        by = y_eixo

        # Linha principal traco-ponto (interrompida pela bolha a esquerda)
        dwg.draw.level = 205
        dwg.draw.color = 7
        dwg.draw.style = 4
        dwg.draw.Line(bx + r_bolha, y_eixo, cx + r_ext - 4.0, y_eixo)
        # Linha paralela traco-ponto do eixo do pilar
        dwg.draw.Line(cx - 42.0, y_pil, cx + 52.0, y_pil)

        # Bolha ciano + letra branca do eixo
        dwg.draw.level = 28
        dwg.draw.color = 4
        dwg.draw.style = 0
        dwg.draw.Circle(bx, by, r_bolha)
        dwg.draw.level = 29
        dwg.draw.color = 7
        dwg.draw.Text(bx - 0.5 * len(nome_eixo) * 15.0 * 0.85, by - 7.5, 15.0, 0.0, nome_eixo)

        # Cota ampliada identica a referencia (linhas de chamada + linha vertical + 2 ticks 45 graus)
        x_dim = cx + 7.0
        dwg.draw.level = 221
        dwg.draw.color = 11
        dwg.draw.style = 0
        dwg.draw.Line(cx - 30.0, y_eixo, cx + 56.0, y_eixo)
        dwg.draw.Line(cx - 30.0, y_pil, cx + 32.0, y_pil)
        dwg.draw.Line(x_dim, min(y_eixo, y_pil) - 27.0, x_dim, max(y_eixo, y_pil) + 27.0)
        # Dois ticks diagonais a 45 graus (\)
        t_d = 17.5
        dwg.draw.Line(x_dim - t_d, y_eixo + t_d, x_dim + t_d, y_eixo - t_d)
        dwg.draw.Line(x_dim - t_d, y_pil + t_d, x_dim + t_d, y_pil - t_d)

        # Valor real da cota (h=20, horizontal, verde)
        dwg.draw.level = 216
        dwg.draw.color = 3
        dwg.draw.style = 0
        y_val = (y_pil - 22.0) if sinal < 0 else (y_pil + 6.0)
        dwg.draw.Text(cx + 42.0, y_val, 20.0, 0.0, txt_val)

        # Chamada em L ligada na linha do EIXO PILAR -> (Pxx) em cima (empilhados se houver varios) e EIXO PILAR em baixo
        x_anc = cx + 32.0
        y_lin = (y_pil - 58.0) if sinal < 0 else (y_pil + 58.0)
        x_esq = cx - 68.0
        dwg.draw.Line(x_anc, y_pil, x_anc, y_lin)
        dwg.draw.Line(x_anc, y_lin, x_esq, y_lin)
        dwg.draw.Text(x_esq + 2.0, y_lin - 14.0, 10.0, 0.0, "EIXO PILAR")
        for i_p, nm_p in enumerate(pilares_lista):
            dwg.draw.Text(x_esq + 16.0, y_lin + 4.0 + i_p * 14.0, 10.0, 0.0, "(%s)" % nm_p)
    else:
        # --- EIXO PRINCIPAL VERTICAL (ex: DET. "B", Eixo 4) ---
        x_eixo = cx + (-5.0 if sinal > 0 else 5.0)
        x_pil = x_eixo + gap
        bx = x_eixo
        by = cy + 84.0

        # Linha principal traco-ponto (interrompida pela bolha no topo)
        dwg.draw.level = 205
        dwg.draw.color = 7
        dwg.draw.style = 4
        dwg.draw.Line(x_eixo, cy - r_ext + 4.0, x_eixo, by - r_bolha)
        # Linha paralela traco-ponto do eixo do pilar
        dwg.draw.Line(x_pil, cy - 55.0, x_pil, cy + 36.0)

        # Bolha ciano + numero branco do eixo
        dwg.draw.level = 28
        dwg.draw.color = 4
        dwg.draw.style = 0
        dwg.draw.Circle(bx, by, r_bolha)
        dwg.draw.level = 29
        dwg.draw.color = 7
        dwg.draw.Text(bx - 0.5 * len(nome_eixo) * 15.0 * 0.85, by - 7.5, 15.0, 0.0, nome_eixo)

        # Cota ampliada identica a referencia (linhas de chamada + linha horizontal + 2 ticks 45 graus)
        y_dim = cy - 12.0
        dwg.draw.level = 221
        dwg.draw.color = 11
        dwg.draw.style = 0
        dwg.draw.Line(x_eixo, cy - 62.0, x_eixo, cy + 25.0)
        dwg.draw.Line(x_pil, cy - 30.0, x_pil, cy + 26.0)
        dwg.draw.Line(min(x_eixo, x_pil) - 20.0, y_dim, max(x_eixo, x_pil) + 27.0, y_dim)
        # Dois ticks diagonais a 45 graus (\)
        t_d = 17.5
        dwg.draw.Line(x_eixo - t_d, y_dim + t_d, x_eixo + t_d, y_dim - t_d)
        dwg.draw.Line(x_pil - t_d, y_dim + t_d, x_pil + t_d, y_dim - t_d)

        # Valor real da cota (h=20, horizontal, verde) acima da cota no lado da excentricidade
        dwg.draw.level = 216
        dwg.draw.color = 3
        dwg.draw.style = 0
        if sinal > 0:
            dwg.draw.Text(x_pil + 10.0, y_dim + 10.0, 20.0, 0.0, txt_val)
        else:
            dwg.draw.Text(x_pil - 14.0 - len(txt_val) * 18.0, y_dim + 10.0, 20.0, 0.0, txt_val)

        # Seta verde apontando para a linha do EIXO PILAR -> EIXO PILAR em cima e (Pxx) empilhados em baixo
        y_lin = cy - 38.0
        if sinal > 0:
            x_end = x_pil + 108.0
            dwg.draw.Line(x_pil, y_lin, x_end, y_lin)
            _desenhar_seta_pequena(dwg, x_pil, y_lin, 1.0, 0.0, lvl=216, col=3, comp=10.0, abertura=3.0)
            dwg.draw.Text(x_pil + 14.0, y_lin + 4.0, 10.0, 0.0, "EIXO PILAR")
            for i_p, nm_p in enumerate(pilares_lista):
                dwg.draw.Text(x_pil + 30.0, y_lin - 14.0 - i_p * 14.0, 10.0, 0.0, "(%s)" % nm_p)
        else:
            x_end = x_pil - 108.0
            dwg.draw.Line(x_pil, y_lin, x_end, y_lin)
            _desenhar_seta_pequena(dwg, x_pil, y_lin, -1.0, 0.0, lvl=216, col=3, comp=10.0, abertura=3.0)
            dwg.draw.Text(x_end + 4.0, y_lin + 4.0, 10.0, 0.0, "EIXO PILAR")
            for i_p, nm_p in enumerate(pilares_lista):
                dwg.draw.Text(x_end + 18.0, y_lin - 14.0 - i_p * 14.0, 10.0, 0.0, "(%s)" % nm_p)


def cmd_detalhe_eixo_pilar(eag, tqsjan):
    """Detecta pilares com excentricidade < 5 cm ao eixo, marca na planta e gera detalhes circulares ao lado."""
    try:
        dwg = tqsjan.dwg
        importlib.reload(cotas_helper)

        # 1. Remove eventual execucao anterior para idempotencia
        _apagar_detalhes_anteriores(dwg)

        # 2. Coleta eixos (nivel 205), bolhas de eixo (nivel 28), pilares (niveis 2..5), CGs (nivel 242) e textos
        eixos_h = []     # (y, xmin, xmax)
        eixos_v = []     # (x, ymin, ymax)
        bolhas_eixo = [] # (bx, by, br)
        txts_all = []    # (lvl, col, h, x, y, txt)
        cgs_242 = []     # (x, y)
        pilares = []     # {"lvl", "bx", "cx", "cy"}

        dwg_xmax = float("-inf")
        conc_ymin = float("inf")
        conc_ymax = float("-inf")

        dwg.iterator.Begin()
        while True:
            t = dwg.iterator.Next()
            if t == TQSDwg.DWGTYPE_EOF:
                break
            if dwg.iterator.inBlock != 0:
                continue

            if t == TQSDwg.DWGTYPE_LINE:
                x1, y1, x2, y2 = dwg.iterator.x1, dwg.iterator.y1, dwg.iterator.x2, dwg.iterator.y2
                dwg_xmax = max(dwg_xmax, x1, x2)
                if dwg.iterator.level == 205 and (dwg.iterator.style == 4 or math.hypot(x2 - x1, y2 - y1) > 300.0):
                    if abs(y1 - y2) <= 1.0 and abs(x2 - x1) >= 250.0:
                        eixos_h.append((0.5 * (y1 + y2), min(x1, x2), max(x1, x2)))
                    elif abs(x1 - x2) <= 1.0 and abs(y2 - y1) >= 250.0:
                        eixos_v.append((0.5 * (x1 + x2), min(y1, y2), max(y1, y2)))
                elif dwg.iterator.level == 242 and abs(x1 - x2) < 0.2 and abs(y1 - y2) < 0.2:
                    cgs_242.append((x1, y1))

            elif t == TQSDwg.DWGTYPE_CIRCLE:
                dwg_xmax = max(dwg_xmax, dwg.iterator.x1 + dwg.iterator.radius)
                if dwg.iterator.level == 28 and dwg.iterator.radius >= 25.0:
                    bolhas_eixo.append((dwg.iterator.x1, dwg.iterator.y1, dwg.iterator.radius))

            elif t == TQSDwg.DWGTYPE_TEXT:
                dwg_xmax = max(dwg_xmax, dwg.iterator.x1)
                txts_all.append((
                    dwg.iterator.level, dwg.iterator.color, dwg.iterator.textHeight,
                    dwg.iterator.x1, dwg.iterator.y1, (dwg.iterator.text or "").strip()
                ))

            elif t == TQSDwg.DWGTYPE_POLYLINE:
                pts = [dwg.iterator.GetPolylinePt(i) for i in range(dwg.iterator.xySize)]
                if not pts:
                    continue
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                bx = (min(xs), min(ys), max(xs), max(ys))
                dwg_xmax = max(dwg_xmax, bx[2])
                if dwg.iterator.level in (2, 3, 4, 5) and len(pts) >= 4:
                    w = bx[2] - bx[0]
                    h = bx[3] - bx[1]
                    if 8.0 <= w <= 600.0 and 8.0 <= h <= 600.0:
                        # Conta vertices unicos para distinguir retangular (4) de poligonal (>4)
                        pts_u = []
                        for px_u, py_u in pts:
                            if not pts_u or abs(px_u - pts_u[-1][0]) > 0.2 or abs(py_u - pts_u[-1][1]) > 0.2:
                                pts_u.append((px_u, py_u))
                        if len(pts_u) > 1 and abs(pts_u[0][0] - pts_u[-1][0]) <= 0.2 and abs(pts_u[0][1] - pts_u[-1][1]) <= 0.2:
                            pts_u.pop()
                        pilares.append({
                            "lvl": dwg.iterator.level,
                            "bx": bx,
                            "cx": 0.5 * (bx[0] + bx[2]),
                            "cy": 0.5 * (bx[1] + bx[3]),
                            "eh_poligonal": len(pts_u) > 4,
                        })
                        conc_ymin = min(conc_ymin, bx[1])
                        conc_ymax = max(conc_ymax, bx[3])

        if not eixos_h and not eixos_v:
            eag.msg.Print("G3 Plugins [Detalhe Eixo Pilar]: Nenhum eixo estrutural (nivel 205) encontrado no desenho.")
            return

        # Limite espacial da planta principal (baseado nos eixos) para ignorar quadros laterais ja copiados
        xs_eix = [e[1] for e in eixos_h] + [e[2] for e in eixos_h] + [e[0] for e in eixos_v]
        ys_eix = [e[0] for e in eixos_h] + [e[1] for e in eixos_v] + [e[2] for e in eixos_v]
        planta_xmin = min(xs_eix) - 150.0
        planta_xmax = max(xs_eix) + 150.0
        planta_ymin = min(ys_eix) - 150.0
        planta_ymax = max(ys_eix) + 150.0

        # Resolve nome de cada eixo a partir da bolha (nivel 28) alinhada
        def _nome_do_eixo(orient, coord):
            for bx, by, br in bolhas_eixo:
                d = abs(by - coord) if orient == "H" else abs(bx - coord)
                if d <= 20.0:
                    for lvl, col, h, tx, ty, txt in txts_all:
                        if 1 <= len(txt) <= 3 and math.hypot(tx - bx, ty - by) <= br + 12.0:
                            return txt
            return "?"

        # Textos candidatos a nome de pilar (P1, P5A, P127B, etc.) com bbox estimado do texto
        nomes_pilar_txts = []
        for lvl, col, h, tx, ty, txt in txts_all:
            u = txt.upper()
            if re.match(r"^P\d+[A-Z]?$", u):
                w_t = max(20.0, len(u) * max(10.0, h) * 0.85)
                h_t = max(10.0, h)
                nomes_pilar_txts.append((tx, ty, tx + w_t, ty + h_t, u))

        def _dist_bbox_a_bbox(a, b):
            dx = max(0.0, a[0] - b[2], b[0] - a[2])
            dy = max(0.0, a[1] - b[3], b[1] - a[3])
            return math.hypot(dx, dy)

        # Coleta textos existentes de chamada na planta (ex: DET"A", DET. "D") para respeitar a letra exata
        dets_planta = []  # (tx, ty, letra)
        for lvl, col, h, tx, ty, txt in txts_all:
            if planta_xmin - 150.0 <= tx <= planta_xmax + 150.0 and planta_ymin - 150.0 <= ty <= planta_ymax + 150.0:
                m_det = re.match(r'^DET\.?\s*"\s*([A-Z]+)\s*"$', txt.strip().upper())
                if m_det:
                    dets_planta.append((tx, ty, m_det.group(1)))

        def _letra_na_planta(px_ref, py_ref):
            melhor_l = ""
            melhor_d = 260.0
            for dx_t, dy_t, lt in dets_planta:
                d = math.hypot(dx_t - px_ref, dy_t - py_ref)
                if d < melhor_d:
                    melhor_d = d
                    melhor_l = lt
            return melhor_l

        # Coleta textos numericos de cota na planta (niveis 216/221) com valor < 5.0 cm
        # para confirmar a excentricidade E puxar exatamente o texto arredondado exibido na planta
        cotas_pequenas = []  # (tx, ty, val_float, txt_orig)
        for lvl, col, h, tx, ty, txt in txts_all:
            if lvl in (216, 221) and planta_xmin <= tx <= planta_xmax and planta_ymin <= ty <= planta_ymax:
                s_num = txt.replace(",", ".").strip()
                if re.match(r"^\d+(\.\d+)?$", s_num):
                    try:
                        val_c = float(s_num)
                        if 0.1 <= val_c < 4.95:
                            cotas_pequenas.append((tx, ty, val_c, s_num))
                    except Exception:
                        pass

        def _buscar_cota_na_planta(px_ref, py_ref, val_abs):
            """Retorna (encontrou, txt_cota) puxando o valor ja arredondado da planta (tolerancia 0.55 cm)."""
            if not cotas_pequenas:
                return (True, _formatar_cm(val_abs))
            melhor_txt = None
            melhor_score = 1e9
            for cx_t, cy_t, vc, txt_s in cotas_pequenas:
                dv = abs(vc - val_abs)
                dd = math.hypot(cx_t - px_ref, cy_t - py_ref)
                if dv <= 0.55 and dd <= 130.0:
                    score = dd + dv * 40.0
                    if score < melhor_score:
                        melhor_score = score
                        melhor_txt = _formatar_cm(vc)
            if melhor_txt is not None:
                return (True, melhor_txt)
            return (False, "")

        # 3. Detecta todos os pilares com excentricidade 0.1 <= |dist| < 4.95 cm
        # Filtra pilares validos dentro da planta principal
        pilares_planta = [
            p for p in pilares
            if planta_xmin <= p["cx"] <= planta_xmax and planta_ymin <= p["cy"] <= planta_ymax
        ]

        itens = []
        chaves_vistas = set()

        for pil in pilares_planta:
            bx = pil["bx"]
            cx, cy = pil["cx"], pil["cy"]

            # Usa CG (nivel 242) apenas para pilares poligonais; em pilares retangulares o eixo e o centro geometrico
            if pil.get("eh_poligonal"):
                for cgx, cgy in cgs_242:
                    if _ponto_em_bbox(cgx, cgy, bx, margem=2.0):
                        cx, cy = cgx, cgy
                        break

            # Acha o nome do pilar mais proximo usando distancia real de bbox-a-bbox
            # e penalizando textos que estejam mais perto de um pilar vizinho (caso de junta / pilares gemeos P8A/P21B)
            nm_pil = "P?"
            best_score = 1e9
            for tx1, ty1, tx2, ty2, txt in nomes_pilar_txts:
                tbx = (tx1, ty1, tx2, ty2)
                d_eu = _dist_bbox_a_bbox(tbx, bx)
                if d_eu > 220.0:
                    continue
                # Verifica se existe outro pilar mais proximo deste mesmo texto
                d_outro = 1e9
                for outro in pilares_planta:
                    if outro is pil:
                        continue
                    do = _dist_bbox_a_bbox(tbx, outro["bx"])
                    if do < d_outro:
                        d_outro = do
                score = d_eu + (250.0 if (d_outro + 2.0) < d_eu else 0.0)
                if score < best_score:
                    best_score = score
                    nm_pil = txt

            # Verifica eixos horizontais que efetivamente passam pelo pilar
            for yh, ex1, ex2 in eixos_h:
                if (ex1 - 60.0) <= cx <= (ex2 + 60.0) and (bx[1] - 5.0) <= yh <= (bx[3] + 5.0):
                    dy = cy - yh
                    if 0.1 <= abs(dy) < 4.95:
                        achou_c, txt_c = _buscar_cota_na_planta(cx, yh, abs(dy))
                        if achou_c:
                            ne = _nome_do_eixo("H", yh)
                            chave = ("H", ne, round(cx / 30.0), round(yh / 30.0), txt_c)
                            if chave not in chaves_vistas:
                                chaves_vistas.add(chave)
                                itens.append({
                                    "pilar": nm_pil,
                                    "orient": "H",
                                    "eixo": ne,
                                    "dist": dy,
                                    "txt_val": txt_c,
                                    "px": cx,
                                    "py": yh,
                                })

            # Verifica eixos verticais que efetivamente passam pelo pilar
            for xv, ey1, ey2 in eixos_v:
                if (ey1 - 60.0) <= cy <= (ey2 + 60.0) and (bx[0] - 5.0) <= xv <= (bx[2] + 5.0):
                    dx = cx - xv
                    if 0.1 <= abs(dx) < 4.95:
                        achou_c, txt_c = _buscar_cota_na_planta(xv, cy, abs(dx))
                        if achou_c:
                            ne = _nome_do_eixo("V", xv)
                            chave = ("V", ne, round(xv / 30.0), round(cy / 30.0), txt_c)
                            if chave not in chaves_vistas:
                                chaves_vistas.add(chave)
                                itens.append({
                                    "pilar": nm_pil,
                                    "orient": "V",
                                    "eixo": ne,
                                    "dist": dx,
                                    "txt_val": txt_c,
                                    "px": xv,
                                    "py": cy,
                                })

        if not itens:
            eag.msg.Print("G3 Plugins [Detalhe Eixo Pilar]: Nenhum pilar com excentricidade menor que 5 cm encontrado.")
            return

        # Associa cada item a sua letra exata da planta (DET"A", DET"B", ...), se existir
        for it in itens:
            it["letra"] = _letra_na_planta(it["px"], it["py"])

        # Agrupa itens LITERALMENTE IDENTICOS: mesmo eixo, orientacao, lado/sinal e valor de cota
        # (respeitando caso ja possuam letras DET"..." diferentes na planta)
        grupos = []
        mapa_grupos = {}
        for it in itens:
            sinal_int = 1 if it["dist"] >= 0.0 else -1
            chave_grp = (it["eixo"], it["orient"], sinal_int, it["txt_val"], it["letra"])
            if chave_grp in mapa_grupos:
                grp = mapa_grupos[chave_grp]
                if it["pilar"] not in grp["pilares"]:
                    grp["pilares"].append(it["pilar"])
            else:
                grp = dict(it)
                grp["pilares"] = [it["pilar"]]
                mapa_grupos[chave_grp] = grp
                grupos.append(grp)

        for grp in grupos:
            grp["pilares"].sort(key=_chave_num_pilar)

        usadas = set(g["letra"] for g in grupos if g["letra"])

        # Para eventuais grupos sem DET"..." na planta, atribui a proxima letra livre
        grupos_sem = [g for g in grupos if not g["letra"]]
        grupos_sem.sort(key=lambda g: (-round(g["py"] / 150.0), g["px"]))
        prox_idx = 0
        for g in grupos_sem:
            while _letra_detalhe(prox_idx) in usadas:
                prox_idx += 1
            lt = _letra_detalhe(prox_idx)
            g["letra"] = lt
            usadas.add(lt)
            prox_idx += 1

        # Ordena em ordem alfabetica exata das letras (A, B, C, D, E, F, G...)
        grupos.sort(key=lambda g: (len(g["letra"]), g["letra"]))
        itens = grupos

        # 4. Posicionamento dos circulos ampliados a direita do desenho (grade de 3 colunas)
        x_base = (dwg_xmax if dwg_xmax > float("-inf") else 0.0) + 240.0
        y_top = conc_ymax if conc_ymax > float("-inf") else 0.0
        r_ext = 130.0
        passo_x = 355.0
        passo_y = 390.0
        cols = 3

        old_lvl = dwg.draw.level
        old_col = dwg.draw.color
        old_sty = dwg.draw.style

        try:
            cotas_helper.configurar_estilo_cotas(
                dwg,
                altura_texto=0.20,
                tamanho_tick=0.20,
                extensao_linha=0.20,
                extensao_chamada=0.20,
                folga_chamada=0.10,
                fator_comprimento=1.0,
            )

            for idx, it in enumerate(itens):
                letra = it["letra"]

                # Detalhe circular ampliado apenas na lateral direita (sem criar nada dentro da planta)
                col_i = idx % cols
                row_i = idx // cols
                cx_det = x_base + col_i * passo_x
                cy_det = y_top - r_ext - 40.0 - row_i * passo_y
                _desenhar_detalhe_circular(dwg, cx_det, cy_det, letra, it, r_ext=r_ext)

        finally:
            dwg.draw.level = old_lvl
            dwg.draw.color = old_col
            dwg.draw.style = old_sty
            cotas_helper.configurar_estilo_cotas(dwg)

        tqsjan.Regen()
        eag.msg.Print(
            "G3 Plugins [Detalhe Eixo Pilar]: %d detalhe(s) gerado(s) (%s)!"
            % (len(itens), ", ".join('DET. "%s"' % it["letra"] for it in itens))
        )
    except Exception as e:
        TQSUtil.ShowException(e)
