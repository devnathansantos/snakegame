
from js import document, window
from pyodide.ffi import create_proxy
import random


# CONFIGURAÇÕES
GRID = 21
CELL = 20
PIXELS = GRID * CELL

canvas = document.getElementById("board")
ctx = canvas.getContext("2d")

score_element = document.getElementById("score")
best_element = document.getElementById("best")
overlay = document.getElementById("overlay")


# ESTADO DO JOGO
snake = [(7, 10), (6, 10), (5, 10)]

direction = (1, 0)
queued_direction = direction

food = (15, 10)

score = 0
best = int(window.localStorage.getItem("snake-best") or "0")

running = False
game_over_state = False

speed = 145
timer = None

# Mantém os eventos Python ativos
proxies = []

best_element.textContent = str(best).zfill(3)


# ATUALIZA PONTUAÇÃO E NÍVEL
def update_hud():

    score_element.textContent = str(score).zfill(3)

    best_element.textContent = str(best).zfill(3)

    level = min(10, score // 50 + 1)

    document.getElementById(
        "level"
    ).textContent = "NÍVEL " + str(level)


# MOSTRA UMA TELA
def show_message(title, text, button_text):

    document.getElementById(
        "overlay-title"
    ).textContent = title

    document.getElementById(
        "overlay-text"
    ).textContent = text

    document.getElementById(
        "overlay-start"
    ).textContent = button_text

    overlay.classList.remove("hidden")


# GERA UMA FRUTA
def place_food():

    global food

    empty_cells = [
        (x, y)
        for x in range(GRID)
        for y in range(GRID)
        if (x, y) not in snake
    ]

    if empty_cells:
        food = random.choice(empty_cells)


# DESENHA O TABULEIRO
def draw():

    ctx.fillStyle = "#0a1220"

    ctx.fillRect(
        0,
        0,
        PIXELS,
        PIXELS
    )

    # Grade
    ctx.strokeStyle = "#17243a"
    ctx.lineWidth = 1

    for n in range(GRID + 1):

        ctx.beginPath()

        ctx.moveTo(n * CELL, 0)
        ctx.lineTo(n * CELL, PIXELS)

        ctx.stroke()

        ctx.beginPath()

        ctx.moveTo(0, n * CELL)
        ctx.lineTo(PIXELS, n * CELL)

        ctx.stroke()

    # Fruta
    fx, fy = food

    ctx.shadowColor = "#ff6689"
    ctx.shadowBlur = 12

    ctx.fillStyle = "#ff6689"

    ctx.beginPath()

    ctx.arc(
        fx * CELL + 10,
        fy * CELL + 10,
        7,
        0,
        6.283
    )

    ctx.fill()

    ctx.shadowBlur = 0

    # Cobrinha
    for i, (x, y) in enumerate(snake):

        if i == 0:
            ctx.fillStyle = "#b8ff7c"
        else:
            ctx.fillStyle = (
                "#75d65d"
                if i % 2
                else "#59b94c"
            )

        ctx.beginPath()

        ctx.roundRect(
            x * CELL + 2,
            y * CELL + 2,
            16,
            16,
            5
        )

        ctx.fill()


# CONTROLES DE DIREÇÃO
def change_direction(dx, dy):

    global queued_direction

    # Não permite virar diretamente para trás
    if (dx, dy) != (
        -direction[0],
        -direction[1]
    ):

        queued_direction = (dx, dy)


# MOVIMENTAÇÃO PRINCIPAL
def tick():

    global direction
    global snake
    global score
    global best
    global speed

    if not running:
        return

    direction = queued_direction

    x, y = snake[0]

    new_head = (
        x + direction[0],
        y + direction[1]
    )

    # Colisão com as paredes
    if (
        new_head[0] < 0
        or new_head[0] >= GRID
        or new_head[1] < 0
        or new_head[1] >= GRID
    ):

        finish_game()
        return

    eating = new_head == food

    # Se não comer, a cauda sai da posição atual
    body = snake if eating else snake[:-1]

    # Colisão com o próprio corpo
    if new_head in body:

        finish_game()
        return

    # Adiciona a nova cabeça
    snake.insert(0, new_head)

    if eating:

        score += 10

        # Atualiza recorde
        if score > best:

            best = score

            window.localStorage.setItem(
                "snake-best",
                str(best)
            )

        place_food()
        update_hud()

        # Aumenta a velocidade conforme os pontos
        new_speed = max(
            75,
            145 - (score // 50) * 7
        )

        if new_speed != speed:

            speed = new_speed

            restart_timer()

    else:

        # Remove a última parte da cauda
        snake.pop()

    draw()


# REINICIA O TEMPORIZADOR
def restart_timer():

    global timer

    if timer is not None:

        window.clearInterval(timer)

    timer = window.setInterval(
        tick_proxy,
        speed
    )


# FIM DE JOGO
def finish_game():

    global running
    global game_over_state

    running = False
    game_over_state = True

    document.getElementById(
        "status"
    ).textContent = "FIM DE JOGO"

    show_message(
        "Fim de jogo!",
        f"Você fez {score} pontos. Recorde: {best}.",
        "Jogar novamente"
    )


# INICIAR
def start_game(event=None):

    global running

    if game_over_state:

        reset_game()

    running = True

    document.getElementById(
        "status"
    ).textContent = "EM JOGO"

    overlay.classList.add("hidden")

    if timer is None:

        restart_timer()


# PAUSAR
def pause_game(event=None):

    global running

    if running:

        running = False

        document.getElementById(
            "status"
        ).textContent = "PAUSADO"

        show_message(
            "Jogo pausado",
            "Sua partida está guardada.",
            "Continuar"
        )

    elif not game_over_state:

        start_game()


# REINICIAR PARTIDA
def reset_game(event=None):

    global snake
    global direction
    global queued_direction
    global score
    global running
    global game_over_state
    global speed

    snake = [
        (7, 10),
        (6, 10),
        (5, 10)
    ]

    direction = (1, 0)
    queued_direction = direction

    score = 0

    running = False
    game_over_state = False

    speed = 145

    place_food()
    update_hud()
    draw()

    document.getElementById(
        "status"
    ).textContent = "PRONTO"

    show_message(
        "Bora jogar?",
        "Pegue as frutas e evite as paredes.",
        "Começar partida"
    )

    restart_timer()


# TECLADO
def keyboard(event):

    key = event.key.lower()

    directions = {

        "arrowup": (0, -1),
        "w": (0, -1),

        "arrowdown": (0, 1),
        "s": (0, 1),

        "arrowleft": (-1, 0),
        "a": (-1, 0),

        "arrowright": (1, 0),
        "d": (1, 0)
    }

    if key in directions:

        event.preventDefault()

        change_direction(
            *directions[key]
        )

    elif key == " ":

        event.preventDefault()
        pause_game()

    elif key == "enter" and not running:

        start_game()


# EVENTOS DO HTML
tick_proxy = create_proxy(tick)
proxies.append(tick_proxy)


def bind_button(element_id, function):

    proxy = create_proxy(function)

    proxies.append(proxy)

    document.getElementById(
        element_id
    ).addEventListener(
        "click",
        proxy
    )


bind_button("start", start_game)
bind_button("overlay-start", start_game)
bind_button("pause", pause_game)
bind_button("restart", reset_game)


keyboard_proxy = create_proxy(keyboard)

proxies.append(keyboard_proxy)

document.addEventListener(
    "keydown",
    keyboard_proxy
)


# CONTROLES PARA CELULAR
for button in document.querySelectorAll(
    "[data-dir]"
):

    directions = {

        "up": (0, -1),
        "down": (0, 1),
        "left": (-1, 0),
        "right": (1, 0)
    }

    vector = directions[
        button.getAttribute("data-dir")
    ]

    proxy = create_proxy(
        lambda event, v=vector:
        change_direction(*v)
    )

    proxies.append(proxy)

    button.addEventListener(
        "click",
        proxy
    )


# PREPARA O JOGO
place_food()
update_hud()
draw()

