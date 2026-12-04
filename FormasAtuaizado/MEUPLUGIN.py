# -*- coding: utf-8 -*-
import os
import json
import math
import subprocess
from TQS import TQSUtil, TQSGeo


def pedir_dados_janela_windows():
    """Gera uma janela nativa do Windows independente do Python para coletar os dados."""
    caminho_script = os.path.dirname(os.path.abspath(__file__))
    hta_path = os.path.join(caminho_script, "dialogo_escada.hta")
    json_path = os.path.join(caminho_script, "dados_temp.json")
    img_path = os.path.join(caminho_script, "diagrama_escada.png")

    if os.path.exists(json_path):
        try:
            os.remove(json_path)
        except:
            pass

    json_js = json_path.replace('\\', '\\\\')
    img_html = "file:///" + img_path.replace('\\', '/')
    logo_path = os.path.join(caminho_script, "logo_g3.png")
    logo_html = "file:///" + logo_path.replace('\\', '/')

    hta_content = f"""<!DOCTYPE html>
    <html>
    <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8" />
        <meta http-equiv="x-ua-compatible" content="ie=edge" />
        <title>G3 Engenharia — Desenhar Escada</title>
        <HTA:APPLICATION ID="oHTA" APPLICATIONNAME="EscadaTQS" BORDER="dialog" INNERBORDER="no" SCROLL="no" SINGLEINSTANCE="yes" WINDOWSTATE="normal" CONTEXTMENU="no" />
        <style>
            * {{ box-sizing: border-box; }}

            html, body {{
                height: 100%;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: 'Segoe UI', Tahoma, sans-serif;
                background: #ffffff;
                font-size: 12.5px;
                color: #0f172a;
                display: flex;
                flex-direction: column;
                overflow: hidden;
            }}

            .topbar {{
                background: #e6f2ff;
                border-bottom: 1px solid #cfe4fc;
                padding: 12px 20px;
                display: flex;
                align-items: center;
                gap: 12px;
                flex-shrink: 0;
            }}

            .topbar .logo-box {{
                width: 38px;
                height: 38px;
                background: #ffffff;
                border: 1px solid #cfe4fc;
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 2px 6px rgba(37, 99, 235, 0.08);
                flex-shrink: 0;
            }}

            .topbar .logo-box img {{
                width: 30px;
                height: 30px;
                display: block;
            }}

            .topbar h1 {{
                margin: 0;
                font-size: 16px;
                font-weight: 700;
                color: #0f172a;
                letter-spacing: -0.02em;
                line-height: 1.2;
            }}

            .topbar p {{
                margin: 2px 0 0 0;
                font-size: 11.5px;
                color: #2563eb;
                font-weight: 600;
            }}

            .container {{
                display: flex;
                gap: 14px;
                padding: 14px 18px;
                flex: 1;
                overflow-y: auto;
                background: #ffffff;
            }}

            .img-box {{
                background: #f8fbff;
                padding: 12px;
                border: 1px solid #cfe4fc;
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
                flex-shrink: 0;
            }}

            .img-box img {{ max-width: 350px; max-height: 500px; border-radius: 6px; }}

            .form-cols {{
                display: flex;
                gap: 12px;
                flex: 1;
            }}

            .col-form {{
                display: flex;
                flex-direction: column;
                gap: 10px;
                flex: 1;
                min-width: 255px;
            }}

            .card {{
                background: #f8fbff;
                border: 1px solid #cfe4fc;
                border-radius: 10px;
                padding: 11px 14px;
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
                transition: border-color 0.2s ease-out;
            }}

            .card:hover {{
                border-color: #93c5fd;
            }}

            .card h3 {{
                margin: 0 0 9px 0;
                color: #2563eb;
                font-size: 11px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.6px;
                border-bottom: 1px solid #e2effe;
                padding-bottom: 6px;
            }}

            .campo {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 6px;
                gap: 8px;
            }}

            .campo:last-child {{ margin-bottom: 0; }}

            label {{
                font-weight: 500;
                color: #334155;
                font-size: 12px;
            }}

            input, select {{
                width: 92px;
                padding: 4px 8px;
                text-align: right;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: #ffffff;
                color: #0f172a;
                font-family: 'Segoe UI', Tahoma, sans-serif;
                font-size: 12px;
                transition: border-color 0.15s ease-out, box-shadow 0.15s ease-out;
            }}

            input:focus, select:focus {{
                outline: none;
                border-color: #2563eb;
                box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
                background: #ffffff;
            }}

            select {{ text-align: left; width: 136px; }}

            input[type="checkbox"] {{
                width: auto;
                text-align: left;
                accent-color: #2563eb;
                cursor: pointer;
                transform: scale(1.1);
            }}

            .sec-opcional {{
                background: #eef6ff;
                padding: 8px 10px;
                border-radius: 8px;
                border: 1px solid #cfe4fc;
                margin-top: 6px;
            }}

            .footer {{
                background: #e6f2ff;
                border-top: 1px solid #cfe4fc;
                padding: 10px 18px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-shrink: 0;
            }}

            .credit {{
                font-size: 11px;
                color: #64748b;
                font-weight: 500;
            }}

            .btns {{
                display: flex;
                justify-content: flex-end;
                gap: 10px;
            }}

            button {{
                padding: 7px 18px;
                cursor: pointer;
                border: 1px solid #cfe4fc;
                border-radius: 7px;
                background: #ffffff;
                font-family: 'Segoe UI', Tahoma, sans-serif;
                font-size: 12.5px;
                font-weight: 600;
                color: #475569;
                transition: all 0.15s ease-out;
            }}

            button:hover {{
                background: #eef6ff;
                color: #0f172a;
                border-color: #93c5fd;
            }}

            .btn-gerar {{
                background: #2563eb;
                color: #ffffff;
                border: 1px solid #2563eb;
                font-weight: 600;
                box-shadow: 0 2px 6px rgba(37, 99, 235, 0.25);
            }}

            .btn-gerar:hover {{
                background: #1d4ed8;
                border-color: #1d4ed8;
                color: #ffffff;
            }}
        </style>
        <script type="text/javascript">
            function toggleExtremos() {{
                var box = document.getElementById('box_extremos');
                var alt = document.getElementById('alterar_extremos').checked;
                box.style.display = alt ? "block" : "none";
            }}

            function togglePatamarPartida() {{
                var box = document.getElementById('box_patamar_partida');
                var tem = document.getElementById('tem_patamar_partida').checked;
                box.style.display = tem ? "flex" : "none";
            }}

            function togglePatamarChegada() {{
                var box = document.getElementById('box_patamar_chegada');
                var tem = document.getElementById('tem_patamar_chegada').checked;
                box.style.display = tem ? "flex" : "none";
            }}

            function toggleLances() {{
                var numLances = parseInt(document.getElementById('num_lances').value);
                var box2 = document.getElementById('box_lance2');
                var campoPat1 = document.getElementById('campo_pat1');

                if (numLances === 1) {{
                    box2.style.display = "none";
                    campoPat1.style.display = "none";
                }} else if (numLances === 2) {{
                    box2.style.display = "block";
                    campoPat1.style.display = "flex";
                }}
            }}

            function togglePlanta() {{
                var desenharPlanta = document.getElementById('desenhar_planta').checked;
                var box = document.getElementById('box_opcoes_planta');
                if (box) {{
                    box.style.display = desenharPlanta ? "block" : "none";
                }}
            }}

            function toggleVao() {{
                var temVao = document.getElementById('tem_vao_lances').checked;
                var box = document.getElementById('box_vao_lances');
                if (box) {{
                    box.style.display = temVao ? "flex" : "none";
                }}
            }}

            function toggleLancesPlanta() {{
                var numLances = parseInt(document.getElementById('num_lances').value);
                var box1 = document.getElementById('box_planta_1lance');
                var boxMulti = document.getElementById('box_planta_multilance');
                if (box1 && boxMulti) {{
                    if (numLances === 1) {{
                        box1.style.display = "block";
                        boxMulti.style.display = "none";
                    }} else {{
                        box1.style.display = "none";
                        boxMulti.style.display = "block";
                    }}
                }}
            }}

            function toggleOpcoesTabela() {{
                var box = document.getElementById('box_opcoes_tabela');
                var gerar = document.getElementById('gerar_tabela').checked;
                if (box) {{
                    box.style.display = gerar ? "block" : "none";
                }}
            }}

            function initDialog() {{
                try {{
                    window.resizeTo(1140, 780);
                    window.moveTo((screen.availWidth - 1140) / 2, (screen.availHeight - 680) / 2);
                }} catch(e) {{}}
                toggleVao();
                togglePlanta();
                toggleOpcoesTabela();
                toggleLances();
                toggleLancesPlanta();
                togglePatamarPartida();
                togglePatamarChegada();
                toggleExtremos();
            }}

            function confirmar() {{
                try {{
                    var espGeral = parseFloat(document.getElementById('espelho').value.replace(',', '.'));
                    var numLances = parseInt(document.getElementById('num_lances').value);
                    var n_deg1 = parseInt(document.getElementById('n_degraus_1').value);
                    var n_deg2 = numLances >= 2 ? parseInt(document.getElementById('n_degraus_2').value) : 0;
                    var temPatPartida = document.getElementById('tem_patamar_partida').checked;
                    var temPatChegada = document.getElementById('tem_patamar_chegada').checked;
                    var altExtremos = document.getElementById('alterar_extremos').checked;

                    var dados = {{
                        "num_lances": numLances,
                        "piso": parseFloat(document.getElementById('piso').value.replace(',', '.')),
                        "espelho": espGeral,
                        "alterar_extremos": altExtremos,
                        "espelho_primeiro": altExtremos ? parseFloat(document.getElementById('espelho_primeiro').value.replace(',', '.')) : espGeral,
                        "espelho_ultimo": altExtremos ? parseFloat(document.getElementById('espelho_ultimo').value.replace(',', '.')) : espGeral,
                        "tipo_escada": document.getElementById('tipo_escada').value,
                        "n_degraus_1": n_deg1,
                        "n_degraus_2": n_deg2,
                        "tem_patamar_partida": temPatPartida,
                        "patamar_partida": temPatPartida ? parseFloat(document.getElementById('patamar_partida').value.replace(',', '.')) : 0.0,
                        "patamar_intermediario_1": parseFloat(document.getElementById('patamar_int_1').value.replace(',', '.')),
                        "tem_patamar_chegada": temPatChegada,
                        "patamar_chegada": temPatChegada ? parseFloat(document.getElementById('patamar_chegada').value.replace(',', '.')) : 0.0,
                        "espessura": parseFloat(document.getElementById('espessura').value.replace(',', '.')),
                        "viga_largura": parseFloat(document.getElementById('viga_largura').value.replace(',', '.')),
                        "viga_altura": parseFloat(document.getElementById('viga_altura').value.replace(',', '.')),
                        "desenhar_planta": document.getElementById('desenhar_planta') ? document.getElementById('desenhar_planta').checked : false,
                        "gerar_tabela": document.getElementById('gerar_tabela') ? document.getElementById('gerar_tabela').checked : true,
                        "classe_agressividade": document.getElementById('classe_agressividade') ? document.getElementById('classe_agressividade').value : "III",
                        "cobrimento_lajes": document.getElementById('cobrimento_lajes') ? (parseFloat(document.getElementById('cobrimento_lajes').value.replace(',', '.')) || 2.0) : 2.0,
                        "largura_lance_1": (numLances === 1) ? (parseFloat(document.getElementById('largura_escada_1').value.replace(',', '.')) || 100.0) : (parseFloat(document.getElementById('largura_lance_1').value.replace(',', '.')) || 120.0),
                        "largura_lance_2": (numLances >= 2) ? (parseFloat(document.getElementById('largura_lance_2').value.replace(',', '.')) || 105.5) : 0.0,
                        "tem_vao_lances": document.getElementById('tem_vao_lances') ? document.getElementById('tem_vao_lances').checked : false,
                        "vao_lances": (numLances >= 2 && document.getElementById('tem_vao_lances') && document.getElementById('tem_vao_lances').checked) ? (parseFloat(document.getElementById('vao_lances').value.replace(',', '.')) || 10.0) : 0.0,
                    }};

                    var fso = new ActiveXObject("Scripting.FileSystemObject");
                    var a = fso.CreateTextFile("{json_js}", true);
                    
                    var jsonStr = '{{"num_lances":' + dados.num_lances + 
                                  ',"piso":' + dados.piso + 
                                  ',"espelho":' + dados.espelho + 
                                  ',"alterar_extremos":' + dados.alterar_extremos + 
                                  ',"espelho_primeiro":' + dados.espelho_primeiro + 
                                  ',"espelho_ultimo":' + dados.espelho_ultimo + 
                                  ',"tipo_escada":"' + dados.tipo_escada + '"' + 
                                  ',"n_degraus_1":' + dados.n_degraus_1 + 
                                  ',"n_degraus_2":' + dados.n_degraus_2 + 
                                  ',"tem_patamar_partida":' + dados.tem_patamar_partida + 
                                  ',"patamar_partida":' + dados.patamar_partida + 
                                  ',"patamar_intermediario_1":' + dados.patamar_intermediario_1 + 
                                  ',"tem_patamar_chegada":' + dados.tem_patamar_chegada + 
                                  ',"patamar_chegada":' + dados.patamar_chegada + 
                                  ',"espessura":' + dados.espessura + 
                                  ',"viga_largura":' + dados.viga_largura + 
                                  ',"viga_altura":' + dados.viga_altura + 
                                  ',"desenhar_planta":' + dados.desenhar_planta + 
                                  ',"gerar_tabela":' + dados.gerar_tabela + 
                                  ',"classe_agressividade":"' + dados.classe_agressividade + '"' + 
                                  ',"cobrimento_lajes":' + dados.cobrimento_lajes + 
                                  ',"largura_lance_1":' + dados.largura_lance_1 + 
                                  ',"largura_lance_2":' + dados.largura_lance_2 + 
                                  ',"tem_vao_lances":' + dados.tem_vao_lances + 
                                  ',"vao_lances":' + dados.vao_lances + '}}';
                    
                    a.WriteLine(jsonStr);
                    a.Close();
                    window.close();
                }} catch (e) {{
                    alert("Erro ao salvar dados: " + e.message);
                }}
            }}
        </script>
    </head>
    <body onload="initDialog();">
        <div class="topbar">
            <div class="logo-box">
                <img src="{logo_html}" alt="G3" onerror="this.parentElement.innerHTML='<span style=\\'color:#2563eb;font-weight:700;font-size:13px;\\'>G3</span>'" />
            </div>
            <div>
                <h1>Desenhar Escada</h1>
                <p>G3 Plugins &#8226; Parâmetros de Corte, Planta e Tabela</p>
            </div>
        </div>

        <div class="container">
            <div class="img-box">
                <img src="{img_html}" alt="Diagrama da Escada" onerror="this.parentElement.innerHTML='<div style=\\'color:#888; text-align:center; padding:40px;\\'>Diagrama ilustrativo indisponível</div>'" />
            </div>

            <div class="form-cols">
                <div class="col-form">
                    <div class="card">
                        <h3>Configuração Geral</h3>
                        <div class="campo">
                            <label>Tipo de Escada:</label>
                            <select id="tipo_escada">
                                <option value="CONVENCIONAL" selected>Normal</option>
                                <option value="PLISSADA">Plissada</option>
                            </select>
                        </div>
                        <div class="campo">
                            <label>Número de Lances:</label>
                            <select id="num_lances" onchange="toggleLances(); toggleLancesPlanta();">
                                <option value="1">1 Lance</option>
                                <option value="2" selected>2 Lances</option>
                            </select>
                        </div>
                        <div class="campo"><label>Espessura escada (cm):</label><input type="text" id="espessura" value="15"></div>
                        <div class="campo"><label>Piso (cm):</label><input type="text" id="piso" value="28"></div>
                        <div class="campo"><label>Espelho Padrão (cm):</label><input type="text" id="espelho" value="17.9"></div>

                        <div class="campo" style="margin-top: 8px;">
                            <label>Alterar espelho do primeiro e último degrau?</label>
                            <input type="checkbox" id="alterar_extremos" onchange="toggleExtremos()">
                        </div>
                        <div id="box_extremos" class="sec-opcional" style="display:none;">
                            <div class="campo"><label>Espelho 1º degrau (cm):</label><input type="text" id="espelho_primeiro" value="17.9"></div>
                            <div class="campo"><label>Espelho último degrau (cm):</label><input type="text" id="espelho_ultimo" value="17.9"></div>
                        </div>
                    </div>

                    <div class="card">
                        <h3>Degraus por Lance</h3>
                        <div class="campo"><label>Degraus Lance 1:</label><input type="text" id="n_degraus_1" value="8"></div>

                        <div id="box_lance2" class="sec-opcional">
                            <div class="campo"><label>Degraus Lance 2:</label><input type="text" id="n_degraus_2" value="8"></div>
                        </div>
                    </div>

                    <div class="card">
                        <h3>Patamares</h3>
                        <div class="campo">
                            <label>Tem patamar de partida?</label>
                            <input type="checkbox" id="tem_patamar_partida" checked onchange="togglePatamarPartida()">
                        </div>
                        <div class="campo" id="box_patamar_partida"><label>Patamar de Partida (cm):</label><input type="text" id="patamar_partida" value="150"></div>
                        <div class="campo" id="campo_pat1"><label>Patamar Intermediário (cm):</label><input type="text" id="patamar_int_1" value="120"></div>
                        <div class="campo">
                            <label>Tem patamar de chegada?</label>
                            <input type="checkbox" id="tem_patamar_chegada" checked onchange="togglePatamarChegada()">
                        </div>
                        <div class="campo" id="box_patamar_chegada"><label>Patamar de Chegada (cm):</label><input type="text" id="patamar_chegada" value="150"></div>
                    </div>
                </div>

                <div class="col-form">
                    <div class="card">
                        <h3>Planta da Escada</h3>
                        <div class="campo">
                            <label>Desenhar Planta da Escada?</label>
                            <input type="checkbox" id="desenhar_planta" checked onchange="togglePlanta()">
                        </div>

                        <div id="box_opcoes_planta" class="sec-opcional" style="margin-top: 6px;">
                            <div id="box_planta_1lance" style="display:none;">
                                <div class="campo"><label>Largura da Escada (cm):</label><input type="text" id="largura_escada_1" value="100"></div>
                            </div>

                            <div id="box_planta_multilance">
                                <div class="campo"><label>Largura Lance 1 (cm):</label><input type="text" id="largura_lance_1" value="120"></div>
                                <div class="campo"><label>Largura Lance 2 (cm):</label><input type="text" id="largura_lance_2" value="105.5"></div>
                                
                                <div class="campo" style="margin-top: 6px;">
                                    <label>Tem vão entre lances?</label>
                                    <input type="checkbox" id="tem_vao_lances" onchange="toggleVao()">
                                </div>
                                <div id="box_vao_lances" class="campo" style="display:none;">
                                    <label>Vão entre lances (cm):</label>
                                    <input type="text" id="vao_lances" value="10">
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="card">
                        <h3>Vigas</h3>
                        <div class="campo"><label>Largura da Viga (cm):</label><input type="text" id="viga_largura" value="20"></div>
                        <div class="campo"><label>Altura da Viga (cm):</label><input type="text" id="viga_altura" value="40"></div>
                    </div>

                    <div class="card">
                        <h3>Configurações da tabela </h3>
                        <div class="campo">
                            <label>Gerar Tabela de Critérios / Quantitativo?</label>
                            <input type="checkbox" id="gerar_tabela" checked onchange="toggleOpcoesTabela()">
                        </div>
                        <div id="box_opcoes_tabela" class="sec-opcional" style="margin-top: 6px;">
                            <div class="campo">
                                <label>Classe de Agressividade (CAA):</label>
                                <select id="classe_agressividade">
                                    <option value="I">I - Fraca (Rural/Submerso)</option>
                                    <option value="II">II - Moderada (Urbano)</option>
                                    <option value="III" selected>III - Forte (Marinho)</option>
                                    <option value="IV">IV - Muito Forte (Respingos)</option>
                                </select>
                            </div>
                            <div class="campo" style="margin-top: 6px;">
                                <label>Cobrimento Lajes (cm):</label>
                                <input type="text" id="cobrimento_lajes" value="2.0">
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        <div class="footer">
            <div class="credit">Ediglanthio Samuel Araujo Brandão</div>
            <div class="btns">
                <button onclick="window.close()">Cancelar</button>
                <button class="btn-gerar" onclick="confirmar()">Gerar Escada</button>
            </div>
        </div>
    </body>
    </html>
    """

    with open(hta_path, "w", encoding="utf-8-sig") as f:
        f.write(hta_content)

    subprocess.call(["mshta", hta_path])

    dados = None
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            dados = json.load(f)
        os.remove(json_path)

    if os.path.exists(hta_path):
        try:
            os.remove(hta_path)
        except:
            pass

    return dados


