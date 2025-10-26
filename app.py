
from flask import Flask, render_template, request, jsonify, session
import random
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# --- CONSTANTES ---
COLUMNAS = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4}
FILAS = {'1': 0, '2': 1, '3': 2, '4': 3, '5': 4}
COLUMNAS_INV = {v: k for k, v in COLUMNAS.items()}
FILAS_INV = {v: k for k, v in FILAS.items()}

def inicializar_tablero():
    tablero = [
        ['-', '-', 'V', '-', '-'],
        ['-', '-', '-', '-', '-'],
        ['-', '-', 'N', '-', '-'],
        ['-', '-', '-', '-', '-'],
        ['-', '-', 'R', '-', '-']
    ]
    return tablero

def es_movimiento_valido(ficha, origen, destino, tablero):
    if not (0 <= destino[0] <= 4 and 0 <= destino[1] <= 4): return False
    dx = abs(origen[1] - destino[1])
    dy = abs(origen[0] - destino[0])
    if dx > 1 or dy > 1: return False
    
    if tablero[destino[0]][destino[1]] == ficha: return False
    
    if ficha == 'R':
        # Puede moverse ABAJO diagonal O horizontal (una casilla)
        if destino[0] > origen[0]: return False  # No puede subir
        # Diagonal abajo-izquierda o diagonal abajo-derecha
        if dy == 1 and dx == 1 and destino[0] < origen[0]: return True
        # Horizontal (izquierda o derecha) - una casilla
        if dy == 0 and dx == 1: return True
        return False
    elif ficha == 'V':
        if dy == 0 and dx == 1: return True
        if dx == 0 and dy == 1: return True
        return False
    
    return False

def a_coords(notacion):
    try:
        col = COLUMNAS[notacion[0]]
        fila = int(notacion[1]) - 1
        return [fila, col]
    except (KeyError, ValueError, IndexError):
        return None

def a_notacion(coords):
    try:
        col = COLUMNAS_INV[coords[1]]
        fila = coords[0] + 1
        return f"{col}{fila}"
    except KeyError:
        return None

def encontrar_fichas(tablero, jugador):
    fichas = []
    for r in range(5):
        for c in range(5):
            if tablero[r][c] == jugador:
                fichas.append([r, c])
    return fichas

def obtener_movimientos_validos(ficha, origen, tablero):
    validos = []
    r_orig, c_orig = origen
    
    for dr in [-1, 0, 1]:
        for dc in [-1, 0, 1]:
            if dr == 0 and dc == 0:
                continue
            
            r_dest, c_dest = r_orig + dr, c_orig + dc
            destino = [r_dest, c_dest]
            
            if es_movimiento_valido(ficha, origen, destino, tablero):
                validos.append(destino)
    return validos

def obtener_todos_movimientos_jugador(tablero, ficha):
    """Devuelve lista de strings con todos los movimientos posibles"""
    movimientos = []
    fichas = encontrar_fichas(tablero, ficha)
    
    for origen in fichas:
        validos = obtener_movimientos_validos(ficha, origen, tablero)
        for destino in validos:
            origen_not = a_notacion(origen)
            destino_not = a_notacion(destino)
            movimientos.append(f"{origen_not} - {destino_not}")
    
    return movimientos

def evaluar_posicion(tablero, estado_juego, elo):
    score = 0
    
    if elo >= 100:
        score += estado_juego['V']['capturas'] * 1000
        score -= estado_juego['R']['capturas'] * 1000
    
    if elo >= 200:
        if tablero[2][2] == 'V':
            score += 50
    
    if elo >= 300:
        fichas_v = encontrar_fichas(tablero, 'V')
        for ficha in fichas_v:
            score += ficha[0] * 10
    
    if elo >= 400:
        fichas_r = encontrar_fichas(tablero, 'R')
        fichas_v = encontrar_fichas(tablero, 'V')
        for fv in fichas_v:
            for fr in fichas_r:
                if abs(fv[0] - fr[0]) <= 1 and abs(fv[1] - fr[1]) <= 1:
                    score += 20
    
    return score

