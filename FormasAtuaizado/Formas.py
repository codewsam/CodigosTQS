# -*- coding: utf-8 -*-
"""
================================================================================
G3 PLUGINS - FORMAS (TQS EAG) — TELA PRINCIPAL & HUB DE COMANDOS
================================================================================
Ponto central do modulo de Formas. Abre a interface principal moderna (tema azul
claro e branco) e delega a execucao para os modulos dedicados:
  - linha_de_corte.py         : Linha de Corte ($CORTEA / 2 pontos)
  - inversoes.py              : Inversoes (VIGA INVERTIDA / LAJE REBAIXADA)
  - corrigir_vazios.py        : Corrigir Vazio e Indicador de Laje
  - mudanca_secao_pilares.py  : Detalhe Mudanca de Secao Pilares (1:25)
  - cotas_helper.py           : Criar Cotas e Arredondar Valor Cota
  - organizar.py              : Organizar sobreposicoes gerais
  - anti_sobreposicao.py      : Organizar Pilares e setas de chamada
================================================================================
"""
import os
import json
import base64
import importlib
import subprocess

import linha_de_corte
import inversoes
import corrigir_vazios
import mudanca_secao_pilares
import pilares_poligonais
import detalhe_eixo_pilar
import tabelas_formas
import g3_undo
import cotas_helper
import anti_sobreposicao
import organizar

# Re-exports de compatibilidade
LIMITE_SEM_SETA_INVERSAO_VIGA = inversoes.LIMITE_SEM_SETA_INVERSAO_VIGA
encontrar_pares_de_corte = linha_de_corte.encontrar_pares_de_corte
coletar_contexto_inversoes = inversoes.coletar_contexto_inversoes
_agrupar_bolinhas_vigas = inversoes._agrupar_bolinhas_vigas
_calcular_melhor_posicao_inversao_viga = inversoes._calcular_melhor_posicao_inversao_viga
_formatar_valor_cm = inversoes._formatar_valor_cm


def cmd_linha_de_corte(eag, tqsjan):
    """Cria automaticamente (ou por 2 pontos) as linhas de corte."""
    importlib.reload(linha_de_corte)
    linha_de_corte.cmd_linha_de_corte(eag, tqsjan)


def cmd_inversoes(eag, tqsjan):
    """Converte bolinhas de desnivel/inversao de vigas (11) e lajes (13)."""
    importlib.reload(anti_sobreposicao)
    importlib.reload(linha_de_corte)
    importlib.reload(inversoes)
    inversoes.cmd_inversoes(eag, tqsjan)


def cmd_criar_cotas(eag, tqsjan):
    """Abre a janela de cotagem automatica da planta de formas."""
    importlib.reload(cotas_helper)
    cotas_helper.cmd_criar_cotas(eag, tqsjan)


def cmd_corrigir_vazios(eag, tqsjan):
    """Corrige vazios em X (241 -> 210), apaga indicadores de laje (240) e fecha shafts (237)."""
    importlib.reload(corrigir_vazios)
    corrigir_vazios.cmd_corrigir_vazios(eag, tqsjan)


def cmd_organizar(eag, tqsjan):
    """Organiza textos de vigas, secoes, bolinhas, pilares e cotas na planta de formas."""
    importlib.reload(anti_sobreposicao)
    importlib.reload(organizar)
    organizar.cmd_organizar(eag, tqsjan)


def cmd_organizar_pilar(eag, tqsjan):
    """Organiza exclusivamente textos de pilares sobrepostos."""
    importlib.reload(anti_sobreposicao)
    anti_sobreposicao.cmd_organizar_pilar(eag, tqsjan)


def cmd_inverter_e_organizar(eag, tqsjan):
    """
    Executa em sequencia os comandos Inversoes e Organizar.
    Mantem o limite maximo de deslocamento de pilares sobrepostos (75 cm).
    """
    chave = "G3_MAX_DESLOC_PILAR"
    valor_anterior = os.environ.get(chave)
    os.environ[chave] = "75.0"
    try:
        cmd_inversoes(eag, tqsjan)
        cmd_organizar(eag, tqsjan)
    finally:
        if valor_anterior is None:
            os.environ.pop(chave, None)
        else:
            os.environ[chave] = valor_anterior


def cmd_corrigir_sobreposicao(eag, tqsjan):
    """Alias de compatibilidade para cmd_organizar."""
    cmd_organizar(eag, tqsjan)


def cmd_detalhe_mudanca_secao_pilares(eag, tqsjan):
    """Gera o quadro lateral de detalhe de mudanca de secao de pilares (escala 1:25)."""
    importlib.reload(cotas_helper)
    importlib.reload(mudanca_secao_pilares)
    mudanca_secao_pilares.cmd_detalhe_mudanca_secao_pilares(eag, tqsjan)


def cmd_detalhe_pilares_poligonais(eag, tqsjan):
    """Gera o quadro lateral de detalhe construtivo para pilares poligonais com CG."""
    importlib.reload(cotas_helper)
    importlib.reload(pilares_poligonais)
    pilares_poligonais.cmd_detalhe_pilares_poligonais(eag, tqsjan)


def cmd_detalhe_eixo_pilar(eag, tqsjan):
    """Detecta pilares com excentricidade < 5 cm ao eixo, marca na planta e gera detalhes circulares ao lado."""
    importlib.reload(cotas_helper)
    importlib.reload(detalhe_eixo_pilar)
    detalhe_eixo_pilar.cmd_detalhe_eixo_pilar(eag, tqsjan)


