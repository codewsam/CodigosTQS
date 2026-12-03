# -*- coding: utf-8 -*-
"""
================================================================================
G3 PLUGINS - TABELAS E LEGENDAS DE FORMAS (TQS EAG)
================================================================================
Gera no DWG, a partir de um ponto clicado na tela, os blocos selecionados pelo
usuario na aba 'Tabelas' do modulo de Formas:
  1. Convencao de Pilares (NASCE, CONTINUA, MORRE, REDUZ)
  2. Classe de Agressividade Ambiental (NBR 6118 + Tabela 7.1, cobrimentos e fck)
  3. Resumo de Quantitativo (Vigas, Pilares, Lajes e Quantitativos Totais)
  4. Corte Esquemático (pilha de pavimentos com niveis e destaque do piso atual)

Os dados sao lidos automaticamente do EDIFICIO.DAT (via API oficial TQSBuild)
e do RESEST.DAT (resumo estrutural do edificio), evitando erros manuais.
================================================================================
"""
import os
import re
import math
from TQS import TQSUtil, TQSDwg, TQSBuild
import cotas_helper


# Tabela 7.1 (NBR 6118) — Correspondencia entre CAA e qualidade do concreto
TABELA_CAA_NBR = {
    1: {
        "romano": "I",
        "classe": "I - FRACA",
        "ambiente": "AMBIENTE RURAL / SUBMERSO",
        "ac_ca": "0,65",
        "ac_cp": "0,60",
        "fck_min_ca": "C20",
        "fck_min_cp": "C25",
        "cobr_padrao": (2.5, 2.5, 2.0),  # (viga, pilar, laje)
    },
    2: {
        "romano": "II",
        "classe": "II - MODERADA",
        "ambiente": "AMBIENTE URBANO",
        "ac_ca": "0,60",
        "ac_cp": "0,55",
        "fck_min_ca": "C25",
        "fck_min_cp": "C30",
        "cobr_padrao": (3.0, 3.0, 2.5),
    },
    3: {
        "romano": "III",
        "classe": "III - FORTE",
        "ambiente": "AMBIENTE MARINHO",
        "ac_ca": "0,55",
        "ac_cp": "0,50",
        "fck_min_ca": "C30",
        "fck_min_cp": "C35",
        "cobr_padrao": (4.0, 4.0, 3.5),
    },
    4: {
        "romano": "IV",
        "classe": "IV - MUITO FORTE",
        "ambiente": "RESPINGOS DE MARE",
        "ac_ca": "0,45",
        "ac_cp": "0,45",
        "fck_min_ca": "C40",
        "fck_min_cp": "C40",
        "cobr_padrao": (5.0, 5.0, 4.5),
    },
}


def _fmt_br(valor, casas=2):
    """Formata numero float no padrao brasileiro (virgula decimal)."""
    try:
        v = float(valor)
    except Exception:
        v = 0.0
    return ("%." + str(casas) + "f") % v if casas >= 0 else str(v)


def _fmt_br_virgula(valor, casas=2):
    return _fmt_br(valor, casas).replace(".", ",")


def _norm_nome(s):
    s = (s or "").strip().upper()
    for a, b in [("Á", "A"), ("À", "A"), ("Ã", "A"), ("Â", "A"),
                 ("É", "E"), ("Ê", "E"), ("Í", "I"),
                 ("Ó", "O"), ("Ô", "O"), ("Õ", "O"),
                 ("Ú", "U"), ("Ç", "C")]:
        s = s.replace(a, b)
    return s


# ==============================================================================
# PARSER DO RESEST.DAT (QUANTITATIVOS POR PAVIMENTO: MADEIRA E CONCRETO)
# ==============================================================================
def _parse_resest_dat(caminho_resest):
    """
    Le o arquivo RESEST.DAT na raiz do edificio e retorna:
      {
        "global": {chave: float, ...},
        "pavimentos": {
            "NOME_PAV_NORM": {
                "nome": str,
                "forma_vig": float, "forma_pil": float, "forma_laj": float,
                "conc_vig": float, "conc_pil": float, "conc_laj": float,
            }
        }
      }
    """
    resultado = {"global": {}, "pavimentos": {}}
    if not caminho_resest or not os.path.isfile(caminho_resest):
        return resultado

    try:
        with open(caminho_resest, "r", encoding="latin-1", errors="ignore") as f:
            linhas = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
    except Exception:
        return resultado

    if not linhas:
        return resultado

    n = len(linhas)

    def _eh_int(s):
        return bool(re.match(r"^\d+$", s))

    def _eh_float(s):
        try:
            float(s)
            return True
        except Exception:
            return False

    # 1. Bloco global inicial: N pares (chave, valor)
    idx = 0
    if _eh_int(linhas[0]):
        n_glob = int(linhas[0])
        idx = 1
        for _ in range(n_glob):
            if idx + 1 >= n:
                break
            k = linhas[idx].upper()
            v_str = linhas[idx + 1]
            if _eh_float(v_str):
                resultado["global"][k] = float(v_str)
            idx += 2

    def _ler_bloco_kv(pos):
        """Le um sub-bloco formato: count, key1, val1, ..., retornando (dict, next_pos)."""
        d = {}
        if pos >= n or not _eh_int(linhas[pos]):
            return d, pos
        cnt = int(linhas[pos])
        pos += 1
        for _ in range(cnt):
            if pos + 1 >= n:
                break
            k = linhas[pos].upper()
            v = linhas[pos + 1]
            if _eh_float(v):
                d[k] = float(v)
            pos += 2
        return d, pos

    # 1b. Extrai DIMPAVX (largura X) e AREA (area estruturada) de cada pavimento na secao de geometria
    dimpavx_map = {}
    area_pav_map = {}
    k_i = idx
    while k_i < n - 3:
        nm_c = linhas[k_i]
        if not _eh_float(nm_c) and _eh_int(linhas[k_i + 1]):
            cnt_g = int(linhas[k_i + 1])
            if 4 <= cnt_g <= 12:
                sub_g, k_nxt = _ler_bloco_kv(k_i + 1)
                if "DIMPAVX" in sub_g or "AREA" in sub_g:
                    chave_g = _norm_nome(nm_c)
                    if "DIMPAVX" in sub_g:
                        dimpavx_map[chave_g] = sub_g["DIMPAVX"]
                    if "AREA" in sub_g:
                        area_pav_map[chave_g] = sub_g["AREA"]
                    k_i = k_nxt
                    continue
        k_i += 1
    resultado["dimpavx"] = dimpavx_map
    resultado["area_estruturada"] = area_pav_map

    # 2. Varre secoes de pavimentos com sub-blocos CONCRETO e MADEIRA

    # Identifica blocos onde um nome de pavimento e seguido por contagem de sub-blocos (>= 5)
    # e contem CONCRETO / MADEIRA logo abaixo
    i = idx
    while i < n - 3:
        nome_cand = linhas[i]
        if not _eh_float(nome_cand) and _eh_int(linhas[i + 1]):
            cnt_sub = int(linhas[i + 1])
            # Verifica se nos proximos ~60 itens aparece CONCRETO e MADEIRA (bloco de quantitativos)
            janela = linhas[i + 2:min(n, i + 80)]
            if cnt_sub >= 5 and "CONCRETO" in janela and "MADEIRA" in janela:
                # Extrai sub-blocos dentro deste pavimento
                p_data = {
                    "nome": nome_cand,
                    "forma_vig": 0.0, "forma_pil": 0.0, "forma_laj": 0.0,
                    "conc_vig": 0.0, "conc_pil": 0.0, "conc_laj": 0.0,
                    "tem_cubeta": False,
                }
                j = i + 2
                lidos = 0
                while j < n - 1 and lidos < cnt_sub:
                    sub_nome = linhas[j].upper()
                    if _eh_int(linhas[j + 1]):
                        sub_d, j_next = _ler_bloco_kv(j + 1)
                        if sub_nome == "CONCRETO":
                            p_data["conc_vig"] = sub_d.get("VIG", 0.0)
                            p_data["conc_pil"] = sub_d.get("PIL", 0.0)
                            p_data["conc_laj"] = sub_d.get("LAJ", 0.0)
                        elif sub_nome == "MADEIRA":
                            p_data["forma_vig"] = sub_d.get("VIG", 0.0)
                            p_data["forma_pil"] = sub_d.get("PIL", 0.0)
                            p_data["forma_laj"] = sub_d.get("LAJ", 0.0)
                        elif sub_nome == "FORNER":
                            # Presenca de formas de cubeta / laje nervurada
                            if any(v > 0.0 for v in sub_d.values()):
                                p_data["tem_cubeta"] = True
                        j = j_next
                        lidos += 1
                    else:
                        j += 1
                chave_norm = _norm_nome(nome_cand)
                if chave_norm not in ("LAJES", "PILAR", "PILARES", "PILARM", "VIGARM", "VIGAS"):
                    resultado["pavimentos"][chave_norm] = p_data
                i = j
                continue
        i += 1

    return resultado


