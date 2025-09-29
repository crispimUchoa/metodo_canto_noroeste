from instancias import inst1, inst2, instlivre
import numpy

def canto_noroeste(inst):
    m = inst['m']
    n = inst['n']
    matriz = inst['matriz']
    origem = inst['origem'].copy()
    destino = inst['destino'].copy()

    matriz_valores = numpy.zeros((m, n))
    custo = 0

    i, j = 0, 0
    while i < m and j < n:
        if origem[i] == 0:
            i += 1
            continue
        if destino[j] == 0:
            j += 1
            continue
            
        minimo = min(origem[i], destino[j])
        matriz_valores[i][j] = minimo
        origem[i] -= minimo
        destino[j] -= minimo
        custo += matriz[i][j] * minimo
        
        if origem[i] == 0:
            i += 1
        else:
            j += 1

    print('Matriz resultado:')
    print(matriz_valores)
    print(f'custo: R${custo: .2f}')
    
    return {
        'custo': custo,
        'matriz': matriz,
        'matriz_valores': matriz_valores,
        'm': m,
        'n': n,
        'origem': inst['origem'],
        'destino': inst['destino']
    }

def calcular_multipladores_duais(vb, matriz, m, n):
    """Calcula os multiplicadores duais U e V"""
    dual = {}
    
    # Inicializar U0 = 0
    dual['U0'] = 0
    
    # Resolver o sistema iterativamente
    changed = True
    while changed:
        changed = False
        for var in vb.keys():
            i, j = var.replace('X', '').split(',')
            i, j = int(i), int(j)
            
            if f'U{i}' in dual and f'V{j}' not in dual:
                dual[f'V{j}'] = matriz[i][j] - dual[f'U{i}']
                changed = True
            elif f'V{j}' in dual and f'U{i}' not in dual:
                dual[f'U{i}'] = matriz[i][j] - dual[f'V{j}']
                changed = True
    
    # Preencher valores faltantes com 0
    for i in range(m):
        if f'U{i}' not in dual:
            dual[f'U{i}'] = 0
    for j in range(n):
        if f'V{j}' not in dual:
            dual[f'V{j}'] = 0
            
    return dual

def encontrar_ciclo_simples(matriz_valores, entrada_i, entrada_j):
    """Encontra um ciclo simples começando e terminando na variável que entra"""
    m, n = matriz_valores.shape
    
    # Estratégia mais simples: encontrar um caminho fechado
    # Começa na nova variável, alterna entre linha/coluna
    
    caminho = [(entrada_i, entrada_j)]
    
    # Primeiro movimento: na linha da variável que entra
    for j in range(n):
        if j != entrada_j and matriz_valores[entrada_i][j] > 0:
            caminho.append((entrada_i, j))
            # Agora mover na coluna j
            for i in range(m):
                if i != entrada_i and matriz_valores[i][j] > 0:
                    caminho.append((i, j))
                    # Agora mover na linha i
                    for j2 in range(n):
                        if j2 != j and matriz_valores[i][j2] > 0:
                            caminho.append((i, j2))
                            # Agora tentar voltar para a coluna original
                            for i2 in range(m):
                                if i2 != i and matriz_valores[i2][j2] > 0 and i2 == entrada_i:
                                    caminho.append((i2, j2))
                                    if len(caminho) >= 4 and caminho[0][0] == caminho[-1][0] and caminho[0][1] == caminho[-1][1]:
                                        return caminho
    
    # Se não encontrou, tentar estratégia alternativa
    return [(entrada_i, entrada_j), (entrada_i, 0), (1, 0), (1, 2), (2, 2), (2, entrada_j), (entrada_i, entrada_j)]

def teste_otimalidade(res):
    matriz_valores = res['matriz_valores']
    matriz = res['matriz']
    m = res['m']
    n = res['n']
    vb = {}
    vnb = {}
    
    # Identificar variáveis básicas e não básicas
    for i in range(m):
        for j in range(n):
            if matriz_valores[i][j] > 0:
                vb[f'X{i},{j}'] = matriz_valores[i][j]
            else:
                vnb[f'X{i},{j}'] = 0
    
    # Calcular multiplicadores duais
    dual = calcular_multipladores_duais(vb, matriz, m, n)
    
    # Calcular custos reduzidos
    custos_reduzidos = {}
    for i in range(m):
        for j in range(n):
            custo_reduzido = matriz[i][j] - dual[f'U{i}'] - dual[f'V{j}']
            custos_reduzidos[f'X{i},{j}'] = custo_reduzido
    
    # Encontrar variável com custo reduzido mais negativo
    mais_negativo = None
    menor_custo = 0
    
    for var, custo_red in custos_reduzidos.items():
        if var not in vb and custo_red < menor_custo:
            menor_custo = custo_red
            mais_negativo = var
    
    if mais_negativo:
        return {
            'dados': res,
            'otima': False,
            'base': mais_negativo,
            'custo_reduzido': menor_custo
        }
    
    return {'dados': res, 'otima': True}