# ==============================================================================
# FUNÇÕES AUXILIARES DE GEOMETRIA
# ==============================================================================
def obter_fundo_lance(p1x, p1y, p2x, p2y, espessura):
    """Calcula a reta paralela da face inferior da laje inclinada."""
    xa1, ya1, xa2, ya2 = TQSGeo.ParallelLine(p1x, p1y, p2x, p2y, espessura)
    xb1, yb1, xb2, yb2 = TQSGeo.ParallelLine(p1x, p1y, p2x, p2y, -espessura)
    ym = (p1y + p2y) / 2.0

    if ((ya1 + ya2) / 2.0) < ym:
        return xa1, ya1, xa2, ya2
    return xb1, yb1, xb2, yb2


def calcular_x_no_y(x1, y1, x2, y2, y_alvo):
    """Calcula o X correspondente a um Y em uma reta (x1, y1) -> (x2, y2)."""
    if abs(y2 - y1) > 1e-9:
        t = (y_alvo - y1) / (y2 - y1)
        return x1 + t * (x2 - x1)
    return x1


def calcular_y_no_x(x1, y1, x2, y2, x_alvo):
    """Calcula o Y correspondente a um X em uma reta (x1, y1) -> (x2, y2)."""
    if abs(x2 - x1) > 1e-9:
        t = (x_alvo - x1) / (x2 - x1)
        return y1 + t * (y2 - y1)
    return y1