# ==============================================================================
# LEITURA UNIFICADA DO EDIFICIO (.DAT VIA TQSBuild + RESEST.DAT)
# ==============================================================================
def _localizar_raiz_edificio(pasta_inicial):
    """Sobe ate 5 niveis buscando a pasta raiz do edificio (com EDIFICIO.DAT e/ou RESEST.DAT)."""
    if not pasta_inicial:
        return None
    atual = os.path.abspath(pasta_inicial)
    if os.path.isfile(atual):
        atual = os.path.dirname(atual)

    melhor = None
    for _ in range(6):
        edif_dat = os.path.join(atual, "EDIFICIO.DAT")
        resest_dat = os.path.join(atual, "RESEST.DAT")
        edif_bde = os.path.join(atual, "EDIFICIO.BDE")
        if os.path.isfile(resest_dat) or os.path.isfile(edif_bde):
            return atual
        if os.path.isfile(edif_dat):
            melhor = atual
        pai = os.path.dirname(atual)
        if not pai or pai == atual:
            break
        atual = pai
    return melhor


def ler_dados_edificio(caminho_dwg="", pasta_edificio_manual="", pavimento_manual=""):
    """
    Le todos os dados reais do edificio via TQSBuild (EDIFICIO.DAT) e RESEST.DAT.
    Retorna um dicionario completo pronto para desenhar os 4 blocos.
    """
    dados = {
        "encontrado": False,
        "origem": "Padrao (sem .DAT)",
        "titulo_edificio": "",
        "nome_edificio": "",
        "pavimento_atual": "",
        "caa_num": 2,  # 1..4
        "fck_viga": "C30",
        "fck_pilar": "C30",
        "fck_pav": "C30",
        "cobr_viga": 3.0,
        "cobr_pilar": 3.0,
        "cobr_laje": 2.5,
        "pavimentos": [],  # lista de {"nome", "h", "rep", "cota", "atual"}
        "quant": {
            "vig_forma": 0.0, "vig_conc": 0.0,
            "pil_forma": 0.0, "pil_conc": 0.0,
            "laj_forma": 0.0, "laj_conc": 0.0,
            "tot_forma": 0.0, "tot_conc": 0.0,
        },
        "tem_quant": False,
        "caminho_esquema": "",
    }

    pasta_dwg = ""
    if caminho_dwg:
        ab = os.path.abspath(caminho_dwg)
        pasta_dwg = ab if os.path.isdir(ab) else os.path.dirname(ab)

    raiz_edif = None
    if pasta_edificio_manual and os.path.isdir(pasta_edificio_manual):
        raiz_edif = _localizar_raiz_edificio(pasta_edificio_manual) or os.path.abspath(pasta_edificio_manual)
    elif pasta_dwg and os.path.isdir(pasta_dwg):
        raiz_edif = _localizar_raiz_edificio(pasta_dwg)

    # 1. Tenta obter contexto e abrir via TQSBuild.Building
    nome_edif = ""
    nome_pav_atual = ""
    old_cwd = os.getcwd()
    try:
        pasta_ctx = pasta_dwg if (pasta_dwg and os.path.isdir(pasta_dwg)) else (raiz_edif or "")
        if pasta_ctx and os.path.isdir(pasta_ctx):
            try:
                os.chdir(pasta_ctx)
                ctx = TQSBuild.BuildingContext()
                if ctx and len(ctx) >= 6 and ctx[5] == 0:
                    nome_edif = str(ctx[3] or "").strip()
                    p_ctx = str(ctx[4] or "").strip()
                    if p_ctx.upper() != "RAIZ":
                        nome_pav_atual = p_ctx
            except Exception:
                pass
    finally:
        try:
            os.chdir(old_cwd)
        except Exception:
            pass

    if not nome_edif and raiz_edif:
        nome_edif = os.path.basename(raiz_edif.rstrip("\\/"))

    if pavimento_manual:
        nome_pav_atual = str(pavimento_manual).strip()
    elif not nome_pav_atual and pasta_dwg and raiz_edif:
        try:
            rel = os.path.relpath(pasta_dwg, raiz_edif)
            if rel and rel != "." and not rel.startswith(".."):
                nome_pav_atual = rel.split(os.sep)[0]
        except Exception:
            pass

    b_aberto = False
    b = None
    if nome_edif:
        try:
            b = TQSBuild.Building()
            ret = b.file.Open(nome_edif)
            if ret == 0:
                b_aberto = True
        except Exception:
            b_aberto = False

    if b_aberto and b is not None:
        dados["encontrado"] = True
        dados["origem"] = "EDIFICIO.DAT (%s)" % nome_edif
        dados["nome_edificio"] = nome_edif
        dados["titulo_edificio"] = str(getattr(b.project, "projectTitle", "") or nome_edif).strip()

        # CAA: TQSBuild usa 0=I, 1=II, 2=III, 3=IV
        try:
            caa_raw = int(b.materials.environmentalClass)
            dados["caa_num"] = max(1, min(4, caa_raw + 1))
        except Exception:
            dados["caa_num"] = 2

        # fck
        try:
            fv = str(b.materials.beamConcreteStrength or "").strip()
            fp = str(b.materials.columnConcreteStrength or "").strip()
            if fv:
                dados["fck_viga"] = fv
                dados["fck_pav"] = fv
            if fp:
                dados["fck_pilar"] = fp
        except Exception:
            pass

        # Cobrimentos globais
        try:
            cv = float(b.covers.beamCover or 0.0)
            cp = float(b.covers.columnCover or 0.0)
            cl = float(b.covers.slabLowerCover or 0.0)
            if cv > 0.0:
                dados["cobr_viga"] = cv
            if cp > 0.0:
                dados["cobr_pilar"] = cp
            if cl > 0.0:
                dados["cobr_laje"] = cl
        except Exception:
            pass

        # Pavimentos (de baixo para cima)
        try:
            nf = int(b.floorsplan.floorsPlanNumber or 0)
            cota_acum = 0.0
            pav_atual_norm = _norm_nome(nome_pav_atual)
            for idx_p in range(nf):
                p_nome = str(b.floorsplan.GetName(idx_p) or ("PAV %d" % (idx_p + 1))).strip()
                p_h = float(b.floorsplan.GetFloorHeight(idx_p) or 0.0)
                p_rep = max(1, int(b.floorsplan.GetRepetition(idx_p) or 1))
                p_fck = ""
                try:
                    p_fck = str(b.materials.GetFloorPlanConcreteStrength(idx_p) or "").strip()
                except Exception:
                    pass

                eh_atual = bool(pav_atual_norm and _norm_nome(p_nome) == pav_atual_norm)
                if eh_atual and p_fck:
                    dados["fck_pav"] = p_fck

                if p_rep == 1:
                    cota_acum += p_h
                    dados["pavimentos"].append({
                        "nome": p_nome,
                        "nome_base": p_nome,
                        "h": p_h,
                        "rep": 1,
                        "cota": cota_acum,
                        "atual": eh_atual,
                    })
                else:
                    for r in range(1, p_rep + 1):
                        cota_acum += p_h
                        dados["pavimentos"].append({
                            "nome": "%do %s" % (r, p_nome),
                            "nome_base": p_nome,
                            "h": p_h,
                            "rep": p_rep,
                            "cota": cota_acum,
                            "atual": eh_atual and (r == 1),
                        })
        except Exception:
            pass

    # 2. Le RESEST.DAT para quantitativos (e fallback de cobrimentos/fck caso TQSBuild nao abra)
    resest_path = os.path.join(raiz_edif, "RESEST.DAT") if raiz_edif else ""
    resest = _parse_resest_dat(resest_path)

    # Marca pavimentos superiores estreitos (barrilete/atico/tampa/caixa) usando DIMPAVX ou nome
    dimpavx_map = resest.get("dimpavx", {})
    max_dimx = max(dimpavx_map.values()) if dimpavx_map else 0.0
    chaves_estreito = ("BARRILETE", "ATICO", "TAMPA", "RESERV", "CAIXA", "ELEVADOR", "MAQ", "HELIPONTO", "CASA DE")
    for p_item in dados["pavimentos"]:
        nb_norm = _norm_nome(p_item.get("nome_base", p_item.get("nome", "")))
        dx_p = dimpavx_map.get(nb_norm, 0.0)
        eh_estreito = False
        if max_dimx > 1.0 and dx_p > 0.1 and dx_p < 0.65 * max_dimx:
            eh_estreito = True
        elif any(k in nb_norm for k in chaves_estreito):
            eh_estreito = True
        p_item["estreito"] = eh_estreito
    if resest["global"] and not dados["encontrado"]:
        dados["encontrado"] = True
        dados["origem"] = "RESEST.DAT (%s)" % (os.path.basename(raiz_edif) if raiz_edif else "")
        g = resest["global"]
        if g.get("COBRMINVIG", 0) > 0:
            dados["cobr_viga"] = g["COBRMINVIG"]
        if g.get("COBRMINPIL", 0) > 0:
            dados["cobr_pilar"] = g["COBRMINPIL"]
        if g.get("COBRMINLAJ", 0) > 0:
            dados["cobr_laje"] = g["COBRMINLAJ"]
        if g.get("FCKMIN", 0) > 0:
            fck_mpa = int(round(g["FCKMIN"] / 10.0))
            dados["fck_pav"] = "C%d" % fck_mpa
            dados["fck_viga"] = dados["fck_pav"]
            dados["fck_pilar"] = dados["fck_pav"]

    # Localiza o Esquema Grafico oficial do TQS (ESPACIAL\EDIFICIO.DWG)
    if raiz_edif:
        for sub_esq in ("ESPACIAL", "Espacial", "espacial"):
            cand_esq = os.path.join(raiz_edif, sub_esq, "EDIFICIO.DWG")
            if os.path.isfile(cand_esq):
                dados["caminho_esquema"] = cand_esq
                break

    # Seleciona quantitativos do pavimento atual (ou soma/primeiro disponivel)
    if resest["pavimentos"]:
        pav_norm = _norm_nome(nome_pav_atual)
        alvo = resest["pavimentos"].get(pav_norm)
        rep_divisor = 1

        if alvo is None and pav_norm:
            for k_norm, v_p in resest["pavimentos"].items():
                if pav_norm in k_norm or k_norm in pav_norm:
                    alvo = v_p
                    break

        if alvo is None:
            # Pega o primeiro pavimento com volume de concreto > 0
            for v_p in resest["pavimentos"].values():
                if (v_p["conc_vig"] + v_p["conc_pil"] + v_p["conc_laj"]) > 0.0:
                    alvo = v_p
                    if not nome_pav_atual:
                        nome_pav_atual = v_p["nome"]
                    break

        if alvo is not None:
            # Descobre se esse pavimento tem repeticao no EDIFICIO.DAT para mostrar quantitativo de 1 forma
            alvo_norm = _norm_nome(alvo["nome"])
            for p_item in dados["pavimentos"]:
                if _norm_nome(p_item.get("nome_base", "")) == alvo_norm:
                    rep_divisor = max(1, int(p_item.get("rep", 1)))
                    break

            vf = alvo["forma_vig"] / rep_divisor
            vc = alvo["conc_vig"] / rep_divisor
            pf = alvo["forma_pil"] / rep_divisor
            pc = alvo["conc_pil"] / rep_divisor
            lf = alvo["forma_laj"] / rep_divisor
            lc = alvo["conc_laj"] / rep_divisor

            # Caso especifico: apenas quando ha laje com cubeta (FORNER no RESEST.DAT), usa a area estruturada
            area_est_tot = resest.get("area_estruturada", {}).get(alvo_norm, 0.0)
            area_est = area_est_tot / rep_divisor if area_est_tot > 0.0 else 0.0
            if alvo.get("tem_cubeta") and area_est > 0.0:
                lf = area_est

            # Arredondamento: area de forma -> proximo inteiro (ceil); volume de concreto -> proximo 0.05 (ceil em 0.05)
            def _prox_inteiro(v):
                return float(math.ceil(round(v, 4) - 1e-9)) if v > 1e-9 else 0.0

            def _prox_005(v):
                return math.ceil(round(v, 4) * 20.0 - 1e-9) / 20.0 if v > 1e-9 else 0.0

            vf = _prox_inteiro(vf)
            pf = _prox_inteiro(pf)
            lf = _prox_inteiro(lf)
            vc = _prox_005(vc)
            pc = _prox_005(pc)
            lc = _prox_005(lc)

            dados["quant"] = {
                "vig_forma": vf, "vig_conc": vc,
                "pil_forma": pf, "pil_conc": pc,
                "laj_forma": lf, "laj_conc": lc,
                "tot_forma": vf + pf + lf,
                "tot_conc": round(vc + pc + lc, 2),
            }
            dados["tem_quant"] = True

    dados["pavimento_atual"] = nome_pav_atual
    # Garante que o pavimento atual (inclusive quando detectado pelo RESEST.DAT) fique marcado para pintura amarela
    if nome_pav_atual and not any(p.get("atual") for p in dados["pavimentos"]):
        alvo_p_norm = _norm_nome(nome_pav_atual)
        for p_item in dados["pavimentos"]:
            nb_norm = _norm_nome(p_item.get("nome_base", p_item.get("nome", "")))
            if nb_norm == alvo_p_norm or alvo_p_norm in nb_norm or nb_norm in alvo_p_norm:
                p_item["atual"] = True
                break
    return dados