def jugar_turno_bot(tablero, estado_juego, elo):
    movimientos_realizados = []
    logs = []
    
    movimientos_disponibles = 2
    if estado_juego['V']['doble_mov']:
        movimientos_disponibles = 4
        logs.append("BOT tiene 4 movimientos disponibles (2 normales + 2 del Núcleo)")
    else:
        logs.append("BOT tiene 2 movimientos disponibles")
    
    for i in range(movimientos_disponibles):
        fichas_vivas = encontrar_fichas(tablero, 'V')
        
        if not fichas_vivas:
            logs.append("BOT: No quedan fichas verdes")
            break
            
        movimientos_posibles = []
        for origen in fichas_vivas:
            validos = obtener_movimientos_validos('V', origen, tablero)
            for destino in validos:
                movimientos_posibles.append((origen, destino))
        
        if not movimientos_posibles:
            logs.append(f"BOT: No hay movimientos legales en turno {i+1}")
            break
        
        if elo < 100:
            mejor_mov = random.choice(movimientos_posibles)
        elif elo < 300:
            mejor_score = -999999
            mejor_mov = movimientos_posibles[0]
            
            for origen, destino in movimientos_posibles:
                score = 0
                target = tablero[destino[0]][destino[1]]
                if target == 'N':
                    score += 500
                elif target == 'R':
                    score += 1000
                else:
                    score = random.randint(0, 10)
                
                if score > mejor_score:
                    mejor_score = score
                    mejor_mov = (origen, destino)
        else:
            mejor_score = -999999
            mejor_mov = movimientos_posibles[0]
            
            for origen, destino in movimientos_posibles:
                tablero_temp = [fila[:] for fila in tablero]
                estado_temp = {
                    'V': {'capturas': estado_juego['V']['capturas'], 'doble_mov': False},
                    'R': {'capturas': estado_juego['R']['capturas'], 'doble_mov': False}
                }
                
                ficha = tablero_temp[origen[0]][origen[1]]
                target = tablero_temp[destino[0]][destino[1]]
                
                if target == 'N':
                    estado_temp['V']['doble_mov'] = True
                elif target == 'R':
                    estado_temp['V']['capturas'] += 1
                
                tablero_temp[destino[0]][destino[1]] = ficha
                tablero_temp[origen[0]][origen[1]] = '-'
                
                score = evaluar_posicion(tablero_temp, estado_temp, elo)
                
                if score > mejor_score:
                    mejor_score = score
                    mejor_mov = (origen, destino)
        
        origen, destino = mejor_mov
        
        ficha = tablero[origen[0]][origen[1]]
        target = tablero[destino[0]][destino[1]]
        
        origen_not = a_notacion(origen)
        destino_not = a_notacion(destino)
        
        if target == 'N':
            estado_juego['V']['doble_mov'] = True
            logs.append(f"BOT: {origen_not} - {destino_not} | ¡CAPTURA NÚCLEO! +2 movimientos extra opcionales")
        elif target == 'R':
            estado_juego['V']['capturas'] += 1
            logs.append(f"BOT: {origen_not} - {destino_not} | ¡ELIMINA CENTINELA ROJO! Total eliminados: {estado_juego['V']['capturas']}")
        else:
            logs.append(f"BOT: {origen_not} - {destino_not}")
            
        tablero[destino[0]][destino[1]] = ficha
        tablero[origen[0]][origen[1]] = '-'
        
        movimientos_realizados.append({
            'origen': origen_not,
            'destino': destino_not,
            'log': logs[-1]
        })
    
    estado_juego['V']['doble_mov'] = False
    
    return movimientos_realizados, logs

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/nuevo_juego', methods=['POST'])
def nuevo_juego():
    data = request.json
    elo = int(data.get('elo', 100))
    nombre = data.get('nombre', 'Jugador')
    
    # Inicializar o recuperar ELO del jugador
    if 'player_elo' not in session:
        session['player_elo'] = 1000
    if 'player_name' not in session or nombre != session.get('player_name'):
        session['player_name'] = nombre
    
    session['tablero'] = inicializar_tablero()
    session['estado_juego'] = {
        'R': {'capturas': 0, 'doble_mov': False},
        'V': {'capturas': 0, 'doble_mov': False}
    }
    session['turno'] = 'V'
    session['elo'] = elo
    session['game_over'] = False
    session['winner'] = None
    
    movimientos, logs = jugar_turno_bot(session['tablero'], session['estado_juego'], session['elo'])
    session['turno'] = 'R'
    
    movimientos_disponibles = obtener_todos_movimientos_jugador(session['tablero'], 'R')
    
    return jsonify({
        'tablero': session['tablero'],
        'estado': session['estado_juego'],
        'turno': session['turno'],
        'movimientos_bot': movimientos,
        'logs': logs,
        'game_over': False,
        'movimientos_disponibles': movimientos_disponibles,
        'player_name': session.get('player_name', 'Jugador'),
        'player_elo': session.get('player_elo', 1000)
    })

