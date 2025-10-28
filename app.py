
from flask import Flask, render_template, request, jsonify, session
import random
import secrets
from replit import db
import hashlib

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config['PERMANENT_SESSION_LIFETIME'] = 2592000  # 30 días
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True

# Sistema extendido de bugs de código (50+ problemas)
BUG_PROBLEMS = [
    {'desc': 'Variable no definida', 'code': ['def suma(a, b):', '    resultado = a + b', '    print(resutado)', '    return resultado'], 'errorLine': 2, 'answer': 'print(resultado)'},
    {'desc': 'Paréntesis faltante', 'code': ['for i in range(10):', '    if i % 2 == 0:', '        print(i', '    else:', '        print("impar")'], 'errorLine': 2, 'answer': 'print(i)'},
    {'desc': 'Indentación incorrecta', 'code': ['def saludar(nombre):', 'print("Hola " + nombre)', '    return True'], 'errorLine': 1, 'answer': '    print("Hola " + nombre)'},
    {'desc': 'Dos puntos faltantes', 'code': ['x = 5', 'if x > 3', '    print("Mayor")'], 'errorLine': 1, 'answer': 'if x > 3:'},
    {'desc': 'Comillas sin cerrar', 'code': ['mensaje = "Hola mundo', 'print(mensaje)'], 'errorLine': 0, 'answer': 'mensaje = "Hola mundo"'},
    {'desc': 'Índice fuera de rango', 'code': ['lista = [1, 2, 3]', 'print(lista[5])'], 'errorLine': 1, 'answer': 'print(lista[2])'},
    {'desc': 'División por cero', 'code': ['x = 10', 'y = 0', 'resultado = x / y'], 'errorLine': 2, 'answer': 'resultado = x / 1'},
    {'desc': 'Tipo incorrecto', 'code': ['num = "5"', 'resultado = num + 10'], 'errorLine': 1, 'answer': 'resultado = int(num) + 10'},
    {'desc': 'Import mal escrito', 'code': ['import ramdom', 'x = ramdom.randint(1, 10)'], 'errorLine': 0, 'answer': 'import random'},
    {'desc': 'Función sin return', 'code': ['def multiplicar(a, b):', '    resultado = a * b'], 'errorLine': 1, 'answer': '    return resultado'},
    {'desc': 'Llave faltante', 'code': ['diccionario = {"clave": "valor"', 'print(diccionario)'], 'errorLine': 0, 'answer': 'diccionario = {"clave": "valor"}'},
    {'desc': 'Comparación con =', 'code': ['if x = 5:', '    print("Es 5")'], 'errorLine': 0, 'answer': 'if x == 5:'},
    {'desc': 'Nombre reservado', 'code': ['list = [1, 2, 3]', 'list.append(4)'], 'errorLine': 0, 'answer': 'my_list = [1, 2, 3]'},
    {'desc': 'Coma faltante', 'code': ['tupla = (1, 2 3, 4)'], 'errorLine': 0, 'answer': 'tupla = (1, 2, 3, 4)'},
    {'desc': 'Else sin if', 'code': ['x = 5', 'else:', '    print("No")'], 'errorLine': 1, 'answer': 'if x > 0:\n    print("Si")\nelse:'},
] + [
    {'desc': f'Error sintáctico {i}', 'code': [f'var{i} = [{i}, {i+1}', f'print(var{i})'], 'errorLine': 0, 'answer': f'var{i} = [{i}, {i+1}]'} for i in range(15, 55)
]

# Inicializar la lista de nombres en Replit DB si no existe
if 'nombres_registrados' not in db:
    db['nombres_registrados'] = []

if 'perfiles' not in db:
    db['perfiles'] = {}

if 'salas' not in db:
    db['salas'] = {}

if 'partidas_activas' not in db:
    db['partidas_activas'] = {}

if 'mapas_creados' not in db:
    db['mapas_creados'] = {}

# Sistema de monedas Replits
REPLITS_POR_VICTORIA = 10
REPLITS_POR_DERROTA = 3