# ==============================================================================
# HELPERS DE DESENHO NO DWG (PADRAO REFERENCIA DOS QUANTITATIVOS)
# ==============================================================================
def _desenhar_retangulo(dwg, x1, y1, x2, y2, lvl, col, sty=0, preenchido=False):
    dwg.draw.level = lvl
    dwg.draw.color = col
    dwg.draw.style = sty
    if preenchido:
        dwg.draw.PolyStart()
        dwg.draw.PolyEnterPoint(x1, y1)
        dwg.draw.PolyEnterPoint(x2, y1)
        dwg.draw.PolyEnterPoint(x2, y2)
        dwg.draw.PolyEnterPoint(x1, y2)
        dwg.draw.PolyEnterPoint(x1, y1)
        dwg.draw.PolylineFilled()
    else:
        dwg.draw.Line(x1, y1, x2, y1)
        dwg.draw.Line(x2, y1, x2, y2)
        dwg.draw.Line(x2, y2, x1, y2)
        dwg.draw.Line(x1, y2, x1, y1)


def _desenhar_texto(dwg, x, y, h, texto, lvl=243, col=9, sty=0):
    dwg.draw.level = lvl
    dwg.draw.color = col
    dwg.draw.style = sty
    dwg.draw.Text(x, y, h, 0.0, str(texto))


