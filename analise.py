"""
Clima da região de Campinas/SP com os dados históricos do INMET:
está ficando mais quente e mais seco, e em que meses isso pesa?

O que faz:
1. Lê os zips anuais do INMET (dados/AAAA.zip), pega só o CSV horário das
   estações usadas, confere os valores e grava num banco SQLite
   (dados/clima.sqlite, recriado a cada execução).
2. Monta a tabela diária (sql/base_dias.sql) e roda as consultas da pasta sql/,
   salvando cada resultado em resultados/.
3. Calcula a tendência por ano (regressão linear com intervalo de confiança)
   e gera os gráficos.
4. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html.

Como rodar:  python -I analise.py
"""
import html
import io
import json
import math
import sqlite3
import sys
import unicodedata
import zipfile
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "clima.sqlite"

ANOS = list(range(2008, 2026))  # anos completos publicados
ESTACOES = ["A739", "A726"]     # Itapira (principal) e Piracicaba (conferência)

# centro de Campinas (coordenadas da sede do município, IBGE)
CAMPINAS = (-22.90556, -47.06083)

# posição das colunas no CSV do INMET (o nome muda entre os anos, a ordem não)
COLUNAS = {0: "data", 1: "hora", 2: "chuva", 7: "temp", 9: "temp_max_h",
           10: "temp_min_h", 14: "umid_min_h", 15: "umid"}
MEDIDAS = ["chuva", "temp", "temp_max_h", "temp_min_h", "umid_min_h", "umid"]
# faixa aceitável de cada medida; fora dela o valor vira vazio e é contado
LIMITES = {"chuva": (0, 150), "temp": (-5, 45), "temp_max_h": (-5, 45),
           "temp_min_h": (-5, 45), "umid_min_h": (1, 100), "umid": (1, 100)}


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def distancia_km(lat, lon):
    lat0, lon0 = map(math.radians, CAMPINAS)
    lat, lon = math.radians(lat), math.radians(lon)
    a = (math.sin((lat - lat0) / 2) ** 2
         + math.cos(lat0) * math.cos(lat) * math.sin((lon - lon0) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(a))


# ---------- 1. dados ----------

def ler_estacao(arquivo_zip, codigo):
    """Lê o CSV de uma estação dentro do zip do ano. Devolve (metadados, tabela horária)."""
    with zipfile.ZipFile(arquivo_zip) as z:
        nomes = [n for n in z.namelist() if f"_{codigo}_" in n.upper()]
        if not nomes:
            return None, None
        texto = z.read(nomes[0]).decode("latin-1")
    linhas = texto.splitlines()
    meta = {}
    for linha in linhas[:8]:
        partes = linha.split(";")
        # o nome da chave vem com acento, sem acento ou com "?" no lugar do acento,
        # dependendo do ano: guarda só as primeiras letras ("ESTAC", "LATIT", "DATA ")
        chave = unicodedata.normalize("NFKD", partes[0]).encode("ascii", "ignore").decode()
        meta[chave.strip().upper()[:5]] = partes[1].strip() if len(partes) > 1 else ""
    df = pd.read_csv(io.StringIO("\n".join(linhas[8:])), sep=";", header=0, dtype=str,
                     usecols=sorted(COLUNAS), keep_default_na=False)
    df.columns = [COLUNAS[i] for i in sorted(COLUNAS)]
    return meta, df


def numero(serie):
    return pd.to_numeric(serie.str.strip().str.replace(",", ".", regex=False), errors="coerce")


def carregar_banco():
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    estacoes = {}
    print("Conferência dos dados (um arquivo por estação e ano)")
    for ano in ANOS:
        arquivo = DADOS / f"{ano}.zip"
        if not arquivo.exists():
            raise SystemExit(f"Falta dados/{ano}.zip. Veja a parte 'Como rodar' do README.")
        for codigo in ESTACOES:
            meta, df = ler_estacao(arquivo, codigo)
            if df is None:
                print(f"  {ano} {codigo}: arquivo ausente no zip")
                continue
            lat = float(meta["LATIT"].replace(",", "."))
            lon = float(meta["LONGI"].replace(",", "."))
            estacoes[codigo] = {
                "estacao": codigo, "nome": meta["ESTAC"].title(),
                "latitude": lat, "longitude": lon,
                "altitude_m": float(meta["ALTIT"].replace(",", ".")),
                "fundacao": meta.get("DATA ", ""),
                "distancia_campinas_km": round(distancia_km(lat, lon), 1),
            }
            # data em dois formatos (2008-01-01 e 2024/01/01); hora "00:00" ou "0000 UTC"
            data = df["data"].str.strip().str.replace("/", "-", regex=False)
            hora = df["hora"].str.strip().str[:2]
            utc = pd.to_datetime(data + " " + hora, format="%Y-%m-%d %H")
            local = utc - pd.Timedelta(hours=3)  # hora de Brasília (UTC-3)
            saida = pd.DataFrame({"estacao": codigo,
                                  "data": local.dt.strftime("%Y-%m-%d"),
                                  "hora": local.dt.hour})
            vazios = fora = 0
            for col in MEDIDAS:
                valores = numero(df[col])
                faltando = valores.isna() | (valores == -9999)
                vazios += int(faltando.sum())
                valores = valores.where(~faltando)
                baixo, alto = LIMITES[col]
                estranho = valores.notna() & ((valores < baixo) | (valores > alto))
                fora += int(estranho.sum())
                saida[col] = valores.where(~estranho)
            repetidas = int(utc.duplicated().sum())
            saida = saida[~utc.duplicated()]
            saida.to_sql("horas", con, index=False, if_exists="append")
            print(f"  {ano} {codigo}: {len(saida)} horas, {repetidas} repetidas, "
                  f"{vazios} valores vazios (-9999 ou em branco), {fora} fora da faixa aceitável")
    # o primeiro arquivo começa às 21h de 31/12/2007 na hora local: fica de fora
    con.execute(f"DELETE FROM horas WHERE data < '{ANOS[0]}-01-01'")
    pd.DataFrame(estacoes.values()).to_sql("estacoes", con, index=False)
    con.executescript((SQL / "base_dias.sql").read_text(encoding="utf-8"))
    con.commit()
    return con, estacoes


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    resultados = {}
    for arquivo in sorted(SQL.glob("[0-9][0-9]_*.sql")):
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con,
                               params={"estacao": ESTACOES[0]})
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        resultados[arquivo.stem] = df
        print(f"\n{arquivo.name} ({len(df)} linhas)\n{df.head(25).to_string(index=False)}")
    return resultados


