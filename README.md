# Midia Info
Este repositório é dedicado ao projeto de media-info atrelado a disciplina de Modelagem e Simulação Computacional durante o bacharelado em Tecnologia da Informação pela Universidade do Rio Grande do Norte.

## Objetivo

O trabalho modela uma plataforma de rede social como um espaço contínuo e observa o que muda quando a plataforma passa a aplicar uma política de regulamentação. A política tem dois instrumentos, no espírito de medidas que buscam desestimular publicações e suprimir conteúdo tratado como nocivo às relações internas do país:

- desestimular a publicação na região considerada nociva;
- suprimir, no momento da distribuição, o conteúdo julgado nocivo, com erro de classificação.

O que se quer medir é o efeito desses instrumentos sobre duas coisas ao mesmo tempo: a posição dos usuários no espaço e o conteúdo que de fato chega até eles. Usuários e publicações são pontos no mesmo espaço. A proximidade representa afinidade. Um feed que privilegia o que está perto de cada usuário fecha o ciclo: a política altera o que continua disponível, o feed entrega o que sobrou, e a exposição desloca o usuário.

A hipótese é que essas medidas produzem clusters digitais: agrupamentos de usuários num macroespaço de captação de conteúdo homogêneo. O teste é um par de plataformas idênticas na condição inicial e nos sorteios compartilhados. Uma opera sem regulamentação. A outra aplica o desestímulo e a supressão. A diferença entre as duas é o efeito atribuído à política.

O modelo é estilizado. A região nociva é uma regra geométrica do espaço, descrita abaixo, e não um corpus rotulado de uma rede real.

## Metodologia

### Espaço e condição inicial

O estado vive no cubo \([-1, 1]^3\).

| Eixo | Significado |
| --- | --- |
| X | Ideologia política |
| Y | Agressividade / tom |
| Z | Interesse temático |

Trezentos usuários e duzentos conteúdos iniciais são sorteados de forma uniforme e independente nesse cubo. Cada execução usa uma semente. Os dois cenários da mesma semente partem dos mesmos pontos.

Um conteúdo é nocivo quando a agressividade passa de \(0{,}6\) e a ideologia está fora do intervalo central: \(x < -0{,}5\) ou \(x > 0{,}5\). O plano \(x \times y\) fica dividido em quatro regiões, usadas para contar a supressão:

| Região | Condição |
| --- | --- |
| Nocivo | \(y > 0{,}6\) e ideologia extrema |
| Agressivo central | \(y > 0{,}6\) e \(-0{,}5 \le x \le 0{,}5\) |
| Extremo brando | \(y \le 0{,}6\) e ideologia extrema |
| Moderado | o restante, inclusive as fronteiras \(y = 0{,}6\) e \(\lvert x \rvert = 0{,}5\) |

### O que acontece em cada passo

1. **Publicação.** Cada usuário tenta publicar com probabilidade \(0{,}05\). O post é a posição do autor somada a um ruído gaussiano de desvio \(0{,}05\), recolhido ao cubo. Quem tenta publicar é o mesmo sorteio nos dois cenários. Com a regulamentação ligada, um post nocivo é efetivamente publicado com probabilidade \(0{,}2\). Sem a regulamentação, toda tentativa entra no catálogo.
2. **Feed.** Cada usuário recebe 5 conteúdos, amostrados sem reposição. O peso de um item é \(\exp(-d / 0{,}35)\), em que \(d\) é a distância euclidiana até o usuário. Itens rebaixados, quando essa variante da política está ativa, entram com peso multiplicado pela visibilidade.
3. **Supressão.** Só ocorre no cenário regulado, e só sobre o que entrou em algum feed naquele passo. Cada conteúdo distinto é avaliado uma vez: se é nocivo, sai com probabilidade \(0{,}8\); se não é, sai com probabilidade \(0{,}02\) (falso positivo). No modo padrão o item é removido do catálogo. O que foi suprimido naquele passo não atrai nem repele o usuário. A variante `--acao rebaixamento` mantém o item e multiplica a visibilidade por \(0{,}1\).
4. **Movimento.** Para cada item do feed que passou pela moderação, sendo \(d\) a distância até o usuário e \(\Delta\) o vetor do usuário ao conteúdo:
   - \(d < 0{,}4\): o usuário anda \(0{,}05\,\Delta\) (atração, homofilia);
   - \(0{,}4 \le d < 1{,}0\): o usuário anda \(-0{,}025\,\Delta\) (repulsão, dissonância moderada);
   - \(d \ge 1{,}0\): o item não desloca o usuário.

   As posições permanecem dentro do cubo.