# ==============================================================================
# BLOCO 1: CONVENCAO DE PILARES (BLOCO CATALOGADO GERAIS\CONVPILMUD.DWG)
# ==============================================================================
def _localizar_bloco_convencao():
    """Busca o bloco catalogado oficial CONVPILMUD.DWG nas bibliotecas do TQS."""
    candidatos = [
        r"C:\TQSW\SUPORTE\BLOCOS\GERAIS\CONVPILMUD.DWG",
        r"C:\TQSW\USUARIO\BLOCOS\GERAIS\CONVPILMUD.DWG",
        r"C:\TQSW\SUPORTE\BLOCOS\GERAIS\CONVPIL.DWG",
    ]
    for p in candidatos:
        if os.path.isfile(p):
            return p
    return ""


def _desenhar_convencao_pilares(dwg, x0, y_topo, largura=540.0):
    """
    Insere a Convencao de Pilares direto do bloco catalogado GERAIS\\CONVPILMUD.DWG
    (escala 1:1, preservando todos os niveis, cores, preenchimentos e textos originais).
    Se o bloco nao existir na maquina, usa fallback desenhado.
    """
    caminho_bloco = _localizar_bloco_convencao()
    if caminho_bloco:
        src = TQSDwg.Dwg()
        if src.file.Open(caminho_bloco) == 0:
            linhas_b, polys_b, circs_b, txts_b = [], [], [], []
            xs_b, ys_b = [], []
            try:
                it = src.iterator
                it.Begin()
                while True:
                    t = it.Next()
                    if t == TQSDwg.DWGTYPE_EOF:
                        break
                    if t == TQSDwg.DWGTYPE_LINE:
                        linhas_b.append((it.level, it.color, it.style, it.x1, it.y1, it.x2, it.y2))
                        xs_b.extend([it.x1, it.x2])
                        ys_b.extend([it.y1, it.y2])
                    elif t == TQSDwg.DWGTYPE_POLYLINE:
                        pts = [it.GetPolylinePt(i) for i in range(it.xySize)]
                        if pts:
                            polys_b.append((it.level, it.color, it.style, bool(it.isFilled), pts))
                            xs_b.extend(p[0] for p in pts)
                            ys_b.extend(p[1] for p in pts)
                    elif t == TQSDwg.DWGTYPE_CIRCLE:
                        circs_b.append((it.level, it.color, it.style, it.x1, it.y1, it.radius))
                        xs_b.extend([it.x1 - it.radius, it.x1 + it.radius])
                        ys_b.extend([it.y1 - it.radius, it.y1 + it.radius])
                    elif t == TQSDwg.DWGTYPE_TEXT:
                        txts_b.append((it.level, it.color, it.style, it.textHeight, it.textAngle, it.x1, it.y1, it.text))
                        xs_b.append(it.x1)
                        ys_b.append(it.y1)
            finally:
                src.file.Close()

            if xs_b and ys_b:
                xmin_b, xmax_b = min(xs_b), max(xs_b)
                ymin_b, ymax_b = min(ys_b), max(ys_b)
                w_b = xmax_b - xmin_b
                h_b = ymax_b - ymin_b
                dx = (x0 + max(0.0, 0.5 * (largura - w_b))) - xmin_b
                dy = y_topo - ymax_b

                for lvl, col, sty, filled, pts in polys_b:
                    dwg.draw.level = lvl
                    dwg.draw.color = col
                    dwg.draw.style = sty
                    dwg.draw.PolyStart()
                    for px, py in pts:
                        dwg.draw.PolyEnterPoint(px + dx, py + dy)
                    if filled:
                        dwg.draw.PolylineFilled()
                    else:
                        dwg.draw.Polyline()

                for lvl, col, sty, x1, y1, x2, y2 in linhas_b:
                    dwg.draw.level = lvl
                    dwg.draw.color = col
                    dwg.draw.style = sty
                    dwg.draw.Line(x1 + dx, y1 + dy, x2 + dx, y2 + dy)

                for lvl, col, sty, cx, cy, r in circs_b:
                    dwg.draw.level = lvl
                    dwg.draw.color = col
                    dwg.draw.style = sty
                    dwg.draw.Circle(cx + dx, cy + dy, r)

                for lvl, col, sty, h, ang, tx, ty, txt in txts_b:
                    dwg.draw.level = lvl
                    dwg.draw.color = col
                    dwg.draw.style = sty
                    dwg.draw.Text(tx + dx, ty + dy, h, ang, txt)

                return y_topo - h_b - 45.0

    # Fallback caso CONVPILMUD.DWG nao exista na maquina
    pw = 46.0
    ph = 86.0
    y_bot_p = y_topo - ph
    # 4 colunas distribuidas na largura
    centros = [x0 + largura * f for f in (0.13, 0.38, 0.63, 0.87)]
    rotulos = ["NASCE", "CONTINUA", "MORRE", "REDUZ"]

    for idx, (cx, rot) in enumerate(zip(centros, rotulos)):
        px1 = cx - 0.5 * pw
        px2 = cx + 0.5 * pw
        py1 = y_bot_p
        py2 = y_topo

        if rot == "NASCE":
            # Retangulo preenchido nivel 3 + 4 perninhas diagonais magenta (nivel 244, cor 6)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=3, col=1, preenchido=True)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=3, col=1, preenchido=False)
            dwg.draw.level = 244
            dwg.draw.color = 6
            dwg.draw.style = 0
            d = 18.0
            dwg.draw.Line(px1, py1, px1 - d, py1 - d)
            dwg.draw.Line(px2, py1, px2 + d, py1 - d)
            dwg.draw.Line(px1, py2, px1 - d, py2 + d)
            dwg.draw.Line(px2, py2, px2 + d, py2 + d)
        elif rot == "CONTINUA":
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=3, col=1, preenchido=True)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=3, col=1, preenchido=False)
        elif rot == "MORRE":
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=4, col=1, preenchido=True)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=4, col=1, preenchido=False)
        else:  # REDUZ
            # Pilar com reducao interna (duas faixas)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=5, col=1, preenchido=True)
            _desenhar_retangulo(dwg, px1, py1, px2, py2, lvl=3, col=1, preenchido=False)
            dwg.draw.level = 3
            dwg.draw.color = 1
            dwg.draw.style = 0
            dwg.draw.Line(cx, py1, cx, py2)

        # Rotulo abaixo do simbolo
        h_rot = 14.0
        x_rot = cx - 0.5 * len(rot) * h_rot * 0.92
        _desenhar_texto(dwg, x_rot, y_bot_p - 30.0, h_rot, rot, lvl=243, col=9)

    # Titulo inferior com circulo decorativo e linha horizontal (padrao da referencia)
    y_tit = y_bot_p - 92.0
    cx_circ = x0 + 68.0
    cy_circ = y_tit + 6.0
    dwg.draw.level = 243
    dwg.draw.color = 9
    dwg.draw.style = 0
    dwg.draw.Circle(cx_circ, cy_circ, 28.0)
    dwg.draw.level = 255
    dwg.draw.color = 31
    dwg.draw.Circle(cx_circ, cy_circ, 22.0)

    dwg.draw.level = 243
    dwg.draw.color = 9
    dwg.draw.Line(cx_circ + 28.0, cy_circ, x0 + largura - 20.0, cy_circ)
    _desenhar_texto(dwg, cx_circ + 38.0, cy_circ + 7.0, 17.5, "CONVENÇÃO DE PILARES", lvl=245, col=2)

    return y_tit - 55.0


