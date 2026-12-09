import argparse
import json
from pathlib import Path

from animacao import salvar_animacao
from metricas import plotar_metricas, plotar_supressao, salvar_csv, salvar_resumo
from simulacao import (
    LIMIAR_AGRESSIVIDADE,
    LIMIAR_EXTREMO,
    PADRAO,
    RAIO_ATRACAO,
    RAIO_REPULSAO,
    TAXA_APRENDIZADO,
    SimuladorRedeSocial,
)


def main():
    args = _argumentos()
    _validar(args)

    politicas = _politicas(args.regulamentacao)
    sementes = [args.semente + i for i in range(args.execucoes)]
    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    print(
        f"Rodando {_contagem(len(sementes), 'semente', 'sementes')} × "
        f"{_contagem(len(politicas), 'cenário', 'cenários')}, "
        f"{args.passos} passos."
    )

    linhas = []
    for semente in sementes:
        for regulamentacao in politicas:
            rotulo = "com regulamentação" if regulamentacao else "sem regulamentação"
            print(f"Semente {semente}: {rotulo}", flush=True)
            guardar = args.gif and semente == sementes[0]
            simulador = _construir(args, regulamentacao, semente)
            resultado = simulador.executar(guardar_historico=guardar)
            for metrica in resultado["metricas"]:
                linhas.append({
                    "semente": semente,
                    "cenario": _nome_cenario(regulamentacao),
                    **metrica,
                })
            if resultado["historico_usuarios"] is not None:
                titulo = (
                    "Simulação 3D: Com regulamentação"
                    if regulamentacao
                    else "Simulação 3D: Sem regulamentação"
                )
                arquivo = (
                    "simulacao_com_regulamentacao.gif"
                    if regulamentacao
                    else "simulacao_sem_regulamentacao.gif"
                )
                salvar_animacao(resultado["historico_usuarios"], titulo, saida / arquivo)

    subtitulo = _subtitulo(sementes, args.passos)
    salvar_csv(linhas, saida / "metricas.csv")
    plotar_metricas(linhas, saida / "metricas_tempo.png", subtitulo)
    plotar_supressao(linhas, saida / "supressao_tempo.png", subtitulo)
    if args.regulamentacao == "ambas":
        salvar_resumo(linhas, saida / "resumo.csv")
    _salvar_parametros(args, sementes, saida / "parametros.json")

    print(f"Métricas em {saida / 'metricas.csv'}")
    print(f"Gráficos em {saida / 'metricas_tempo.png'}")
    if any(linha["cenario"] == "com_regulamentacao" for linha in linhas):
        print(f"Supressão em {saida / 'supressao_tempo.png'}")
    if args.regulamentacao == "ambas":
        print(f"Resumo em {saida / 'resumo.csv'}")


def _argumentos():
    parser = argparse.ArgumentParser(
        description="Simula o efeito da regulamentação das redes sociais sobre clusters e distribuição de conteúdo."
    )
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--passos", type=int, default=PADRAO["max_steps"])
    parser.add_argument("--usuarios", type=int, default=PADRAO["num_usuarios"])
    parser.add_argument("--conteudos", type=int, default=PADRAO["num_conteudos"])
    parser.add_argument("--execucoes", type=int, default=5,
                        help="Quantidade de sementes consecutivas a partir de --semente")
    parser.add_argument("--regulamentacao", choices=["sim", "nao", "ambas"], default="ambas")
    parser.add_argument("--acao", choices=["remocao", "rebaixamento"], default=PADRAO["acao"])
    parser.add_argument("--prob-deteccao", type=float, default=PADRAO["prob_deteccao"])
    parser.add_argument("--prob-falso-positivo", type=float, default=PADRAO["prob_falso_positivo"])
    parser.add_argument("--prob-publicacao", type=float, default=PADRAO["prob_publicacao"])
    parser.add_argument("--prob-publicar-nocivo", type=float, default=PADRAO["prob_publicar_nocivo"],
                        help="Chance de um post nocivo ainda ser publicado quando a regulamentação está ligada")
    parser.add_argument("--gif", dest="gif", action="store_true", default=True)
    parser.add_argument("--sem-gif", dest="gif", action="store_false")
    parser.add_argument("--saida", default="resultados")
    return parser.parse_args()