# ---------- 2. estatística: tendência por regressão linear ----------

def _beta_cf(a, b, x):
    """Fração contínua da função beta incompleta (Numerical Recipes, betacf)."""
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-12:
            break
    return h


def _beta_inc(a, b, x):
    if x <= 0 or x >= 1:
        return 0.0 if x <= 0 else 1.0
    frente = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                      + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return frente * _beta_cf(a, b, x) / a
    return 1 - frente * _beta_cf(b, a, 1 - x) / b


def t_acumulada(t, gl):
    """Probabilidade acumulada da distribuição t de Student com gl graus de liberdade."""
    cauda = 0.5 * _beta_inc(gl / 2, 0.5, gl / (gl + t * t))
    return 1 - cauda if t >= 0 else cauda


def t_critico(gl, confianca=0.95):
    alvo, baixo, alto = 1 - (1 - confianca) / 2, 0.0, 50.0
    for _ in range(100):
        meio = (baixo + alto) / 2
        baixo, alto = (meio, alto) if t_acumulada(meio, gl) < alvo else (baixo, meio)
    return (baixo + alto) / 2


def regressao(anos, valores):
    """Reta de mínimos quadrados: inclinação por década, intervalo de 95% e valor-p."""
    x, y = np.asarray(anos, float), np.asarray(valores, float)
    n = len(x)
    sxx = ((x - x.mean()) ** 2).sum()
    b = ((x - x.mean()) * (y - y.mean())).sum() / sxx
    a = y.mean() - b * x.mean()
    residuos = y - (a + b * x)
    s = math.sqrt((residuos ** 2).sum() / (n - 2))
    erro_b = s / math.sqrt(sxx)
    t = b / erro_b
    margem = t_critico(n - 2) * erro_b
    r2 = 1 - (residuos ** 2).sum() / ((y - y.mean()) ** 2).sum()
    # resíduos em ordem de ano: se um ano se parece com o anterior (autocorrelação), o
    # intervalo de 95% fica estreito demais. Durbin-Watson perto de 2 = sem autocorrelação.
    e = residuos - residuos.mean()
    autocorr = (e[1:] * e[:-1]).sum() / (e ** 2).sum()
    durbin_watson = (np.diff(residuos) ** 2).sum() / (residuos ** 2).sum()
    return {"n_anos": n, "inclinacao_decada": round(b * 10, 2),
            "ic95_min": round((b - margem) * 10, 2), "ic95_max": round((b + margem) * 10, 2),
            "valor_p": round(2 * (1 - t_acumulada(abs(t), n - 2)), 4), "r2": round(r2, 2),
            "autocorr_residuos_lag1": round(autocorr, 2), "durbin_watson": round(durbin_watson, 2),
            "intercepto": a, "inclinacao_ano": b}


def calcular_tendencias(r):
    anual = r["02_anual"]
    ok = anual[anual["ano_ok"] == 1]
    linhas = []
    for coluna, nome in [("anomalia_maximas", "média das máximas"),
                         ("anomalia_media", "temperatura média"),
                         ("anomalia_minimas", "média das mínimas")]:
        linhas.append({"estacao": ESTACOES[0], "medida": nome, "coluna": coluna,
                       **regressao(ok["ano"], ok[coluna])})
    for codigo, grupo in r["07_estacoes"].groupby("estacao"):
        if codigo != ESTACOES[0]:
            linhas.append({"estacao": codigo, "medida": "média das máximas",
                           "coluna": "anomalia_maximas",
                           **regressao(grupo["ano"], grupo["anomalia_maximas"])})
    tend = pd.DataFrame(linhas)
    tend.drop(columns=["intercepto", "inclinacao_ano"]).to_csv(
        RESULTADOS / "08_tendencia.csv", index=False, encoding="utf-8-sig")
    return tend


# limites do calendário de risco (médias por mês, nos meses aproveitados)
RISCO = {"calor": ("dias_34", 3), "ar seco": ("dias_umid_30", 10), "chuva forte": ("chuva_mm", 150)}