# ==============================================================================
# BLOCO 2: TABELA CLASSE DE AGRESSIVIDADE AMBIENTAL (NBR 6118)
# ==============================================================================
def _desenhar_tabela_caa(dwg, x0, y_topo, dados, largura=540.0):
    """Desenha a tabela de CAA com dados lidos do .DAT + Tabela 7.1. Retorna y_final."""
    caa_info = TABELA_CAA_NBR.get(dados.get("caa_num", 2), TABELA_CAA_NBR[2])

    h_cab = 52.0
    h_row1 = 104.0
    h_row2 = 104.0
    x_mid = x0 + largura * 0.37

    y1 = y_topo - h_cab
    y2 = y1 - h_row1
    y3 = y2 - h_row2

    # Cabecalho (moldura dourada/bege nivel 246, cor 55)
    _desenhar_retangulo(dwg, x0, y1, x0 + largura, y_topo, lvl=246, col=55)
    _desenhar_texto(dwg, x0 + 18.0, y_topo - 23.0, 14.5, "CLASSE DE AGRESSIVIDADE AMBIENTAL", lvl=246, col=55)
    _desenhar_texto(dwg, x0 + 175.0, y_topo - 44.0, 11.5, "(NBR-6118: 2026)", lvl=243, col=9)

    # Corpo 2x2 (grade magenta nivel 244, cor 6)
    _desenhar_retangulo(dwg, x0, y3, x0 + largura, y1, lvl=244, col=6)
    dwg.draw.level = 244
    dwg.draw.color = 6
    dwg.draw.style = 0
    dwg.draw.Line(x0, y2, x0 + largura, y2)
    dwg.draw.Line(x_mid, y3, x_mid, y1)

    # Celula Superior Esquerda: Classe e Ambiente
    _desenhar_texto(dwg, x0 + 22.0, y1 - 40.0, 12.5, caa_info["classe"], lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 14.0, y1 - 64.0, 9.5, caa_info["ambiente"], lvl=243, col=9)

    # Celula Superior Direita: Fatores Atenuantes
    _desenhar_texto(dwg, x_mid + 12.0, y1 - 22.0, 11.5, "FATORES ATENUANTES:", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 12.0, y1 - 42.0, 8.5, "-Rígido controle de qualidade e", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 20.0, y1 - 57.0, 8.5, "de tolerância de medidas na obra.", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 12.0, y1 - 76.0, 8.5, "-Ambientes revestidos com argamassa", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 20.0, y1 - 91.0, 8.5, "e pintura.", lvl=243, col=9)

    # Celula Inferior Esquerda: Cobrimentos (lidos do .DAT)
    _desenhar_texto(dwg, x0 + 14.0, y2 - 24.0, 11.5, "COBRIMENTOS:", lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 22.0, y2 - 46.0, 10.0, "PILARES: %scm" % _fmt_br_virgula(dados.get("cobr_pilar", 3.0), 1), lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 22.0, y2 - 66.0, 10.0, "VIGAS: %scm" % _fmt_br_virgula(dados.get("cobr_viga", 3.0), 1), lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 22.0, y2 - 86.0, 10.0, "LAJES: %scm" % _fmt_br_virgula(dados.get("cobr_laje", 2.5), 1), lvl=243, col=9)

    # Celula Inferior Direita: Fator a/c (Tabela 7.1)
    _desenhar_texto(dwg, x_mid + 16.0, y2 - 26.0, 11.5, "FATOR ÁGUA/CIMENTO", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 16.0, y2 - 46.0, 11.5, "DO CONCRETO:", lvl=243, col=9)
    _desenhar_texto(dwg, x_mid + 88.0, y2 - 78.0, 11.0, "a/c <= %s" % caa_info["ac_ca"], lvl=243, col=9)

    return y3 - 38.0


