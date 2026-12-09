import numpy as np

from metricas import CHAVES_SUPRESSAO, agrupar, distancia_intra, silhueta

# Espaço [-1, 1]. X: ideologia. Y: agressividade. Z: interesse temático.
LIMIAR_AGRESSIVIDADE = 0.6
LIMIAR_EXTREMO = 0.5
RAIO_ATRACAO = 0.4
RAIO_REPULSAO = 1.0
TAXA_APRENDIZADO = 0.05

PADRAO = {
    "num_usuarios": 300,
    "num_conteudos": 200,
    "max_steps": 200,
    "prob_deteccao": 0.8,
    "prob_falso_positivo": 0.02,
    "acao": "remocao",
    "fator_rebaixamento": 0.1,
    "prob_publicacao": 0.05,
    "prob_publicar_nocivo": 0.2,
    "tamanho_feed": 5,
    "escala_feed": 0.35,
    "ruido_publicacao": 0.05,
    "k_clusters": 4,
}

REGIAO_PARA_CHAVE = {
    "nocivo": "suprimidos_nocivo",
    "agressivo_central": "suprimidos_agressivo_central",
    "extremo_brando": "suprimidos_extremo_brando",
    "moderado": "suprimidos_moderado",
}


def conteudo_nocivo(conteudos):
    """Nocivo: agressividade alta e ideologia fora do intervalo central."""
    conteudos = np.atleast_2d(conteudos)
    x = conteudos[:, 0]
    y = conteudos[:, 1]
    extremo = (x < -LIMIAR_EXTREMO) | (x > LIMIAR_EXTREMO)
    return (y > LIMIAR_AGRESSIVIDADE) & extremo


def classificar_regiao(conteudos):
    conteudos = np.atleast_2d(conteudos)
    x = conteudos[:, 0]
    y = conteudos[:, 1]
    extremo = (x < -LIMIAR_EXTREMO) | (x > LIMIAR_EXTREMO)
    agressivo = y > LIMIAR_AGRESSIVIDADE
    rotulos = np.full(len(conteudos), "moderado", dtype=object)
    rotulos[extremo & ~agressivo] = "extremo_brando"
    rotulos[~extremo & agressivo] = "agressivo_central"
    rotulos[extremo & agressivo] = "nocivo"
    return rotulos


def amostrar_feed(usuarios, conteudos, visibilidade, rng, tamanho, escala):
    """Amostra sem reposição com peso exponencial na proximidade (Efraimidis–Spirakis)."""
    dist = np.linalg.norm(usuarios[:, None, :] - conteudos[None, :, :], axis=2)
    pesos = np.exp(-dist / escala) * visibilidade[None, :]
    pesos = np.maximum(pesos, 1e-12)
    n_itens = conteudos.shape[0]
    k = min(tamanho, n_itens)
    if k == n_itens:
        return np.tile(np.arange(n_itens), (len(usuarios), 1))

    uniforme = rng.random(pesos.shape)
    np.clip(uniforme, 1e-12, 1 - 1e-12, out=uniforme)
    chaves = np.log(uniforme) / pesos
    return np.argpartition(-chaves, k - 1, axis=1)[:, :k]


def atualizar_usuarios(usuarios, vistos, bloqueado):
    delta = vistos - usuarios[:, None, :]
    dist = np.linalg.norm(delta, axis=2)
    aplicar = ~bloqueado
    atrai = aplicar & (dist < RAIO_ATRACAO)
    repele = aplicar & (dist >= RAIO_ATRACAO) & (dist < RAIO_REPULSAO)
    movimento = (TAXA_APRENDIZADO * delta * atrai[..., None]).sum(axis=1)
    movimento -= ((TAXA_APRENDIZADO / 2) * delta * repele[..., None]).sum(axis=1)
    return np.clip(usuarios + movimento, -1.0, 1.0)