# ==============================================================================
# FUNÇÃO DE DESENHO DA GEOMETRIA NO TQS
# ==============================================================================
def desenhar_perfil_escada(dwg, x0, y0, dados):
    num_lances = dados.get("num_lances", 2)
    piso = float(dados["piso"])
    espelho = float(dados["espelho"])
    espessura = float(dados["espessura"])
    viga_largura = float(dados["viga_largura"])
    viga_altura = float(dados["viga_altura"])
    largura_escada = float(dados.get("largura_escada", 100.0))

    alterar_extremos = dados.get("alterar_extremos", False)
    if isinstance(alterar_extremos, str):
        alterar_extremos = (alterar_extremos.lower() in ["true", "1", "sim"])

    if alterar_extremos:
        espelho_primeiro = float(dados.get("espelho_primeiro", espelho))
        espelho_ultimo = float(dados.get("espelho_ultimo", espelho))
    else:
        espelho_primeiro = espelho
        espelho_ultimo = espelho

    tem_patamar_partida = dados.get("tem_patamar_partida", True)
    if isinstance(tem_patamar_partida, str):
        tem_patamar_partida = (tem_patamar_partida.lower() in ["true", "1", "sim"])

    tem_patamar_chegada = dados.get("tem_patamar_chegada", True)
    if isinstance(tem_patamar_chegada, str):
        tem_patamar_chegada = (tem_patamar_chegada.lower() in ["true", "1", "sim"])

    patamar_partida = float(dados.get("patamar_partida", 150))
    patamar_int_1 = float(dados.get("patamar_intermediario_1", 120))
    patamar_chegada = float(dados.get("patamar_chegada", 150))

    n1 = int(dados["n_degraus_1"])
    n2 = int(dados.get("n_degraus_2", 0))

    draw = dwg.draw

    # --------------------------------------------------------------------------
    # 1. LANCE 1 (NIVEL 241) - Apenas a parte de baixo (Viga Partida, Degraus e Fundo Lance 1)
    # --------------------------------------------------------------------------
    draw.level = 241
    draw.color = -1
    draw.style = -1

    if num_lances == 1:
        if n1 > 1:
            y_topo_l1 = y0 + espelho_primeiro + (n1 - 2) * espelho + espelho_ultimo
        else:
            y_topo_l1 = y0 + espelho_primeiro
    else:
        y_topo_l1 = y0 + espelho_primeiro + (n1 - 1) * espelho

    y_fundo_pat1 = y_topo_l1 - espessura

    # Degraus Lance 1
    x, y = x0, y0
    for i in range(n1):
        if num_lances > 1 and i == n1 - 1:
            if y < y_fundo_pat1:
                draw.Line(x, y, x, y_fundo_pat1)
            y = y_topo_l1
        else:
            if i == 0:
                h_esp = espelho_primeiro
            elif num_lances == 1 and i == n1 - 1:
                h_esp = espelho_ultimo
            else:
                h_esp = espelho

            draw.Line(x, y, x, y + h_esp)
            y += h_esp

        if i < n1 - 1:
            draw.Line(x, y, x + piso, y)
            x += piso

    x_inicio_l2 = x

    tipo_escada = dados.get("tipo_escada", "CONVENCIONAL")
    is_plissada = (tipo_escada == "PLISSADA")

    if is_plissada:
        # ======================================================================
        # FUNDO PLISSADO - LANCE 1
        # ======================================================================
        if tem_patamar_partida:
            x_partida = x0 - patamar_partida
            y_partida = y0
            draw.Line(x_partida, y_partida, x0, y0)

            y_base_partida = y0 - espessura
            draw.Line(x_partida, y_base_partida, x0 + espessura, y_base_partida)

            # Viga de Partida
            x_viga_s_ini = x_partida - viga_largura
            x_viga_s_meio = x_partida
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_viga_s_corte = y0 - espessura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x_viga_s_meio, y_viga_s_base)
            draw.Line(x_viga_s_meio, y_viga_s_base, x_viga_s_meio, y_viga_s_corte)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_partida, y_viga_s_topo)
        else:
            x_viga_s_ini = x0 - viga_largura
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x0, y_viga_s_topo)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x0, y_viga_s_base)
            draw.Line(x0, y_viga_s_base, x0, y0 - espessura)
            draw.Line(x0, y0 - espessura, x0 + espessura, y0 - espessura)

        # 1º espelho vertical do fundo plissado
        draw.Line(x0 + espessura, y0 - espessura, x0 + espessura, y0 + espelho_primeiro - espessura)

        y_curr = y0 + espelho_primeiro
        for i in range(n1 - 1):
            x_start = x0 + i * piso + espessura
            x_end = x0 + (i + 1) * piso + espessura
            draw.Line(x_start, y_curr - espessura, x_end, y_curr - espessura)

            if i < n1 - 2:
                h_next_esp = espelho
            else:
                h_next_esp = espelho_ultimo if num_lances == 1 else espelho

            draw.Line(x_end, y_curr - espessura, x_end, y_curr + h_next_esp - espessura)
            y_curr += h_next_esp

        if num_lances == 1:
            x_fim_pat1 = x_inicio_l2 + (patamar_chegada if tem_patamar_chegada else 0.0)
            x_viga_p1_ext = x_fim_pat1 + viga_largura
            if tem_patamar_chegada:
                draw.Line(x_inicio_l2, y_topo_l1, x_fim_pat1, y_topo_l1)
                draw.Line(x_inicio_l2 + espessura, y_fundo_pat1, x_fim_pat1, y_fundo_pat1)
                draw.Line(x_fim_pat1, y_topo_l1, x_viga_p1_ext, y_topo_l1)
                draw.Line(x_viga_p1_ext, y_topo_l1, x_viga_p1_ext, y_topo_l1 - viga_altura)
                draw.Line(x_viga_p1_ext, y_topo_l1 - viga_altura, x_fim_pat1, y_topo_l1 - viga_altura)
                draw.Line(x_fim_pat1, y_topo_l1 - viga_altura, x_fim_pat1, y_fundo_pat1)
            else:
                draw.Line(x_inicio_l2, y_topo_l1, x_viga_p1_ext, y_topo_l1)
                draw.Line(x_viga_p1_ext, y_topo_l1, x_viga_p1_ext, y_topo_l1 - viga_altura)
                draw.Line(x_viga_p1_ext, y_topo_l1 - viga_altura, x_inicio_l2 + espessura, y_topo_l1 - viga_altura)
                draw.Line(x_inicio_l2 + espessura, y_topo_l1 - viga_altura, x_inicio_l2 + espessura, y_fundo_pat1)
            return
    else:
        # ======================================================================
        # FUNDO CONVENCIONAL (RETO) - LANCE 1
        # ======================================================================
        p1x, p1y = x0 + piso, y0 + espelho_primeiro
        p2x, p2y = x0 + (n1 - 1) * piso, y0 + espelho_primeiro + (n1 - 2) * espelho if n1 > 1 else (p1x + piso, p1y + espelho)
        f1_x1, f1_y1, f1_x2, f1_y2 = obter_fundo_lance(p1x, p1y, p2x, p2y, espessura)

        if tem_patamar_partida:
            x_partida = x0 - patamar_partida
            y_partida = y0
            draw.Line(x_partida, y_partida, x0, y0)

            y_base_partida = y0 - espessura
            x_base_partida_fim = calcular_x_no_y(f1_x1, f1_y1, f1_x2, f1_y2, y_base_partida)
            draw.Line(x_partida, y_base_partida, x_base_partida_fim, y_base_partida)

            # Viga de Partida
            x_viga_s_ini = x_partida - viga_largura
            x_viga_s_meio = x_partida
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_viga_s_corte = y0 - espessura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x_viga_s_meio, y_viga_s_base)
            draw.Line(x_viga_s_meio, y_viga_s_base, x_viga_s_meio, y_viga_s_corte)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_partida, y_viga_s_topo)

            x_fundo_l1_ini = x_base_partida_fim
            y_fundo_l1_ini = y_base_partida
        else:
            x_viga_s_ini = x0 - viga_largura
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_fundo_no_x0 = calcular_y_no_x(f1_x1, f1_y1, f1_x2, f1_y2, x0)

            draw.Line(x_viga_s_ini, y_viga_s_topo, x0, y_viga_s_topo)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x0, y_viga_s_base)
            draw.Line(x0, y_viga_s_base, x0, y_fundo_no_x0)

            x_fundo_l1_ini = x0
            y_fundo_l1_ini = y_fundo_no_x0

        # Linha inclinada de fundo do Lance 1 (NIVEL 241)
        x_fundo_l1_fim = calcular_x_no_y(f1_x1, f1_y1, f1_x2, f1_y2, y_fundo_pat1)
        draw.Line(x_fundo_l1_ini, y_fundo_l1_ini, x_fundo_l1_fim, y_fundo_pat1)

        # Caso seja 1 lance apenas
        if num_lances == 1:
            x_fim_pat1 = x_inicio_l2 + (patamar_chegada if tem_patamar_chegada else 0.0)
            x_viga_p1_ext = x_fim_pat1 + viga_largura
            if tem_patamar_chegada:
                draw.Line(x_inicio_l2, y_topo_l1, x_fim_pat1, y_topo_l1)
                draw.Line(x_fundo_l1_fim, y_fundo_pat1, x_fim_pat1, y_fundo_pat1)
                draw.Line(x_fim_pat1, y_topo_l1, x_viga_p1_ext, y_topo_l1)
                draw.Line(x_viga_p1_ext, y_topo_l1, x_viga_p1_ext, y_topo_l1 - viga_altura)
                draw.Line(x_viga_p1_ext, y_topo_l1 - viga_altura, x_fim_pat1, y_topo_l1 - viga_altura)
                draw.Line(x_fim_pat1, y_topo_l1 - viga_altura, x_fim_pat1, y_fundo_pat1)
            else:
                y_fundo_no_xtopo = calcular_y_no_x(f1_x1, f1_y1, f1_x2, f1_y2, x_inicio_l2)
                draw.Line(x_inicio_l2, y_topo_l1, x_viga_p1_ext, y_topo_l1)
                draw.Line(x_viga_p1_ext, y_topo_l1, x_viga_p1_ext, y_topo_l1 - viga_altura)
                draw.Line(x_viga_p1_ext, y_topo_l1 - viga_altura, x_inicio_l2, y_topo_l1 - viga_altura)
                draw.Line(x_inicio_l2, y_topo_l1 - viga_altura, x_inicio_l2, y_fundo_no_xtopo)
                draw.Line(x_fundo_l1_ini, y_fundo_l1_ini, x_inicio_l2, y_fundo_no_xtopo)
            return

    # --------------------------------------------------------------------------
    # 2. LANCE 2 (NIVEL 242) - Patamar Intermediario, Degraus Lance 2, Fundo e Chegada
    # --------------------------------------------------------------------------
    draw.level = 242
    draw.color = -1
    draw.style = -1

    # Patamar Intermediario 1 e Viga Direita (NIVEL 242)
    x_fim_pat1 = x_inicio_l2 + patamar_int_1
    x_viga_p1_ext = x_fim_pat1 + viga_largura

    draw.Line(x_inicio_l2, y_topo_l1, x_fim_pat1, y_topo_l1)
    draw.Line(x_fim_pat1, y_topo_l1, x_viga_p1_ext, y_topo_l1)
    draw.Line(x_viga_p1_ext, y_topo_l1, x_viga_p1_ext, y_topo_l1 - viga_altura)
    draw.Line(x_viga_p1_ext, y_topo_l1 - viga_altura, x_fim_pat1, y_topo_l1 - viga_altura)
    draw.Line(x_fim_pat1, y_topo_l1 - viga_altura, x_fim_pat1, y_fundo_pat1)

    x, y = x_inicio_l2, y_topo_l1
    if n2 > 1:
        y_topo_l2 = y_topo_l1 + (n2 - 1) * espelho + espelho_ultimo
    else:
        y_topo_l2 = y_topo_l1 + (espelho_ultimo if n2 == 1 else 0)

    # Degraus Lance 2 (topo)
    for i in range(n2):
        if i == n2 - 1:
            h_esp = espelho_ultimo
        else:
            h_esp = espelho

        draw.Line(x, y, x, y + h_esp)
        y += h_esp

        if i < n2 - 1:
            draw.Line(x, y, x - piso, y)
            x -= piso

    x_topo_l2 = x

    if is_plissada:
        # ======================================================================
        # FUNDO PLISSADO - LANCE 2
        # ======================================================================
        # Fundo do patamar intermediario conectando ao Lance 2
        draw.Line(x_inicio_l2 - espessura, y_fundo_pat1, x_fim_pat1, y_fundo_pat1)

        # 1º espelho vertical do Lance 2
        draw.Line(x_inicio_l2 - espessura, y_topo_l1 - espessura, x_inicio_l2 - espessura, y_topo_l1 + espelho - espessura)

        y_curr = y_topo_l1 + espelho
        for j in range(n2 - 1):
            x_start = x_inicio_l2 - j * piso - espessura
            x_end = x_inicio_l2 - (j + 1) * piso - espessura
            draw.Line(x_start, y_curr - espessura, x_end, y_curr - espessura)

            if j < n2 - 2:
                h_next_esp = espelho
            else:
                h_next_esp = espelho_ultimo

            draw.Line(x_end, y_curr - espessura, x_end, y_curr + h_next_esp - espessura)
            y_curr += h_next_esp

        # Chegada Lance 2
        y_fundo_chegada = y_topo_l2 - espessura
        if tem_patamar_chegada:
            x_fim_chegada = x_topo_l2 - patamar_chegada
            draw.Line(x_topo_l2, y_topo_l2, x_fim_chegada, y_topo_l2)
            draw.Line(x_topo_l2 - espessura, y_fundo_chegada, x_fim_chegada, y_fundo_chegada)

            # Viga de Chegada (Lado Esquerdo Superior)
            x_viga_c_ext = x_fim_chegada - viga_largura
            draw.Line(x_fim_chegada, y_topo_l2, x_viga_c_ext, y_topo_l2)
            draw.Line(x_viga_c_ext, y_topo_l2, x_viga_c_ext, y_topo_l2 - viga_altura)
            draw.Line(x_viga_c_ext, y_topo_l2 - viga_altura, x_fim_chegada, y_topo_l2 - viga_altura)
            draw.Line(x_fim_chegada, y_topo_l2 - viga_altura, x_fim_chegada, y_fundo_chegada)
        else:
            x_viga_c_ext = x_topo_l2 - viga_largura
            draw.Line(x_topo_l2, y_topo_l2, x_viga_c_ext, y_topo_l2)
            draw.Line(x_viga_c_ext, y_topo_l2, x_viga_c_ext, y_topo_l2 - viga_altura)
            draw.Line(x_viga_c_ext, y_topo_l2 - viga_altura, x_topo_l2 - espessura, y_topo_l2 - viga_altura)
            draw.Line(x_topo_l2 - espessura, y_topo_l2 - viga_altura, x_topo_l2 - espessura, y_fundo_chegada)
    else:
        # ======================================================================
        # FUNDO CONVENCIONAL (RETO) - LANCE 2
        # ======================================================================
        p2_1x, p2_1y = x_inicio_l2 - piso, y_topo_l1 + espelho
        p2_2x, p2_2y = x_inicio_l2 - (n2 - 1) * piso, y_topo_l1 + (n2 - 1) * espelho if n2 > 1 else (p2_1x - piso, p2_1y + espelho)
        f2_x1, f2_y1, f2_x2, f2_y2 = obter_fundo_lance(p2_1x, p2_1y, p2_2x, p2_2y, espessura)

        # O Fundo do Lance 2 desce ate a cota de baixo do patamar (y_fundo_pat1)
        x_fundo_l2_no_pat1 = calcular_x_no_y(f2_x1, f2_y1, f2_x2, f2_y2, y_fundo_pat1)

        # Linha de BAIXO do patamar 1 (Nivel 242)
        draw.Line(x_fundo_l2_no_pat1, y_fundo_pat1, x_fim_pat1, y_fundo_pat1)

        # ==========================================================================
        # CASO 2 LANCES: Finaliza o Lance 2 no patamar de chegada superior a esquerda
        # ==========================================================================
        if tem_patamar_chegada:
            x_fim_chegada = x_topo_l2 - patamar_chegada
            draw.Line(x_topo_l2, y_topo_l2, x_fim_chegada, y_topo_l2)

            y_fundo_chegada = y_topo_l2 - espessura
            x_fundo_l2_fim = calcular_x_no_y(f2_x1, f2_y1, f2_x2, f2_y2, y_fundo_chegada)

            draw.Line(x_fundo_l2_no_pat1, y_fundo_pat1, x_fundo_l2_fim, y_fundo_chegada)
            draw.Line(x_fundo_l2_fim, y_fundo_chegada, x_fim_chegada, y_fundo_chegada)

            # Viga de Chegada (Lado Esquerdo Superior)
            x_viga_c_ext = x_fim_chegada - viga_largura
            draw.Line(x_fim_chegada, y_topo_l2, x_viga_c_ext, y_topo_l2)
            draw.Line(x_viga_c_ext, y_topo_l2, x_viga_c_ext, y_topo_l2 - viga_altura)
            draw.Line(x_viga_c_ext, y_topo_l2 - viga_altura, x_fim_chegada, y_topo_l2 - viga_altura)
            draw.Line(x_fim_chegada, y_topo_l2 - viga_altura, x_fim_chegada, y_fundo_chegada)
        else:
            x_viga_c_ext = x_topo_l2 - viga_largura
            y_fundo_no_xtopo2 = calcular_y_no_x(f2_x1, f2_y1, f2_x2, f2_y2, x_topo_l2)

            draw.Line(x_topo_l2, y_topo_l2, x_viga_c_ext, y_topo_l2)
            draw.Line(x_viga_c_ext, y_topo_l2, x_viga_c_ext, y_topo_l2 - viga_altura)
            draw.Line(x_viga_c_ext, y_topo_l2 - viga_altura, x_topo_l2, y_topo_l2 - viga_altura)
            draw.Line(x_topo_l2, y_topo_l2 - viga_altura, x_topo_l2, y_fundo_no_xtopo2)
            draw.Line(x_fundo_l2_no_pat1, y_fundo_pat1, x_topo_l2, y_fundo_no_xtopo2)

    # Indicacao do Corte de 2 lances (CORTE B-B)
    x_rotulo_bb = x_viga_s_ini + 10.0
    y_rotulo_bb = (y0 - viga_altura) - 120.0
    desenhar_indicacao_corte(dwg, x_rotulo_bb, y_rotulo_bb, "CORTE B-B", "ESCALA: 1/20")