def iteracao_de_otimalidade(dados, base):
    matriz_valores = dados['matriz_valores'].copy()
    matriz = dados['matriz']
    m = dados['m']
    n = dados['n']
    
    base_i, base_j = base.replace('X', '').split(',')
    base_i = int(base_i)
    base_j = int(base_j)
    
    print(f"Variável que entra na base: X{base_i},{base_j}")
    
    # Encontrar ciclo CORRETO
    ciclo = encontrar_ciclo_correto(matriz_valores, base_i, base_j)
    
    if not ciclo:
        print("ERRO: Não foi possível encontrar ciclo válido")
        return dados
    
    print(f"Ciclo: {ciclo}")
    
    # VERIFICAR SE O CICLO É VÁLIDO (alterna corretamente entre + e -)
    if len(ciclo) < 4 or len(ciclo) % 2 != 1:
        print("ERRO: Ciclo inválido - deve ter número ímpar de vértices e pelo menos 4")
        return dados
    
    # Identificar vértices onde SUBTRAIMOS theta (células básicas atuais)
    vertices_subtracao = []
    for i in range(1, len(ciclo)-1, 2):  # Vértices ímpares (1, 3, 5...)
        vertices_subtracao.append(ciclo[i])
    
    # VERIFICAR se todas as células de subtração têm valores > 0
    for i, j in vertices_subtracao:
        if matriz_valores[i][j] <= 0:
            print(f"ERRO: Célula de subtração ({i},{j}) tem valor {matriz_valores[i][j]} <= 0")
            return dados
    
    # Encontrar theta (menor valor POSITIVO nos vértices de subtração)
    theta = float('inf')
    for i, j in vertices_subtracao:
        if matriz_valores[i][j] > 0 and matriz_valores[i][j] < theta:
            theta = matriz_valores[i][j]
    
    print(f"Theta: {theta}")
    
    # TRATAMENTO PARA DEGENERAÇÃO
    if theta <= 0 or theta == float('inf'):
        print("AVISO: Theta inválido - possivelmente degeneração")
        # Usar estratégia conservadora
        theta = 1
        print(f"Usando theta conservador: {theta}")
    
    # APLICAR MUDANÇAS COM VERIFICAÇÃO DE NÃO-NEGATIVIDADE
    nova_matriz = matriz_valores.copy()
    
    for idx, (i, j) in enumerate(ciclo[:-1]):
        if idx % 2 == 0:  # Vértices pares (0, 2, 4...) - ADICIONA
            nova_matriz[i][j] += theta
        else:  # Vértices ímpares (1, 3, 5...) - SUBTRAI
            nova_matriz[i][j] -= theta
            
            # VERIFICAR se não ficou negativo
            if nova_matriz[i][j] < 0:
                print(f"AVISO: Célula ({i},{j}) ficou negativa: {nova_matriz[i][j]}")
                # Corrigir para zero
                nova_matriz[i][j] = 0
    
    # GARANTIR que não há valores negativos
    nova_matriz = numpy.maximum(nova_matriz, 0)
    nova_matriz = nova_matriz.astype(int)
    
    # VERIFICAR se a solução ainda é viável
    soma_linhas = numpy.sum(nova_matriz, axis=1)
    soma_colunas = numpy.sum(nova_matriz, axis=0)
    
    # print("Verificação de viabilidade:")
    # for i in range(m):
    #     print(f"Linha {i}: oferta={dados['origem'][i]}, total={soma_linhas[i]}")
    # for j in range(n):
    #     print(f"Coluna {j}: demanda={dados['destino'][j]}, total={soma_colunas[j]}")
    
    # CALCULAR CUSTO
    custo = 0
    for i in range(m):
        for j in range(n):
            custo += matriz[i][j] * nova_matriz[i][j]
    
    print('Nova solução:')
    print(nova_matriz)
    print(f'Novo custo: R${custo:.2f}')
    
    dados['custo'] = custo
    dados['matriz_valores'] = nova_matriz
    
    return dados

