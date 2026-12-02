# -*- coding: utf-8 -*-
"""
CMA - Centro Inteligente de Monitoramento de Ativos Rodoviários
Protótipo da Sprint 1 (Challenge Motiva + FIAP 2026) - Equipe Aurora (RM575826)

A Sprint 1 não exige código. Este script existe para TESTAR as regras propostas no
README com dados simulados: organização dos registros, índice de saúde (0 a 100),
classificação normal/atenção/crítica, prioridade de manutenção e tendência por
regressão linear simples. Usa apenas Python puro.

Execução:  python cma_prototipo.py
"""

# ---------------------------------------------------------------------------
# 1. DADOS SIMULADOS
# ---------------------------------------------------------------------------
# Cadastro fixo: tupla (tipo, rodovia, km, sentido, tipo de trecho)
# Dados operacionais: dicionário (mudam a cada leitura)
EQUIPAMENTOS = {
    "CFTV-0142": {
        "cadastro": ("CFTV", "SP-330", 47.2, "Norte", "tunel"),
        "disponibilidade_30d": 0.97,   # fração do tempo em operação nos últimos 30 dias
        "alarmes_7d": [("perda_video", 2), ("perda_video", 2), ("temperatura", 1)],
        "dias_desde_preventiva": 40, "intervalo_preventiva": 90,
        "corretivas_90d": 1,
        "idade_anos": 4, "vida_util_anos": 8,
        "online": True,
        "historico_is": [83, 82, 82, 81, 81, 80, 80, 79, 79, 78, 78, 77, 77, 76],
    },
    "PMV-0031": {
        "cadastro": ("PMV", "SP-348", 112.5, "Sul", "serra"),
        "disponibilidade_30d": 0.88,
        "alarmes_7d": [("modulo_led", 2)] * 4 + [("comunicacao", 3), ("fonte", 3)],
        "dias_desde_preventiva": 150, "intervalo_preventiva": 120,
        "corretivas_90d": 2,
        "idade_anos": 9, "vida_util_anos": 10,
        "online": True,
        "historico_is": [64, 62, 61, 59, 58, 56, 55, 53, 52, 50, 49, 47, 46, 44],
    },
    "SAT-0208": {
        "cadastro": ("SAT", "SP-330", 88.0, "Norte", "planicie"),
        "disponibilidade_30d": 0.995,
        "alarmes_7d": [],
        "dias_desde_preventiva": 20, "intervalo_preventiva": 180,
        "corretivas_90d": 0,
        "idade_anos": 2, "vida_util_anos": 10,
        "online": True,
        "historico_is": [96, 96, 97, 96, 96, 96, 97, 96, 96, 96, 96, 96, 97, 96],
    },
    "SCA-0007": {
        "cadastro": ("SCA", "SP-348", 120.3, "Sul", "serra"),
        "disponibilidade_30d": 0.93,
        "alarmes_7d": [("sensor_visibilidade", 2), ("sensor_visibilidade", 2), ("bateria", 1)],
        "dias_desde_preventiva": 100, "intervalo_preventiva": 120,
        "corretivas_90d": 1,
        "idade_anos": 6, "vida_util_anos": 10,
        "online": True,
        "historico_is": [77, 76, 76, 75, 74, 74, 73, 72, 72, 71, 70, 70, 69, 68],
    },
    "CALL-0415": {
        "cadastro": ("CALLBOX", "SP-348", 98.1, "Norte", "serra"),
        "disponibilidade_30d": 0.61,
        "alarmes_7d": [("sem_comunicacao", 3)] * 3 + [("bateria", 2)] * 2,
        "dias_desde_preventiva": 200, "intervalo_preventiva": 180,
        "corretivas_90d": 3,
        "idade_anos": 11, "vida_util_anos": 12,
        "online": False,
        "historico_is": [63, 60, 58, 55, 53, 50, 48, 45, 43, 41, 38, 36, 33, 31],
    },
    "CFTV-0150": {
        "cadastro": ("CFTV", "SP-330", 52.9, "Sul", "planicie"),
        "disponibilidade_30d": 0.99,
        "alarmes_7d": [("temperatura", 1)] * 9,
        "dias_desde_preventiva": 60, "intervalo_preventiva": 90,
        "corretivas_90d": 0,
        "idade_anos": 3, "vida_util_anos": 8,
        "online": True,
        "historico_is": [75, 75, 74, 75, 75, 74, 75, 75, 74, 75, 74, 75, 75, 74],
    },
}

# Criticidade operacional (1 a 3): depende do tipo e de onde o ativo está
CRITICIDADE_TIPO = {"CFTV": 2, "PMV": 2, "SAT": 1, "SCA": 2, "CALLBOX": 3}
TRECHO_EXTRA = {"tunel": 1, "serra": 1, "planicie": 0}
PESO_CRITICIDADE = {1: 1.0, 2: 1.5, 3: 2.0}


# ---------------------------------------------------------------------------
# 2. INDICADORES
# ---------------------------------------------------------------------------
def limitar(x, minimo=0.0, maximo=1.0):
    return max(minimo, min(maximo, x))