def abrir_tela_formas():
    """
    Exibe a janela principal moderna de Formas (tema azul claro e branco):
      - Esquerda superior: marca G3 Engenharia + cartao limpo de detalhes
      - Direita: menu de ferramentas com selecao multipla (1 ou varias de uma vez)
      - Rodape inferior: credito Ediglanthio Samuel Araujo Brandao (esquerda) e
        botoes Fechar + Executar (direita)
    Retorna lista de chaves das acoes selecionadas ou [] se cancelado.
    """
    pasta_temp = os.environ.get("TEMP", os.path.dirname(os.path.abspath(__file__)))
    hta_path = os.path.join(pasta_temp, "g3_formas_hub.hta")
    json_path = os.path.join(pasta_temp, "g3_formas_hub.json")
    json_js = json_path.replace("\\", "\\\\")

    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_g3.png")
    brand_mark_html = '<div class="brand-mark-fallback">G3</div>'
    if os.path.exists(logo_path):
        try:
            with open(logo_path, "rb") as f_logo:
                b64_logo = base64.b64encode(f_logo.read()).decode("ascii")
            brand_mark_html = (
                '<div class="brand-mark">'
                '<img src="data:image/png;base64,' + b64_logo + '" alt="G3 Engenharia" />'
                '</div>'
            )
        except Exception:
            pass

    if os.path.exists(json_path):
        try:
            os.remove(json_path)
        except Exception:
            pass

    hta_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="Content-Type" content="text/html; charset=utf-8" />
    <meta http-equiv="x-ua-compatible" content="ie=edge" />
    <title>G3 Engenharia — F&ocirc;rmas</title>
    <HTA:APPLICATION
        ID="oHTA"
        APPLICATIONNAME="G3FormasHub"
        BORDER="dialog"
        MAXIMIZEBUTTON="no"
        MINIMIZEBUTTON="no"
        INNERBORDER="no"
        SCROLL="no"
        SINGLEINSTANCE="yes"
        WINDOWSTATE="normal"
        CONTEXTMENU="no"
    />
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}

        html, body {{
            width: 100%;
            height: 100%;
            overflow: hidden;
            font-family: 'Segoe UI', Tahoma, -apple-system, sans-serif;
            background: linear-gradient(145deg, #dff0ff 0%, #eef7ff 50%, #ffffff 100%);
            color: #1e293b;
            user-select: none;
        }}

        .page {{
            display: flex;
            flex-direction: column;
            width: 100%;
            height: 100%;
        }}

        .shell {{
            display: flex;
            flex: 1;
            min-height: 0;
        }}

        /* COLUNA ESQUERDA — MARCA + PREVIEW */
        .left-pane {{
            flex: 1;
            padding: 32px 32px 24px 34px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}

        .brand-row {{
            display: flex;
            align-items: center;
        }}

        .brand-mark {{
            width: 52px;
            height: 52px;
            border-radius: 13px;
            background: #ffffff;
            border: 1px solid rgba(59, 130, 246, 0.18);
            padding: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 6px 16px rgba(30, 64, 175, 0.08);
            margin-right: 13px;
            flex-shrink: 0;
        }}

        .brand-mark img {{
            width: 100%;
            height: 100%;
            display: block;
        }}

        .brand-mark-fallback {{
            width: 48px;
            height: 48px;
            border-radius: 12px;
            background: linear-gradient(135deg, #38bdf8 0%, #2563eb 100%);
            color: #ffffff;
            font-size: 16px;
            font-weight: 700;
            letter-spacing: -0.02em;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 6px 16px rgba(37, 99, 235, 0.22);
            margin-right: 13px;
            flex-shrink: 0;
        }}

        .brand-text h1 {{
            font-size: 19px;
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.15;
            color: #0f172a;
        }}

        .brand-text span {{
            display: block;
            font-size: 12px;
            font-weight: 500;
            color: #3b82f6;
            margin-top: 2px;
        }}

        .hero-copy {{
            margin-top: 28px;
            margin-bottom: 24px;
        }}

        .hero-pill {{
            display: inline-block;
            font-size: 10.5px;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #1d4ed8;
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid rgba(59, 130, 246, 0.22);
            padding: 4px 11px;
            border-radius: 999px;
            margin-bottom: 12px;
        }}

        .hero-copy h2 {{
            font-size: 24px;
            font-weight: 700;
            letter-spacing: -0.025em;
            line-height: 1.2;
            color: #0f172a;
        }}

        .hero-copy p {{
            font-size: 13px;
            line-height: 1.6;
            color: #475569;
            margin-top: 8px;
        }}

        /* CARD DE DETALHES LIMPO (SEM TAGS) */
        .preview-card {{
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid rgba(59, 130, 246, 0.16);
            border-radius: 14px;
            padding: 20px 22px;
            box-shadow: 0 8px 24px rgba(30, 64, 175, 0.06);
            min-height: 120px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            transition: all 0.2s ease-out;
        }}

        .preview-top {{
            display: flex;
            align-items: center;
            margin-bottom: 8px;
        }}

        .preview-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #38bdf8;
            margin-right: 9px;
            flex-shrink: 0;
        }}

        .preview-title {{
            font-size: 14.5px;
            font-weight: 700;
            letter-spacing: -0.01em;
            color: #0f172a;
        }}

        .preview-desc {{
            font-size: 12.8px;
            line-height: 1.55;
            color: #475569;
        }}

        /* COLUNA DIREITA — ABAS ESTILO PASTA + CONTEUDO */
        .right-menu {{
            width: 385px;
            background: #ffffff;
            border-left: 1px solid rgba(59, 130, 246, 0.14);
            display: flex;
            flex-direction: column;
            box-shadow: -8px 0 28px rgba(30, 64, 175, 0.04);
        }}

        /* ABAS ESTILO PASTA / FICHARIO */
        .folder-tabs {{
            display: flex;
            align-items: flex-end;
            background: #e8f3ff;
            padding: 14px 20px 0 20px;
            border-bottom: 1px solid rgba(59, 130, 246, 0.20);
            flex-shrink: 0;
        }}

        .folder-tab {{
            position: relative;
            top: 1px;
            background: #d8ebff;
            color: #475569;
            border: 1px solid rgba(59, 130, 246, 0.18);
            border-bottom: 1px solid rgba(59, 130, 246, 0.20);
            border-radius: 10px 10px 0 0;
            padding: 9px 18px 8px 18px;
            margin-right: 6px;
            font-size: 12.5px;
            font-weight: 600;
            letter-spacing: -0.01em;
            cursor: pointer;
            transition: all 0.18s ease-out;
        }}

        .folder-tab:hover {{
            background: #eef6ff;
            color: #1d4ed8;
        }}

        .folder-tab.active {{
            background: #ffffff;
            color: #1d4ed8;
            border-color: rgba(59, 130, 246, 0.22);
            border-bottom-color: #ffffff;
            padding-top: 10px;
            padding-bottom: 9px;
            box-shadow: 0 -2px 8px rgba(30, 64, 175, 0.04);
        }}

        .tab-body {{
            flex: 1;
            padding: 16px 24px 18px 24px;
            display: flex;
            flex-direction: column;
            min-height: 0;
        }}

        .tab-pane {{
            display: none;
            flex-direction: column;
            flex: 1;
        }}

        .tab-pane.active {{
            display: flex;
        }}

        .menu-header-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 2px 10px 2px;
            border-bottom: 1px solid #f1f5f9;
            margin-bottom: 12px;
        }}

        .menu-header {{
            font-size: 10.5px;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #64748b;
        }}

        .empty-state {{
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 28px 22px;
            background: #f8fbff;
            border: 1px dashed rgba(59, 130, 246, 0.28);
            border-radius: 14px;
        }}

        .empty-icon {{
            width: 48px;
            height: 48px;
            border-radius: 12px;
            background: #eff6ff;
            border: 1px solid #dbeafe;
            color: #3b82f6;
            font-size: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 12px;
        }}

        .empty-title {{
            font-size: 14px;
            font-weight: 600;
            color: #0f172a;
            margin-bottom: 6px;
        }}

        .empty-desc {{
            font-size: 12px;
            line-height: 1.5;
            color: #64748b;
            max-width: 240px;
        }}

        .btn-toggle-all {{
            background: transparent;
            border: none;
            color: #2563eb;
            font-size: 11.5px;
            font-weight: 600;
            cursor: pointer;
            padding: 2px 6px;
            border-radius: 6px;
            transition: all 0.15s ease-out;
        }}

        .btn-toggle-all:hover {{
            background: #eff6ff;
            color: #1d4ed8;
        }}

        .menu-list {{
            display: flex;
            flex-direction: column;
            flex: 1;
        }}

        .menu-item {{
            display: flex;
            align-items: center;
            width: 100%;
            text-align: left;
            background: #f8fbff;
            border: 1.5px solid #e2eefc;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 10px;
            cursor: pointer;
            transition: all 0.18s ease-out;
        }}

        .menu-item:hover {{
            background: #f0f7ff;
            border-color: #93c5fd;
        }}

        .menu-item.selected {{
            background: #eff6ff;
            border-color: #3b82f6;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.10);
        }}

        .item-icon {{
            width: 36px;
            height: 36px;
            border-radius: 9px;
            background: #ffffff;
            border: 1px solid #dbeafe;
            color: #2563eb;
            font-size: 15px;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 12px;
            flex-shrink: 0;
            transition: all 0.18s ease-out;
        }}

        .menu-item.selected .item-icon {{
            background: linear-gradient(135deg, #38bdf8 0%, #2563eb 100%);
            border-color: transparent;
            color: #ffffff;
        }}

        .item-body {{
            flex: 1;
            min-width: 0;
        }}

        .item-title {{
            font-size: 13.5px;
            font-weight: 600;
            color: #0f172a;
            line-height: 1.25;
        }}

        .item-sub {{
            font-size: 11.5px;
            color: #64748b;
            margin-top: 2px;
            line-height: 1.25;
        }}

        .item-check {{
            width: 22px;
            height: 22px;
            border-radius: 7px;
            border: 1.5px solid #cbd5e1;
            background: #ffffff;
            color: transparent;
            font-size: 13px;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-left: 10px;
            flex-shrink: 0;
            transition: all 0.18s ease-out;
        }}

        .menu-item.selected .item-check {{
            background: #2563eb;
            border-color: #2563eb;
            color: #ffffff;
        }}

        /* BARRA INFERIOR — CREDITO A ESQUERDA + BOTOES A DIREITA */
        .bottom-bar {{
            height: 62px;
            background: rgba(255, 255, 255, 0.94);
            border-top: 1px solid rgba(59, 130, 246, 0.14);
            padding: 0 24px 0 34px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-shrink: 0;
        }}

        .author-credit {{
            font-size: 12px;
            color: #64748b;
            font-weight: 500;
        }}

        .author-credit strong {{
            color: #1e3a8a;
            font-weight: 600;
        }}

        .footer-actions {{
            display: flex;
            align-items: center;
        }}

        .btn-close {{
            background: #ffffff;
            color: #475569;
            border: 1px solid #cbd5e1;
            border-radius: 9px;
            padding: 9px 18px;
            font-size: 12.5px;
            font-weight: 600;
            cursor: pointer;
            margin-right: 10px;
            transition: all 0.18s ease-out;
        }}

        .btn-close:hover {{
            background: #f1f5f9;
            color: #0f172a;
            border-color: #94a3b8;
        }}

        .btn-run {{
            background: linear-gradient(135deg, #38bdf8 0%, #2563eb 100%);
            color: #ffffff;
            border: none;
            border-radius: 9px;
            padding: 9px 22px;
            font-size: 12.5px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.25);
            transition: all 0.18s ease-out;
        }}

        .btn-run:hover {{
            background: linear-gradient(135deg, #0ea5e9 0%, #1d4ed8 100%);
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.32);
        }}

        .btn-run.disabled {{
            background: #cbd5e1;
            color: #f8fafc;
            box-shadow: none;
            cursor: default;
        }}

        /* --- ESTILOS ABA TABELAS (.DAT + TABELA 7.1 COMPACTA) --- */
        .dat-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            background: #f0f7ff;
            border: 1px solid #cfe4fc;
            border-radius: 9px;
            padding: 7px 10px;
            margin-top: 8px;
        }}

        .dat-info {{
            min-width: 0;
            flex: 1;
        }}

        .dat-label {{
            font-size: 9.5px;
            font-weight: 700;
            color: #2563eb;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }}

        .dat-path {{
            font-size: 10.5px;
            color: #475569;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        .btn-dat {{
            background: #ffffff;
            color: #2563eb;
            border: 1px solid #bfdbfe;
            border-radius: 7px;
            padding: 5px 9px;
            font-size: 10.5px;
            font-weight: 600;
            cursor: pointer;
            flex-shrink: 0;
            transition: all 0.15s ease-out;
        }}

        .btn-dat:hover {{
            background: #dbeafe;
            border-color: #60a5fa;
        }}

        .nbr-box {{
            margin-top: 8px;
            background: #ffffff;
            border: 1px solid #cfe4fc;
            border-radius: 9px;
            padding: 7px 9px;
        }}

        .nbr-title {{
            font-size: 10px;
            font-weight: 700;
            color: #1e3a8a;
            margin-bottom: 5px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}

        .nbr-title span {{
            font-size: 9px;
            font-weight: 600;
            color: #64748b;
        }}

        .nbr-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 9.8px;
            text-align: center;
        }}

        .nbr-table th {{
            background: #e6f2ff;
            color: #1e3a8a;
            font-weight: 700;
            padding: 3px 4px;
            border: 1px solid #cfe4fc;
        }}

        .nbr-table td {{
            padding: 2.5px 4px;
            border: 1px solid #e2effe;
            color: #334155;
        }}

        .nbr-table td.col-lbl {{
            text-align: left;
            font-weight: 600;
            color: #0f172a;
            background: #f8fbff;
            padding-left: 5px;
        }}
    </style>
    <script language="javascript">
        var ordemFerramentas = [
            "linha_de_corte",
            "corrigir_vazios",
            "inverter_e_organizar",
            "mudanca_secao_pilares",
            "pilares_poligonais",
            "detalhe_eixo_pilar",
            "criar_cotas"
        ];

        var ferramentas = {{
            "linha_de_corte": {{
                titulo: "Linha de Corte",
                desc: "Conecta automaticamente todos os pares de marcadores de corte ($CORTEA) no desenho ou permite tra\u00e7ar manualmente por 2 pontos."
            }},
            "criar_cotas": {{
                titulo: "Criar Cotas",
                desc: "Abre o painel de cotagem para Cota de Pilar (quadrados/capit\u00e9is e contorno lateral), Cota Geral em 3 camadas e Cotar Detalhe."
            }},
            "corrigir_vazios": {{
                titulo: "Corrigir Vazio e Indicador de Laje",
                desc: "Corrige as linhas em X de vazios, remove setas de dire\u00e7\u00e3o de laje e cria o fechamento dos shafts."
            }},
            "inverter_e_organizar": {{
                titulo: "Inverter e Organizar",
                desc: "Converte bolinhas de viga e laje mantendo a orienta\u00e7\u00e3o original, puxa seta quando necess\u00e1rio e resolve sobreposi\u00e7\u00f5es."
            }},
            "mudanca_secao_pilares": {{
                titulo: "Detalhe Mudan\u00e7a de Se\u00e7\u00e3o Pilares",
                desc: "Detecta pilares com redu\u00e7\u00e3o de se\u00e7\u00e3o, agrupa pilares id\u00eanticos e desenha o quadro lateral ampliado em escala 1:25 j\u00e1 cotado."
            }},
            "pilares_poligonais": {{
                titulo: "Pilares Poligonais",
                desc: "Detecta pilares poligonais (L, U, T, etc.) com ponto de CG (N\u00edvel 242), copia para a lateral em quadro organizado e gera toda a cotagem construtiva."
            }},
            "detalhe_eixo_pilar": {{
                titulo: "Detalhe Eixo Pilar",
                desc: "Detecta pilares com excentricidade menor que 5 cm em rela\u00e7\u00e3o ao eixo estrutural, marca na planta e gera os detalhes circulares ampliados (DET. \"A\", \"B\"...) ao lado."
            }}
        }};

        var ordemTabelas = [
            "convencao_pilares",
            "tabela_caa",
            "resumo_quantitativo",
            "corte_esquematico"
        ];

        var tabelasInfo = {{
            "convencao_pilares": {{
                titulo: "Conven\u00e7\u00e3o de Pilares",
                desc: "Desenha a legenda padr\u00e3o dos pilares (NASCE, CONTINUA, MORRE e REDUZ) no estilo do escrit\u00f3rio."
            }},
            "tabela_caa": {{
                titulo: "Classe de Agressividade (CAA)",
                desc: "L\u00ea CAA, cobrimentos (vigas, pilares e lajes) e fck direto do EDIFICIO.DAT e aplica a rela\u00e7\u00e3o a/c da Tabela 7.1 (NBR 6118)."
            }},
            "resumo_quantitativo": {{
                titulo: "Resumo de Quantitativo",
                desc: "Extrai do RESEST.DAT a \u00e1rea de f\u00f4rmas (m\u00b2) e o volume de concreto (m\u00b3) de Vigas, Pilares, Lajes e Totais."
            }},
            "corte_esquematico": {{
                titulo: "Corte Esquem\u00e1tico",
                desc: "Desenha todos os pavimentos do EDIFICIO.DAT com p\u00e9-direito, cotas acumuladas e destaque em amarelo no pavimento atual."
            }}
        }};

        var selecionadas = {{}};
        var selecionadasTabelas = {{}};
        var pastaDatManual = "";
        var abaAtual = "ferramentas";
        var ultimaFerramenta = "linha_de_corte";
        var ultimaTabela = "convencao_pilares";

        function initDialog() {{
            try {{
                var w = 880, h = 650;
                window.resizeTo(w, h);
                window.moveTo(
                    Math.max(0, Math.floor((screen.availWidth - w) / 2)),
                    Math.max(0, Math.floor((screen.availHeight - h) / 2))
                );
            }} catch (e) {{}}
            mostrarPreview("linha_de_corte");
            atualizarBotaoExecutar();
        }}

        function trocarAba(aba) {{
            abaAtual = aba;
            var tabF = document.getElementById("tab-ferramentas");
            var tabT = document.getElementById("tab-tabelas");
            var paneF = document.getElementById("pane-ferramentas");
            var paneT = document.getElementById("pane-tabelas");

            if (aba === "tabelas") {{
                tabF.className = "folder-tab";
                tabT.className = "folder-tab active";
                paneF.className = "tab-pane";
                paneT.className = "tab-pane active";
                mostrarPreviewTabela(ultimaTabela);
            }} else {{
                tabF.className = "folder-tab active";
                tabT.className = "folder-tab";
                paneF.className = "tab-pane active";
                paneT.className = "tab-pane";
                mostrarPreview(ultimaFerramenta);
            }}
        }}

        function mostrarPreview(acao) {{
            var info = ferramentas[acao];
            if (!info) return;
            ultimaFerramenta = acao;
            document.getElementById("prev-title").innerText = info.titulo;
            document.getElementById("prev-desc").innerText = info.desc;
        }}

        function mostrarPreviewTabela(chave) {{
            var info = tabelasInfo[chave];
            if (!info) return;
            ultimaTabela = chave;
            document.getElementById("prev-title").innerText = info.titulo;
            document.getElementById("prev-desc").innerText = info.desc;
        }}

        function alternarItem(acao, el) {{
            selecionadas[acao] = !selecionadas[acao];
            el.className = selecionadas[acao] ? "menu-item selected" : "menu-item";
            mostrarPreview(acao);
            atualizarBotaoExecutar();
        }}

        function alternarTabela(chave, el) {{
            selecionadasTabelas[chave] = !selecionadasTabelas[chave];
            el.className = selecionadasTabelas[chave] ? "menu-item selected" : "menu-item";
            mostrarPreviewTabela(chave);
            atualizarBotaoExecutar();
        }}

        function alternarTodas() {{
            var qtd = contarSelecionadas();
            var marcar = (qtd < ordemFerramentas.length);
            for (var i = 0; i < ordemFerramentas.length; i++) {{
                var k = ordemFerramentas[i];
                selecionadas[k] = marcar;
                var el = document.getElementById("btn-" + k);
                if (el) {{
                    el.className = marcar ? "menu-item selected" : "menu-item";
                }}
            }}
            atualizarBotaoExecutar();
        }}

        function alternarTodasTabelas() {{
            var qtd = contarTabelasSelecionadas();
            var marcar = (qtd < ordemTabelas.length);
            for (var i = 0; i < ordemTabelas.length; i++) {{
                var k = ordemTabelas[i];
                selecionadasTabelas[k] = marcar;
                var el = document.getElementById("btn-tab-" + k);
                if (el) {{
                    el.className = marcar ? "menu-item selected" : "menu-item";
                }}
            }}
            atualizarBotaoExecutar();
        }}

        function selecionarPastaDat() {{
            try {{
                var shell = new ActiveXObject("Shell.Application");
                var folder = shell.BrowseForFolder(0, "Selecione a pasta raiz do Edif\u00edcio TQS (onde est\u00e1 o EDIFICIO.DAT)", 0, 0);
                if (folder && folder.Self && folder.Self.Path) {{
                    pastaDatManual = folder.Self.Path;
                    document.getElementById("lbl-dat-path").innerText = pastaDatManual;
                }}
            }} catch (e) {{
                alert("N\u00e3o foi poss\u00edvel abrir o seletor de pastas: " + e.message);
            }}
        }}

        function contarSelecionadas() {{
            var n = 0;
            for (var i = 0; i < ordemFerramentas.length; i++) {{
                if (selecionadas[ordemFerramentas[i]]) n++;
            }}
            return n;
        }}

        function contarTabelasSelecionadas() {{
            var n = 0;
            for (var i = 0; i < ordemTabelas.length; i++) {{
                if (selecionadasTabelas[ordemTabelas[i]]) n++;
            }}
            return n;
        }}

        function atualizarBotaoExecutar() {{
            var nf = contarSelecionadas();
            var nt = contarTabelasSelecionadas();
            var total = nf + nt;
            var btn = document.getElementById("btn-executar");
            var btnAll = document.getElementById("btn-toggle-all");
            var btnAllT = document.getElementById("btn-toggle-all-tab");
            if (total === 0) {{
                btn.innerText = "Executar";
                btn.className = "btn-run disabled";
            }} else if (total === 1) {{
                btn.innerText = "Executar (1)";
                btn.className = "btn-run";
            }} else {{
                btn.innerText = "Executar (" + total + ")";
                btn.className = "btn-run";
            }}
            if (btnAll) btnAll.innerText = (nf === ordemFerramentas.length) ? "Limpar sele\u00e7\u00e3o" : "Selecionar tudo";
            if (btnAllT) btnAllT.innerText = (nt === ordemTabelas.length) ? "Limpar sele\u00e7\u00e3o" : "Selecionar tudo";
        }}

        function _escJson(s) {{
            return String(s || "").replace(/\\\\/g, "\\\\\\\\").replace(/"/g, '\\\\"');
        }}

        function confirmarExecucao() {{
            var lista = [];
            for (var i = 0; i < ordemFerramentas.length; i++) {{
                var k = ordemFerramentas[i];
                if (selecionadas[k]) lista.push('"' + k + '"');
            }}
            var listaTab = [];
            for (var j = 0; j < ordemTabelas.length; j++) {{
                var kt = ordemTabelas[j];
                if (selecionadasTabelas[kt]) listaTab.push('"' + kt + '"');
            }}
            if (lista.length === 0 && listaTab.length === 0) {{
                return;
            }}
            try {{
                var fso = new ActiveXObject("Scripting.FileSystemObject");
                var f = fso.CreateTextFile("{json_js}", true);
                f.WriteLine('{{"acoes":[' + lista.join(",") + '],"tabelas":[' + listaTab.join(",") + '],"pasta_dat":"' + _escJson(pastaDatManual) + '"}}');
                f.Close();
                window.close();
            }} catch (e) {{
                alert("Erro ao iniciar ferramenta(s): " + e.message);
            }}
        }}

        function executarUnica(acao) {{
            try {{
                var fso = new ActiveXObject("Scripting.FileSystemObject");
                var f = fso.CreateTextFile("{json_js}", true);
                f.WriteLine('{{"acoes":["' + acao + '"]}}');
                f.Close();
                window.close();
            }} catch (e) {{
                alert("Erro ao iniciar ferramenta: " + e.message);
            }}
        }}

        function onKeyDown(ev) {{
            var e = ev || window.event;
            if (!e) return;
            if (e.keyCode === 27) {{
                window.close();
            }} else if (e.keyCode === 13) {{
                confirmarExecucao();
            }}
        }}
    </script>
</head>
<body onload="initDialog();" onkeydown="onKeyDown(event);">
    <div class="page">
        <div class="shell">
            <!-- LADO ESQUERDO: MARCA G3 ENGENHARIA + PREVIEW -->
            <div class="left-pane">
                <div>
                    <div class="brand-row">
                        {brand_mark_html}
                        <div class="brand-text">
                            <h1>G3 Engenharia</h1>
                            <span>M&oacute;dulo de F&ocirc;rmas &bull; TQS EAG</span>
                        </div>
                    </div>

                    <div class="hero-copy">
                        <span class="hero-pill">Central de F&ocirc;rmas</span>
                        <p>Selecione uma ou mais ferramentas no menu ao lado e clique em <strong>Executar</strong> (ou d&ecirc; duplo clique em uma op&ccedil;&atilde;o para rodar direto).</p>
                    </div>
                </div>

                <div class="preview-card">
                    <div class="preview-top">
                        <span class="preview-dot"></span>
                        <div id="prev-title" class="preview-title">Linha de Corte</div>
                    </div>
                    <div id="prev-desc" class="preview-desc"></div>
                </div>
            </div>

            <!-- LADO DIREITO: ABAS ESTILO PASTA (FERRAMENTAS / TABELAS) -->
            <div class="right-menu">
                <div class="folder-tabs">
                    <button id="tab-ferramentas" class="folder-tab active" onclick="trocarAba('ferramentas')">Ferramentas de F&ocirc;rmas</button>
                    <button id="tab-tabelas" class="folder-tab" onclick="trocarAba('tabelas')">Tabelas</button>
                </div>

                <div class="tab-body">
                    <!-- ABA 1: FERRAMENTAS DE FORMAS -->
                    <div id="pane-ferramentas" class="tab-pane active">
                        <div class="menu-header-row">
                            <div class="menu-header">Selecione 1 ou mais op&ccedil;&otilde;es</div>
                            <button id="btn-toggle-all" class="btn-toggle-all" onclick="alternarTodas()">Selecionar tudo</button>
                        </div>
                        <div class="menu-list">
                            <button id="btn-linha_de_corte" class="menu-item"
                                onmouseover="mostrarPreview('linha_de_corte')"
                                onclick="alternarItem('linha_de_corte', this)"
                                ondblclick="executarUnica('linha_de_corte')">
                                <div class="item-icon">&#9986;</div>
                                <div class="item-body">
                                    <div class="item-title">Linha de Corte</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-criar_cotas" class="menu-item"
                                onmouseover="mostrarPreview('criar_cotas')"
                                onclick="alternarItem('criar_cotas', this)"
                                ondblclick="executarUnica('criar_cotas')">
                                <div class="item-icon">&#8660;</div>
                                <div class="item-body">
                                    <div class="item-title">Criar Cotas</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-corrigir_vazios" class="menu-item"
                                onmouseover="mostrarPreview('corrigir_vazios')"
                                onclick="alternarItem('corrigir_vazios', this)"
                                ondblclick="executarUnica('corrigir_vazios')">
                                <div class="item-icon">&#10006;</div>
                                <div class="item-body">
                                    <div class="item-title">Corrigir Vazio e Indicador</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-inverter_e_organizar" class="menu-item"
                                onmouseover="mostrarPreview('inverter_e_organizar')"
                                onclick="alternarItem('inverter_e_organizar', this)"
                                ondblclick="executarUnica('inverter_e_organizar')">
                                <div class="item-icon">&#8635;</div>
                                <div class="item-body">
                                    <div class="item-title">Inverter e Organizar</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-mudanca_secao_pilares" class="menu-item"
                                onmouseover="mostrarPreview('mudanca_secao_pilares')"
                                onclick="alternarItem('mudanca_secao_pilares', this)"
                                ondblclick="executarUnica('mudanca_secao_pilares')">
                                <div class="item-icon">&#9635;</div>
                                <div class="item-body">
                                    <div class="item-title">Mudan&ccedil;a de Se&ccedil;&atilde;o Pilares</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-pilares_poligonais" class="menu-item"
                                onmouseover="mostrarPreview('pilares_poligonais')"
                                onclick="alternarItem('pilares_poligonais', this)"
                                ondblclick="executarUnica('pilares_poligonais')">
                                <div class="item-icon">&#9633;</div>
                                <div class="item-body">
                                    <div class="item-title">Pilares Poligonais</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-detalhe_eixo_pilar" class="menu-item"
                                onmouseover="mostrarPreview('detalhe_eixo_pilar')"
                                onclick="alternarItem('detalhe_eixo_pilar', this)"
                                ondblclick="executarUnica('detalhe_eixo_pilar')">
                                <div class="item-icon">&#8853;</div>
                                <div class="item-body">
                                    <div class="item-title">Detalhe Eixo Pilar</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>
                        </div>
                    </div>

                    <!-- ABA 2: TABELAS -->
                    <div id="pane-tabelas" class="tab-pane">
                        <div class="menu-header-row">
                            <div class="menu-header">Selecione as tabelas (lidas do .DAT)</div>
                            <button id="btn-toggle-all-tab" class="btn-toggle-all" onclick="alternarTodasTabelas()">Selecionar tudo</button>
                        </div>
                        <div class="menu-list">
                            <button id="btn-tab-convencao_pilares" class="menu-item"
                                onmouseover="mostrarPreviewTabela('convencao_pilares')"
                                onclick="alternarTabela('convencao_pilares', this)">
                                <div class="item-icon">&#9641;</div>
                                <div class="item-body">
                                    <div class="item-title">Conven&ccedil;&atilde;o de Pilares</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-tab-tabela_caa" class="menu-item"
                                onmouseover="mostrarPreviewTabela('tabela_caa')"
                                onclick="alternarTabela('tabela_caa', this)">
                                <div class="item-icon">&#9733;</div>
                                <div class="item-body">
                                    <div class="item-title">Classe de Agressividade (CAA)</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-tab-resumo_quantitativo" class="menu-item"
                                onmouseover="mostrarPreviewTabela('resumo_quantitativo')"
                                onclick="alternarTabela('resumo_quantitativo', this)">
                                <div class="item-icon">&#9638;</div>
                                <div class="item-body">
                                    <div class="item-title">Resumo de Quantitativo</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>

                            <button id="btn-tab-corte_esquematico" class="menu-item"
                                onmouseover="mostrarPreviewTabela('corte_esquematico')"
                                onclick="alternarTabela('corte_esquematico', this)">
                                <div class="item-icon">&#9776;</div>
                                <div class="item-body">
                                    <div class="item-title">Corte Esquem&aacute;tico</div>
                                    <div class="item-sub"></div>
                                </div>
                                <div class="item-check">&#10003;</div>
                            </button>
                        </div>

                        <!-- TABELA 7.1 COMPACTA (NBR 6118) -->
                        <div class="nbr-box">
                            <div class="nbr-title">Tabela 7.1 &mdash; Qualidade do Concreto <span>NBR 6118</span></div>
                            <table class="nbr-table">
                                <tr>
                                    <th>Concreto</th>
                                    <th>Tipo</th>
                                    <th>I</th>
                                    <th>II</th>
                                    <th>III</th>
                                    <th>IV</th>
                                </tr>
                                <tr>
                                    <td class="col-lbl" rowspan="2">Rela&ccedil;&atilde;o a/c</td>
                                    <td>CA</td>
                                    <td>&le; 0,65</td>
                                    <td>&le; 0,60</td>
                                    <td>&le; 0,55</td>
                                    <td>&le; 0,45</td>
                                </tr>
                                <tr>
                                    <td>CP</td>
                                    <td>&le; 0,60</td>
                                    <td>&le; 0,55</td>
                                    <td>&le; 0,50</td>
                                    <td>&le; 0,45</td>
                                </tr>
                                <tr>
                                    <td class="col-lbl" rowspan="2">Classe (NBR 8953)</td>
                                    <td>CA</td>
                                    <td>&ge; C20</td>
                                    <td>&ge; C25</td>
                                    <td>&ge; C30</td>
                                    <td>&ge; C40</td>
                                </tr>
                                <tr>
                                    <td>CP</td>
                                    <td>&ge; C25</td>
                                    <td>&ge; C30</td>
                                    <td>&ge; C35</td>
                                    <td>&ge; C40</td>
                                </tr>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- RODAPE INFERIOR -->
        <div class="bottom-bar">
            <div class="author-credit">Desenvolvido por <strong>Ediglanthio Samuel Araujo Brand&atilde;o</strong></div>
            <div class="footer-actions">
                <button class="btn-close" onclick="window.close()">Fechar</button>
                <button id="btn-executar" class="btn-run disabled" onclick="confirmarExecucao()">Executar</button>
            </div>
        </div>
    </div>
</body>
</html>"""

    try:
        with open(hta_path, "w", encoding="utf-8-sig") as f:
            f.write(hta_content)

        subprocess.call(["mshta", hta_path])

        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                dados = json.load(f)
            acoes = dados.get("acoes")
            if not isinstance(acoes, list):
                acao_unica = dados.get("acao")
                acoes = [acao_unica] if acao_unica else []
            tabelas = dados.get("tabelas")
            if not isinstance(tabelas, list):
                tabelas = []
            pasta_dat = str(dados.get("pasta_dat") or "").strip()
            return {"acoes": acoes, "tabelas": tabelas, "pasta_dat": pasta_dat}
        return {"acoes": [], "tabelas": [], "pasta_dat": ""}
    finally:
        for p in (json_path, hta_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


def _capturar_snapshot_dwg(dwg):
    return g3_undo.capturar_snapshot(dwg)


def _registrar_diff_undo(dwg, tqsjan, snap_antes, rotulo):
    return g3_undo.registrar_diff(dwg, tqsjan, snap_antes, rotulo)


def cmd_desfazer_ultimo(eag, tqsjan):
    """Desfaz integralmente tudo o que o ultimo plugin G3 fez em 1 clique."""
    importlib.reload(g3_undo)
    g3_undo.desfazer_ultimo(eag, tqsjan)


def meucmd(eag, tqsjan):
    """Entry point principal de Formas: executa fila do Painel Lateral ou abre a tela principal."""
    import time
    pasta_temp = os.environ.get("TEMP", os.path.dirname(os.path.abspath(__file__)))
    fila_path = os.path.join(pasta_temp, "g3_formas_fila.json")
    payload = None

    if os.path.exists(fila_path):
        try:
            with open(fila_path, "r", encoding="utf-8") as f:
                dados = json.load(f)
            os.remove(fila_path)
            ts = float(dados.get("ts", 0.0))
            if (time.time() - ts) <= 20.0:
                payload = {
                    "acoes": dados.get("acoes") if isinstance(dados.get("acoes"), list) else [],
                    "tabelas": dados.get("tabelas") if isinstance(dados.get("tabelas"), list) else [],
                    "pasta_dat": str(dados.get("pasta_dat") or "").strip(),
                    "pavimento": str(dados.get("pavimento") or "").strip(),
                }
        except Exception:
            try:
                os.remove(fila_path)
            except Exception:
                pass

    if payload is None:
        payload = abrir_tela_formas()
    if not payload:
        return

    acoes = payload.get("acoes") or []
    tabelas = payload.get("tabelas") or []
    pasta_dat = payload.get("pasta_dat") or ""
    pavimento = payload.get("pavimento") or ""

    # Comando especial: Desfazer tudo que o ultimo plugin fez
    if acoes == ["desfazer_ultimo"] and not tabelas:
        cmd_desfazer_ultimo(eag, tqsjan)
        return

    # Captura snapshot antes da execucao para permitir desfazer 100% em 1 clique
    dwg = tqsjan.dwg
    snap_antes = None
    try:
        snap_antes = _capturar_snapshot_dwg(dwg)
    except Exception:
        snap_antes = None

    mapa_acoes = {
        "linha_de_corte": cmd_linha_de_corte,
        "criar_cotas": cmd_criar_cotas,
        "corrigir_vazios": cmd_corrigir_vazios,
        "inverter_e_organizar": cmd_inverter_e_organizar,
        "mudanca_secao_pilares": cmd_detalhe_mudanca_secao_pilares,
        "pilares_poligonais": cmd_detalhe_pilares_poligonais,
        "detalhe_eixo_pilar": cmd_detalhe_eixo_pilar,
    }
    executadas = []
    for acao in acoes:
        fn = mapa_acoes.get(acao)
        if fn is not None:
            fn(eag, tqsjan)
            executadas.append(acao)

    if tabelas:
        importlib.reload(tabelas_formas)
        tabelas_formas.executar_tabelas_formas(
            eag, tqsjan, tabelas,
            pasta_edificio_manual=pasta_dat,
            pavimento_manual=pavimento,
        )
        executadas.append("tabelas")

    if snap_antes is not None and executadas:
        try:
            _registrar_diff_undo(dwg, tqsjan, snap_antes, ", ".join(executadas))
        except Exception:
            pass


if __name__ == "__main__":
    print("Acoes selecionadas:", abrir_tela_formas())