class SimuladorRedeSocial:
    def __init__(self, num_usuarios=300, num_conteudos=200, max_steps=200,
                 regulamentacao=True, seed=42, prob_deteccao=0.8,
                 prob_falso_positivo=0.02, acao="remocao", fator_rebaixamento=0.1,
                 prob_publicacao=0.05, prob_publicar_nocivo=0.2, tamanho_feed=5,
                 escala_feed=0.35, ruido_publicacao=0.05, k_clusters=4):
        if acao not in ("remocao", "rebaixamento"):
            raise ValueError("acao deve ser 'remocao' ou 'rebaixamento'")
        if tamanho_feed < 1:
            raise ValueError("tamanho_feed deve ser positivo")

        self.num_usuarios = num_usuarios
        self.num_conteudos = num_conteudos
        self.max_steps = max_steps
        self.regulamentacao = regulamentacao
        self.seed = seed
        self.prob_deteccao = prob_deteccao
        self.prob_falso_positivo = prob_falso_positivo
        self.acao = acao
        self.fator_rebaixamento = fator_rebaixamento
        self.prob_publicacao = prob_publicacao
        self.prob_publicar_nocivo = prob_publicar_nocivo
        self.tamanho_feed = tamanho_feed
        self.escala_feed = escala_feed
        self.ruido_publicacao = ruido_publicacao
        self.k_clusters = k_clusters

        # Publicação, feed e moderação têm geradores próprios, derivados da mesma semente.
        # O desestímulo e a supressão não deslocam quem tenta publicar nem a condição inicial.
        partes = np.random.SeedSequence(seed).spawn(5)
        (self.rng_inicial, self.rng_publicacao, self.rng_feed,
         self.rng_moderacao, self.rng_desestimulo) = (np.random.default_rng(parte) for parte in partes)

        self.usuarios = self.rng_inicial.uniform(-1.0, 1.0, (num_usuarios, 3))
        self.conteudos = self.rng_inicial.uniform(-1.0, 1.0, (num_conteudos, 3))
        self.visibilidade = np.ones(num_conteudos)
        self.ativo = np.ones(num_conteudos, dtype=bool)

    def executar(self, guardar_historico=False):
        historico = [self.usuarios.copy()] if guardar_historico else None
        linhas = [self._registrar(0, _publicacao_vazia(), _feed_vazio(), _supressao_vazia())]

        for passo in range(1, self.max_steps + 1):
            publicacao = self._publicar()
            vistos, bloqueado, feed, supressao = self._distribuir()
            if vistos is not None:
                self.usuarios = atualizar_usuarios(self.usuarios, vistos, bloqueado)
            if historico is not None:
                historico.append(self.usuarios.copy())
            linhas.append(self._registrar(passo, publicacao, feed, supressao))

        return {"historico_usuarios": historico, "metricas": linhas}

    def _publicar(self):
        n = self.num_usuarios
        tenta = self.rng_publicacao.random(n) < self.prob_publicacao
        ruido = self.rng_publicacao.normal(0.0, self.ruido_publicacao, size=(n, 3))
        propostas = np.clip(self.usuarios + ruido, -1.0, 1.0)
        nocivas = conteudo_nocivo(propostas)

        if self.regulamentacao:
            sorteio = self.rng_desestimulo.random(n)
            bloqueadas = tenta & nocivas & (sorteio >= self.prob_publicar_nocivo)
        else:
            bloqueadas = np.zeros(n, dtype=bool)

        publica = tenta & ~bloqueadas
        if np.any(publica):
            novos = propostas[publica]
            self.conteudos = np.vstack([self.conteudos, novos])
            self.visibilidade = np.concatenate([self.visibilidade, np.ones(novos.shape[0])])
            self.ativo = np.concatenate([self.ativo, np.ones(novos.shape[0], dtype=bool)])

        return {
            "tentativas_publicacao": int(tenta.sum()),
            "publicacoes": int(publica.sum()),
            "publicacoes_nocivas": int((publica & nocivas).sum()),
            "bloqueadas_desestimulo": int(bloqueadas.sum()),
        }

    def _distribuir(self):
        ativos = np.flatnonzero(self.ativo)
        if len(ativos) == 0:
            return None, None, _feed_vazio(), _supressao_vazia()

        locais = amostrar_feed(
            self.usuarios,
            self.conteudos[ativos],
            self.visibilidade[ativos],
            self.rng_feed,
            self.tamanho_feed,
            self.escala_feed,
        )
        indices = ativos[locais]
        bloqueado, supressao = self._suprimir(indices)
        vistos = self.conteudos[indices]

        centro = vistos.mean(axis=1, keepdims=True)
        variancia = float(((vistos - centro) ** 2).sum(axis=2).mean())
        dist = np.linalg.norm(vistos - self.usuarios[:, None, :], axis=2)
        feed = {
            "dist_media_feed": float(dist.mean()),
            "variancia_feed": variancia,
            "fracao_nociva_feed": float(conteudo_nocivo(vistos.reshape(-1, 3)).mean()),
        }
        return vistos, bloqueado, feed, supressao

    def _suprimir(self, indices):
        contagem = _supressao_vazia()
        if not self.regulamentacao:
            return np.zeros(indices.shape, dtype=bool), contagem

        servidos, inverso = np.unique(indices, return_inverse=True)
        nocivo = conteudo_nocivo(self.conteudos[servidos])
        sorteio = self.rng_moderacao.random(len(servidos))
        flag = np.where(nocivo, sorteio < self.prob_deteccao, sorteio < self.prob_falso_positivo)

        alvos = servidos[flag]
        for rotulo in classificar_regiao(self.conteudos[alvos]):
            contagem[REGIAO_PARA_CHAVE[rotulo]] += 1

        if self.acao == "remocao":
            self.ativo[alvos] = False
        else:
            self.visibilidade[alvos] = np.maximum(
                self.visibilidade[alvos] * self.fator_rebaixamento,
                1e-8,
            )

        bloqueado = flag[inverso].reshape(indices.shape)
        return bloqueado, contagem

    def _registrar(self, passo, publicacao, feed, supressao):
        rotulos, centros = agrupar(self.usuarios, self.k_clusters)
        pubs = publicacao["publicacoes"]
        linha = {
            "passo": passo,
            "distancia_intra": distancia_intra(self.usuarios, rotulos, centros),
            "silhueta": silhueta(self.usuarios, rotulos),
            "taxa_posts_nocivos": publicacao["publicacoes_nocivas"] / pubs if pubs else float("nan"),
        }
        linha.update(publicacao)
        linha.update(feed)
        linha.update(supressao)
        return linha


def _publicacao_vazia():
    return {
        "tentativas_publicacao": 0,
        "publicacoes": 0,
        "publicacoes_nocivas": 0,
        "bloqueadas_desestimulo": 0,
    }


def _feed_vazio():
    return {
        "dist_media_feed": float("nan"),
        "variancia_feed": float("nan"),
        "fracao_nociva_feed": float("nan"),
    }


def _supressao_vazia():
    return {chave: 0 for chave in CHAVES_SUPRESSAO}