# Tutoriales del Bot ReplitGen
TUTORIALES_BOT = [
    "¡Bienvenido! Soy ReplitGen 🤖. Usa las direcciones: up, down, left, right para mover tus centinelas.",
    "💡 Consejo: Captura el NÚCLEO (×) para obtener 2 movimientos extra en tu turno.",
    "💡 Estrategia: Los centinelas rojos pueden moverse en 4 direcciones cardinales.",
    "💡 Importante: Los centinelas verdes solo pueden moverse horizontalmente.",
    "💡 Victoria: Elimina 2 centinelas enemigos para ganar la partida.",
    "💡 Replits: Gana partidas para obtener monedas Replits y crear tus propios mapas.",
]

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
    
    if tablero[destino[0]][destino[1]] == ficha: return False
    
    if ficha == 'R':
        # Puede moverse en 4 direcciones cardinales (una casilla)
        if (dy == 1 and dx == 0) or (dy == 0 and dx == 1) or (dx == 1 and dy == 0) or (dx == 0 and dy == 1):
            return True
        return False
    elif ficha == 'V':
        # Puede moverse solo vertical (una casilla arriba o abajo)
        if dx == 0 and dy == 1:
            return True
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

@app.route('/qr')
def qr_code():
    # Obtener la URL del Repl con HTTPS
    repl_url = request.url_root
    # Asegurar que use HTTPS en producción
    if repl_url.startswith('http://'):
        repl_url = repl_url.replace('http://', 'https://')
    # Remover trailing slash
    repl_url = repl_url.rstrip('/')
    return render_template('qr.html', url=repl_url)

@app.route('/sesion_activa', methods=['GET'])
def sesion_activa():
    nombre = session.get('player_name')
    if nombre:
        perfiles = db.get('perfiles', {})
        if nombre in perfiles:
            return jsonify({
                'activa': True,
                'nombre': nombre,
                'elo': session.get('player_elo', 0),
                'victorias': session.get('victorias', 0),
                'replits': perfiles[nombre].get('replits', 0)
            })
    return jsonify({'activa': False})

@app.route('/verificar_nombre', methods=['POST'])
def verificar_nombre():
    data = request.json
    nombre = data.get('nombre', '').strip()
    
    if not nombre:
        return jsonify({'disponible': False, 'mensaje': 'Nombre vacío'})
    
    if len(nombre) > 20:
        return jsonify({'disponible': False, 'mensaje': 'Máximo 20 caracteres'})
    
    perfiles = db.get('perfiles', {})
    if nombre.lower() in [n.lower() for n in perfiles.keys()]:
        return jsonify({'disponible': False, 'mensaje': 'Nombre ya registrado'})
    
    return jsonify({'disponible': True})

@app.route('/registrar', methods=['POST'])
def registrar():
    data = request.json
    nombre = data.get('nombre', '').strip()
    password = data.get('password', '')
    
    if not nombre or len(nombre) < 3:
        return jsonify({'error': 'El nombre debe tener al menos 3 caracteres'}), 400
    
    if len(nombre) > 20:
        return jsonify({'error': 'El nombre no puede exceder 20 caracteres'}), 400
    
    if not password or len(password) < 6:
        return jsonify({'error': 'La contraseña debe tener al menos 6 caracteres'}), 400
    
    perfiles = db.get('perfiles', {})
    
    if nombre.lower() in [n.lower() for n in perfiles.keys()]:
        return jsonify({'error': 'El nombre de usuario ya existe'}), 400
    
    # Hash de la contraseña
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    # Crear perfil
    perfiles[nombre] = {
        'password_hash': password_hash,
        'elo': 0,
        'victorias': 0,
        'replits': 0,
        'mapas_creados': []
    }
    db['perfiles'] = perfiles
    
    # Iniciar sesión automáticamente
    session.permanent = True
    session['player_name'] = nombre
    session['player_elo'] = 0
    session['victorias'] = 0
    
    return jsonify({
        'success': True,
        'nombre': nombre,
        'elo': 0,
        'victorias': 0
    })

@app.route('/iniciar_sesion', methods=['POST'])
def iniciar_sesion():
    data = request.json
    nombre = data.get('nombre', '').strip()
    password = data.get('password', '')
    
    if not nombre or not password:
        return jsonify({'error': 'Nombre y contraseña son requeridos'}), 400
    
    perfiles = db.get('perfiles', {})
    
    # Buscar el perfil (case-insensitive)
    perfil_encontrado = None
    nombre_real = None
    for n, p in perfiles.items():
        if n.lower() == nombre.lower():
            perfil_encontrado = p
            nombre_real = n
            break
    
    if not perfil_encontrado:
        return jsonify({'error': 'Usuario no encontrado'}), 401
    
    # Verificar contraseña
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    if perfil_encontrado.get('password_hash') != password_hash:
        return jsonify({'error': 'Contraseña incorrecta'}), 401
    
    # Iniciar sesión
    session.permanent = True
    session['player_name'] = nombre_real
    session['player_elo'] = perfil_encontrado.get('elo', 0)
    session['victorias'] = perfil_encontrado.get('victorias', 0)
    
    return jsonify({
        'success': True,
        'nombre': nombre_real,
        'elo': perfil_encontrado.get('elo', 0),
        'victorias': perfil_encontrado.get('victorias', 0)
    })

