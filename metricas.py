import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

CHAVES_SUPRESSAO = (
    "suprimidos_nocivo",
    "suprimidos_agressivo_central",
    "suprimidos_extremo_brando",
    "suprimidos_moderado",
)

CAMPOS = [
    "semente",
    "cenario",
    "passo",
    "distancia_intra",
    "silhueta",
    "dist_media_feed",
    "variancia_feed",
    "fracao_nociva_feed",
    "taxa_posts_nocivos",
    "tentativas_publicacao",
    "publicacoes",
    "publicacoes_nocivas",
    "bloqueadas_desestimulo",
    *CHAVES_SUPRESSAO,
]

CORES_CENARIO = {
    "sem_regulamentacao": "#4C72B0",
    "com_regulamentacao": "#C44E52",
}
ROTULOS_CENARIO = {
    "sem_regulamentacao": "Sem regulamentação",
    "com_regulamentacao": "Com regulamentação",
}
CORES_REGIAO = {
    "suprimidos_nocivo": "#C44E52",
    "suprimidos_agressivo_central": "#DD8452",
    "suprimidos_extremo_brando": "#4C72B0",
    "suprimidos_moderado": "#55A868",
}
ROTULOS_REGIAO = {
    "suprimidos_nocivo": "Nocivo",
    "suprimidos_agressivo_central": "Agressivo central",
    "suprimidos_extremo_brando": "Extremo brando",
    "suprimidos_moderado": "Moderado",
}


def agrupar(pontos, k, n_iter=40):
    """k-means com inicialização determinística pelo ponto mais distante."""
    pontos = np.asarray(pontos, dtype=float)
    n = len(pontos)
    k = int(min(k, n))
    if k <= 1:
        return np.zeros(n, dtype=int), pontos.mean(axis=0, keepdims=True)

    centros = np.empty((k, pontos.shape[1]))
    dist_min = np.full(n, np.inf)
    indice = 0
    for j in range(k):
        centros[j] = pontos[indice]
        dist_min = np.minimum(dist_min, np.linalg.norm(pontos - centros[j], axis=1))
        indice = int(np.argmax(dist_min))

    rotulos = np.full(n, -1, dtype=int)
    for _ in range(n_iter):
        distancias = np.linalg.norm(pontos[:, None, :] - centros[None, :, :], axis=2)
        novos = np.argmin(distancias, axis=1)
        if np.array_equal(novos, rotulos):
            break
        rotulos = novos
        _atualizar_centros(pontos, rotulos, centros, k)

    distancias = np.linalg.norm(pontos[:, None, :] - centros[None, :, :], axis=2)
    rotulos = np.argmin(distancias, axis=1)
    _atualizar_centros(pontos, rotulos, centros, k)
    return rotulos, centros


def _atualizar_centros(pontos, rotulos, centros, k):
    for j in range(k):
        mascara = rotulos == j
        if np.any(mascara):
            centros[j] = pontos[mascara].mean(axis=0)


def distancia_intra(pontos, rotulos, centros):
    return float(np.linalg.norm(pontos - centros[rotulos], axis=1).mean())


def silhueta(pontos, rotulos):
    n = len(pontos)
    classes, contagens = np.unique(rotulos, return_counts=True)
    if len(classes) < 2 or n < 2:
        return 0.0

    dist = np.linalg.norm(pontos[:, None, :] - pontos[None, :, :], axis=2)
    a = np.zeros(n)
    b = np.full(n, np.inf)
    solteiro = np.zeros(n, dtype=bool)

    for classe, contagem in zip(classes, contagens):
        mascara = rotulos == classe
        soma = dist[:, mascara].sum(axis=1)
        if contagem == 1:
            solteiro[mascara] = True
        else:
            a[mascara] = soma[mascara] / (contagem - 1)
        externos = ~mascara
        if np.any(externos):
            b[externos] = np.minimum(b[externos], soma[externos] / contagem)

    denominador = np.maximum(a, b)
    valor = np.zeros(n)
    valido = (~solteiro) & np.isfinite(b) & (denominador > 0)
    valor[valido] = (b[valido] - a[valido]) / denominador[valido]
    return float(valor.mean())


