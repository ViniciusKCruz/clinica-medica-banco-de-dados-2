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

alvo = dataframe['faixa_preco']
delimitador = dataframe.drop(columns=['faixa_preco', 'valor_liquido'])
x = pd.get_dummies(delimitador)

print("Distribuição do alvo:", alvo.value_counts())
print("Total de colunas numéricas em X:", x.shape[1])

delimitador_train, delimitador_test, alvo_train, alvo_test = train_test_split(x, alvo, test_size=0.3, random_state=42)

print("Consultas para treino:", delimitador_train.shape[0])
print("Consultas para teste:", delimitador_test.shape[0])

buscarPreco = DecisionTreeClassifier(max_depth=3, random_state=42)
buscarPreco.fit(delimitador_train, alvo_train)


def traduzir_condicao(coluna, sinal, corte):
    if corte == 0.5:
        campo, valor = coluna.rsplit("_", 1)
        verbo = "NÃO é" if sinal == "<=" else "É"
        return f"{campo} {verbo} {valor}"

    numero_inteiro = int(corte)
    if coluna == "dia_semana":
        if sinal == "<=":
            return f"dia_semana está entre 1 e {numero_inteiro}"
        else:
            return f"dia_semana está entre {numero_inteiro + 1} e 7"

    if sinal == "<=":
        return f"{coluna} vai até {numero_inteiro}"
    else:
        return f"{coluna} passa de {numero_inteiro}"


def mostrar_regras(modelo, nomes_colunas):
    arvore = modelo.tree_
    classes = modelo.classes_
    contador = [1]

    def percorrer(no, condicoes):
        if arvore.feature[no] < 0:
            indice_vencedor = arvore.value[no][0].argmax()
            resultado = classes[indice_vencedor].strip()
            total = arvore.n_node_samples[no]
            certeza = (arvore.value[no][0][indice_vencedor] / arvore.value[no][0].sum()) * 100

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

        condicao_esq = traduzir_condicao(coluna, "<=", corte)
        percorrer(arvore.children_left[no], condicoes + [condicao_esq])

        condicao_dir = traduzir_condicao(coluna, ">", corte)
        percorrer(arvore.children_right[no], condicoes + [condicao_dir])

    percorrer(0, [])


previsoes = buscarPreco.predict(delimitador_test)
acuracia = accuracy_score(alvo_test, previsoes)
print(f"\nTaxa de acerto (Acurácia): {acuracia:.2%}\n")

mostrar_regras(buscarPreco, list(x.columns))