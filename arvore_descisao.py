import pandas as pd
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score

engine = create_engine("postgresql+psycopg2://postgres:804050@localhost:5432/sistema_consulta_medica")

query = """
SELECT 
    clinica.bairro, 
    clinica.cidade AS clinica_cidade,
    medico.especialidade, 
    tempo.dia_semana,
    tempo.mes, 
    paciente.cidade AS cidade_paciente, 
    consulta.valor_liquido,
    CASE 
        WHEN consulta.valor_liquido >= 150 THEN 'preco alto'
        ELSE 'Preco menor'
    END AS faixa_preco 
FROM dw.fato_consulta consulta
INNER JOIN dw.dim_clinica clinica ON consulta.sk_clinica = clinica.sk_clinica
INNER JOIN dw.dim_medico medico ON consulta.sk_medico = medico.sk_medico
INNER JOIN dw.dim_tempo tempo ON consulta.sk_tempo = tempo.sk_tempo
INNER JOIN dw.dim_paciente paciente ON consulta.sk_paciente = paciente.sk_paciente
"""

dataframe = pd.read_sql(query, engine)
dataframe = dataframe.dropna()


colunas_categoricas = ['bairro', 'clinica_cidade', 'especialidade', 'cidade_paciente']
valores_reais = {col: sorted(dataframe[col].unique().tolist()) for col in colunas_categoricas}

y = dataframe['faixa_preco']
x = dataframe.drop(columns=['faixa_preco', 'valor_liquido'])
x = pd.get_dummies(x)

print("Distribuição do alvo:", y.value_counts())
print("Total de colunas numéricas em X:", x.shape[1])

x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.3, random_state=42)

print("Consultas para treino:", x_train.shape[0])
print("Consultas para teste:", x_test.shape[0])


buscarPreco = DecisionTreeClassifier(max_depth=5, min_samples_leaf=15, random_state=42)
buscarPreco.fit(x_train, y_train)


def formatar_regras_exatas(passos, valores_reais):
    estado_cat = {}
    ordem_campos = []
    limites_num = {}

    for coluna, sinal, corte in passos:
        campo_cat = None
        valor_cat = None
        for col_nome in valores_reais:
            prefixo = col_nome + "_"
            if coluna.startswith(prefixo):
                campo_cat = col_nome
                valor_cat = coluna[len(prefixo):]
                break

        if campo_cat is not None:
            if campo_cat not in estado_cat:
                estado_cat[campo_cat] = {"positivo": None, "excluidos": set()}
                ordem_campos.append(("cat", campo_cat))
            if sinal == ">":
                estado_cat[campo_cat]["positivo"] = valor_cat
            else:
                estado_cat[campo_cat]["excluidos"].add(valor_cat)
        else:
            if coluna not in limites_num:
                teto_padrao = 7 if coluna == "dia_semana" else 12
                limites_num[coluna] = [1, teto_padrao]
                ordem_campos.append(("num", coluna))
            num = int(corte)
            if sinal == "<=":
                limites_num[coluna][1] = min(limites_num[coluna][1], num)
            else:
                limites_num[coluna][0] = max(limites_num[coluna][0], num + 1)

    frases = []
    for tipo, campo in ordem_campos:
        if tipo == "cat":
            info = estado_cat[campo]
            if info["positivo"] is not None:
                frases.append(f"{campo} é {info['positivo']}")
            else:
                restantes = [v for v in valores_reais[campo] if v not in info["excluidos"]]
                if len(restantes) == 1:
                    frases.append(f"{campo} é {restantes[0]}")
                elif len(restantes) > 1:
                    lista_txt = ", ".join(restantes[:-1]) + " ou " + restantes[-1]
                    frases.append(f"{campo} é {lista_txt}")
        else:
            min_v, max_v = limites_num[campo]
            if min_v == max_v:
                frases.append(f"{campo} é {min_v}")
            else:
                frases.append(f"{campo} está entre {min_v} e {max_v}")

    return frases


def mostrar_regras(modelo, nomes_colunas, valores_reais):
    arvore = modelo.tree_
    classes = modelo.classes_
    contador = [1]

    def percorrer(no, passos):
        if arvore.feature[no] < 0:
            indice_vencedor = arvore.value[no][0].argmax()
            resultado = classes[indice_vencedor].strip()
            total = arvore.n_node_samples[no]
            certeza = (arvore.value[no][0][indice_vencedor] / arvore.value[no][0].sum()) * 100

            condicoes = formatar_regras_exatas(passos, valores_reais)
            if len(condicoes) > 1:
                frase_condicoes = ", ".join(condicoes[:-1]) + " e " + condicoes[-1]
            else:
                frase_condicoes = condicoes[0]

            print(f"Regra {contador[0]} ({total} consultas | {certeza:.1f}% de certeza):")
            print(f"  Quando {frase_condicoes}, a consulta tende a ser '{resultado}'.\n")
            contador[0] += 1
            return

        coluna = nomes_colunas[arvore.feature[no]]
        corte = arvore.threshold[no]

        percorrer(arvore.children_left[no], passos + [(coluna, "<=", corte)])
        percorrer(arvore.children_right[no], passos + [(coluna, ">", corte)])

    percorrer(0, [])


previsoes = buscarPreco.predict(x_test)
acuracia = accuracy_score(y_test, previsoes)
print(f"\nTaxa de acerto (Acurácia): {acuracia:.2%}\n")

mostrar_regras(buscarPreco, list(x.columns), valores_reais)