# ==============================================================================
# BLOCO 3: RESUMO DE QUANTITATIVO (VIGAS, PILARES, LAJES, TOTAIS)
# ==============================================================================
def _desenhar_resumo_quantitativo(dwg, x0, y_topo, dados, largura=540.0):
    """Desenha as 4 sub-tabelas de quantitativo de forma e concreto. Retorna y_final."""
    q = dados.get("quant", {})
    secoes = [
        ("VIGAS", q.get("vig_forma", 0.0), q.get("vig_conc", 0.0)),
        ("PILARES", q.get("pil_forma", 0.0), q.get("pil_conc", 0.0)),
        ("LAJES", q.get("laj_forma", 0.0), q.get("laj_conc", 0.0)),
        ("QUANTITATIVOS TOTAIS", q.get("tot_forma", 0.0), q.get("tot_conc", 0.0)),
    ]

    h_cab = 42.0
    h_lin = 34.0
    x_col = x0 + largura * 0.72
    y_cur = y_topo

    for titulo_sec, area_f, vol_c in secoes:
        # Rotulo acima da tabela
        _desenhar_texto(dwg, x0 + 6.0, y_cur - 12.0, 10.0, titulo_sec, lvl=243, col=9)
        y_tab_top = y_cur - 20.0
        y_tab_cab = y_tab_top - h_cab
        y_tab_r1 = y_tab_cab - h_lin
        y_tab_r2 = y_tab_r1 - h_lin

        # Cabecalho nivel 246 cor 55
        _desenhar_retangulo(dwg, x0, y_tab_cab, x0 + largura, y_tab_top, lvl=246, col=55)
        _desenhar_texto(dwg, x0 + 62.0, y_tab_cab + 13.0, 15.0, "**RESUMO DE QUANTITATIVO", lvl=246, col=55)

        # 2 linhas grade magenta nivel 244 cor 6
        _desenhar_retangulo(dwg, x0, y_tab_r2, x0 + largura, y_tab_cab, lvl=244, col=6)
        dwg.draw.level = 244
        dwg.draw.color = 6
        dwg.draw.style = 0
        dwg.draw.Line(x0, y_tab_r1, x0 + largura, y_tab_r1)
        dwg.draw.Line(x_col, y_tab_r2, x_col, y_tab_cab)

        # Textos das linhas (com '2' e '3' sobrescritos nativos para a fonte vetorial TQS)
        _desenhar_texto(dwg, x0 + 18.0, y_tab_r1 + 11.0, 10.0, "*ÁREA DE FORMAS", lvl=243, col=9)
        txt_area = "%s m" % _fmt_br_virgula(area_f, 2)
        _desenhar_texto(dwg, x_col + 14.0, y_tab_r1 + 11.0, 10.0, txt_area, lvl=243, col=9)
        _desenhar_texto(dwg, x_col + 14.0 + len(txt_area) * 10.2, y_tab_r1 + 17.5, 6.5, "2", lvl=243, col=9)

        _desenhar_texto(dwg, x0 + 18.0, y_tab_r2 + 11.0, 10.0, "*VOLUME DE CONCRETO", lvl=243, col=9)
        txt_vol = "%s m" % _fmt_br_virgula(vol_c, 2)
        _desenhar_texto(dwg, x_col + 14.0, y_tab_r2 + 11.0, 10.0, txt_vol, lvl=243, col=9)
        _desenhar_texto(dwg, x_col + 14.0 + len(txt_vol) * 10.2, y_tab_r2 + 17.5, 6.5, "3", lvl=243, col=9)

        y_cur = y_tab_r2 - 22.0

    # Notas de rodape
    _desenhar_texto(dwg, x0 + 18.0, y_cur - 12.0, 10.5, "*CONFERIR QUANTITATIVOS NA OBRA", lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 18.0, y_cur - 30.0, 9.5, "*QUANTITATIVOS LEVANTADOS SEM CONSIDERAR", lvl=243, col=9)
    _desenhar_texto(dwg, x0 + 28.0, y_cur - 46.0, 9.5, "PERDAS OPERACIONAIS OU ACRÉSCIMOS", lvl=243, col=9)
    return y_cur - 82.0


def _importar_esquema_grafico_espacial(dwg, x0, y_topo, caminho_esquema, pavimento_atual="", largura=540.0):
    """
    Copia diretamente o Esquema Grafico oficial do TQS (ESPACIAL\\EDIFICIO.DWG),
    filtrando a coluna de codigos a esquerda (x < 0), aplicando escala 0.20 (padrao da referencia)
    e destacando em amarelo (nivel 226, cor 2) o pavimento atual.
    """
    if not caminho_esquema or not os.path.isfile(caminho_esquema):
        return None

    src = TQSDwg.Dwg()
    if src.file.Open(caminho_esquema) != 0:
        return None

    linhas_src = []
    polys_src = []
    circs_src = []
    txts_src = []
    xs_all, ys_all = [], []

    try:
        it = src.iterator
        it.Begin()
        while True:
            t = it.Next()
            if t == TQSDwg.DWGTYPE_EOF:
                break
            if t == TQSDwg.DWGTYPE_LINE:
                if min(it.x1, it.x2) < 0.0:
                    continue
                linhas_src.append((it.level, it.color, it.style, it.x1, it.y1, it.x2, it.y2))
                xs_all.extend([it.x1, it.x2])
                ys_all.extend([it.y1, it.y2])
            elif t == TQSDwg.DWGTYPE_POLYLINE:
                pts = [it.GetPolylinePt(i) for i in range(it.xySize)]
                if not pts or min(p[0] for p in pts) < 0.0:
                    continue
                polys_src.append((it.level, it.color, it.style, bool(it.isFilled), pts))
                xs_all.extend(p[0] for p in pts)
                ys_all.extend(p[1] for p in pts)
            elif t == TQSDwg.DWGTYPE_CIRCLE:
                if it.x1 < 0.0:
                    continue
                circs_src.append((it.level, it.color, it.style, it.x1, it.y1, it.radius))
                xs_all.append(it.x1)
                ys_all.append(it.y1)
            elif t == TQSDwg.DWGTYPE_TEXT:
                if it.x1 < 0.0:
                    continue
                txts_src.append((it.level, it.color, it.style, it.textHeight, it.textAngle, it.x1, it.y1, it.text))
                xs_all.append(it.x1)
                ys_all.append(it.y1)
    finally:
        src.file.Close()

    if not xs_all or not ys_all:
        return None

    xmin, xmax = min(xs_all), max(xs_all)
    ymin, ymax = min(ys_all), max(ys_all)
    escala = 0.20

    def _tx(x):
        return x0 + (x - xmin) * escala

    def _ty(y):
        return y_topo - (ymax - y) * escala

    # 1. Hachura amarela em U invertido no pavimento atual (laje superior + pilares externos esq/dir)
    pav_norm = _norm_nome(pavimento_atual)
    if pav_norm:
        # Encontra a cota Y do pavimento atual e do pavimento imediatamente abaixo
        y_pisos = sorted(set(round(y, 1) for lvl, col, sty, h, ang, x, y, txt in txts_src if 400.0 <= x <= 2000.0 and txt.strip()))
        y_alvo = None
        for lvl, col, sty, h, ang, x, y, txt in txts_src:
            if 400.0 <= x <= 2000.0:
                tn = _norm_nome(txt)
                if tn and (tn == pav_norm or pav_norm.startswith(tn) or tn.startswith(pav_norm[:6])):
                    y_alvo = y
                    break

        if y_alvo is not None:
            # Em EDIFICIO.DWG, o texto do pavimento fica logo acima da laje daquele piso;
            # os pilares desse pavimento descem ate o piso imediatamente abaixo.
            abaixo = [yp for yp in y_pisos if yp < y_alvo - 30.0]
            y_inf_ref = abaixo[-1] if abaixo else (y_alvo - 300.0)

            # Encontra linhas verticais e horizontais do corpo do predio (x < 2350) nesta faixa
            v_xs = []
            h_ys_top = []
            h_ys_bot = []
            for lvl, col, sty, x1, y1, x2, y2 in linhas_src:
                xm = 0.5 * (x1 + x2)
                if xm > 2350.0:
                    continue
                if abs(x1 - x2) <= 2.0 and abs(y2 - y1) >= 40.0:
                    ym_v = 0.5 * (y1 + y2)
                    if (y_inf_ref - 40.0) <= ym_v <= (y_alvo + 40.0):
                        v_xs.append(xm)
                        h_ys_bot.append(min(y1, y2))
                elif abs(y1 - y2) <= 2.0 and abs(x2 - x1) >= 100.0:
                    yh = 0.5 * (y1 + y2)
                    if (y_alvo - 90.0) <= yh <= (y_alvo + 30.0):
                        h_ys_top.append(yh)

            if v_xs and h_ys_top:
                # Agrupa coordenadas X dos pilares (externo esquerdo e externo direito)
                v_xs_ord = sorted(v_xs)
                x_esq_a = v_xs_ord[0]
                # Proximo X distinto (~espessura do pilar, tipicamente 30..80 unidades do EDIFICIO.DWG)
                x_esq_b = next((xv for xv in v_xs_ord if 15.0 <= (xv - x_esq_a) <= 120.0), x_esq_a + 50.0)
                x_dir_b = v_xs_ord[-1]
                x_dir_a = next((xv for xv in reversed(v_xs_ord) if 15.0 <= (x_dir_b - xv) <= 120.0), x_dir_b - 50.0)

                y_laje_sup = max(h_ys_top)
                y_laje_inf = min(h_ys_top)
                if (y_laje_sup - y_laje_inf) < 10.0:
                    y_laje_inf = y_laje_sup - 40.0
                y_piso_bot = min(h_ys_bot) if h_ys_bot else y_inf_ref

                # Desenha a hachura solida amarela em U invertido (laje superior + coluna esq + coluna dir)
                _desenhar_retangulo(dwg, _tx(x_esq_a), _ty(y_laje_inf), _tx(x_dir_b), _ty(y_laje_sup), lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, _tx(x_esq_a), _ty(y_piso_bot), _tx(x_esq_b), _ty(y_laje_sup), lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, _tx(x_dir_a), _ty(y_piso_bot), _tx(x_dir_b), _ty(y_laje_sup), lvl=226, col=2, preenchido=True)

    # 2. Copia todas as linhas, polylines, circulos e textos originais por cima (contorno nitido)
    for lvl, col, sty, x1, y1, x2, y2 in linhas_src:
        dwg.draw.level = lvl if lvl != 0 else 1
        dwg.draw.color = col
        dwg.draw.style = sty
        dwg.draw.Line(_tx(x1), _ty(y1), _tx(x2), _ty(y2))

    for lvl, col, sty, filled, pts in polys_src:
        dwg.draw.level = lvl if lvl != 0 else 1
        dwg.draw.color = col
        dwg.draw.style = sty
        dwg.draw.PolyStart()
        for px, py in pts:
            dwg.draw.PolyEnterPoint(_tx(px), _ty(py))
        if filled:
            dwg.draw.PolylineFilled()
        else:
            dwg.draw.Polyline()

    for lvl, col, sty, cx, cy, r in circs_src:
        dwg.draw.level = lvl if lvl != 0 else 1
        dwg.draw.color = col
        dwg.draw.style = sty
        dwg.draw.Circle(_tx(cx), _ty(cy), max(0.5, r * escala))

    for lvl, col, sty, h, ang, tx, ty, txt in txts_src:
        dwg.draw.level = lvl if lvl != 0 else 1
        dwg.draw.color = col
        dwg.draw.style = sty
        dwg.draw.Text(_tx(tx), _ty(ty), max(4.0, h * escala), ang, txt)

    return y_topo - (ymax - ymin) * escala - 45.0