# ==============================================================================
# DESENHO DA PLANTA DA ESCADA
# ==============================================================================
def desenhar_planta_escada(dwg, x0, y0, dados):
    """Desenha a vista em planta (forma) da escada com cotas completas, vigas e anotacoes."""
    num_lances = dados.get("num_lances", 2)
    piso = float(dados["piso"])
    viga_largura = float(dados["viga_largura"])
    viga_altura = float(dados["viga_altura"])

    largura_l1 = float(dados.get("largura_lance_1", 120.0))
    largura_l2 = float(dados.get("largura_lance_2", 105.5))
    vao_lances = float(dados.get("vao_lances", 0.0))

    tem_patamar_partida = dados.get("tem_patamar_partida", True)
    if isinstance(tem_patamar_partida, str):
        tem_patamar_partida = (tem_patamar_partida.lower() in ["true", "1", "sim"])

    tem_patamar_chegada = dados.get("tem_patamar_chegada", True)
    if isinstance(tem_patamar_chegada, str):
        tem_patamar_chegada = (tem_patamar_chegada.lower() in ["true", "1", "sim"])

    patamar_partida = float(dados.get("patamar_partida", 150))
    patamar_int_1 = float(dados.get("patamar_intermediario_1", 120))
    patamar_chegada = float(dados.get("patamar_chegada", 150))

    n1 = int(dados["n_degraus_1"])
    n2 = int(dados.get("n_degraus_2", 0))

    draw = dwg.draw
    draw.level = 242
    draw.color = -1
    draw.style = -1  # Verde para forma

    dist_offset = viga_altura + 370.0
    y_planta_top = y0 - dist_offset

    if num_lances == 1:
        # ======================================================================
        # PLANTA: 1 LANCE
        # ======================================================================
        y_min_int = y_planta_top - largura_l1
        y_max_int = y_planta_top
        y_min_ext = y_min_int - viga_largura
        y_max_ext = y_max_int + viga_largura

        x_deg_ini = x0
        x_deg_fim = x0 + (n1 - 1) * piso

        pat_esq = patamar_partida if tem_patamar_partida else 0.0
        pat_dir = patamar_chegada if tem_patamar_chegada else 0.0

        x_min_int = x_deg_ini - pat_esq
        x_min_ext = x_min_int - viga_largura
        x_max_int = x_deg_fim + pat_dir
        x_max_ext = x_max_int + viga_largura

        # Retangulo Externo (Caixa de Escada / Vigas)
        draw.Line(x_min_ext, y_min_ext, x_max_ext, y_min_ext)
        draw.Line(x_max_ext, y_min_ext, x_max_ext, y_max_ext)
        draw.Line(x_max_ext, y_max_ext, x_min_ext, y_max_ext)
        draw.Line(x_min_ext, y_max_ext, x_min_ext, y_min_ext)

        # Retangulo Interno
        draw.Line(x_min_int, y_min_int, x_max_int, y_min_int)
        draw.Line(x_max_int, y_min_int, x_max_int, y_max_int)
        draw.Line(x_max_int, y_max_int, x_min_int, y_max_int)
        draw.Line(x_min_int, y_max_int, x_min_int, y_min_int)

        # Linhas divisorias de patamares
        if tem_patamar_partida:
            draw.Line(x_deg_ini, y_min_int, x_deg_ini, y_max_int)
        if tem_patamar_chegada:
            draw.Line(x_deg_fim, y_min_int, x_deg_fim, y_max_int)

        # Degraus
        for i in range(1, n1 - 1):
            x_deg = x_deg_ini + i * piso
            draw.Line(x_deg, y_min_int, x_deg, y_max_int)

        # Numeracao dos degraus
        draw.color = 7  # Branco/Texto
        for i in range(n1):
            x_c = (x_deg_ini - 0.5 * piso) if i == 0 else (x_deg_ini + (i - 0.5) * piso)
            y_c = y_min_int + largura_l1 / 2.0
            draw.Text(x_c - 4.0, y_c - 4.0, 8.0, 0.0, f"{i + 1:02d}")

        # Seta de fluxo
        draw.level = 241
        draw.color = -1  # Por nivel
        draw.style = -1  # -1 por nivel
        try:
            dwg.settings.originalColorsMode = 0
        except Exception:
            pass
        x_seta_start = x_deg_ini + piso * 0.5
        x_seta_end = x_deg_fim + (pat_dir * 0.5 if tem_patamar_chegada else 0.0)
        y_seta = y_min_int + largura_l1 / 2.0
        draw.Line(x_seta_start, y_seta, x_seta_end, y_seta)
        draw.Line(x_seta_end, y_seta, x_seta_end - 10.0, y_seta + 5.0)
        draw.Line(x_seta_end, y_seta, x_seta_end - 10.0, y_seta - 5.0)
        draw.Text(x_seta_start + 10.0, y_seta + 6.0, 8.0, 0.0, "DESCE")

        # COTAS
        y_cota_top1 = y_max_ext + 35.0
        y_cota_top2 = y_max_ext + 70.0

        # Cotas parciais
        dwg.dim.DimHorizontal(x_min_ext, y_max_ext, x_min_int, y_max_ext, x_min_ext, y_cota_top1)
        if tem_patamar_partida:
            dwg.dim.DimHorizontal(x_min_int, y_max_ext, x_deg_ini, y_max_ext, x_min_int, y_cota_top1)

        for i in range(n1 - 1):
            x_a = x_deg_ini + i * piso
            x_b = x_a + piso
            dwg.dim.DimHorizontal(x_a, y_max_ext, x_b, y_max_ext, x_a, y_cota_top1)

        if tem_patamar_chegada:
            dwg.dim.DimHorizontal(x_deg_fim, y_max_ext, x_max_int, y_max_ext, x_deg_fim, y_cota_top1)
        dwg.dim.DimHorizontal(x_max_int, y_max_ext, x_max_ext, y_max_ext, x_max_int, y_cota_top1)

        # Cota total horizontal
        dwg.dim.DimHorizontal(x_min_ext, y_max_ext, x_max_ext, y_max_ext, x_min_ext, y_cota_top2)

        # Cotas verticais (largura)
        x_cota_dir1 = x_max_ext + 35.0
        x_cota_dir2 = x_max_ext + 70.0
        dwg.dim.DimVertical(x_max_ext, y_min_ext, x_max_ext, y_min_int, x_cota_dir1, y_min_ext)
        dwg.dim.DimVertical(x_max_ext, y_min_int, x_max_ext, y_max_int, x_cota_dir1, y_min_int)
        dwg.dim.DimVertical(x_max_ext, y_max_int, x_max_ext, y_max_ext, x_cota_dir1, y_max_int)
        dwg.dim.DimVertical(x_max_ext, y_min_ext, x_max_ext, y_max_ext, x_cota_dir2, y_min_ext)

        # Indicacao de PLANTA BAIXA
        x_rotulo_planta = x_min_ext + 10.0
        y_rotulo_planta = y_min_ext - 60.0
        desenhar_indicacao_corte(dwg, x_rotulo_planta, y_rotulo_planta, "PLANTA BAIXA", "ESCALA: 1/20")

    elif num_lances == 2:
        # ======================================================================
        # PLANTA: 2 LANCES (Escada em U Simetrica com Vigas Envolventes)
        # ======================================================================
        largura_total = largura_l1 + vao_lances + largura_l2
        y_min_int = y_planta_top - largura_total
        y_max_int = y_planta_top
        y_min_ext = y_min_int - viga_largura
        y_max_ext = y_max_int + viga_largura

        y_l1_topo = y_min_int + largura_l1
        y_l2_base = y_l1_topo + vao_lances
        y_l2_topo = y_max_int

        # Degraus
        if n2 <= 0:
            n2 = n1

        num_pisos_l1 = n1 - 1
        num_pisos_l2 = n2 - 1
        num_deg_flight = max(num_pisos_l1, num_pisos_l2)

        x_deg_ini = x0
        x_deg_fim = x0 + num_deg_flight * piso

        # Limites individuais de cada lance
        x_l1_fim = x_deg_fim
        x_l1_ini = x_deg_fim - num_pisos_l1 * piso

        x_l2_ini = x_deg_fim
        x_l2_fim = x_deg_fim - num_pisos_l2 * piso

        # Patamares
        pat_l1 = patamar_partida if tem_patamar_partida else 0.0
        x_l1_pat_ext = x_l1_ini - pat_l1
        x_l1_viga_ext = x_l1_pat_ext - viga_largura

        pat_l2 = patamar_chegada if tem_patamar_chegada else 0.0
        x_l2_pat_ext = x_l2_fim - pat_l2
        x_l2_viga_ext = x_l2_pat_ext - viga_largura

        pat_dir = patamar_int_1

        x_min_int = min(x_l1_pat_ext, x_l2_pat_ext)
        x_min_ext = min(x_l1_viga_ext, x_l2_viga_ext)

        x_max_int = x_deg_fim + pat_dir
        x_max_ext = x_max_int + viga_largura

        # ----------------------------------------------------------------------
        # 1. LINHAS DE FORMA (Nivel 242, Cor por nivel, Estilo -1)
        # ----------------------------------------------------------------------
        draw.level = 242
        draw.color = -1
        draw.style = -1

        # Retangulo Externo Completo (Vigas Perimetrais da Caixa de Escada)
        draw.Line(x_min_ext, y_min_ext, x_max_ext, y_min_ext)
        draw.Line(x_max_ext, y_min_ext, x_max_ext, y_max_ext)
        draw.Line(x_max_ext, y_max_ext, x_min_ext, y_max_ext)
        draw.Line(x_min_ext, y_max_ext, x_min_ext, y_min_ext)

        # Retangulo Interno Completo (Borda Interna das Vigas)
        draw.Line(x_min_int, y_min_int, x_max_int, y_min_int)
        draw.Line(x_max_int, y_min_int, x_max_int, y_max_int)
        draw.Line(x_max_int, y_max_int, x_min_int, y_max_int)
        draw.Line(x_min_int, y_max_int, x_min_int, y_min_int)

        # Divisorias verticais do Patamar Esquerdo (com os lances)
        if tem_patamar_partida:
            draw.Line(x_l1_ini, y_min_int, x_l1_ini, y_l1_topo)
        if tem_patamar_chegada:
            draw.Line(x_l2_fim, y_l2_base, x_l2_fim, y_max_int)

        # Divisorias verticais do Patamar Direito (com os lances)
        draw.Line(x_l1_fim, y_min_int, x_l1_fim, y_l1_topo)
        draw.Line(x_l2_ini, y_l2_base, x_l2_ini, y_max_int)

        # (linha que separa os dois patamares)
        x_vao_esq = x_min_int
        draw.Line(x_vao_esq, y_l1_topo, x_deg_fim, y_l1_topo)
        if vao_lances > 0:
            draw.Line(x_vao_esq, y_l2_base, x_deg_fim, y_l2_base)
            draw.Line(x_vao_esq, y_l1_topo, x_vao_esq, y_l2_base)
            draw.Line(x_deg_fim, y_l1_topo, x_deg_fim, y_l2_base)

        # Degraus Lance 1 (Inferior)
        for i in range(1, num_pisos_l1):
            x_deg = x_l1_ini + i * piso
            draw.Line(x_deg, y_min_int, x_deg, y_l1_topo)

        # Degraus Lance 2 (Superior) - Desenhados a partir da direita (patamar intermediario) para a esquerda
        for j in range(1, num_pisos_l2):
            x_deg = x_l2_ini - j * piso
            draw.Line(x_deg, y_l2_base, x_deg, y_max_int)

        # ----------------------------------------------------------------------
        # 2. NUMERACAO DOS DEGRAUS E TEXTOS
        # ----------------------------------------------------------------------
        draw.color = 7  # Branco/Texto

        # Numeracao Lance 1 (01, 02, 03... da esquerda para a direita)
        for i in range(n1):
            x_c = (x_l1_ini - 0.5 * piso) if i == 0 else (x_l1_ini + (i - 0.5) * piso)
            y_c = y_min_int + largura_l1 / 2.0
            draw.Text(x_c - 4.0, y_c - 4.0, 8.0, 0.0, f"{i + 1:02d}")

        # Numeracao Lance 2 (da direita para a esquerda a partir do patamar intermediario)
        for j in range(n2):
            num_deg = n1 + 1 + j
            x_c = (x_l2_ini + 0.5 * piso) if j == 0 else (x_l2_ini - (j - 0.5) * piso)
            y_c = y_l2_base + largura_l2 / 2.0
            draw.Text(x_c - 4.0, y_c - 4.0, 8.0, 0.0, f"{num_deg:02d}")

        # Seta e Linha de Fluxo (Sentido de Subida: SOBE)
        draw.level = 241
        draw.color = -1  # Por nivel
        draw.style = -1  # -1 por nivel
        try:
            dwg.settings.originalColorsMode = 0
        except Exception:
            pass
        y_m1 = y_min_int + largura_l1 / 2.0
        y_m2 = y_l2_base + largura_l2 / 2.0
        x_m_start = x_l1_ini + piso * 0.5
        x_m_pat = x_deg_fim + pat_dir * 0.5
        x_m_arr = x_l2_fim - (pat_l2 * 0.5 if pat_l2 > 0 else 20.0)

        # Circulo de inicio no degrau 01
        r_circ = 2.5
        draw.Line(x_m_start - r_circ, y_m1, x_m_start + r_circ, y_m1)
        draw.Line(x_m_start, y_m1 - r_circ, x_m_start, y_m1 + r_circ)

        # Trajeto do fluxo
        draw.Line(x_m_start, y_m1, x_m_pat, y_m1)
        draw.Line(x_m_pat, y_m1, x_m_pat, y_m2)
        draw.Line(x_m_pat, y_m2, x_m_arr, y_m2)

        # Seta apontando para a esquerda na chegada do Lance 2
        draw.Line(x_m_arr, y_m2, x_m_arr + 12.0, y_m2 + 5.0)
        draw.Line(x_m_arr, y_m2, x_m_arr + 12.0, y_m2 - 5.0)

        # Texto SOBE posicionado de forma limpa no inicio
        draw.Text(x_l1_ini + 10.0, y_m1 + 12.0, 8.0, 0.0, "SOBE")

        # ----------------------------------------------------------------------
        # 3. LINHAS DE COTA (dwg.dim)
        # ----------------------------------------------------------------------
        y_cota_top1 = y_max_ext + 35.0
        y_cota_top2 = y_max_ext + 70.0

        # Linha 1 de Cotas Superiores (Parciais)
        # Viga Esquerda
        dwg.dim.DimHorizontal(x_min_ext, y_max_ext, x_min_int, y_max_ext, x_min_ext, y_cota_top1)

        # Patamar Esquerdo
        x_deg_esq_ref = min(x_l1_ini, x_l2_fim)
        if x_deg_esq_ref > x_min_int:
            dwg.dim.DimHorizontal(x_min_int, y_max_ext, x_deg_esq_ref, y_max_ext, x_min_int, y_cota_top1)

        # Degraus
        for i in range(num_deg_flight):
            x_a = x_deg_esq_ref + i * piso
            x_b = x_a + piso
            dwg.dim.DimHorizontal(x_a, y_max_ext, x_b, y_max_ext, x_a, y_cota_top1)

        # Patamar Direito (Intermediario 1)
        dwg.dim.DimHorizontal(x_deg_fim, y_max_ext, x_max_int, y_max_ext, x_deg_fim, y_cota_top1)

        # Viga Direita
        dwg.dim.DimHorizontal(x_max_int, y_max_ext, x_max_ext, y_max_ext, x_max_int, y_cota_top1)

        # Linha 2 de Cotas Superiores (Cota Total da Caixa da Escada)
        dwg.dim.DimHorizontal(x_min_ext, y_max_ext, x_max_ext, y_max_ext, x_min_ext, y_cota_top2)

        # Cotas Verticais a Direita
        x_cota_dir1 = x_max_ext + 35.0
        x_cota_dir2 = x_max_ext + 70.0

        # Viga Inferior
        dwg.dim.DimVertical(x_max_ext, y_min_ext, x_max_ext, y_min_int, x_cota_dir1, y_min_ext)

        # Lance 1
        dwg.dim.DimVertical(x_max_ext, y_min_int, x_max_ext, y_l1_topo, x_cota_dir1, y_min_int)

        # Vao entre Lances
        if vao_lances > 0:
            dwg.dim.DimVertical(x_max_ext, y_l1_topo, x_max_ext, y_l2_base, x_cota_dir1, y_l1_topo)

        # Lance 2
        dwg.dim.DimVertical(x_max_ext, y_l2_base, x_max_ext, y_max_int, x_cota_dir1, y_l2_base)

        # Viga Superior
        dwg.dim.DimVertical(x_max_ext, y_max_int, x_max_ext, y_max_ext, x_cota_dir1, y_max_int)

        # Cota Vertical Total
        dwg.dim.DimVertical(x_max_ext, y_min_ext, x_max_ext, y_max_ext, x_cota_dir2, y_min_ext)

        # Indicacao de PLANTA BAIXA
        x_rotulo_planta = x_min_ext + 10.0
        y_rotulo_planta = y_min_ext - 60.0
        desenhar_indicacao_corte(dwg, x_rotulo_planta, y_rotulo_planta, "PLANTA BAIXA", "ESCALA: 1/20")