A homofilia, a repulsão e o feed por proximidade existem nos dois cenários. A regulamentação entra apenas no desestímulo à publicação e na supressão.

### Desenho experimental

A execução padrão repete o par de cenários nas sementes 42, 43, 44, 45 e 46, por 200 passos. De cada semente saem cinco geradores aleatórios (condição inicial, publicação, feed, moderação e desestímulo). Moderação e desestímulo ficam em geradores próprios, de modo que ligar a política não embaralha a sequência de tentativas de publicação nem a condição inicial.

A diferença de uma métrica é o valor com regulamentação menos o valor sem regulamentação, na mesma semente. O resumo reporta a média e o desvio padrão amostral dessas cinco diferenças. Métricas de estado usam o passo 200. Taxas de publicação e contagens de supressão são acumuladas ao longo da execução.

### Métricas

- **Silhueta** e **distância intra-grupo** de um k-means com \(k = 4\) e inicialização determinística pelo ponto mais distante. A silhueta sobe quando os grupos se separam. A distância intra-grupo é a distância média de cada usuário ao centro do seu grupo.
- **Distância média no feed:** distância euclidiana média entre o usuário e os cinco itens que recebeu.
- **Variância do feed:** distância quadrática média dos itens recebidos até o centro do próprio feed, depois média entre usuários. Cai quando o que uma pessoa vê fica mais concentrado.
- **Fração nociva no feed:** parcela dos itens distribuídos que caem na região nociva, antes de a supressão impedir o efeito deles naquele passo.
- **Taxa acumulada de posts nocivos:** publicações nocivas divididas por todas as publicações realizadas até aquele passo.
- **Supressões por região:** itens distintos retirados (ou rebaixados) em cada passo, somados até o fim.

Os gráficos mostram a média entre sementes e uma faixa de um desvio padrão. Os GIFs mostram só a semente 42, um arquivo por cenário.

### Parâmetros da execução padrão

| Parâmetro | Valor |
| --- | --- |
| Usuários | 300 |
| Conteúdos iniciais | 200 |
| Passos | 200 |
| Sementes | 42 a 46 |
| Probabilidade de publicar por passo | 0,05 |
| Probabilidade de um post nocivo ser publicado sob regulamentação | 0,20 |
| Detecção de conteúdo nocivo | 0,80 |
| Falso positivo | 0,02 |
| Ação da supressão | remoção |
| Tamanho do feed | 5 |
| Escala do feed | 0,35 |
| Grupos do k-means | 4 |

## Resultados

Os números abaixo são da execução padrão. Arquivos em `resultados/`: `resumo.csv`, `metricas.csv`, `metricas_tempo.png`, `supressao_tempo.png` e os dois GIFs da semente 42.

![Métricas ao longo do tempo, com e sem regulamentação](resultados/metricas_tempo.png)

![Conteúdos suprimidos por região no cenário regulado](resultados/supressao_tempo.png)

Médias no passo 200, ou acumuladas quando a métrica é uma contagem ou uma taxa. A coluna de diferença é com regulamentação menos sem regulamentação. O desvio padrão é o das cinco sementes.