# ==============================================================================
# BLOCO 4: CORTE ESQUEMATICO (ESPACIAL\\EDIFICIO.DWG COM FALLBACK DUPLO)
# ==============================================================================
def _desenhar_corte_esquematico(dwg, x0, y_topo, dados, largura=540.0):
    """
    Importa o Esquema Grafico oficial do TQS (ESPACIAL\\EDIFICIO.DWG) quando existir.
    Caso contrario, desenha o corte esquematico no formato padrao da referencia.
    """
    caminho_esq = dados.get("caminho_esquema", "")
    if caminho_esq and os.path.isfile(caminho_esq):
        y_fim = _importar_esquema_grafico_espacial(
            dwg, x0, y_topo, caminho_esq,
            pavimento_atual=dados.get("pavimento_atual", ""),
            largura=largura,
        )
        if y_fim is not None:
            return y_fim
    pavs = list(dados.get("pavimentos") or [])
    if not pavs:
        pavs = [
            {"nome": "TÉRREO", "h": 3.0, "cota": 0.0, "atual": True, "estreito": False},
            {"nome": "1o PAV. TIPO", "h": 3.0, "cota": 3.0, "atual": False, "estreito": False},
            {"nome": "COBERTA", "h": 3.0, "cota": 6.0, "atual": False, "estreito": False},
        ]

    n_pavs = len(pavs)
    h_piso_des = 72.0
    esp_laje = 8.0
    esp_pil = 10.0

    # Largura total 360 (igual a referencia: vao esq 80 + centro 160 + dir 80 + 4 pilares de 10)
    w_predio = 360.0
    x_pred = x0 + 25.0
    x_cota = x_pred + w_predio + 65.0

    # Coordenadas X das 4 colunas estruturais (pilares duplos)
    c0_a, c0_b = x_pred, x_pred + esp_pil
    c1_a, c1_b = c0_b + 80.0, c0_b + 80.0 + esp_pil
    c2_a, c2_b = c1_b + 160.0, c1_b + 160.0 + esp_pil
    c3_a, c3_b = c2_b + 80.0, c2_b + 80.0 + esp_pil  # == x_pred + 360

    _desenhar_texto(dwg, x_pred + 55.0, y_topo - 16.0, 12.0, "Corte esquemático", lvl=1, col=7)

    y_top_pred = y_topo - 46.0
    y_bot_pred = y_top_pred - n_pavs * h_piso_des

    # Linha de solo/terreno na base
    dwg.draw.level = 1
    dwg.draw.color = 7
    dwg.draw.style = 0
    dwg.draw.Line(x_pred - 45.0, y_bot_pred, x_pred + w_predio + 45.0, y_bot_pred)

    for i, pav in enumerate(pavs):
        yp1 = y_bot_pred + i * h_piso_des
        yp2 = yp1 + h_piso_des
        y_laje_inf = yp2 - esp_laje
        eh_atual = bool(pav.get("atual", False))
        eh_estreito = bool(pav.get("estreito", False))

        lvl_p = 226 if eh_atual else 1
        col_p = 2 if eh_atual else 7
        preench = eh_atual  # Pinta pilares e laje em amarelo no pavimento atual!

        if eh_estreito:
            # Pavimento superior recuado (somente vao central: entre c1_a e c2_b)
            if eh_atual:
                _desenhar_retangulo(dwg, c1_a, y_laje_inf, c2_b, yp2, lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, c1_a, yp1, c1_b, yp2, lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, c2_a, yp1, c2_b, yp2, lvl=226, col=2, preenchido=True)
            _desenhar_retangulo(dwg, c1_a, yp1, c1_b, y_laje_inf, lvl=1, col=7, preenchido=False)
            _desenhar_retangulo(dwg, c2_a, yp1, c2_b, y_laje_inf, lvl=1, col=7, preenchido=False)
            _desenhar_retangulo(dwg, c1_a, y_laje_inf, c2_b, yp2, lvl=1, col=7, preenchido=False)
        else:
            # Pavimento completo: hachura amarela em U invertido (laje superior + pilares externos esq/dir)
            if eh_atual:
                _desenhar_retangulo(dwg, c0_a, y_laje_inf, c3_b, yp2, lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, c0_a, yp1, c0_b, yp2, lvl=226, col=2, preenchido=True)
                _desenhar_retangulo(dwg, c3_a, yp1, c3_b, yp2, lvl=226, col=2, preenchido=True)
            for pa, pb in ((c0_a, c0_b), (c1_a, c1_b), (c2_a, c2_b), (c3_a, c3_b)):
                _desenhar_retangulo(dwg, pa, yp1, pb, y_laje_inf, lvl=1, col=7, preenchido=False)
            _desenhar_retangulo(dwg, c0_a, y_laje_inf, c3_b, yp2, lvl=1, col=7, preenchido=False)

        # Nome do pavimento no vao central
        nm = str(pav.get("nome", ""))[:20]
        _desenhar_texto(dwg, c1_b + 8.0, yp1 + 8.0, 8.0, nm, lvl=lvl_p, col=col_p)

        # Cota vertical verde de pe-direito
        dwg.draw.level = 221
        dwg.draw.color = 11
        dwg.draw.style = 0
        dwg.draw.Line(x_cota, yp1, x_cota, yp2)
        dwg.draw.Line(x_cota - 10.0, yp2, x_cota + 10.0, yp2)
        if i == 0:
            dwg.draw.Line(x_cota - 10.0, yp1, x_cota + 10.0, yp1)

        h_val = float(pav.get("h", 0.0) or 0.0)
        if h_val > 0.01:
            _desenhar_texto(dwg, x_cota - 36.0, yp1 + 0.5 * h_piso_des - 4.0, 8.0, _fmt_br(h_val, 2), lvl=221, col=11)

        # Simbolo de nivel (linha + triangulo preenchido + cota em m)
        cota_val = float(pav.get("cota", 0.0) or 0.0)
        dwg.draw.level = 1
        dwg.draw.color = 7
        dwg.draw.style = 0
        x_niv1 = x_cota + 16.0
        x_niv2 = x_cota + 78.0
        dwg.draw.Line(x_niv1, yp2, x_niv2, yp2)
        # Triangulo invertido de nivel
        tx = x_niv2 - 6.0
        dwg.draw.PolyStart()
        dwg.draw.PolyEnterPoint(tx, yp2)
        dwg.draw.PolyEnterPoint(tx - 5.0, yp2 + 9.0)
        dwg.draw.PolyEnterPoint(tx + 5.0, yp2 + 9.0)
        dwg.draw.PolyEnterPoint(tx, yp2)
        dwg.draw.PolylineFilled()
        _desenhar_texto(dwg, x_niv1 + 2.0, yp2 + 4.0, 8.0, "%.2f" % cota_val, lvl=1, col=7)

    return y_bot_pred - 45.0