def indice_saude(eq):
    """Índice de saúde (IS) de 0 a 100.

    IS = 100 * [0,35*D + 0,25*(1 - A) + 0,15*(1 - M) + 0,15*(1 - R) + 0,10*(1 - V)]
      D = disponibilidade nos últimos 30 dias (0 a 1)
      A = carga de alarmes: soma das severidades em 7 dias / 20 (limitado a 1)
      M = atraso da preventiva: dias desde a preventiva / intervalo recomendado (limitado a 1)
      R = reincidência: corretivas em 90 dias / 3 (limitado a 1)
      V = desgaste: idade / vida útil (limitado a 1)
    """
    d = eq["disponibilidade_30d"]
    a = limitar(sum(sev for _tipo, sev in eq["alarmes_7d"]) / 20)
    m = limitar(eq["dias_desde_preventiva"] / eq["intervalo_preventiva"])
    r = limitar(eq["corretivas_90d"] / 3)
    v = limitar(eq["idade_anos"] / eq["vida_util_anos"])
    return round(100 * (0.35 * d + 0.25 * (1 - a) + 0.15 * (1 - m) + 0.15 * (1 - r) + 0.10 * (1 - v)), 1)


def regressao_linear(y):
    """Mínimos quadrados para y = a + b*x, com x = 0, 1, 2, ... (dias)."""
    n = len(y)
    x = list(range(n))
    mx, my = sum(x) / n, sum(y) / n
    b = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sum((xi - mx) ** 2 for xi in x)
    a = my - b * mx
    return a, b


def dias_ate(y, limite):
    """Quantos dias faltam para a reta de tendência cruzar 'limite' (None se não cai)."""
    a, b = regressao_linear(y)
    if b >= -0.05:              # tendência estável ou subindo
        return None
    hoje = len(y) - 1
    dia_cruzamento = (limite - a) / b
    return max(0.0, dia_cruzamento - hoje)


def criticidade(eq):
    tipo, _rod, _km, _sent, trecho = eq["cadastro"]
    return min(3, CRITICIDADE_TIPO[tipo] + TRECHO_EXTRA[trecho])


def classificar(eq, is_valor):
    """Normal / atenção / crítica (regras do fluxograma)."""
    if not eq["online"]:
        return "CRÍTICA"                       # fora do ar é crítico independentemente do índice
    if any(sev == 3 for _t, sev in eq["alarmes_7d"]) and is_valor < 75:
        return "CRÍTICA"
    if is_valor < 50:
        return "CRÍTICA"
    if is_valor < 75:
        return "ATENÇÃO"
    return "NORMAL"


def prioridade(eq, is_valor):
    """Pontuação de prioridade e ação recomendada."""
    _a, b = regressao_linear(eq["historico_is"])
    bonus_tendencia = 15 if b <= -1.0 else (5 if b <= -0.3 else 0)
    p = (100 - is_valor) * PESO_CRITICIDADE[criticidade(eq)] + bonus_tendencia
    if not eq["online"]:
        p = max(p, 90)                         # ativo fora do ar sempre vai para o topo
    if p >= 90:
        acao = "Atendimento prioritário (equipe em até 4 h)"
    elif p >= 60:
        acao = "Programar manutenção (até 48 h)"
    elif p >= 35:
        acao = "Inspecionar (até 7 dias)"
    else:
        acao = "Monitorar"
    return round(p, 1), acao


# ---------------------------------------------------------------------------
# 3. CONSULTAS (busca e ordenação)
# ---------------------------------------------------------------------------
def buscar(campo_cadastro, valor):
    """Busca linear por um campo do cadastro (0 = tipo, 1 = rodovia, 4 = trecho)."""
    return [cod for cod, eq in EQUIPAMENTOS.items() if eq["cadastro"][campo_cadastro] == valor]


def ordenar_por_prioridade(resultados):
    """Ordenação por inserção (decrescente), como visto em aula."""
    lista = list(resultados)
    for i in range(1, len(lista)):
        atual = lista[i]
        j = i - 1
        while j >= 0 and lista[j]["prioridade"] < atual["prioridade"]:
            lista[j + 1] = lista[j]
            j -= 1
        lista[j + 1] = atual
    return lista


def avaliar_todos():
    resultados = []
    for cod, eq in EQUIPAMENTOS.items():
        is_valor = indice_saude(eq)
        _a, b = regressao_linear(eq["historico_is"])
        p, acao = prioridade(eq, is_valor)
        resultados.append({
            "codigo": cod, "tipo": eq["cadastro"][0], "local": f"{eq['cadastro'][1]} km {eq['cadastro'][2]}",
            "is": is_valor, "classe": classificar(eq, is_valor), "crit": criticidade(eq),
            "tendencia": round(b, 2), "dias_ate_50": dias_ate(eq["historico_is"], 50),
            "prioridade": p, "acao": acao,
        })
    return ordenar_por_prioridade(resultados)


if __name__ == "__main__":
    print("FILA DE MANUTENÇÃO DO CMA (ordenada por prioridade)\n")
    print(f"{'Código':<10}{'Tipo':<8}{'Local':<17}{'IS':>6}{'Classe':>9}{'Crit':>5}{'Tend/dia':>9}"
          f"{'Dias→50':>8}{'Prior.':>7}  Ação")
    for r in avaliar_todos():
        d50 = "-" if r["dias_ate_50"] is None else f"{r['dias_ate_50']:.0f}"
        print(f"{r['codigo']:<10}{r['tipo']:<8}{r['local']:<17}{r['is']:>6}{r['classe']:>9}{r['crit']:>5}"
              f"{r['tendencia']:>9}{d50:>8}{r['prioridade']:>7}  {r['acao']}")
    print("\nBusca: equipamentos em trecho de serra ->", ", ".join(buscar(4, "serra")))
    print("Busca: equipamentos do tipo CFTV ->", ", ".join(buscar(0, "CFTV")))