@app.route('/cerrar_sesion', methods=['POST'])
def cerrar_sesion():
    session.clear()
    return jsonify({'success': True})

@app.route('/nuevo_juego', methods=['POST'])
def nuevo_juego():
    data = request.json
    elo = int(data.get('elo', 100))
    
    # Verificar que el usuario esté autenticado
    nombre = session.get('player_name')
    if not nombre:
        return jsonify({'error': 'Debes iniciar sesión primero'}), 401
    
    # Cargar perfil del jugador
    perfiles = db.get('perfiles', {})
    if nombre not in perfiles:
        return jsonify({'error': 'Perfil no encontrado'}), 404
    
    perfil = perfiles[nombre]
    session['player_elo'] = perfil.get('elo', 0)
    session['victorias'] = perfil.get('victorias', 0)
    session['replits'] = perfil.get('replits', 0)
    
    # No permitir booster si el jugador tiene ELO alto
    if session.get('player_elo', 0) >= 100 and elo >= 500:
        elo = 400  # Limitar el ELO del bot para jugadores avanzados
    
    # Cargar mapa personalizado si está especificado
    mapa_id = data.get('mapa_id')
    if mapa_id:
        mapas = db.get('mapas_creados', {})
        if mapa_id in mapas:
            session['tablero'] = mapas[mapa_id]['tablero']
            session['modo_infinito'] = mapas[mapa_id].get('modo_infinito', False)
        else:
            session['tablero'] = inicializar_tablero()
            session['modo_infinito'] = False
    else:
        session['tablero'] = inicializar_tablero()
        session['modo_infinito'] = False
    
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
    
    # Agregar consejo del Bot ReplitGen
    consejo_bot = random.choice(TUTORIALES_BOT)
    logs.insert(0, f"🤖 ReplitGen: {consejo_bot}")
    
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
        'player_elo': session.get('player_elo', 0),
        'victorias': session.get('victorias', 0),
        'replits': session.get('replits', 0)
    })