# ==============================================================================
# DESENHO DO CORTE DO 1º LANCE ISOLADO (EMBAIXO DA PLANTA)
# ==============================================================================

# ==============================================================================
# DESENHO DO SIMBOLO/TITULO DO CORTE (CORTE A-A / ESCALA)
# ==============================================================================
def desenhar_indicacao_corte(dwg, x_pos, y_pos, titulo="CORTE A-A", escala="ESCALA: 1/20"):
    """Desenha o rotulo padrao de corte com circulo duplo (niveis 243 e 255), titulo (245), linha e texto (243)."""
    draw = dwg.draw

    raio_ext = 13.5
    raio_int = 12.0
    xc = x_pos
    yc = y_pos

    # 1. Circulo Interno (Nivel 255)
    draw.level = 255
    draw.color = -1
    draw.style = -1
    draw.Circle(xc, yc, raio_int)

    # 2. Circulo Externo (Nivel 243)
    draw.level = 243
    draw.color = -1
    draw.style = -1
    draw.Circle(xc, yc, raio_ext)

    # 3. Linha divisoria que toca no circulo (Nivel 243)
    x_ini_linha = xc + raio_ext
    x_texto = xc + raio_ext + 10.0
    largura_linha = max(len(titulo) * 11.5, 115.0)
    x_fim_linha = x_texto + largura_linha

    draw.level = 243
    draw.color = -1
    draw.style = -1
    draw.Line(x_ini_linha, yc, x_fim_linha, yc)

    # 4. Titulo "CORTE A-A" (Nivel 245)
    draw.level = 245
    draw.color = -1
    draw.style = -1
    draw.Text(x_texto, yc + 3.0, 13.0, 0.0, titulo)

    # 5. Texto da Escala "ESCALA: 1/20" (Nivel 243)
    draw.level = 243
    draw.color = -1
    draw.style = -1
    draw.Text(x_texto, yc - 12.0, 8.5, 0.0, escala)