@app.route('/mover', methods=['POST'])
def mover():
    if session.get('game_over'):
        return jsonify({'error': 'El juego ha terminado'}), 400
    
    data = request.json
    comando = data.get('movimiento', '').lower()
    
    # Formato esperado: "set R > down left/right" o "set R > left/right"
    partes = comando.split()
    
    if len(partes) < 4 or partes[0] != 'set' or partes[1] != 'r' or partes[2] != '>':
        return jsonify({
            'error': 'Formato inválido',
            'log': f'ERROR: Usa "set R > down left/right" o "set R > left/right"'
        }), 400
    
    # Verificar si es movimiento diagonal (down) o horizontal
    es_diagonal = partes[3] == 'down'
    
    if es_diagonal:
        if len(partes) < 5:
            return jsonify({
                'error': 'Dirección faltante',
                'log': f'ERROR: Especifica la dirección. Usa "set R > down left" o "set R > down right"'
            }), 400
        direccion = partes[4]
    else:
        direccion = partes[3]
    
    if direccion not in ['left', 'right']:
        return jsonify({
            'error': 'Dirección inválida',
            'log': f'ERROR: Dirección inválida "{direccion}". Usa "left" o "right"'
        }), 400
    
    tablero = session['tablero']
    estado_juego = session['estado_juego']
    
    # Encontrar fichas rojas
    fichas_rojas = encontrar_fichas(tablero, 'R')
    
    if not fichas_rojas:
        return jsonify({
            'error': 'No hay fichas rojas',
            'log': f'ERROR: No quedan fichas rojas en el tablero'
        }), 400
    
    # Seleccionar la primera ficha roja disponible que pueda moverse en esa dirección
    origen_coords = None
    destino_coords = None
    
    for ficha_pos in fichas_rojas:
        r, c = ficha_pos
        # Calcular destino según dirección y tipo de movimiento
        if es_diagonal:
            if direccion == 'left':
                # Diagonal abajo-izquierda
                nuevo_r, nuevo_c = r - 1, c - 1
            else:  # right
                # Diagonal abajo-derecha
                nuevo_r, nuevo_c = r - 1, c + 1
        else:
            # Movimiento horizontal
            if direccion == 'left':
                nuevo_r, nuevo_c = r, c - 1
            else:  # right
                nuevo_r, nuevo_c = r, c + 1
        
        destino_temp = [nuevo_r, nuevo_c]
        
        if es_movimiento_valido('R', ficha_pos, destino_temp, tablero):
            origen_coords = ficha_pos
            destino_coords = destino_temp
            break
    
    if not origen_coords:
        tipo_mov = "abajo-" + direccion if es_diagonal else direccion
        return jsonify({
            'error': 'Movimiento no disponible',
            'log': f'ERROR: Ninguna ficha roja puede moverse hacia {tipo_mov}'
        }), 400
    
    target = tablero[destino_coords[0]][destino_coords[1]]
    
    origen_not = a_notacion(origen_coords)
    destino_not = a_notacion(destino_coords)
    log_jugador = ""
    
    tipo_mov_str = f"down {direccion}" if es_diagonal else direccion
    
    if target == 'N':
        estado_juego['R']['doble_mov'] = True
        log_jugador = f'JUGADOR: set R > {tipo_mov_str} ({origen_not}→{destino_not}) | ¡CAPTURA NÚCLEO! +2 movimientos extra opcionales'
    elif target == 'V':
        estado_juego['R']['capturas'] += 1
        log_jugador = f'JUGADOR: set R > {tipo_mov_str} ({origen_not}→{destino_not}) | ¡ELIMINA CENTINELA VERDE! Total eliminados: {estado_juego["R"]["capturas"]}'
    else:
        log_jugador = f'JUGADOR: set R > {tipo_mov_str} ({origen_not}→{destino_not})'
        
    tablero[destino_coords[0]][destino_coords[1]] = 'R'
    tablero[origen_coords[0]][origen_coords[1]] = '-'
    
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    fichas_verdes_restantes = len(encontrar_fichas(tablero, 'V'))
    if fichas_verdes_restantes == 0:
        session['game_over'] = True
        session['winner'] = 'R'
        session['player_elo'] = session.get('player_elo', 1000) + 2
        return jsonify({
            'tablero': tablero,
            'estado': estado_juego,
            'game_over': True,
            'winner': 'R',
            'log': log_jugador,
            'victory_log': '¡TODAS LAS FICHAS VERDES ELIMINADAS! ¡¡¡VICTORIA DEL JUGADOR!!!',
            'movimientos_disponibles': [],
            'player_name': session.get('player_name', 'Jugador'),
            'player_elo': session.get('player_elo', 1000)
        })
    
    movimientos_bot, logs_bot = jugar_turno_bot(tablero, estado_juego, session['elo'])
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    fichas_rojas_restantes = len(encontrar_fichas(tablero, 'R'))
    if fichas_rojas_restantes == 0:
        session['game_over'] = True
        session['winner'] = 'V'
        return jsonify({
            'tablero': tablero,
            'estado': estado_juego,
            'movimientos_bot': movimientos_bot,
            'logs_bot': logs_bot,
            'game_over': True,
            'winner': 'V',
            'log': log_jugador,
            'victory_log': '¡TODAS LAS FICHAS ROJAS ELIMINADAS! ¡¡¡VICTORIA DEL BOT!!!',
            'movimientos_disponibles': [],
            'player_name': session.get('player_name', 'Jugador'),
            'player_elo': session.get('player_elo', 1000)
        })
    
    movimientos_disponibles = obtener_todos_movimientos_jugador(tablero, 'R')
    
    return jsonify({
        'tablero': tablero,
        'estado': estado_juego,
        'movimientos_bot': movimientos_bot,
        'logs_bot': logs_bot,
        'game_over': False,
        'log': log_jugador,
        'movimientos_disponibles': movimientos_disponibles,
        'player_name': session.get('player_name', 'Jugador'),
        'player_elo': session.get('player_elo', 1000)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