def _validar(args):
    if args.passos < 1:
        raise SystemExit("--passos deve ser pelo menos 1.")
    if args.execucoes < 1:
        raise SystemExit("--execucoes deve ser pelo menos 1.")
    if args.usuarios < 2:
        raise SystemExit("--usuarios deve ser pelo menos 2.")
    if args.conteudos < 1:
        raise SystemExit("--conteudos deve ser pelo menos 1.")
    for nome in ("prob_deteccao", "prob_falso_positivo", "prob_publicacao", "prob_publicar_nocivo"):
        valor = getattr(args, nome)
        if not 0.0 <= valor <= 1.0:
            opcao = "--" + nome.replace("_", "-")
            raise SystemExit(f"{opcao} deve estar entre 0 e 1.")


def _politicas(modo):
    if modo == "sim":
        return [True]
    if modo == "nao":
        return [False]
    return [False, True]


def _construir(args, regulamentacao, semente):
    return SimuladorRedeSocial(
        num_usuarios=args.usuarios,
        num_conteudos=args.conteudos,
        max_steps=args.passos,
        regulamentacao=regulamentacao,
        seed=semente,
        prob_deteccao=args.prob_deteccao,
        prob_falso_positivo=args.prob_falso_positivo,
        acao=args.acao,
        fator_rebaixamento=PADRAO["fator_rebaixamento"],
        prob_publicacao=args.prob_publicacao,
        prob_publicar_nocivo=args.prob_publicar_nocivo,
        tamanho_feed=PADRAO["tamanho_feed"],
        escala_feed=PADRAO["escala_feed"],
        ruido_publicacao=PADRAO["ruido_publicacao"],
        k_clusters=PADRAO["k_clusters"],
    )


def _contagem(n, singular, plural):
    if n == 1:
        return f"1 {singular}"
    return f"{n} {plural}"


def _nome_cenario(regulamentacao):
    return "com_regulamentacao" if regulamentacao else "sem_regulamentacao"


def _subtitulo(sementes, passos):
    if len(sementes) == 1:
        return f"1 execução, semente {sementes[0]}, {passos} passos"
    return f"{len(sementes)} execuções, sementes {sementes[0]} a {sementes[-1]}, {passos} passos"


def _salvar_parametros(args, sementes, caminho):
    registro = {
        "semente_inicial": args.semente,
        "sementes": sementes,
        "execucoes": args.execucoes,
        "regulamentacao": args.regulamentacao,
        "num_usuarios": args.usuarios,
        "num_conteudos": args.conteudos,
        "max_steps": args.passos,
        "acao": args.acao,
        "prob_deteccao": args.prob_deteccao,
        "prob_falso_positivo": args.prob_falso_positivo,
        "prob_publicacao": args.prob_publicacao,
        "prob_publicar_nocivo": args.prob_publicar_nocivo,
        "fator_rebaixamento": PADRAO["fator_rebaixamento"],
        "tamanho_feed": PADRAO["tamanho_feed"],
        "escala_feed": PADRAO["escala_feed"],
        "ruido_publicacao": PADRAO["ruido_publicacao"],
        "k_clusters": PADRAO["k_clusters"],
        "raio_atracao": RAIO_ATRACAO,
        "raio_repulsao": RAIO_REPULSAO,
        "taxa_aprendizado": TAXA_APRENDIZADO,
        "limiar_agressividade": LIMIAR_AGRESSIVIDADE,
        "limiar_extremo": LIMIAR_EXTREMO,
        "gif": args.gif,
    }
    caminho.write_text(json.dumps(registro, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
