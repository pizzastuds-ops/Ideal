
import random

# --- CONSTANTES ---
COLUMNAS = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4}
FILAS = {'1': 0, '2': 1, '3': 2, '4': 3, '5': 4}
COLUMNAS_INV = {v: k for k, v in COLUMNAS.items()}
FILAS_INV = {v: k for k, v in FILAS.items()}
FILAS_NUM = [0, 1, 2, 3, 4]


# --- FUNCIONES BÁSICAS (del código que proporcionaste) ---

def inicializar_tablero():
    tablero = [
        ['V', '-', '-', '-', 'V'],  # Fila 1 (Índice 0)
        ['-', '-', '-', '-', '-'],  # Fila 2 (Índice 1)
        ['-', '-', 'N', '-', '-'],  # Fila 3 (Índice 2) - Núcleo
        ['-', '-', '-', '-', '-'],  # Fila 4 (Índice 3)
        ['R', '-', '-', '-', 'R']   # Fila 5 (Índice 4)
    ]
    return tablero

def imprimir_tablero(tablero):
    columnas = ['A', 'B', 'C', 'D', 'E']
    print("\n   A B C D E")
    print("  -----------")
    for i in range(4, -1, -1):  # Recorrer de Fila 5 (índice 4) a Fila 1 (índice 0)
        fila_visual = i + 1
        fila_contenido = ' '.join(tablero[i])
        print(f"{fila_visual} |{fila_contenido}|")
    print("  -----------")

def es_movimiento_valido(ficha, origen, destino, tablero):
    # (El código de validación de movimiento es el mismo que proporcionaste)
    if not (0 <= destino[0] <= 4 and 0 <= destino[1] <= 4): return False
    dx = abs(origen[1] - destino[1])
    dy = abs(origen[0] - destino[0])
    if dx > 1 or dy > 1: return False
    
    if tablero[destino[0]][destino[1]] == ficha: return False # No puede aterrizar en su propia ficha
    
    if ficha == 'R':
        if destino[0] > origen[0]: return False  # No puede subir (excepto horizontal)
        if dy == 0 and dx == 1: return True       # Horizontal
        if dy == 1 and dx == 1 and destino[0] < origen[0]: return True  # Diagonal Abajo
        return False

    elif ficha == 'V':
        if dy == 0 and dx == 1: return True       # Solo Horizontal
        return False
    
    return False

# --- NUEVAS FUNCIONES DE LÓGICA DEL JUEGO ---

def a_coords(notacion):
    """Convierte 'A5' a coordenadas de matriz [fila, columna] (ej: [4, 0])."""
    try:
        col = COLUMNAS[notacion[0]]
        fila_str = notacion[1]
        # La fila 5 es índice 4, la fila 1 es índice 0
        fila = int(fila_str) - 1
        return [fila, col]
    except (KeyError, ValueError, IndexError):
        return None

def a_notacion(coords):
    """Convierte coordenadas de matriz [fila, columna] (ej: [4, 0]) a 'A5'."""
    try:
        col = COLUMNAS_INV[coords[1]]
        fila = coords[0] + 1
        return f"{col}{fila}"
    except KeyError:
        return None

def encontrar_fichas(tablero, jugador):
    """Devuelve una lista de coordenadas [fila, col] de las fichas del jugador."""
    fichas = []
    for r in range(5):
        for c in range(5):
            if tablero[r][c] == jugador:
                fichas.append([r, c])
    return fichas

def ejecutar_movimiento(tablero, origen, destino, estado_juego):
    """Aplica el movimiento al tablero y maneja capturas/efectos."""
    ficha = tablero[origen[0]][origen[1]]
    target = tablero[destino[0]][destino[1]]
    
    # 1. Captura de Núcleo
    if target == 'N':
        estado_juego[ficha]['doble_mov'] = True
        print(f"¡{ficha} captura el NÚCLEO! Gana un movimiento extra este turno.")
    
    # 2. Captura de Centinela (Oponente)
    elif target in ('R', 'V'):
        oponente = 'V' if ficha == 'R' else 'R'
        if target == oponente:
            estado_juego[ficha]['capturas'] += 1
            print(f"¡{ficha} captura un Centinela de {oponente}! Total: {estado_juego[ficha]['capturas']}")
            
    # 3. Mover la ficha
    tablero[destino[0]][destino[1]] = ficha
    tablero[origen[0]][origen[1]] = '-'
    
    return estado_juego

def obtener_movimientos_validos(ficha, origen, tablero):
    """Calcula todos los posibles destinos válidos desde el origen."""
    validos = []
    r_orig, c_orig = origen
    
    # Posibles desplazamientos (Horizontal y Diagonal)
    for dr in [-1, 0, 1]:  # Fila: Arriba, Misma, Abajo
        for dc in [-1, 0, 1]:  # Columna: Izquierda, Misma, Derecha
            if dr == 0 and dc == 0:
                continue
            
            r_dest, c_dest = r_orig + dr, c_orig + dc
            destino = [r_dest, c_dest]
            
            if es_movimiento_valido(ficha, origen, destino, tablero):
                validos.append(destino)
    return validos