def listar_pavimentos_edificio(pasta_edificio):
    """Retorna a lista de nomes de pavimentos de um edificio para popular o seletor da UI."""
    d = ler_dados_edificio(pasta_edificio_manual=pasta_edificio)
    vistos = []
    for p in d.get("pavimentos", []):
        nb = p.get("nome_base") or p.get("nome") or ""
        if nb and nb not in vistos:
            vistos.append(nb)
    return vistos


# ==============================================================================
# COMANDO PRINCIPAL: INSERIR TABELAS SELECIONADAS CLICANDO EM UM PONTO
# ==============================================================================
def executar_tabelas_formas(eag, tqsjan, opcoes_selecionadas, pasta_edificio_manual="", pavimento_manual=""):
    """
    Insere os blocos de tabelas selecionados a partir de um ponto clicado pelo usuario no EAG.
    opcoes_selecionadas: lista com subconjunto de:
      ['convencao_pilares', 'tabela_caa', 'resumo_quantitativo', 'corte_esquematico']
    """
    if not opcoes_selecionadas:
        return

    try:
        dwg = tqsjan.dwg

        # Descobre o caminho do DWG aberto (com fallback para cwd do EAG)
        caminho_dwg = ""
        for getter in (
            lambda: getattr(dwg.file, "name", ""),
            lambda: getattr(dwg.file, "filename", ""),
            lambda: getattr(tqsjan, "name", ""),
            lambda: os.getcwd(),
        ):
            try:
                val = str(getter() or "").strip()
                if val:
                    caminho_dwg = val
                    break
            except Exception:
                pass

        # 1. Le dados do edificio (.DAT + RESEST.DAT)
        dados = ler_dados_edificio(
            caminho_dwg=caminho_dwg,
            pasta_edificio_manual=pasta_edificio_manual,
            pavimento_manual=pavimento_manual,
        )
        if not dados.get("encontrado"):
            eag.msg.Print(
                "G3 Plugins [Tabelas]: AVISO — Nenhum EDIFICIO.DAT/RESEST.DAT encontrado nesta pasta. "
                "Abra um DWG dentro de um edificio TQS ou use o botao 'Pasta...' na aba Tabelas."
            )

        # 2. Pede ao usuario o ponto de insercao clicando na tela
        eag.msg.Print("G3 Plugins [Tabelas]: Clique no ponto superior esquerdo para inserir as tabelas...")
        icod, x0, y0 = eag.locate.GetPoint(tqsjan, "Clique no ponto de insercao das tabelas (ESC cancela)")
        if icod != 1:
            eag.msg.Print("G3 Plugins [Tabelas]: Operacao cancelada.")
            return

        old_lvl = dwg.draw.level
        old_col = dwg.draw.color
        old_sty = dwg.draw.style

        try:
            y_cur = float(y0)
            largura = 540.0
            inseridos = []

            if "convencao_pilares" in opcoes_selecionadas:
                y_cur = _desenhar_convencao_pilares(dwg, x0, y_cur, largura=largura)
                inseridos.append("Convenção de Pilares")

            if "tabela_caa" in opcoes_selecionadas:
                y_cur = _desenhar_tabela_caa(dwg, x0, y_cur, dados, largura=largura)
                inseridos.append("CAA")

            if "resumo_quantitativo" in opcoes_selecionadas:
                y_cur = _desenhar_resumo_quantitativo(dwg, x0, y_cur, dados, largura=largura)
                inseridos.append("Quantitativos")

            if "corte_esquematico" in opcoes_selecionadas:
                y_cur = _desenhar_corte_esquematico(dwg, x0, y_cur, dados, largura=largura)
                inseridos.append("Corte Esquemático")

        finally:
            dwg.draw.level = old_lvl
            dwg.draw.color = old_col
            dwg.draw.style = old_sty

        tqsjan.Regen()
        eag.msg.Print(
            "G3 Plugins [Tabelas]: Inserido (%s) | Origem: %s"
            % (", ".join(inseridos), dados.get("origem", "Padrao"))
        )

    except Exception as e:
        TQSUtil.ShowException(e)