def calendario_risco(mes):
    linhas = []
    for m in mes.itertuples():
        alertas = [nome for nome, (col, lim) in RISCO.items() if getattr(m, col) >= lim]
        linhas.append({"mes": m.mes, "nome": MESES_NOME[m.mes - 1], "dias_30": m.dias_30,
                       "dias_34": m.dias_34, "dias_umid_30": m.dias_umid_30,
                       "chuva_mm": m.chuva_mm, "alertas": ", ".join(alertas) or "nenhum"})
    df = pd.DataFrame(linhas)
    df.to_csv(RESULTADOS / "09_calendario_risco.csv", index=False, encoding="utf-8-sig")
    return df


# ---------- 2b. antes x depois: o "ano típico" mudou mesmo? ----------
# Medidas comparadas e a coluna de "mês aproveitado" de cada uma (mesmas regras do 04_mes_a_mes.sql)
COMPARACOES = {"dias_34": "mes_ok", "dias_30": "mes_ok", "dias_umid_30": "mes_ok_umid",
               "chuva_mm": "mes_ok_chuva"}
SORTEIOS = 10000


def ano_tipico_dif(tabela, depois):
    """Soma, nos 12 meses, de (média do mês nos anos 'depois' - média nos anos 'antes').
    tabela: anos x meses (vazio = mês sem medição); depois: vetor booleano por ano."""
    with np.errstate(all="ignore"):
        a = np.nanmean(tabela[~depois], axis=0)
        d = np.nanmean(tabela[depois], axis=0)
    dif = d - a
    return np.nan if np.isnan(dif).any() else dif.sum()


def comparar_periodos(cal):
    """Teste de permutação e intervalo bootstrap para a diferença do ano típico.
    A unidade sorteada é o ano inteiro, para manter juntos os meses de um mesmo ano."""
    gerador = np.random.default_rng(1412)
    linhas = []
    for medida, coluna_ok in COMPARACOES.items():
        tabela = (cal[cal[coluna_ok] == 1].pivot(index="ano", columns="mes", values=medida)
                  .reindex(index=ANOS, columns=range(1, 13)).to_numpy(float))
        depois = np.array([a >= 2017 for a in ANOS])
        observada = ano_tipico_dif(tabela, depois)
        # permutação: se os períodos não importassem, qualquer divisão dos 18 anos em 9 + 9 daria
        # diferenças parecidas com a observada
        perm = np.array([ano_tipico_dif(tabela, gerador.permutation(depois)) for _ in range(SORTEIOS)])
        perm = perm[~np.isnan(perm)]
        p = (1 + (np.abs(perm) >= abs(observada)).sum()) / (1 + len(perm))
        # bootstrap: sorteia anos com reposição dentro de cada período
        ia, idp = np.where(~depois)[0], np.where(depois)[0]
        boot = []
        for _ in range(SORTEIOS):
            idx = np.concatenate([gerador.choice(ia, len(ia)), gerador.choice(idp, len(idp))])
            boot.append(ano_tipico_dif(tabela[idx], depois[idx]))
        boot = np.array(boot)
        boot = boot[~np.isnan(boot)]
        linhas.append({"medida": medida, "diferenca_ano_tipico": round(observada, 1),
                       "ic95_min": round(np.percentile(boot, 2.5), 1),
                       "ic95_max": round(np.percentile(boot, 97.5), 1),
                       "valor_p_permutacao": round(p, 4),
                       "sorteios_validos_perm": len(perm), "sorteios_validos_boot": len(boot)})
    df = pd.DataFrame(linhas)
    df.to_csv(RESULTADOS / "10_antes_depois.csv", index=False, encoding="utf-8-sig")
    return df


# ---------- 3. gráficos ----------

MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
MESES_NOME = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
              "agosto", "setembro", "outubro", "novembro", "dezembro"]
TINTA, GRAFITE, AZUL_CHUVA = "#1C2A2B", "#4D5856", "#2F5DA8"
CINZA, CINZA_CLARO = "#7F8A87", "#CFC9BC"
QUENTE, FRIO = "#C4622A", "#2F5DA8"
# escala divergente (frio, neutro, quente) e sequencial quente, claro -> escuro
DIVERGENTE = ["#1E3F7A", "#4C74B8", "#A8BEE0", "#E8E3D8", "#F3C9A0", "#E3874A", "#A8401C"]

plt.rcParams.update({
    "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#B0B6AE", "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 12, "text.color": TINTA,
    "axes.labelcolor": GRAFITE, "xtick.color": GRAFITE, "ytick.color": GRAFITE,
})


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def grafico_anomalia(anual, tend):
    linha = tend[(tend["estacao"] == ESTACOES[0]) & (tend["coluna"] == "anomalia_maximas")].iloc[0]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for a in anual.itertuples():
        if a.ano_ok:
            cor = QUENTE if a.anomalia_maximas > 0 else FRIO
            ax.bar(a.ano, a.anomalia_maximas, color=cor, width=0.7)
        else:
            ax.bar(a.ano, a.anomalia_maximas, color="white", edgecolor=CINZA, hatch="///",
                   width=0.7, linewidth=0.8)
    ok = anual[anual["ano_ok"] == 1]
    xs = np.array([ok["ano"].min(), ok["ano"].max()])
    ax.plot(xs, linha["intercepto"] + linha["inclinacao_ano"] * xs, color=TINTA,
            linewidth=1.6, linestyle=(0, (4, 3)))
    ax.axhline(0, color=GRAFITE, linewidth=0.8)
    ax.set_xticks(range(ANOS[0], ANOS[-1] + 1))
    ax.set_xticklabels([str(a)[2:] for a in range(ANOS[0], ANOS[-1] + 1)])
    ax.set_ylabel("°C acima (+) ou abaixo (-) do normal")
    ax.grid(axis="y", color="#E6E9E4")
    ax.set_axisbelow(True)
    ax.text(0.01, 0.97, f"tendência: {br(linha['inclinacao_decada'], 2)} °C por década "
            f"(95%: {br(linha['ic95_min'], 2)} a {br(linha['ic95_max'], 2)})",
            transform=ax.transAxes, va="top", fontsize=10, color=TINTA)
    ax.text(0.99, 0.03, "hachurado: ano com menos de 8 meses medidos (fora da reta)",
            transform=ax.transAxes, ha="right", fontsize=8.5, color=GRAFITE)
    ax.set_title("Média das temperaturas máximas: quanto cada ano ficou acima do normal\n"
                 f"Estação INMET {ESTACOES[0]} (Itapira), {ANOS[0]} a {ANOS[-1]}")
    salvar(fig, "anomalia_anual.png")