# --- LÓGICA DEL BOT DE ELO (IA SIMPLE) ---

def jugar_turno_bot(tablero, estado_juego):
    """El Bot Verde (V) realiza sus dos jugadas horizontales."""
    print("\n--- Turno del Bot Verde (V) ---")
    
    for i in range(2): # El Bot siempre tiene 2 movimientos
        fichas_vivas = encontrar_fichas(tablero, 'V')
        
        # Si no quedan fichas, termina el turno
        if not fichas_vivas:
            return estado_juego
            
        # 1. Encontrar todos los movimientos válidos para todas las fichas 'V'
        movimientos_posibles = []
        for origen in fichas_vivas:
            validos = obtener_movimientos_validos('V', origen, tablero)
            for destino in validos:
                movimientos_posibles.append((origen, destino))
        
        if not movimientos_posibles:
            print("V: No hay movimientos legales disponibles.")
            return estado_juego # No puede mover más
            
        # 2. Estrategia del Bot (Ejemplo: priorizar movimientos de evasión o aleatorios)
        
        # Prioridad simple: si una ficha 'V' está en la Fila 1 y es la única viva, ¡moverse!
        if len(fichas_vivas) == 1 and fichas_vivas[0][0] == 0:
            mejor_mov = movimientos_posibles[0] # Solo queda movimiento horizontal
        else:
            # Seleccionar un movimiento aleatorio (Bot simple)
            mejor_mov = random.choice(movimientos_posibles)
            
        origen, destino = mejor_mov
        
        # 3. Ejecutar la jugada
        notacion_origen = a_notacion(origen)
        notacion_destino = a_notacion(destino)
        
        print(f"V: Mueve {notacion_origen} a {notacion_destino}")
        estado_juego = ejecutar_movimiento(tablero, origen, destino, estado_juego)
        imprimir_tablero(tablero)

    return estado_juego


# --- BUCLE PRINCIPAL DEL JUEGO ---

def jugar_partida():
    tablero = inicializar_tablero()
    estado_juego = {
        'R': {'capturas': 0, 'doble_mov': False},
        'V': {'capturas': 0, 'doble_mov': False}
    }
    
    turno = 'V' # El Bot Verde comienza
    
    print("¡Bienvenido a Choque de Centinelas!")
    print("Notación: ColumnaFila (Ej: A5, C3). Capturar 2 Centinelas para ganar.")
    
    while True:
        imprimir_tablero(tablero)
        
        # --- VERIFICAR VICTORIA ---
        if estado_juego['R']['capturas'] >= 2:
            print("\n🎉 ¡EL JUGADOR ROJO HA GANADO LA PARTIDA! 🎉")
            break
        if estado_juego['V']['capturas'] >= 2:
            print("\n🤖 ¡EL BOT VERDE HA GANADO LA PARTIDA! 🤖")
            break
        
        # --- TURNO DEL BOT (V) ---
        if turno == 'V':
            estado_juego = jugar_turno_bot(tablero, estado_juego)
            turno = 'R'
            continue
            
        # --- TURNO DEL JUGADOR (R) ---
        
        # Determinar cuántos movimientos tiene el jugador (1 o 2)
        movimientos_restantes = 2 if estado_juego['R']['doble_mov'] else 1
        estado_juego['R']['doble_mov'] = False # Usar el doble movimiento solo una vez
        
        print(f"\n--- Tu Turno (R) --- Tienes {movimientos_restantes} movimiento(s).")

        for i in range(movimientos_restantes):
            fichas_rojas = encontrar_fichas(tablero, 'R')
            if not fichas_rojas:
                print("Rojo no tiene fichas. Victoria para Verde.")
                estado_juego['V']['capturas'] = 2
                break

            # Solicitar la jugada
            while True:
                entrada = input(f"Movimiento {i+1}/{movimientos_restantes} (Origen Destino, Ej: A5 B4): ").upper().split()
                
                if len(entrada) != 2:
                    print("Formato incorrecto. Usa 'Origen Destino' (Ej: A5 B4).")
                    continue
                
                origen_not = entrada[0]
                destino_not = entrada[1]
                
                origen_coords = a_coords(origen_not)
                destino_coords = a_coords(destino_not)
                
                if not origen_coords or not destino_coords:
                    print("Coordenadas inválidas. Asegúrate de usar A1-E5.")
                    continue

                if tablero[origen_coords[0]][origen_coords[1]] != 'R':
                    print(f"La casilla {origen_not} no contiene tu ficha (R).")
                    continue
                
                if not es_movimiento_valido('R', origen_coords, destino_coords, tablero):
                    print(f"Movimiento ilegal: {origen_not} a {destino_not}. Rojo solo puede mover Horizontal o Diagonalmente ABAJO.")
                    continue
                
                # Movimiento válido: ejecutarlo
                estado_juego = ejecutar_movimiento(tablero, origen_coords, destino_coords, estado_juego)
                imprimir_tablero(tablero)
                break
                
            # Verificar si se ganó en el primer movimiento doble
            if estado_juego['R']['capturas'] >= 2: break
            
        turno = 'V' # Pasar el turno al Bot

if __name__ == "__main__":
    jugar_partida()