def desenhar_perfil_lance1_isolado(dwg, x0, y0, dados):
    """Desenha o corte do primeiro lance isolado (com patamar intermediario e viga superior a direita)."""
    piso = float(dados["piso"])
    espelho = float(dados["espelho"])
    espessura = float(dados["espessura"])
    viga_largura = float(dados["viga_largura"])
    viga_altura = float(dados["viga_altura"])

    alterar_extremos = dados.get("alterar_extremos", False)
    if isinstance(alterar_extremos, str):
        alterar_extremos = (alterar_extremos.lower() in ["true", "1", "sim"])

    espelho_primeiro = float(dados.get("espelho_primeiro", espelho)) if alterar_extremos else espelho

    tem_patamar_partida = dados.get("tem_patamar_partida", True)
    if isinstance(tem_patamar_partida, str):
        tem_patamar_partida = (tem_patamar_partida.lower() in ["true", "1", "sim"])

    patamar_partida = float(dados.get("patamar_partida", 150))
    patamar_int_1 = float(dados.get("patamar_intermediario_1", 120))
    n1 = int(dados["n_degraus_1"])

    tipo_escada = dados.get("tipo_escada", "CONVENCIONAL")
    is_plissada = (tipo_escada == "PLISSADA")

    draw = dwg.draw
    draw.level = 242
    draw.color = -1
    draw.style = -1

    # Altura do topo do Lance 1
    y_topo_l1 = y0 + espelho_primeiro + (n1 - 1) * espelho
    y_fundo_pat1 = y_topo_l1 - espessura

    # Degraus Lance 1
    x, y = x0, y0
    for i in range(n1):
        h_esp = espelho_primeiro if i == 0 else espelho
        draw.Line(x, y, x, y + h_esp)
        y += h_esp
        if i < n1 - 1:
            draw.Line(x, y, x + piso, y)
            x += piso

    x_fim_deg_l1 = x

    if is_plissada:
        # ======================================================================
        # FUNDO PLISSADO - LANCE 1 ISOLADO
        # ======================================================================
        if tem_patamar_partida:
            x_partida = x0 - patamar_partida
            y_partida = y0
            draw.Line(x_partida, y_partida, x0, y0)

            y_base_partida = y0 - espessura
            draw.Line(x_partida, y_base_partida, x0 + espessura, y_base_partida)

            # Viga de Saida / Partida
            x_viga_s_ini = x_partida - viga_largura
            x_viga_s_meio = x_partida
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_viga_s_corte = y0 - espessura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x_viga_s_meio, y_viga_s_base)
            draw.Line(x_viga_s_meio, y_viga_s_base, x_viga_s_meio, y_viga_s_corte)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_partida, y_viga_s_topo)
        else:
            x_viga_s_ini = x0 - viga_largura
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x0, y_viga_s_topo)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x0, y_viga_s_base)
            draw.Line(x0, y_viga_s_base, x0, y0 - espessura)
            draw.Line(x0, y0 - espessura, x0 + espessura, y0 - espessura)

        # 1º espelho vertical do fundo plissado
        draw.Line(x0 + espessura, y0 - espessura, x0 + espessura, y0 + espelho_primeiro - espessura)

        y_curr = y0 + espelho_primeiro
        for i in range(n1 - 1):
            x_start = x0 + i * piso + espessura
            x_end = x0 + (i + 1) * piso + espessura
            draw.Line(x_start, y_curr - espessura, x_end, y_curr - espessura)
            draw.Line(x_end, y_curr - espessura, x_end, y_curr + espelho - espessura)
            y_curr += espelho

        # Patamar Intermediario / Chegada do Lance 1 (Lado Direito Superior)
        x_fim_pat1 = x_fim_deg_l1 + patamar_int_1
        draw.Line(x_fim_deg_l1, y_topo_l1, x_fim_pat1, y_topo_l1)

        y_fundo_chegada = y_topo_l1 - espessura
        draw.Line(x_fim_deg_l1 + espessura, y_fundo_chegada, x_fim_pat1, y_fundo_chegada)

        # Viga de Apoio do Patamar Intermediario (Lado Direito Superior)
        x_viga_c_ext = x_fim_pat1 + viga_largura
        draw.Line(x_fim_pat1, y_topo_l1, x_viga_c_ext, y_topo_l1)
        draw.Line(x_viga_c_ext, y_topo_l1, x_viga_c_ext, y_topo_l1 - viga_altura)
        draw.Line(x_viga_c_ext, y_topo_l1 - viga_altura, x_fim_pat1, y_topo_l1 - viga_altura)
        draw.Line(x_fim_pat1, y_topo_l1 - viga_altura, x_fim_pat1, y_fundo_chegada)

    else:
        # ======================================================================
        # FUNDO CONVENCIONAL (RETO) - LANCE 1 ISOLADO
        # ======================================================================
        p1x, p1y = x0 + piso, y0 + espelho_primeiro
        p2x, p2y = x0 + (n1 - 1) * piso, y0 + espelho_primeiro + (n1 - 2) * espelho if n1 > 1 else (p1x + piso, p1y + espelho)
        f1_x1, f1_y1, f1_x2, f1_y2 = obter_fundo_lance(p1x, p1y, p2x, p2y, espessura)

        # Patamar de Partida (Lado Esquerdo Inferior)
        if tem_patamar_partida:
            x_partida = x0 - patamar_partida
            y_partida = y0
            draw.Line(x_partida, y_partida, x0, y0)

            y_base_partida = y0 - espessura
            x_base_partida_fim = calcular_x_no_y(f1_x1, f1_y1, f1_x2, f1_y2, y_base_partida)
            draw.Line(x_partida, y_base_partida, x_base_partida_fim, y_base_partida)

            # Viga de Saida / Partida
            x_viga_s_ini = x_partida - viga_largura
            x_viga_s_meio = x_partida
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_viga_s_corte = y0 - espessura

            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x_viga_s_meio, y_viga_s_base)
            draw.Line(x_viga_s_meio, y_viga_s_base, x_viga_s_meio, y_viga_s_corte)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_partida, y_viga_s_topo)

            x_fundo_l1_ini = x_base_partida_fim
            y_fundo_l1_ini = y_base_partida
        else:
            x_viga_s_ini = x0 - viga_largura
            y_viga_s_topo = y0
            y_viga_s_base = y0 - viga_altura
            y_fundo_no_x0 = calcular_y_no_x(f1_x1, f1_y1, f1_x2, f1_y2, x0)

            draw.Line(x_viga_s_ini, y_viga_s_topo, x0, y_viga_s_topo)
            draw.Line(x_viga_s_ini, y_viga_s_topo, x_viga_s_ini, y_viga_s_base)
            draw.Line(x_viga_s_ini, y_viga_s_base, x0, y_viga_s_base)
            draw.Line(x0, y_viga_s_base, x0, y_fundo_no_x0)

            x_fundo_l1_ini = x0
            y_fundo_l1_ini = y_fundo_no_x0

        # Patamar Intermediario / Chegada do Lance 1 (Lado Direito Superior)
        x_fim_pat1 = x_fim_deg_l1 + patamar_int_1
        draw.Line(x_fim_deg_l1, y_topo_l1, x_fim_pat1, y_topo_l1)

        y_fundo_chegada = y_topo_l1 - espessura
        x_fundo_l1_fim = calcular_x_no_y(f1_x1, f1_y1, f1_x2, f1_y2, y_fundo_chegada)

        draw.Line(x_fundo_l1_ini, y_fundo_l1_ini, x_fundo_l1_fim, y_fundo_chegada)
        draw.Line(x_fundo_l1_fim, y_fundo_chegada, x_fim_pat1, y_fundo_chegada)

        # Viga de Apoio do Patamar Intermediario (Lado Direito Superior)
        x_viga_c_ext = x_fim_pat1 + viga_largura
        draw.Line(x_fim_pat1, y_topo_l1, x_viga_c_ext, y_topo_l1)
        draw.Line(x_viga_c_ext, y_topo_l1, x_viga_c_ext, y_topo_l1 - viga_altura)
        draw.Line(x_viga_c_ext, y_topo_l1 - viga_altura, x_fim_pat1, y_topo_l1 - viga_altura)
        draw.Line(x_fim_pat1, y_topo_l1 - viga_altura, x_fim_pat1, y_fundo_chegada)

    # Indicacao de corte abaixo do 1º lance
    x_rotulo = x_viga_s_ini + 10.0
    y_rotulo = (y0 - viga_altura) - 175.0
    desenhar_indicacao_corte(dwg, x_rotulo, y_rotulo, "CORTE A-A", "ESCALA: 1/20")