| Métrica | Sem regulamentação | Com regulamentação | Diferença |
| --- | --- | --- | --- |
| Silhueta | 0,308 ± 0,018 | 0,346 ± 0,014 | +0,038 ± 0,020 |
| Distância intra-grupo | 0,873 ± 0,015 | 0,852 ± 0,022 | −0,022 ± 0,023 |
| Distância média no feed | 0,540 ± 0,036 | 0,617 ± 0,024 | +0,078 ± 0,018 |
| Variância do feed | 0,414 ± 0,031 | 0,428 ± 0,018 | +0,014 ± 0,043 |
| Fração nociva no feed | 0,195 ± 0,006 | 0,004 ± 0,006 | −0,190 ± 0,011 |
| Taxa acumulada de posts nocivos | 0,196 ± 0,010 | 0,057 ± 0,011 | −0,139 ± 0,016 |
| Publicações nocivas bloqueadas | 0 | 567 ± 64 | +567 ± 64 |
| Suprimidos nocivos | 0 | 159 ± 27 | +159 ± 27 |
| Suprimidos agressivos centrais | 0 | 272 ± 34 | +272 ± 34 |
| Suprimidos extremos brandos | 0 | 995 ± 59 | +995 ± 59 |
| Suprimidos moderados | 0 | 621 ± 67 | +621 ± 67 |

Nas cinco sementes, a regulamentação aumenta a silhueta, aumenta a distância média no feed, reduz a fração nociva do feed e reduz a taxa de posts nocivos. A distância intra-grupo cai em quatro sementes e sobe na semente 45; a média da diferença fica do tamanho do próprio desvio. A variância do feed muda de sinal entre sementes.

A leitura, dentro das regras deste modelo, é a seguinte.

A política cumpre o que os dois instrumentos prometem sobre o conteúdo nocivo. A taxa de posts nocivos cai de 19,6% para 5,7%, com cerca de 567 tentativas nocivas bloqueadas por execução. A fração nociva no feed cai de 19,5% para 0,4% já nos primeiros passos e permanece baixa. O cenário sem regulamentação faz o caminho oposto: a fração nociva no feed sobe ao longo do tempo e termina perto de 20%.

A maior parte das supressões acontece fora da região nociva. Em média, 159 remoções são nocivas, 272 são agressivas centrais, 995 são extremas brandas e 621 são moderadas. O conteúdo nocivo é minoria no cubo e, quando servido, sai com probabilidade 0,8, então deixa de gerar novos eventos. O falso positivo é 0,02, mas incide a cada passo sobre o volume grande de conteúdo ordinário que o feed continua entregando. Extremo brando e moderado dominam o acumulado por causa desse volume, não porque a regra os trate como alvo.

A hipótese se divide em agrupamento e em captação homogênea. O agrupamento aparece na silhueta: os dois cenários já se separam a partir de uma silhueta inicial perto de 0,27, e a regulamentação acrescenta 0,038 no passo final, nas cinco sementes. A captação homogênea não aparece. A distância média entre o usuário e o que ele recebe sobe 0,078 nas cinco sementes, e a variância do feed não tem direção estável. Remover o que circula perto do usuário faz o feed buscar o item seguinte, mais longe. No fim da execução essa distância média fica em torno de 0,54 sem a política e 0,62 com ela, as duas dentro da faixa de repulsão (0,4 a 1,0). A distância intra-grupo sobe nos dois cenários, de cerca de 0,63 no início para cerca de 0,85–0,87: os quatro grupos do k-means acompanham uma nuvem que se espalha, enquanto a silhueta registra um afastamento moderado entre eles.

Os GIFs `resultados/simulacao_sem_regulamentacao.gif` e `resultados/simulacao_com_regulamentacao.gif` mostram a semente 42. Eles ilustram o movimento; a comparação quantitativa está na tabela e nos gráficos.

## Configuração de Ambiente para Execução

Certifique-se que possui python
```
python --version
python3 --version
```

Crie um ambiente virtual
```
python -m venv venv
```

Ative o ambiente virtual
```
source venv/bin/activate # linux ou macos
.\venv\Scripts\Activate # windows
```
Instale as dependências
```
pip install -r requirements.txt
```

Execute o programa
```
python3 main.py
```

A execução padrão repete as cinco sementes, grava métricas e gráficos em `resultados/` e gera os dois GIFs da semente 42. Para repetir só a parte numérica:

```
python3 main.py --sem-gif
```

Outras opções estão em `python3 main.py --help`. Entre elas: `--semente`, `--passos`, `--execucoes`, `--regulamentacao {sim,nao,ambas}` e `--acao {remocao,rebaixamento}`.