def grafico_calendario(cal):
    tabela = cal.pivot(index="ano", columns="mes", values="anomalia_maximas").reindex(ANOS)
    lim = 3.0
    from matplotlib.colors import BoundaryNorm, ListedColormap
    cores = ListedColormap(DIVERGENTE)
    norma = BoundaryNorm([-lim, -2, -1, -0.35, 0.35, 1, 2, lim], cores.N)
    fig, ax = plt.subplots(figsize=(9, 7.2))
    ax.set_facecolor("white")
    m = np.ma.masked_invalid(tabela.values.astype(float))
    img = ax.pcolormesh(np.arange(13), np.arange(len(ANOS) + 1), np.clip(m, -lim + 0.01, lim - 0.01),
                        cmap=cores, norm=norma, edgecolors="white", linewidth=2)
    for i, ano in enumerate(ANOS):
        for j in range(12):
            if np.ma.is_masked(m[i, j]):
                ax.text(j + 0.5, i + 0.5, "·", ha="center", va="center", color=CINZA, fontsize=9)
    ax.set_xticks(np.arange(12) + 0.5)
    ax.set_xticklabels(MESES)
    ax.set_yticks(np.arange(len(ANOS)) + 0.5)
    ax.set_yticklabels(ANOS)
    ax.invert_yaxis()
    ax.tick_params(length=0)
    for lado in ax.spines.values():
        lado.set_visible(False)
    barra = fig.colorbar(img, ax=ax, shrink=0.6, pad=0.02, ticks=[-2, -1, 0, 1, 2])
    barra.set_label("°C contra o mesmo mês nos outros anos")
    barra.outline.set_visible(False)
    ax.set_title("Calendário de calor: média das máximas de cada mês contra o normal do mês\n"
                 "(ponto = mês com menos de 80% dos dias medidos)")
    salvar(fig, "calendario_calor.png")


def grafico_antes_depois(mes, coluna, titulo, rotulo_y, nome):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = np.arange(12)
    ax.bar(x - 0.2, mes[f"{coluna}_antes"], width=0.38, color=CINZA_CLARO, label="2008 a 2016")
    ax.bar(x + 0.2, mes[f"{coluna}_depois"], width=0.38, color=QUENTE, label="2017 a 2025")
    ax.set_xticks(x)
    ax.set_xticklabels(MESES)
    ax.set_ylabel(rotulo_y)
    ax.grid(axis="y", color="#E6E9E4")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.set_title(titulo)
    salvar(fig, nome)