# ==============================================================================
# CÁLCULO AUTOMÁTICO DE QUANTITATIVOS (ÁREA DE FORMAS E VOLUME DE CONCRETO)
# ==============================================================================
def calcular_quantitativos_escada(dados):
    """
    Calcula a Area de Formas (m2) e o Volume de Concreto (m3) da escada
    com base nas dimensoes geometricas reais.
    """
    if not dados:
        return 0.0, 0.0

    num_lances = int(dados.get("num_lances", 2))
    piso = float(dados.get("piso", 28.0))
    espelho = float(dados.get("espelho", 17.9))
    espessura = float(dados.get("espessura", 15.0))
    tipo_escada = str(dados.get("tipo_escada", "CONVENCIONAL")).upper()

    alterar_extremos = dados.get("alterar_extremos", False)
    if isinstance(alterar_extremos, str):
        alterar_extremos = (alterar_extremos.lower() in ["true", "1", "sim"])

    esp_prim = float(dados.get("espelho_primeiro", espelho)) if alterar_extremos else espelho
    esp_ult = float(dados.get("espelho_ultimo", espelho)) if alterar_extremos else espelho

    n1 = int(dados.get("n_degraus_1", 8))
    n2 = int(dados.get("n_degraus_2", 0)) if num_lances >= 2 else 0

    larg_l1 = float(dados.get("largura_lance_1", 120.0))
    larg_l2 = float(dados.get("largura_lance_2", 105.5)) if num_lances >= 2 else 0.0
    vao = float(dados.get("vao_lances", 0.0))

    tem_pat_part = dados.get("tem_patamar_partida", True)
    if isinstance(tem_pat_part, str):
        tem_pat_part = (tem_pat_part.lower() in ["true", "1", "sim"])
    pat_part = float(dados.get("patamar_partida", 150.0)) if tem_pat_part else 0.0

    tem_pat_cheg = dados.get("tem_patamar_chegada", True)
    if isinstance(tem_pat_cheg, str):
        tem_pat_cheg = (tem_pat_cheg.lower() in ["true", "1", "sim"])
    pat_cheg = float(dados.get("patamar_chegada", 150.0)) if tem_pat_cheg else 0.0

    pat_int = float(dados.get("patamar_intermediario_1", 120.0)) if num_lances >= 2 else 0.0

    vol_cm3 = 0.0
    area_form_cm2 = 0.0

    # 1. Patamares
    if tem_pat_part and pat_part > 0:
        vol_cm3 += pat_part * espessura * larg_l1
        area_form_cm2 += pat_part * larg_l1
        area_form_cm2 += pat_part * espessura

    if num_lances >= 2 and pat_int > 0:
        larg_pat_int = larg_l1 + larg_l2 + vao
        vol_cm3 += pat_int * espessura * larg_pat_int
        area_form_cm2 += pat_int * larg_pat_int
        area_form_cm2 += pat_int * espessura * 2.0

    if tem_pat_cheg and pat_cheg > 0:
        larg_cheg = larg_l2 if num_lances >= 2 else larg_l1
        vol_cm3 += pat_cheg * espessura * larg_cheg
        area_form_cm2 += pat_cheg * larg_cheg
        area_form_cm2 += pat_cheg * espessura

    # 2. Lances
    lances = [(n1, larg_l1, True)]
    if num_lances >= 2 and n2 > 0:
        lances.append((n2, larg_l2, False))

    for idx, (n_deg, larg_lance, is_l1) in enumerate(lances):
        if n_deg <= 0:
            continue
        espelhos_lance = []
        for i in range(n_deg):
            if is_l1 and i == 0:
                espelhos_lance.append(esp_prim)
            elif (not is_l1 or num_lances == 1) and i == n_deg - 1:
                espelhos_lance.append(esp_ult)
            else:
                espelhos_lance.append(espelho)

        h_total_lance = sum(espelhos_lance)
        l_horiz = max(n_deg - 1, 1) * piso
        l_inc = math.hypot(l_horiz, h_total_lance)

        # Forma dos espelhos (frente vertical)
        for h_deg in espelhos_lance:
            area_form_cm2 += h_deg * larg_lance

        if tipo_escada == "PLISSADA":
            for h_deg in espelhos_lance:
                a_deg = (piso * espessura) + (h_deg * espessura) - (espessura * espessura)
                vol_cm3 += a_deg * larg_lance
                area_form_cm2 += (piso + h_deg) * larg_lance
                area_form_cm2 += 2.0 * ((piso + h_deg) * espessura)
        else:  # CONVENCIONAL
            vol_cm3 += l_inc * espessura * larg_lance
            for h_deg in espelhos_lance:
                vol_cm3 += (piso * h_deg / 2.0) * larg_lance

            area_form_cm2 += l_inc * larg_lance
            area_lat_lado = l_inc * espessura
            for h_deg in espelhos_lance:
                area_lat_lado += (piso * h_deg / 2.0)
            area_form_cm2 += 2.0 * area_lat_lado

    vol_m3 = vol_cm3 / 1000000.0
    area_m2 = area_form_cm2 / 10000.0
    return area_m2, vol_m3


