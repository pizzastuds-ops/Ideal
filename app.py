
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
        ['V', '-', '-', '-', 'V'],
        ['-', '-', '-', '-', '-'],
        ['-', '-', 'N', '-', '-'],
        ['-', '-', '-', '-', '-'],
        ['R', '-', '-', '-', 'R']
    ]
    return tablero

def es_movimiento_valido(ficha, origen, destino, tablero):
    if not (0 <= destino[0] <= 4 and 0 <= destino[1] <= 4): return False
    dx = abs(origen[1] - destino[1])
    dy = abs(origen[0] - destino[0])
    if dx > 1 or dy > 1: return False
    
    if tablero[destino[0]][destino[1]] == ficha: return False
    
    if ficha == 'R':
        # VALIDACIÓN: NO puede moverse verticalmente
        if dx == 0 and dy > 0:
            return False
        
        if destino[0] > origen[0]: return False
        if dy == 0 and dx == 1: return True
        if dy == 1 and dx == 1 and destino[0] < origen[0]: return True
        return False
    elif ficha == 'V':
        # Verde solo horizontal
        if dy == 0 and dx == 1: return True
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

def evaluar_posicion(tablero, estado_juego, elo):
    """Evalúa la posición según el nivel de ELO"""
    score = 0
    
    if elo >= 100:
        # Valorar capturas
        score += estado_juego['V']['capturas'] * 1000
        score -= estado_juego['R']['capturas'] * 1000
    
    if elo >= 200:
        # Valorar control del centro
        if tablero[2][2] == 'V':
            score += 50
    
    if elo >= 300:
        # Valorar progreso hacia arriba
        fichas_v = encontrar_fichas(tablero, 'V')
        for ficha in fichas_v:
            score += ficha[0] * 10
    
    if elo >= 400:
        # Valorar amenazas a fichas rojas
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
    
    # Determinar movimientos disponibles (2 normales + 2 opcionales si tiene núcleo)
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
        
        # Selección de movimiento según ELO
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
        
        # Ejecutar movimiento
        ficha = tablero[origen[0]][origen[1]]
        target = tablero[destino[0]][destino[1]]
        
        origen_not = a_notacion(origen)
        destino_not = a_notacion(destino)
        
        if target == 'N':
            estado_juego['V']['doble_mov'] = True
            logs.append(f"BOT: {origen_not} → {destino_not} | ¡CAPTURA NÚCLEO! +2 movimientos extra opcionales")
        elif target == 'R':
            estado_juego['V']['capturas'] += 1
            logs.append(f"BOT: {origen_not} → {destino_not} | ¡ELIMINA CENTINELA ROJO! Total eliminados: {estado_juego['V']['capturas']}")
        else:
            logs.append(f"BOT: {origen_not} → {destino_not}")
            
        tablero[destino[0]][destino[1]] = ficha
        tablero[origen[0]][origen[1]] = '-'
        
        movimientos_realizados.append({
            'origen': origen_not,
            'destino': destino_not,
            'log': logs[-1]
        })
    
    # Consumir el bonus del núcleo después de usarlo
    estado_juego['V']['doble_mov'] = False
    
    return movimientos_realizados, logs

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/nuevo_juego', methods=['POST'])
def nuevo_juego():
    data = request.json
    elo = int(data.get('elo', 100))
    
    session['tablero'] = inicializar_tablero()
    session['estado_juego'] = {
        'R': {'capturas': 0, 'doble_mov': False},
        'V': {'capturas': 0, 'doble_mov': False}
    }
    session['turno'] = 'V'
    session['elo'] = elo
    session['game_over'] = False
    session['winner'] = None
    
    # Bot juega primero
    movimientos, logs = jugar_turno_bot(session['tablero'], session['estado_juego'], session['elo'])
    session['turno'] = 'R'
    
    return jsonify({
        'tablero': session['tablero'],
        'estado': session['estado_juego'],
        'turno': session['turno'],
        'movimientos_bot': movimientos,
        'logs': logs,
        'game_over': False
    })