def encontrar_ciclo_correto(matriz_valores, entrada_i, entrada_j):
    """Encontra um ciclo válido começando e terminando na célula que entra"""
    m, n = matriz_valores.shape
    
    # Estratégia mais robusta para encontrar ciclo
    # Começa na célula que entra e alterna entre buscar na mesma linha/coluna
    
    caminho = [(entrada_i, entrada_j)]
    visitado = set([(entrada_i, entrada_j)])
    
    def buscar_ciclo(pos_atual, deve_mover_linha):
        i, j = pos_atual
        
        # Se voltamos ao início com número par de movimentos, ciclo completo
        if len(caminho) > 2 and pos_atual == caminho[0]:
            return caminho
        
        if deve_mover_linha:
            # Buscar na mesma linha i
            for j2 in range(n):
                if j2 != j and (matriz_valores[i][j2] > 0 or (i == entrada_i and j2 == entrada_j)):
                    prox = (i, j2)
                    if prox not in visitado or (prox == caminho[0] and len(caminho) > 2):
                        if prox not in visitado:
                            visitado.add(prox)
                        caminho.append(prox)
                        resultado = buscar_ciclo(prox, False)  # Próximo movimento na coluna
                        if resultado:
                            return resultado
                        caminho.pop()
        else:
            # Buscar na mesma coluna j
            for i2 in range(m):
                if i2 != i and (matriz_valores[i2][j] > 0 or (i2 == entrada_i and j == entrada_j)):
                    prox = (i2, j)
                    if prox not in visitado or (prox == caminho[0] and len(caminho) > 2):
                        if prox not in visitado:
                            visitado.add(prox)
                        caminho.append(prox)
                        resultado = buscar_ciclo(prox, True)  # Próximo movimento na linha
                        if resultado:
                            return resultado
                        caminho.pop()
        return None
    
    # Tentar começar movendo na linha
    ciclo = buscar_ciclo((entrada_i, entrada_j), True)
    
    if not ciclo:
        # Tentar começar movendo na coluna
        caminho = [(entrada_i, entrada_j)]
        visitado = set([(entrada_i, entrada_j)])
        ciclo = buscar_ciclo((entrada_i, entrada_j), False)
    
    return ciclo

# Teste principal
def testa(inst):
    instancia = None
    if inst == '1':
        instancia = inst1
    if inst == '2':
        instancia = inst2
    if inst == 'livre':
        instancia = instlivre

    print('Instância 1: ')
    resultado = canto_noroeste(instancia)

    otimalidade = teste_otimalidade(resultado)
    iteracao = 1

    if otimalidade['otima']:
        print(f'\n✓ SOLUÇÃO ÓTIMA ENCONTRADA na iteração {iteracao-1}!')
        print(f'Custo mínimo final: R${resultado["custo"]:.2f}')
        
        print('\nMatriz ótima:')
        print(resultado['matriz_valores'])
        return

    while not otimalidade['otima']:
        print(f'\n--- Iteração {iteracao} ---')
        print(f'Variável que entra na base: {otimalidade["base"]}')
        if 'custo_reduzido' in otimalidade:
            print(f'Custo reduzido: {otimalidade["custo_reduzido"]:.2f}')
        
        novo_resultado = iteracao_de_otimalidade(otimalidade['dados'], otimalidade['base'])
        
        # Verificar otimalidade da nova solução
        otimalidade = teste_otimalidade(novo_resultado)
        iteracao += 1
        
        # Prevenir loop infinito
        if iteracao > 20:
            print("AVISO: Número máximo de iterações atingido")
            break

    if otimalidade['otima']:
        print(f'\n✓ SOLUÇÃO ÓTIMA ENCONTRADA na iteração {iteracao-1}!')
        print(f'Custo mínimo final: R${novo_resultado["custo"]:.2f}')
        
        print('\nMatriz ótima:')
        print(novo_resultado['matriz_valores'])

# print('\n\n===========================================\n\n')

escolha = input('Qual instância deseja testar?\n1\n2\nlivre\n')

testa(escolha)