@app.route('/mover', methods=['POST'])
def mover():
    if session.get('game_over'):
        return jsonify({'error': 'El juego ha terminado'}), 400
    
    data = request.json
    direccion = data.get('movimiento', '').strip().lower()
    
    if direccion not in ['down', 'up', 'left', 'right']:
        return jsonify({
            'error': 'Dirección inválida',
            'log': f'ERROR: Dirección inválida "{direccion}". Usa down/up/left/right'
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
        # Calcular destino según dirección
        if direccion == 'down':
            nuevo_r, nuevo_c = r - 1, c  # down disminuye fila (hacia abajo en tablero visual)
        elif direccion == 'up':
            nuevo_r, nuevo_c = r + 1, c  # up aumenta fila (hacia arriba en tablero visual)
        elif direccion == 'left':
            nuevo_r, nuevo_c = r, c - 1
        else:  # right
            nuevo_r, nuevo_c = r, c + 1
        
        destino_temp = [nuevo_r, nuevo_c]
        
        if es_movimiento_valido('R', ficha_pos, destino_temp, tablero):
            origen_coords = ficha_pos
            destino_coords = destino_temp
            break
    
    if not origen_coords:
        return jsonify({
            'error': 'Movimiento no disponible',
            'log': f'ERROR: Ninguna ficha roja puede moverse hacia {direccion}'
        }), 400
    
    target = tablero[destino_coords[0]][destino_coords[1]]
    
    origen_not = a_notacion(origen_coords)
    destino_not = a_notacion(destino_coords)
    
    log_jugador = f'>> Mover {direccion.upper()} | {origen_not}→{destino_not}'
    
    if target == 'N':
        estado_juego['R']['doble_mov'] = True
        log_jugador += f'\n   EVENTO: ¡CAPTURA NÚCLEO! +2 movimientos'
    elif target == 'V':
        estado_juego['R']['capturas'] += 1
        log_jugador += f'\n   EVENTO: ¡ELIMINA CENTINELA V! Total: {estado_juego["R"]["capturas"]}'
        
    tablero[destino_coords[0]][destino_coords[1]] = 'R'
    tablero[origen_coords[0]][origen_coords[1]] = '-'
    
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    fichas_verdes_restantes = len(encontrar_fichas(tablero, 'V'))
    if fichas_verdes_restantes == 0:
        session['game_over'] = True
        session['winner'] = 'R'
        
        # Calcular ganancia de ELO y Replits
        bot_elo = session.get('elo', 100)
        player_elo = session.get('player_elo', 0)
        
        if bot_elo >= 1000:
            ganancia_elo = 20
        elif bot_elo >= 500:
            ganancia_elo = min(20, 10 + (bot_elo - 500) // 50)
        else:
            ganancia_elo = 5
        
        nuevo_elo = player_elo + ganancia_elo
        nuevas_victorias = session.get('victorias', 0) + 1
        nuevos_replits = session.get('replits', 0) + REPLITS_POR_VICTORIA
        
        session['player_elo'] = nuevo_elo
        session['victorias'] = nuevas_victorias
        session['replits'] = nuevos_replits
        
        # Guardar progreso en DB
        perfiles = db.get('perfiles', {})
        if session['player_name'] in perfiles:
            perfiles[session['player_name']]['elo'] = nuevo_elo
            perfiles[session['player_name']]['victorias'] = nuevas_victorias
            perfiles[session['player_name']]['replits'] = nuevos_replits
            db['perfiles'] = perfiles
        
        return jsonify({
            'tablero': tablero,
            'estado': estado_juego,
            'game_over': True,
            'winner': 'R',
            'log': log_jugador,
            'victory_log': f'¡VICTORIA! +{ganancia_elo} ELO | +{REPLITS_POR_VICTORIA} Replits',
            'movimientos_disponibles': [],
            'player_name': session.get('player_name', 'Jugador'),
            'player_elo': session.get('player_elo', 0),
            'replits': session.get('replits', 0),
            'elo_ganado': ganancia_elo
        })
    
    movimientos_bot, logs_bot = jugar_turno_bot(tablero, estado_juego, session['elo'])
    session['tablero'] = tablero
    session['estado_juego'] = estado_juego
    
    fichas_rojas_restantes = len(encontrar_fichas(tablero, 'R'))
    if fichas_rojas_restantes == 0:
        session['game_over'] = True
        session['winner'] = 'V'
        
        # Dar replits por derrota
        nuevos_replits = session.get('replits', 0) + REPLITS_POR_DERROTA
        session['replits'] = nuevos_replits
        
        perfiles = db.get('perfiles', {})
        if session['player_name'] in perfiles:
            perfiles[session['player_name']]['replits'] = nuevos_replits
            db['perfiles'] = perfiles
        
        return jsonify({
            'tablero': tablero,
            'estado': estado_juego,
            'movimientos_bot': movimientos_bot,
            'logs_bot': logs_bot,
            'game_over': True,
            'winner': 'V',
            'log': log_jugador,
            'victory_log': f'¡DERROTA! +{REPLITS_POR_DERROTA} Replits de consolación',
            'defeat_log': '💔 Has perdido esta batalla. ¡Analiza tus movimientos y vuelve más fuerte!',
            'movimientos_disponibles': [],
            'player_name': session.get('player_name', 'Jugador'),
            'player_elo': session.get('player_elo', 0),
            'replits': session.get('replits', 0),
            'elo_ganado': 0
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
        'player_elo': session.get('player_elo', 0)
    })

@app.route('/crear_mapa', methods=['POST'])
def crear_mapa():
    data = request.json
    nombre = session.get('player_name')
    
    if not nombre:
        return jsonify({'error': 'No hay sesión activa'}), 400
    
    tablero = data.get('tablero')
    nombre_mapa = data.get('nombre_mapa', 'Mi Mapa')
    modo_infinito = data.get('modo_infinito', False)
    
    # Validar que hay exactamente un spawn rojo y uno verde
    spawn_r = 0
    spawn_v = 0
    for fila in tablero:
        spawn_r += fila.count('R')
        spawn_v += fila.count('V')
    
    if spawn_r != 1 or spawn_v != 1:
        return jsonify({'error': 'Debe haber exactamente 1 spawn rojo y 1 spawn verde'}), 400
    
    mapa_id = secrets.token_hex(6)
    mapas = db.get('mapas_creados', {})
    
    mapas[mapa_id] = {
        'creador': nombre,
        'nombre': nombre_mapa,
        'tablero': tablero,
        'modo_infinito': modo_infinito,
        'jugadas': 0,
        'me_gusta': 0
    }
    
    db['mapas_creados'] = mapas
    
    perfiles = db.get('perfiles', {})
    if nombre in perfiles:
        if 'mapas_creados' not in perfiles[nombre]:
            perfiles[nombre]['mapas_creados'] = []
        perfiles[nombre]['mapas_creados'].append(mapa_id)
        db['perfiles'] = perfiles
    
    return jsonify({'success': True, 'mapa_id': mapa_id})

@app.route('/listar_mapas', methods=['GET'])
def listar_mapas():
    mapas = db.get('mapas_creados', {})
    mapas_lista = []
    
    for mapa_id, mapa_data in mapas.items():
        mapas_lista.append({
            'id': mapa_id,
            'nombre': mapa_data['nombre'],
            'creador': mapa_data['creador'],
            'jugadas': mapa_data.get('jugadas', 0),
            'me_gusta': mapa_data.get('me_gusta', 0)
        })
    
    return jsonify({'mapas': mapas_lista})

@app.route('/obtener_mapa/<mapa_id>', methods=['GET'])
def obtener_mapa(mapa_id):
    mapas = db.get('mapas_creados', {})
    
    if mapa_id not in mapas:
        return jsonify({'error': 'Mapa no encontrado'}), 404
    
    return jsonify({'mapa': mapas[mapa_id]})

@app.route('/crear_sala', methods=['POST'])
def crear_sala():
    nombre = session.get('player_name')
    victorias = session.get('victorias', 0)
    
    if not nombre:
        return jsonify({'error': 'No hay sesión activa'}), 400
    
    if victorias < 1:
        return jsonify({'error': 'Necesitas al menos 1 victoria para jugar multijugador'}), 400
    
    sala_id = secrets.token_hex(4)
    salas = db.get('salas', {})
    
    salas[sala_id] = {
        'host': nombre,
        'jugadores': [nombre],
        'estado': 'esperando',
        'max_jugadores': 2,
        'tiempo_turno': 10,
        'obstaculos_activos': True
    }
    
    db['salas'] = salas
    session['sala_actual'] = sala_id
    
    return jsonify({'sala_id': sala_id, 'success': True})

@app.route('/unirse_sala', methods=['POST'])
def unirse_sala():
    data = request.json
    sala_id = data.get('sala_id')
    nombre = session.get('player_name')
    victorias = session.get('victorias', 0)
    
    if not nombre:
        return jsonify({'error': 'No hay sesión activa'}), 400
    
    if victorias < 1:
        return jsonify({'error': 'Necesitas al menos 1 victoria'}), 400
    
    salas = db.get('salas', {})
    
    if sala_id not in salas:
        return jsonify({'error': 'Sala no encontrada'}), 400
    
    sala = salas[sala_id]
    
    if len(sala['jugadores']) >= sala['max_jugadores']:
        return jsonify({'error': 'Sala llena'}), 400
    
    if nombre not in sala['jugadores']:
        sala['jugadores'].append(nombre)
    
    if len(sala['jugadores']) == sala['max_jugadores']:
        sala['estado'] = 'en_juego'
    
    salas[sala_id] = sala
    db['salas'] = salas
    session['sala_actual'] = sala_id
    
    return jsonify({'success': True, 'sala': sala})

@app.route('/estado_sala/<sala_id>', methods=['GET'])
def estado_sala(sala_id):
    salas = db.get('salas', {})
    
    if sala_id not in salas:
        return jsonify({'error': 'Sala no encontrada'}), 400
    
    return jsonify({'sala': salas[sala_id]})

@app.route('/listar_salas', methods=['GET'])
def listar_salas():
    salas = db.get('salas', {})
    salas_disponibles = {k: v for k, v in salas.items() if v['estado'] == 'esperando'}
    
    return jsonify({'salas': salas_disponibles})

@app.route('/ranking', methods=['GET'])
def obtener_ranking():
    # Simulación de ranking - en producción usarías una base de datos
    if 'rankings' not in session:
        session['rankings'] = {}
    
    rankings = session.get('rankings', {})
    nombre_actual = session.get('player_name', 'Jugador')
    elo_actual = session.get('player_elo', 0)
    
    # Actualizar el ranking del jugador actual
    if nombre_actual:
        rankings[nombre_actual] = elo_actual
    
    # Ordenar por ELO descendente
    ranking_lista = sorted(rankings.items(), key=lambda x: x[1], reverse=True)[:10]
    
    session['rankings'] = rankings
    
    return jsonify({
        'ranking': ranking_lista,
        'player_name': nombre_actual,
        'player_elo': elo_actual
    })

@app.route('/consejo_bot', methods=['GET'])
def consejo_bot():
    consejo = random.choice(TUTORIALES_BOT)
    return jsonify({'consejo': consejo})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