def grafico_chuva(mes):
    fig, ax = plt.subplots(figsize=(10, 4))
    x = np.arange(12)
    ax.bar(x, mes["chuva_mm"], color=AZUL_CHUVA, width=0.65)
    for xi, v in zip(x, mes["chuva_mm"]):
        ax.text(xi, v + 4, br(v, 0), ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(MESES)
    ax.set_ylabel("mm no mês (média)")
    ax.set_ylim(0, mes["chuva_mm"].max() * 1.15)
    ax.grid(axis="y", color="#E6E9E4")
    ax.set_axisbelow(True)
    ax.set_title("Chuva média de cada mês (meses com 80% dos dias medidos)")
    salvar(fig, "chuva_mensal.png")


def grafico_estacoes(est):
    fig, ax = plt.subplots(figsize=(10, 4))
    for (codigo, grupo), cor in zip(est.groupby("estacao", sort=False), [CINZA, QUENTE]):
        nome = grupo["nome"].iloc[0]
        ax.plot(grupo["ano"], grupo["anomalia_maximas"], color=cor, linewidth=2, marker="o",
                markersize=5, label=f"{nome} ({codigo})")
    ax.axhline(0, color=GRAFITE, linewidth=0.8)
    ax.set_xticks(range(ANOS[0], ANOS[-1] + 1))
    ax.set_xticklabels([str(a)[2:] for a in range(ANOS[0], ANOS[-1] + 1)])
    ax.set_ylabel("°C contra o normal")
    ax.grid(axis="y", color="#E6E9E4")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("As duas estações mais próximas de Campinas contam a mesma história\n"
                 "(média das máximas, anos com 8 meses medidos ou mais)")
    salvar(fig, "estacoes.png")


# ---------- 4. números e conclusões ----------

def lista_pt(itens):
    itens = list(itens)
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


def valor_p(p):
    return "menor que 0,001" if p < 0.001 else br(p, 3)


def sinal(valor, casas=1):
    return ("+" if valor > 0 else "") + br(valor, casas)


def calcular_numeros(r, tend, risco, estacoes, comp):
    anual, cal, mes = r["02_anual"], r["03_calendario"], r["04_mes_a_mes"]
    quentes, seca, cob = r["05_dias_mais_quentes"], r["06_sequencia_seca"], r["01_cobertura"]
    est = estacoes[ESTACOES[0]]
    est2 = estacoes[ESTACOES[1]]

    def tendencia(codigo, coluna):
        return tend[(tend["estacao"] == codigo) & (tend["coluna"] == coluna)].iloc[0]

    tmax, tmed, tmin = (tendencia(ESTACOES[0], c) for c in
                        ("anomalia_maximas", "anomalia_media", "anomalia_minimas"))
    tmax2 = tendencia(ESTACOES[1], "anomalia_maximas")
    ok = anual[anual["ano_ok"] == 1].sort_values("anomalia_maximas", ascending=False)
    fora = anual[anual["ano_ok"] == 0]["ano"].tolist()
    sem_dado = [a for a in ANOS if a not in anual["ano"].tolist()]
    soma = {c: mes[c].sum() for c in mes.columns if c.endswith(("_antes", "_depois"))}
    mes["dif_34"] = mes["dias_34_depois"] - mes["dias_34_antes"]
    mes["dif_30"] = mes["dias_30_depois"] - mes["dias_30_antes"]
    mes["dif_umid"] = mes["dias_umid_30_depois"] - mes["dias_umid_30_antes"]
    top_dif30 = mes.sort_values("dif_30", ascending=False).head(3)
    top_dif_umid = mes.sort_values("dif_umid", ascending=False).head(2)
    pico34 = mes.sort_values("dias_34", ascending=False).head(2)
    pico_umid = mes.sort_values("dias_umid_30", ascending=False).head(3)
    chuvosos = mes[mes["chuva_mm"] >= RISCO["chuva forte"][1]]
    q1 = quentes.iloc[0]
    seca_max = seca.sort_values("dias_seguidos", ascending=False).iloc[0]
    ano_menor_umid = anual.loc[anual["menor_umidade"].idxmin()]
    principal = cob[cob["estacao"] == ESTACOES[0]]
    meses_ok = int(cal["mes_ok"].sum())

    def nomes(df):
        return lista_pt(MESES_NOME[m - 1] for m in df["mes"])

    t = {
        "periodo": f"{ANOS[0]} a {ANOS[-1]}",
        "n_anos": len(ANOS),
        "estacao": ESTACOES[0], "estacao_nome": est["nome"],
        "estacao_dist": br(est["distancia_campinas_km"], 0),
        "estacao_alt": br(est["altitude_m"], 0),
        "estacao2": ESTACOES[1], "estacao2_nome": est2["nome"],
        "estacao2_dist": br(est2["distancia_campinas_km"], 0),
        "meses_ok": meses_ok, "meses_total": len(cal),
        "pct_meses_ok": br(100 * meses_ok / len(cal), 0),
        "pct_dias_temp": br(100 * (principal["pct_dias_temp"] * principal["dias"]).sum()
                            / principal["dias"].sum() / 100, 0),
        "anos_fora": lista_pt(str(a) for a in sorted(fora + sem_dado)),
        "n_anos_tendencia": int(tmax["n_anos"]),
        "tend_max": sinal(tmax["inclinacao_decada"], 2),
        "tend_max_ic_min": br(tmax["ic95_min"], 2), "tend_max_ic_max": br(tmax["ic95_max"], 2),
        "tend_max_p": valor_p(tmax["valor_p"]),
        "tend_max_r2": br(tmax["r2"], 2),
        "tend_max_autocorr": br(tmax["autocorr_residuos_lag1"], 2),
        "tend_max_dw": br(tmax["durbin_watson"], 2),
        "tend_med": sinal(tmed["inclinacao_decada"], 2),
        "tend_med_ic_min": br(tmed["ic95_min"], 2), "tend_med_ic_max": br(tmed["ic95_max"], 2),
        "tend_med_p": valor_p(tmed["valor_p"]),
        "tend_min": sinal(tmin["inclinacao_decada"], 2),
        "tend_min_ic_min": br(tmin["ic95_min"], 2), "tend_min_ic_max": br(tmin["ic95_max"], 2),
        "tend_max2": sinal(tmax2["inclinacao_decada"], 2),
        "tend_max2_ic_min": br(tmax2["ic95_min"], 2), "tend_max2_ic_max": br(tmax2["ic95_max"], 2),
        "tend_max2_p": valor_p(tmax2["valor_p"]),
        "anos_quentes": lista_pt(str(a) for a in ok["ano"].head(3)),
        "ano_quente": int(ok.iloc[0]["ano"]),
        "ano_quente_anom": sinal(ok.iloc[0]["anomalia_maximas"], 1),
        "ano_quente_vs_ant": sinal(ok.iloc[0]["acima_dos_anos_anteriores"], 1),
        "d30_antes": br(soma["dias_30_antes"], 0), "d30_depois": br(soma["dias_30_depois"], 0),
        "d30_dif": br(soma["dias_30_depois"] - soma["dias_30_antes"], 0),
        "d34_antes": br(soma["dias_34_antes"], 0), "d34_depois": br(soma["dias_34_depois"], 0),
        "d34_dif": br(soma["dias_34_depois"] - soma["dias_34_antes"], 0),
        "umid_antes": br(soma["dias_umid_30_antes"], 0), "umid_depois": br(soma["dias_umid_30_depois"], 0),
        "umid_dif": br(soma["dias_umid_30_depois"] - soma["dias_umid_30_antes"], 0),
        "chuva_antes": br(soma["chuva_mm_antes"], 0), "chuva_depois": br(soma["chuva_mm_depois"], 0),
        "chuva_ano": br(mes["chuva_mm"].sum(), 0),
        "meses_mais_30": nomes(top_dif30),
        "meses_mais_30_dif": lista_pt("+" + br(v, 1) for v in top_dif30["dif_30"]),
        "meses_mais_secos_dif": nomes(top_dif_umid),
        "pico34": nomes(pico34), "pico34_dias": lista_pt(br(v, 1) for v in pico34["dias_34"]),
        "pico_umid": nomes(pico_umid),
        "pico_umid_dias": lista_pt(br(v, 1) for v in pico_umid["dias_umid_30"]),
        "chuvosos": nomes(chuvosos),
        "chuvosos_pct": br(100 * chuvosos["chuva_mm"].sum() / mes["chuva_mm"].sum(), 0),
        "dia_quente": f"{q1['data'][8:]}/{q1['data'][5:7]}/{q1['data'][:4]}",
        "dia_quente_temp": br(q1["temp_max"], 1),
        "dia_quente_umid": br(q1["umid_min"], 0),
        "quentes_set_out_nov": int(quentes["mes"].isin([9, 10, 11]).sum()),
        "quentes_n": len(quentes),
        "quentes_primavera": (f"todos os {len(quentes)}" if quentes["mes"].isin([9, 10, 11]).all()
                              else f"{int(quentes['mes'].isin([9, 10, 11]).sum())} dos {len(quentes)}"),
        "risco_duplo": lista_pt(risco[risco["alertas"].str.contains("calor")
                                      & risco["alertas"].str.contains("ar seco")]["nome"]).capitalize(),
        "seca_max": int(seca_max["dias_seguidos"]), "seca_max_ano": int(seca_max["ano"]),
        "seca_max_inicio": f"{seca_max['inicio'][8:]}/{seca_max['inicio'][5:7]}",
        "seca_max_fim": f"{seca_max['fim'][8:]}/{seca_max['fim'][5:7]}",
        "umid_minima": br(ano_menor_umid["menor_umidade"], 0),
        "umid_minima_ano": int(ano_menor_umid["ano"]),
        "risco_calor": lista_pt(risco[risco["alertas"].str.contains("calor")]["nome"]),
        "risco_seco": lista_pt(risco[risco["alertas"].str.contains("ar seco")]["nome"]),
        "risco_chuva": lista_pt(risco[risco["alertas"].str.contains("chuva")]["nome"]),
    }
    for medida, chave in [("dias_34", "d34"), ("dias_30", "d30"), ("dias_umid_30", "umid"),
                          ("chuva_mm", "chuva")]:
        c = comp[comp["medida"] == medida].iloc[0]
        # uma casa decimal: as médias "antes" e "depois" são arredondadas cada uma por conta própria,
        # e a diferença inteira podia não bater com a conta que o leitor faz
        t[f"{chave}_teste_dif"] = sinal(c["diferenca_ano_tipico"], 1)
        t[f"{chave}_teste_ic_min"] = sinal(c["ic95_min"], 0)
        t[f"{chave}_teste_ic_max"] = sinal(c["ic95_max"], 0)
        t[f"{chave}_teste_p"] = valor_p(c["valor_p_permutacao"])
    t["sorteios"] = br(SORTEIOS, 0)
    # 4 medidas testadas: com a correção de Bonferroni, cada uma precisa de valor-p abaixo de 0,05 / 4
    limite = 0.05 / len(COMPARACOES)
    p30 = comp.loc[comp["medida"] == "dias_30", "valor_p_permutacao"].iloc[0]
    t["n_testes"] = len(COMPARACOES)
    t["limite_bonferroni"] = br(limite, 4)
    t["d30_bonferroni"] = (f"passa também na correção para {len(COMPARACOES)} testes (limite {br(limite, 4)})"
                           if p30 < limite else
                           f"não passa na correção para {len(COMPARACOES)} testes (limite {br(limite, 4)})")
    passam = comp[comp["valor_p_permutacao"] < 0.05]["medida"].tolist()
    t["passam_5"] = ("só a dos dias de 30 °C passa" if passam == ["dias_30"]
                     else f"{len(passam)} passam")
    t["tend_med_frase"] = ("subiu" if tmed["ic95_min"] > 0 else "não mudou de forma clara")
    conclusoes = [
        f"Temperatura máxima: na estação {t['estacao']} ({t['estacao_nome']}, a {t['estacao_dist']} km "
        f"de Campinas), a média das temperaturas máximas subiu {t['tend_max']} °C por década de "
        f"{t['periodo']} (regressão linear com {t['n_anos_tendencia']} anos; intervalo de 95%: "
        f"{t['tend_max_ic_min']} a {t['tend_max_ic_max']} °C; valor-p {t['tend_max_p']}). "
        f"Os 3 anos mais quentes da série foram {t['anos_quentes']}.",
        f"A estação de {t['estacao2_nome']} ({t['estacao2_dist']} km) mostra a mesma direção: "
        f"{t['tend_max2']} °C por década nas máximas (95%: {t['tend_max2_ic_min']} a "
        f"{t['tend_max2_ic_max']}). A temperatura média {t['tend_med_frase']} ({t['tend_med']} °C por "
        f"década; 95%: {t['tend_med_ic_min']} a {t['tend_med_ic_max']}) e a média das mínimas não subiu "
        f"({t['tend_min']} °C por década; 95%: {t['tend_min_ic_min']} a {t['tend_min_ic_max']}).",
        f"Um ano típico de 2017 a 2025 teve {t['d30_depois']} dias com máxima de 30 °C ou mais, "
        f"contra {t['d30_antes']} em 2008 a 2016 ({t['d30_teste_dif']} dias; intervalo bootstrap de "
        f"95%: {t['d30_teste_ic_min']} a {t['d30_teste_ic_max']}; teste de permutação por ano: valor-p "
        f"{t['d30_teste_p']}). Testei {t['n_testes']} medidas, e {t['passam_5']} a 5%; "
        f"essa diferença {t['d30_bonferroni']}. O número combina com a subida das máximas, "
        f"sem ser uma prova à parte. "
        f"Os dias de 34 °C ou mais foram de {t['d34_antes']} para "
        f"{t['d34_depois']}, mas o intervalo ({t['d34_teste_ic_min']} a {t['d34_teste_ic_max']}; "
        f"valor-p {t['d34_teste_p']}) inclui o zero: com 9 anos de cada lado, essa diferença cabe "
        f"na variação comum entre anos. Os meses que mais ganharam dias de 30 °C foram {t['meses_mais_30']} "
        f"({t['meses_mais_30_dif']} dias por mês).",
        f"O calor extremo pesa no fim do inverno e na primavera: {t['pico34']} têm mais dias de "
        f"34 °C ou mais ({t['pico34_dias']} por mês, em média), e {t['quentes_primavera']} "
        f"dias mais quentes da série caíram entre setembro e novembro. O recorde foi "
        f"{t['dia_quente_temp']} °C em {t['dia_quente']}, com umidade mínima de {t['dia_quente_umid']}%.",
        f"Umidade e chuva: os dias com umidade abaixo de 30% (nível de atenção) passaram "
        f"de {t['umid_antes']} para {t['umid_depois']} num ano típico, diferença que o teste não separa do acaso "
        f"(95%: {t['umid_teste_ic_min']} a {t['umid_teste_ic_max']} dias; valor-p {t['umid_teste_p']}). "
        f"Eles se concentram em {t['pico_umid']} "
        f"({t['pico_umid_dias']} dias por mês). A chuva de um ano típico ficou parecida "
        f"({t['chuva_antes']} mm antes, {t['chuva_depois']} mm depois; valor-p {t['chuva_teste_p']}); "
        f"{t['chuvosos']} juntam "
        f"{t['chuvosos_pct']}% dela. A maior sequência sem chuva foi de {t['seca_max']} dias, de "
        f"{t['seca_max_inicio']} a {t['seca_max_fim']} de {t['seca_max_ano']}.",
        f"Calendário de risco para planejar: calor forte em {t['risco_calor']}; ar seco em "
        f"{t['risco_seco']}; chuva forte em {t['risco_chuva']}. {t['risco_duplo']} somam calor "
        f"forte e ar seco no mesmo mês.",
    ]
    return t, conclusoes


# ---------- 5. painel ----------

def limpo(valor):
    """NaN vira null no JSON; números do numpy viram números do Python."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)) or pd.isna(valor):
        return None
    return valor.item() if hasattr(valor, "item") else valor


def registros(df, colunas):
    return [{novo: limpo(getattr(linha, velho)) for novo, velho in colunas.items()}
            for linha in df.itertuples()]


def gerar_painel(t, conclusoes, r, tend, risco, estacoes):
    anual, est = r["02_anual"], r["07_estacoes"]
    principal, segunda = ESTACOES
    series = {principal: [{"ano": int(a.ano), "anom": float(a.anomalia_maximas), "ok": bool(a.ano_ok),
                           "meses_ok": int(a.meses_ok)} for a in anual.itertuples()],
              segunda: [{"ano": int(a.ano), "anom": float(a.anomalia_maximas), "ok": True,
                         "meses_ok": int(a.meses_ok)} for a in est[est["estacao"] == segunda].itertuples()]}
    tendencia, anos_reta = {}, {}
    for codigo in ESTACOES:
        linha = tend[(tend["estacao"] == codigo) & (tend["coluna"] == "anomalia_maximas")].iloc[0]
        tendencia[codigo] = {c: float(linha[c]) for c in
                             ("inclinacao_decada", "ic95_min", "ic95_max", "intercepto", "inclinacao_ano")}
        usados = [s["ano"] for s in series[codigo] if s["ok"]]
        anos_reta[codigo] = [min(usados), max(usados)]
    dados = {
        "principal": principal, "anosTodos": ANOS,
        "nomes": {c: estacoes[c]["nome"] for c in ESTACOES},
        "cal": registros(r["03_calendario"], {"ano": "ano", "mes": "mes", "anom": "anomalia_maximas",
                                               "d30": "dias_30", "d34": "dias_34", "umid": "dias_umid_30",
                                               "chuva": "chuva_mm", "max_media": "media_das_maximas",
                                               "maior": "maior_maxima"}),
        "anual": registros(anual, {"ano": "ano", "meses_ok": "meses_ok", "anom": "anomalia_maximas",
                                   "d30": "dias_30_nos_meses_ok", "d34": "dias_34_nos_meses_ok",
                                   "maior": "maior_maxima"}),
        "estacoes": series, "tendencia": tendencia, "tendenciaAnos": anos_reta,
        "mes": [{k: limpo(v) for k, v in linha.items()} for linha in r["04_mes_a_mes"].to_dict("records")],
        "seca": registros(r["06_sequencia_seca"], {"ano": "ano", "inicio": "inicio", "fim": "fim",
                                                   "dias_seguidos": "dias_seguidos"}),
    }
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    valores["tend_max_abs"] = html.escape(t["tend_max"].lstrip("+"))
    valores["risco_duplo_minusculo"] = html.escape(t["risco_duplo"].lower())
    valores["pico34_maiusculo"] = html.escape(t["pico34"].capitalize())
    seco = risco[risco["alertas"].str.contains("ar seco")]["nome"].tolist()
    valores["risco_seco_curto"] = html.escape(f"{seco[0]} a {seco[-1]}")
    for n, c in enumerate(conclusoes, start=1):
        valores[f"achado{n}"] = html.escape(c)

    classes = {"calor": ("calor", "calor forte"), "ar seco": ("seco", "ar seco"),
               "chuva forte": ("chuva", "chuva forte")}
    itens = []
    for m in risco.itertuples():
        alertas = [a for a in classes if a in m.alertas]
        etiquetas = "".join(f'<span class="etiqueta {classes[a][0]}">{classes[a][1]}</span>' for a in alertas)             or '<span class="etiqueta calmo">sem alerta</span>'
        itens.append(f"<li><b>{html.escape(m.nome)}</b>{etiquetas}</li>")
    valores["risco_html"] = "".join(itens)
    linhas = []
    for q in r["05_dias_mais_quentes"].itertuples():
        data = f"{q.data[8:]}/{q.data[5:7]}/{q.data[:4]}"
        linhas.append(f'<tr><td class="num" data-valor="{q.posicao}">{q.posicao}</td>'
                      f'<td data-valor="{q.data}">{data}</td>'
                      f'<td class="num" data-valor="{q.temp_max}">{br(q.temp_max, 1)}</td>'
                      f'<td class="num" data-valor="{q.umid_min}">{br(q.umid_min, 0)}</td></tr>')
    valores["tabela_dias"] = "".join(linhas)
    # "</" escapado para o JSON não fechar a tag <script> por engano
    valores["dados_json"] = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    modelo = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8"))
    (PASTA / "painel.html").write_text(modelo.substitute(valores), encoding="utf-8")


def destaques(t):
    """Os 3 números principais, com texto curto que se entende sozinho."""
    return [
        {"numero": f"{t['tend_max']} °C",
         "texto": f"por década na média das máximas, perto de Campinas ({t['periodo']})"},
        {"numero": f"{t['d30_antes']} → {t['d30_depois']}",
         "texto": "dias de 30 °C ou mais num ano típico, 2008-2016 contra 2017-2025 "
                  f"(95%: {t['d30_teste_ic_min']} a {t['d30_teste_ic_max']} dias; valor-p {t['d30_teste_p']}, "
                  f"que {t['d30_bonferroni']})"},
        {"numero": t["risco_duplo"],
         "texto": "meses em que calor forte e ar seco caem juntos"},
    ]


def atualizar_readme(conclusoes):
    """Troca o bloco de conclusões do README pelos números desta rodada."""
    readme = PASTA / "README.md"
    if not readme.exists():
        return
    texto = readme.read_text(encoding="utf-8")
    inicio, fim = "<!-- CONCLUSOES:INICIO -->", "<!-- CONCLUSOES:FIM -->"
    if inicio not in texto or fim not in texto:
        return
    bloco = "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1))
    antes, resto = texto.split(inicio, 1)
    depois = resto.split(fim, 1)[1]
    readme.write_text(f"{antes}{inicio}\n{bloco}\n{fim}{depois}", encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    con, estacoes = carregar_banco()
    r = rodar_consultas(con)
    con.close()

    tend = calcular_tendencias(r)
    print(f"\nTendência (regressão linear, por década)\n{tend.drop(columns=['intercepto', 'inclinacao_ano']).to_string(index=False)}")
    risco = calendario_risco(r["04_mes_a_mes"])
    print(f"\nCalendário de risco\n{risco.to_string(index=False)}")
    comp = comparar_periodos(r["03_calendario"])
    print(f"\nAntes x depois (ano típico, permutação e bootstrap por ano)\n{comp.to_string(index=False)}")

    grafico_anomalia(r["02_anual"], tend)
    grafico_calendario(r["03_calendario"])
    grafico_antes_depois(r["04_mes_a_mes"], "dias_30",
                         "Dias com máxima de 30 °C ou mais, por mês (média de cada período)",
                         "dias por mês", "dias_30_por_mes.png")
    grafico_antes_depois(r["04_mes_a_mes"], "dias_umid_30",
                         "Dias com umidade mínima abaixo de 30%, por mês (média de cada período)",
                         "dias por mês", "umidade_por_mes.png")
    grafico_chuva(r["04_mes_a_mes"])
    grafico_estacoes(r["07_estacoes"])

    t, conclusoes = calcular_numeros(r, tend, risco, estacoes, comp)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "destaques": destaques(t), "conclusoes": conclusoes},
                   ensure_ascii=False, indent=2),
        encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n", encoding="utf-8")
    atualizar_readme(conclusoes)
    if (PASTA / "painel_modelo.html").exists():
        gerar_painel(t, conclusoes, r, tend, risco, estacoes)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