# ==============================================================================
# DESENHO DA TABELA DE CRITÉRIOS AMBIENTAIS E RESUMO DE QUANTITATIVO
# ==============================================================================
def desenhar_tabela_criterios_quantitativos(dwg, x_tab, y_tab, dados=None):
    """
    Desenha a Tabela de Classe de Agressividade Ambiental e o Resumo de Quantitativo
    a direita da escada, com layout e proporções bem ajustados.
    """
    draw = dwg.draw

    largura_tab = 320.0
    larg_col1 = 115.0
    x_div = x_tab + larg_col1
    x_fim = x_tab + largura_tab

    # ==========================================================================
    # 1. TABELA DE AGRESSIVIDADE AMBIENTAL (TOPO)
    # ==========================================================================
    h_header1 = 26.0
    h_row1 = 46.0
    h_row2 = 40.0

    y_top1 = y_tab
    y_hdr_bot1 = y_top1 - h_header1
    y_row1_bot = y_hdr_bot1 - h_row1
    y_row2_bot = y_row1_bot - h_row2

    # --- Cabecalho (Amarelo / Nivel 245) ---
    draw.level = 245
    draw.color = 2  # Amarelo
    draw.style = -1

    # Retangulo do cabecalho
    draw.Line(x_tab, y_top1, x_fim, y_top1)
    draw.Line(x_fim, y_top1, x_fim, y_hdr_bot1)
    draw.Line(x_fim, y_hdr_bot1, x_tab, y_hdr_bot1)
    draw.Line(x_tab, y_hdr_bot1, x_tab, y_top1)

    # Textos do cabecalho centralizados (Amarelo)
    draw.Text(x_tab + 75.0, y_top1 - 10.0, 6.0, 0.0, "CLASSE DE AGRESSIVIDADE AMBIENTAL")
    draw.Text(x_tab + 120.0, y_top1 - 19.5, 5.5, 0.0, "(NBR-6118: 2023)")

    # --- Corpo da Tabela 1 (Bordas Magenta / Nivel 243) ---
    draw.level = 243
    draw.color = 6  # Magenta

    # Contorno externo do corpo
    draw.Line(x_tab, y_hdr_bot1, x_fim, y_hdr_bot1)
    draw.Line(x_fim, y_hdr_bot1, x_fim, y_row2_bot)
    draw.Line(x_fim, y_row2_bot, x_tab, y_row2_bot)
    draw.Line(x_tab, y_row2_bot, x_tab, y_hdr_bot1)

    # Linha divisoria vertical (entre col1 e col2)
    draw.Line(x_div, y_hdr_bot1, x_div, y_row2_bot)

    # Linha divisoria horizontal (entre row1 e row2)
    draw.Line(x_tab, y_row1_bot, x_fim, y_row1_bot)

    # --- Obter Classe de Agressividade Ambiental e Cobrimento dos dados ---
    classe_agr = (dados.get("classe_agressividade", "III") if dados else "III").upper()

    if classe_agr == "I":
        txt_classe_l1 = "I - FRACA"
        txt_classe_l2 = "RURAL"
        txt_ac = "a/c <= 0, 65"
    elif classe_agr == "II":
        txt_classe_l1 = "II - MODERADA"
        txt_classe_l2 = "URBANO"
        txt_ac = "a/c <= 0, 60"
    elif classe_agr == "IV":
        txt_classe_l1 = "IV - MUITO FORTE"
        txt_classe_l2 = "RESPINGOS DE MARE"
        txt_ac = "a/c <= 0, 45"
    else:  # Classe III (Padrao)
        txt_classe_l1 = "III - FORTE"
        txt_classe_l2 = "AMBIENTE MARINHO"
        txt_ac = "a/c <= 0, 55"

    cob_val = float(dados.get("cobrimento_lajes", 2.0)) if dados else 2.0
    txt_cob = f"LAJES  {cob_val:.1f}cm"

    # --- Textos do Corpo da Tabela 1 (Amarelo) ---
    draw.color = 2  # Amarelo

    # Row 1 - Coluna 1: Classe de Agressividade (Centralizado)
    larg_txt1 = len(txt_classe_l1) * (6.0 * 0.8)
    x_c1 = x_tab + max((larg_col1 - larg_txt1) / 2.0, 5.0)
    draw.Text(x_c1, y_hdr_bot1 - 17.0, 6.0, 0.0, txt_classe_l1)

    larg_txt2 = len(txt_classe_l2) * (5.5 * 0.8)
    x_c2 = x_tab + max((larg_col1 - larg_txt2) / 2.0, 5.0)
    draw.Text(x_c2, y_hdr_bot1 - 30.0, 5.5, 0.0, txt_classe_l2)

    # Row 1 - Coluna 2: FATORES ATENUANTES
    draw.Text(x_div + 8.0, y_hdr_bot1 - 8.5, 5.5, 0.0, "FATORES ATENUANTES:")
    draw.Text(x_div + 8.0, y_hdr_bot1 - 16.5, 4.2, 0.0, "-Rigido controle de qualidade e")
    draw.Text(x_div + 12.0, y_hdr_bot1 - 23.5, 4.2, 0.0, "de tolerancia de medidas na obra.")
    draw.Text(x_div + 8.0, y_hdr_bot1 - 31.0, 4.2, 0.0, "-Ambientes revestidos com argamassa")
    draw.Text(x_div + 12.0, y_hdr_bot1 - 38.0, 4.2, 0.0, "e pintura.")

    # Row 2 - Coluna 1: COBRIMENTOS: LAJES
    draw.Text(x_tab + 12.0, y_row1_bot - 14.0, 5.5, 0.0, "COBRIMENTOS:")
    draw.Text(x_tab + 12.0, y_row1_bot - 26.0, 5.5, 0.0, txt_cob)

    # Row 2 - Coluna 2: FATOR AGUA/CIMENTO DO CONCRETO
    draw.Text(x_div + 8.0, y_row1_bot - 11.0, 5.5, 0.0, "FATOR AGUA/CIMENTO")
    draw.Text(x_div + 8.0, y_row1_bot - 19.5, 5.5, 0.0, "DO CONCRETO:")
    draw.Text(x_div + 60.0, y_row1_bot - 31.0, 5.5, 0.0, txt_ac)

    # ==========================================================================
    # 2. TABELA DE RESUMO DE QUANTITATIVO (ABAIXO)
    # ==========================================================================
    gap_tabelas = 22.0
    y_top2 = y_row2_bot - gap_tabelas
    h_header2 = 20.0
    h_row_q = 15.0

    y_hdr_bot2 = y_top2 - h_header2
    y_q_row1_bot = y_hdr_bot2 - h_row_q
    y_q_row2_bot = y_q_row1_bot - h_row_q

    x_div_q = x_tab + 215.0

    # --- Cabecalho Quantitativo (Amarelo) ---
    draw.level = 245
    draw.color = 2  # Amarelo

    # Retangulo cabecalho
    draw.Line(x_tab, y_top2, x_fim, y_top2)
    draw.Line(x_fim, y_top2, x_fim, y_hdr_bot2)
    draw.Line(x_fim, y_hdr_bot2, x_tab, y_hdr_bot2)
    draw.Line(x_tab, y_hdr_bot2, x_tab, y_top2)

    # Texto cabecalho centralizado
    draw.Text(x_tab + 95.0, y_top2 - 13.0, 6.5, 0.0, "**RESUMO DE QUANTITATIVO")

    # --- Grade Quantitativo (Magenta) ---
    draw.level = 243
    draw.color = 6  # Magenta

    # Contorno
    draw.Line(x_tab, y_hdr_bot2, x_fim, y_hdr_bot2)
    draw.Line(x_fim, y_hdr_bot2, x_fim, y_q_row2_bot)
    draw.Line(x_fim, y_q_row2_bot, x_tab, y_q_row2_bot)
    draw.Line(x_tab, y_q_row2_bot, x_tab, y_hdr_bot2)

    # Divisoria vertical
    draw.Line(x_div_q, y_hdr_bot2, x_div_q, y_q_row2_bot)

    # Divisoria horizontal entre formas e concreto
    draw.Line(x_tab, y_q_row1_bot, x_fim, y_q_row1_bot)

    # --- Calcular Quantitativos Reais ---
    area_m2, vol_m3 = calcular_quantitativos_escada(dados)
    txt_area = f"{area_m2:.2f} m2"
    txt_vol = f"{vol_m3:.2f} m3"

    # --- Textos Quantitativo (Amarelo) ---
    draw.color = 2  # Amarelo

    # Row 1: AREA DE FORMAS
    draw.Text(x_tab + 12.0, y_hdr_bot2 - 10.0, 5.5, 0.0, "*AREA DE FORMAS")
    larg_txt_a = len(txt_area) * (5.5 * 0.8)
    x_pos_a = x_div_q + max((105.0 - larg_txt_a) / 2.0, 5.0)
    draw.Text(x_pos_a, y_hdr_bot2 - 10.0, 5.5, 0.0, txt_area)

    # Row 2: VOLUME DE CONCRETO
    draw.Text(x_tab + 12.0, y_q_row1_bot - 10.0, 5.5, 0.0, "*VOLUME DE CONCRETO")
    larg_txt_v = len(txt_vol) * (5.5 * 0.8)
    x_pos_v = x_div_q + max((105.0 - larg_txt_v) / 2.0, 5.0)
    draw.Text(x_pos_v, y_q_row1_bot - 10.0, 5.5, 0.0, txt_vol)

    # --- Nota de Rodape ---
    draw.Text(x_tab + 80.0, y_q_row2_bot - 13.0, 6.0, 0.0, "**CONFERIR QUANTITATIVOS NA OBRA")


def meucmd(eag, tqsjan):
    """Funcao principal acionada pelo menu TQS."""
    dados = pedir_dados_janela_windows()

    if dados is None:
        return

    icod, x0, y0 = eag.locate.GetPoint(tqsjan, "Clique no ponto inicial da escada")
    if icod == -1:
        return

    desenhar_perfil_escada(tqsjan.dwg, x0, y0, dados)
    if dados.get("desenhar_planta", True):
        desenhar_planta_escada(tqsjan.dwg, x0, y0, dados)

        # Se for escada de 2 lances, desenha tambem o corte do 1º lance isolado abaixo da planta
        if dados.get("num_lances", 2) == 2:
            largura_l1 = float(dados.get("largura_lance_1", 120.0))
            largura_l2 = float(dados.get("largura_lance_2", 105.5))
            vao_lances = float(dados.get("vao_lances", 0.0))
            largura_total = largura_l1 + vao_lances + largura_l2
            viga_largura = float(dados.get("viga_largura", 20.0))
            viga_altura = float(dados.get("viga_altura", 40.0))

            dist_offset = viga_altura + 270.0
            y_planta_top = y0 - dist_offset
            y_planta_bot = y_planta_top - largura_total
            y_min_ext = y_planta_bot - viga_largura

            n1 = int(dados["n_degraus_1"])
            espelho = float(dados["espelho"])
            alterar_extremos = dados.get("alterar_extremos", False)
            if isinstance(alterar_extremos, str):
                alterar_extremos = (alterar_extremos.lower() in ["true", "1", "sim"])
            espelho_primeiro = float(dados.get("espelho_primeiro", espelho)) if alterar_extremos else espelho
            altura_l1 = espelho_primeiro + (n1 - 1) * espelho

            # Folga abaixo da planta para o topo do 1º lance
            dist_offset_l1 = viga_altura + 240.0
            y0_lance1 = y_min_ext - dist_offset_l1 - altura_l1

            desenhar_perfil_lance1_isolado(tqsjan.dwg, x0, y0_lance1, dados)

    # Desenha a Tabela de Criterios e Resumo de Quantitativo a direita da escada
    gerar_tabela = dados.get("gerar_tabela", True)
    if isinstance(gerar_tabela, str):
        gerar_tabela = (gerar_tabela.lower() in ["true", "1", "sim"])

    if gerar_tabela:
        num_lances = dados.get("num_lances", 2)
        piso = float(dados["piso"])
        n1 = int(dados["n_degraus_1"])
        espelho = float(dados["espelho"])
        alterar_extremos = dados.get("alterar_extremos", False)
        if isinstance(alterar_extremos, str):
            alterar_extremos = (alterar_extremos.lower() in ["true", "1", "sim"])
        espelho_primeiro = float(dados.get("espelho_primeiro", espelho)) if alterar_extremos else espelho
        altura_l1 = espelho_primeiro + (n1 - 1) * espelho

        patamar_int_1 = float(dados.get("patamar_intermediario_1", 120.0))
        patamar_chegada = float(dados.get("patamar_chegada", 150.0))
        tem_patamar_chegada = dados.get("tem_patamar_chegada", True)
        if isinstance(tem_patamar_chegada, str):
            tem_patamar_chegada = (tem_patamar_chegada.lower() in ["true", "1", "sim"])
        viga_largura = float(dados.get("viga_largura", 20.0))

        if num_lances >= 2:
            x_max_escada = x0 + (n1 - 1) * piso + patamar_int_1 + viga_largura
        else:
            x_max_escada = x0 + (n1 - 1) * piso + (patamar_chegada + viga_largura if tem_patamar_chegada else viga_largura)

        x_tabela = x_max_escada + 120.0
        y_tabela = y0 + altura_l1 + 10.0

        desenhar_tabela_criterios_quantitativos(tqsjan.dwg, x_tabela, y_tabela, dados)

    tqsjan.ZoomTotal()
    tqsjan.Regen()


try:
    import g3_undo as _g3_undo
    meucmd = _g3_undo.wrap_comando("Desenhar Escada", meucmd)
except Exception:
    pass
