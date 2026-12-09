from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation


def salvar_animacao(historico_usuarios, titulo, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(projection="3d")
    num_frames = len(historico_usuarios)

    def atualizar(frame):
        ax.clear()
        ax.set_xlim([-1.1, 1.1])
        ax.set_ylim([-1.1, 1.1])
        ax.set_zlim([-1.1, 1.1])
        ax.set_title(f"{titulo} (Passo {frame}/{num_frames - 1})", fontsize=12)
        ax.set_xlabel("Eixo X (Ideologia Política)", fontsize=9)
        ax.set_ylabel("Eixo Y (Agressividade / Tom)", fontsize=9)
        ax.set_zlabel("Eixo Z (Interesse Temático)", fontsize=9)

        posicoes_atuais = historico_usuarios[frame]
        ax.scatter(
            posicoes_atuais[:, 0],
            posicoes_atuais[:, 1],
            posicoes_atuais[:, 2],
            c="royalblue",
            s=60,
            alpha=0.8,
            edgecolors="w",
        )
        ax.view_init(elev=30, azim=45)

    print(f"Gerando e salvando a animação em '{caminho}' (isso pode levar alguns segundos)...")
    anim = FuncAnimation(fig, atualizar, frames=num_frames, interval=150, repeat=False)
    try:
        anim.save(caminho, writer="pillow", fps=8)
    finally:
        plt.close(fig)
    print(f"Arquivo '{caminho.name}' gerado e salvo com sucesso.")