@app.route('/mover', methods=['POST'])
def mover():
    if session.get('game_over'):
        return jsonify({'error': 'El juego ha terminado'}), 400
    
    data = request.json
    origen_not = data.get('origen', '').upper()
    destino_not = data.get('destino', '').upper()
    
    origen_coords = a_coords(origen_not)
    destino_coords = a_coords(destino_not)
    
    tablero = session['tablero']
    estado_juego = session['estado_juego']
    
    if not origen_coords or not destino_coords:
        return jsonify({
            'error': 'Coordenadas inválidas',
            'log': f'ERROR: Coordenadas inválidas "{origen_not} {destino_not}". Usa formato A1-E5'
        }), 400
    
    if tablero[origen_coords[0]][origen_coords[1]] != 'R':
        return jsonify({
            'error': 'No hay ficha roja en el origen',
            'log': f'ERROR: La casilla {origen_not} no contiene tu ficha (R)'
        }), 400
    
    # Validación especial para movimiento vertical
    dx = abs(origen_coords[1] - destino_coords[1])
    dy = abs(origen_coords[0] - destino_coords[0])
    
    if dx == 0 and dy > 0:
        return jsonify({
            'error': 'Movimiento vertical no permitido',
            'log': f'ERROR: {origen_not} → {destino_not} | ¡NO PUEDES MOVERTE VERTICALMENTE! Solo horizontal o diagonal hacia abajo.'
        }), 400
    
    if not es_movimiento_valido('R', origen_coords, destino_coords, tablero):
        return jsonify({
            'error': 'Movimiento ilegal',
            'log': f'ERROR: {origen_not} → {destino_not} | Movimiento ilegal. Rojo solo puede: Horizontal o Diagonal ABAJO'
        }), 400
    
    # Ejecutar movimiento del jugador
    target = tablero[destino_coords[0]][destino_coords[1]]
    log_jugador = ""
    
    if target == 'N':
        estado_juego['R']['doble_mov'] = True
        log_jugador = f'JUGADOR: {origen_not} → {destino_not} | ¡CAPTURA NÚCLEO! +2 movimientos extra opcionales'
    elif target == 'V':
        estado_juego['R']['capturas'] += 1
        log_jugador = f'JUGADOR: {origen_not} → {destino_not} | ¡ELIMINA CENTINELA VERDE! Total eliminados: {estado_juego["R"]["capturas"]}'
    else:
        log_jugador = f'JUGADOR: {origen_not} → {destino_not}'
        
    tablero[destino_coords[0]][destino_coords[1]] = 'R'
    tablero[origen_coords[0]][origen_coords[1]] = '-'
    
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    # Verificar victoria del jugador (todas las fichas verdes eliminadas)
    fichas_verdes_restantes = len(encontrar_fichas(tablero, 'V'))
    if fichas_verdes_restantes == 0:
        session['game_over'] = True
        session['winner'] = 'R'
        return jsonify({
            'tablero': tablero,
            'estado': estado_juego,
            'game_over': True,
            'winner': 'R',
            'log': log_jugador,
            'victory_log': '¡TODAS LAS FICHAS VERDES ELIMINADAS! ¡¡¡VICTORIA DEL JUGADOR!!!'
        })
    
    # Turno del bot
    movimientos_bot, logs_bot = jugar_turno_bot(tablero, estado_juego, session['elo'])
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    # Verificar victoria del bot (todas las fichas rojas eliminadas)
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
            'victory_log': '¡TODAS LAS FICHAS ROJAS ELIMINADAS! ¡¡¡VICTORIA DEL BOT!!!'
        })
    
    return jsonify({
        'tablero': tablero,
        'estado': estado_juego,
        'movimientos_bot': movimientos_bot,
        'logs_bot': logs_bot,
        'game_over': False,
        'log': log_jugador
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