def salvar_csv(linhas, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({campo: _formatar(linha[campo]) for campo in CAMPOS})


def salvar_resumo(linhas, caminho):
    grupos = _por_execucao(linhas)
    sementes = sorted({semente for semente, _ in grupos})
    especificacoes = _especificacoes_resumo()
    registros = []

    for nome, extrator, inteiro in especificacoes:
        sem, com, diferencas = [], [], []
        for semente in sementes:
            valor_sem = _aplicar(extrator, grupos.get((semente, "sem_regulamentacao")))
            valor_com = _aplicar(extrator, grupos.get((semente, "com_regulamentacao")))
            if valor_sem is not None:
                sem.append(valor_sem)
            if valor_com is not None:
                com.append(valor_com)
            if valor_sem is not None and valor_com is not None and np.isfinite(valor_sem) and np.isfinite(valor_com):
                diferencas.append(valor_com - valor_sem)
        media_sem, dp_sem = _media_dp(sem)
        media_com, dp_com = _media_dp(com)
        media_dif, dp_dif = _media_dp(diferencas)
        registros.append({
            "metrica": nome,
            "media_sem": media_sem,
            "dp_sem": dp_sem,
            "media_com": media_com,
            "dp_com": dp_com,
            "media_diferenca": media_dif,
            "dp_diferenca": dp_dif,
            "inteiro": inteiro,
        })

    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    campos = ["metrica", "media_sem", "dp_sem", "media_com", "dp_com", "media_diferenca", "dp_diferenca"]
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos)
        escritor.writeheader()
        for registro in registros:
            escritor.writerow({campo: _formatar(registro[campo]) for campo in campos})

    print()
    print(f"Diferença final (com − sem regulamentação), {len(sementes)} sementes")
    for registro in registros:
        print(
            f"{registro['metrica']:<44} "
            f"sem {_fmt_num(registro['media_sem'], registro['inteiro'])} ± {_fmt_num(registro['dp_sem'], registro['inteiro'])} | "
            f"com {_fmt_num(registro['media_com'], registro['inteiro'])} ± {_fmt_num(registro['dp_com'], registro['inteiro'])} | "
            f"diferença {_fmt_num(registro['media_diferenca'], registro['inteiro'])} ± {_fmt_num(registro['dp_diferenca'], registro['inteiro'])}"
        )
    print()
    return registros


def plotar_metricas(linhas, caminho, subtitulo):
    derivadas = _com_acumulados(linhas)
    paineis = [
        ("silhueta", "Silhueta"),
        ("distancia_intra", "Distância intra-grupo"),
        ("dist_media_feed", "Distância média no feed"),
        ("variancia_feed", "Variância do feed"),
        ("fracao_nociva_feed", "Fração nociva no feed"),
        ("taxa_acumulada", "Taxa acumulada de posts nocivos"),
    ]
    fig, eixos = plt.subplots(3, 2, figsize=(12, 9), sharex=True)
    for eixo, (chave, rotulo) in zip(eixos.ravel(), paineis):
        for cenario in ("sem_regulamentacao", "com_regulamentacao"):
            passos, media, dp = _series(derivadas, cenario, chave)
            if len(passos) == 0:
                continue
            eixo.plot(passos, media, color=CORES_CENARIO[cenario], label=ROTULOS_CENARIO[cenario])
            eixo.fill_between(passos, media - dp, media + dp, color=CORES_CENARIO[cenario], alpha=0.18)
        eixo.set_title(rotulo)
        eixo.set_xlabel("Passo")
        eixo.grid(True, alpha=0.3)

    fig.suptitle(subtitulo, fontsize=13)
    handles, labels = eixos.ravel()[0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02), frameon=False)
    fig.tight_layout()
    _salvar_figura(fig, caminho)


def plotar_supressao(linhas, caminho, subtitulo):
    derivadas = _com_acumulados(linhas)
    cenario = "com_regulamentacao"
    if not any(linha["cenario"] == cenario for linha in derivadas):
        return

    fig, eixo = plt.subplots(figsize=(8, 5))
    for chave in CHAVES_SUPRESSAO:
        passos, media, dp = _series(derivadas, cenario, f"{chave}_acumulado")
        if len(passos) == 0:
            continue
        eixo.plot(passos, media, color=CORES_REGIAO[chave], label=ROTULOS_REGIAO[chave])
        eixo.fill_between(
            passos,
            np.maximum(media - dp, 0),
            media + dp,
            color=CORES_REGIAO[chave],
            alpha=0.15,
        )
    eixo.set_title("Conteúdos suprimidos por região, com regulamentação")
    eixo.set_xlabel("Passo")
    eixo.set_ylabel("Total acumulado")
    eixo.grid(True, alpha=0.3)
    eixo.legend(frameon=False)
    fig.suptitle(subtitulo, fontsize=12)
    fig.tight_layout()
    _salvar_figura(fig, caminho)


def _salvar_figura(fig, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=120, bbox_inches="tight")
    plt.close(fig)


def _por_execucao(linhas):
    grupos = {}
    for linha in linhas:
        grupos.setdefault((linha["semente"], linha["cenario"]), []).append(linha)
    for serie in grupos.values():
        serie.sort(key=lambda linha: linha["passo"])
    return grupos


def _com_acumulados(linhas):
    grupos = {}
    for indice, linha in enumerate(linhas):
        grupos.setdefault((linha["semente"], linha["cenario"]), []).append(indice)

    derivadas = []
    for indices in grupos.values():
        indices = sorted(indices, key=lambda indice: linhas[indice]["passo"])
        pubs = 0
        nocivas = 0
        suprimidos = {chave: 0 for chave in CHAVES_SUPRESSAO}
        for indice in indices:
            linha = linhas[indice]
            pubs += linha["publicacoes"]
            nocivas += linha["publicacoes_nocivas"]
            nova = dict(linha)
            nova["taxa_acumulada"] = nocivas / pubs if pubs else float("nan")
            for chave in CHAVES_SUPRESSAO:
                suprimidos[chave] += linha[chave]
                nova[f"{chave}_acumulado"] = suprimidos[chave]
            derivadas.append(nova)
    return derivadas


def _series(linhas, cenario, chave):
    por_passo = {}
    for linha in linhas:
        if linha["cenario"] != cenario:
            continue
        valor = linha[chave]
        if isinstance(valor, float) and not np.isfinite(valor):
            continue
        por_passo.setdefault(linha["passo"], []).append(float(valor))
    passos = sorted(por_passo)
    medias = []
    dps = []
    for passo in passos:
        valores = por_passo[passo]
        medias.append(float(np.mean(valores)))
        dps.append(float(np.std(valores, ddof=1)) if len(valores) > 1 else 0.0)
    return np.array(passos), np.array(medias), np.array(dps)


def _especificacoes_resumo():
    return [
        ("Silhueta no passo final", lambda serie: serie[-1]["silhueta"], False),
        ("Distância intra-grupo no passo final", lambda serie: serie[-1]["distancia_intra"], False),
        ("Distância média no feed no passo final", lambda serie: serie[-1]["dist_media_feed"], False),
        ("Variância do feed no passo final", lambda serie: serie[-1]["variancia_feed"], False),
        ("Fração nociva no feed no passo final", lambda serie: serie[-1]["fracao_nociva_feed"], False),
        ("Taxa acumulada de posts nocivos", _taxa_acumulada, False),
        ("Publicações nocivas bloqueadas", lambda serie: float(sum(linha["bloqueadas_desestimulo"] for linha in serie)), True),
        ("Suprimidos na região nociva", lambda serie: float(sum(linha["suprimidos_nocivo"] for linha in serie)), True),
        ("Suprimidos agressivos centrais", lambda serie: float(sum(linha["suprimidos_agressivo_central"] for linha in serie)), True),
        ("Suprimidos extremos brandos", lambda serie: float(sum(linha["suprimidos_extremo_brando"] for linha in serie)), True),
        ("Suprimidos moderados", lambda serie: float(sum(linha["suprimidos_moderado"] for linha in serie)), True),
    ]


def _taxa_acumulada(serie):
    pubs = sum(linha["publicacoes"] for linha in serie)
    if pubs == 0:
        return float("nan")
    nocivas = sum(linha["publicacoes_nocivas"] for linha in serie)
    return nocivas / pubs


def _aplicar(extrator, serie):
    if serie is None:
        return None
    return extrator(serie)


def _media_dp(valores):
    arr = np.array([valor for valor in valores if valor is not None and np.isfinite(valor)], dtype=float)
    if len(arr) == 0:
        return float("nan"), float("nan")
    media = float(arr.mean())
    dp = float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
    return media, dp


def _formatar(valor):
    if isinstance(valor, float):
        if not np.isfinite(valor):
            return ""
        return f"{valor:.6f}"
    return valor


def _fmt_num(valor, inteiro):
    if valor is None or not np.isfinite(valor):
        return "—"
    if inteiro:
        return f"{valor:.1f}"
    return f"{valor:.4f}"
