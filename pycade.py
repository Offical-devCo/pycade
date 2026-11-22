#!/usr/bin/env python3
"""
PYCADE - a tiny game collection for the macOS terminal.

Run:  python3 pycade.py
Needs: Python 3 (curses is built in). Terminal size 80x24 or bigger works best.

Games: Snake, Pong (vs CPU), Tic-Tac-Toe (vs computer), Hangman
"""
import curses
import json
import os
import random
import time

SCORE_FILE = os.path.expanduser("~/.pycade_scores.json")

GREEN, RED, YELLOW, CYAN, MAGENTA, BLUE = 1, 2, 3, 4, 5, 6


# ---------------------------------------------------------------- helpers
def load_scores():
    try:
        with open(SCORE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def record(key, value, mode="max"):
    scores = load_scores()
    if mode == "max":
        scores[key] = max(scores.get(key, 0), value)
    else:
        scores[key] = scores.get(key, 0) + value
    try:
        with open(SCORE_FILE, "w") as f:
            json.dump(scores, f)
    except OSError:
        pass


def init_colors():
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK
    for i, c in enumerate(
        [curses.COLOR_GREEN, curses.COLOR_RED, curses.COLOR_YELLOW,
         curses.COLOR_CYAN, curses.COLOR_MAGENTA, curses.COLOR_BLUE], 1):
        curses.init_pair(i, c, bg)


def col(n):
    return curses.color_pair(n)


def put(s, y, x, text, attr=0):
    h, w = s.getmaxyx()
    if y < 0 or y >= h or x >= w:
        return
    if x < 0:
        text = text[-x:]
        x = 0
    text = text[: w - x]
    if not text:
        return
    try:
        s.addstr(y, x, text, attr)
    except curses.error:
        pass


def center(s, y, text, attr=0):
    _, w = s.getmaxyx()
    put(s, y, max(0, (w - len(text)) // 2), text, attr)


def wait_key(s):
    s.timeout(-1)
    curses.flushinp()
    return s.getch()


def is_quit(k):
    return k in (ord("q"), ord("Q"), 27)


def message(s, title, lines, attr=0):
    s.erase()
    h, _ = s.getmaxyx()
    top = max(0, h // 2 - len(lines) // 2 - 2)
    center(s, top, title, attr | curses.A_BOLD)
    for i, line in enumerate(lines):
        center(s, top + 2 + i, line)
    center(s, top + 3 + len(lines), "Press any key...", curses.A_DIM)
    s.refresh()
    return wait_key(s)


def too_small(s):
    message(s, "Terminal too small", ["Make the window bigger and try again."], col(RED))


def box(s, y, x, h, w, attr=0):
    """Draw a box with its top-left corner at (y, x), outer size h x w."""
    put(s, y, x, "┌" + "─" * (w - 2) + "┐", attr)
    for r in range(1, h - 1):
        put(s, y + r, x, "│", attr)
        put(s, y + r, x + w - 1, "│", attr)
    put(s, y + h - 1, x, "└" + "─" * (w - 2) + "┘", attr)


# ------------------------------------------------------------------ snake
SNAKE_DIRS = {
    curses.KEY_UP: (-1, 0), ord("w"): (-1, 0), ord("W"): (-1, 0),
    curses.KEY_DOWN: (1, 0), ord("s"): (1, 0), ord("S"): (1, 0),
    curses.KEY_LEFT: (0, -1), ord("a"): (0, -1), ord("A"): (0, -1),
    curses.KEY_RIGHT: (0, 1), ord("d"): (0, 1), ord("D"): (0, 1),
}


def play_snake(s):
    while True:
        h, w = s.getmaxyx()
        cols = max(12, min((w - 2) // 2, 30))
        rows = max(8, min(h - 5, 20))
        if w < cols * 2 + 2 or h < rows + 4:
            return too_small(s)
        y0 = 2
        x0 = (w - (cols * 2 + 2)) // 2

        snake = [(rows // 2, cols // 2 - i) for i in range(3)]
        d = (0, 1)
        score = 0

        def new_food():
            taken = set(snake)
            free = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in taken]
            return random.choice(free) if free else None

        food = new_food()
        best = load_scores().get("snake", 0)
        dead = False

        while not dead:
            s.erase()
            center(s, 0, f"SNAKE   score {score}   best {max(best, score)}   (arrows/WASD, q quits)", col(GREEN))
            box(s, y0 - 1, x0, rows + 2, cols * 2 + 2, col(BLUE))
            if food:
                put(s, y0 + food[0], x0 + 1 + food[1] * 2, "● ", col(RED) | curses.A_BOLD)
            for i, (r, c) in enumerate(snake):
                put(s, y0 + r, x0 + 1 + c * 2, "██" if i else "▓▓", col(GREEN))
            s.refresh()

            tick = max(0.055, 0.13 - score * 0.002)
            end = time.time() + tick
            pending = None
            while True:
                rem = end - time.time()
                if rem <= 0:
                    break
                s.timeout(max(1, int(rem * 1000)))
                k = s.getch()
                if is_quit(k):
                    return
                nd = SNAKE_DIRS.get(k)
                if nd and (nd[0] != -d[0] or nd[1] != -d[1]):
                    pending = nd
            if pending:
                d = pending

            head = (snake[0][0] + d[0], snake[0][1] + d[1])
            grow = head == food
            if not grow:
                snake.pop()
            if not (0 <= head[0] < rows and 0 <= head[1] < cols) or head in snake:
                dead = True
                break
            snake.insert(0, head)
            if grow:
                score += 1
                food = new_food()
                if food is None:
                    break

        record("snake", score, "max")
        k = message(s, "GAME OVER" if dead else "YOU FILLED THE BOARD!",
                    [f"Score: {score}", "Any key = play again, q = menu"], col(RED))
        if is_quit(k):
            return


# three-line instruction helper not needed; pong below
# ------------------------------------------------------------------- pong
def play_pong(s):
    h, w = s.getmaxyx()
    fw = max(30, min(w - 2, 70))
    fh = max(10, min(h - 5, 20))
    if w < fw + 2 or h < fh + 4:
        return too_small(s)
    y0 = 2
    x0 = (w - fw - 2) // 2
    ph = max(3, fh // 4)
    target = 7

    py = cpy = (fh - ph) / 2
    pscore = cscore = 0

    def serve(direction):
        return fw / 2, fh / 2, 0.7 * direction, random.choice([-0.3, 0.3])

    bx, by, vx, vy = serve(random.choice([-1, 1]))
    frame = 1 / 30

    while True:
        t0 = time.time()
        s.timeout(0)
        while True:
            k = s.getch()
            if k == -1:
                break
            if is_quit(k):
                return
            if k in (curses.KEY_UP, ord("w"), ord("W")):
                py -= 2
            elif k in (curses.KEY_DOWN, ord("s"), ord("S")):
                py += 2
        py = max(0, min(fh - ph, py))

        # ball
        bx += vx
        by += vy
        if by < 0:
            by, vy = -by, -vy
        if by > fh - 1:
            by, vy = 2 * (fh - 1) - by, -vy

        # cpu paddle
        if vx > 0 or bx > fw / 2:
            diff = (by - ph / 2) - cpy
        else:
            diff = ((fh - ph) / 2) - cpy
        cpy += max(-0.42, min(0.42, diff))
        cpy = max(0, min(fh - ph, cpy))

        # paddle hits (player at column 1, cpu at column fw-2)
        if vx < 0 and bx <= 1.5:
            if int(py) <= int(by) <= int(py) + ph - 1:
                bx = 2.0
                vx = min(1.3, -vx * 1.06)
                vy = ((by - (py + ph / 2)) / (ph / 2)) * 0.6
            elif bx < 0:
                cscore += 1
                bx, by, vx, vy = serve(-1)
                time.sleep(0.5)
        elif vx > 0 and bx >= fw - 2.5:
            if int(cpy) <= int(by) <= int(cpy) + ph - 1:
                bx = fw - 3.0
                vx = -min(1.3, vx * 1.06)
                vy = ((by - (cpy + ph / 2)) / (ph / 2)) * 0.6
            elif bx > fw - 1:
                pscore += 1
                bx, by, vx, vy = serve(1)
                time.sleep(0.5)

        # draw
        s.erase()
        center(s, 0, f"PONG   YOU {pscore}  -  {cscore} CPU   (first to {target})   up/down or W/S, q quits", col(YELLOW))
        box(s, y0 - 1, x0, fh + 2, fw + 2, col(BLUE))
        for r in range(0, fh, 2):
            put(s, y0 + r, x0 + 1 + fw // 2, "┊", curses.A_DIM)
        for r in range(ph):
            put(s, y0 + int(py) + r, x0 + 2, "█", col(CYAN))
            put(s, y0 + int(cpy) + r, x0 + fw - 1, "█", col(RED))
        put(s, y0 + max(0, min(fh - 1, int(by))), x0 + 1 + max(0, min(fw - 1, int(bx))), "●", curses.A_BOLD)
        s.refresh()

        if pscore >= target or cscore >= target:
            won = pscore >= target
            if won:
                record("pong_wins", 1, "add")
            k = message(s, "YOU WIN!" if won else "CPU WINS",
                        [f"Final score: {pscore} - {cscore}", "Any key = rematch, q = menu"],
                        col(GREEN if won else RED))
            if is_quit(k):
                return
            py = cpy = (fh - ph) / 2
            pscore = cscore = 0
            bx, by, vx, vy = serve(random.choice([-1, 1]))

        spare = frame - (time.time() - t0)
        if spare > 0:
            time.sleep(spare)


# ------------------------------------------------------------ tic-tac-toe
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def winner(b):
    for a, c, d in LINES:
        if b[a] != " " and b[a] == b[c] == b[d]:
            return b[a]
    return None


def minimax(b, turn):
    w = winner(b)
    if w == "O":
        return 1
    if w == "X":
        return -1
    if " " not in b:
        return 0
    scores = []
    for i in range(9):
        if b[i] == " ":
            b[i] = turn
            scores.append(minimax(b, "X" if turn == "O" else "O"))
            b[i] = " "
    return max(scores) if turn == "O" else min(scores)


def ai_move(b):
    empty = [i for i in range(9) if b[i] == " "]
    if len(empty) == 9:
        return random.choice([0, 2, 4, 6, 8])
    if random.random() < 0.2:  # sometimes slips up so you can win
        return random.choice(empty)
    best, best_moves = -2, []
    for i in empty:
        b[i] = "O"
        sc = minimax(b, "X")
        b[i] = " "
        if sc > best:
            best, best_moves = sc, [i]
        elif sc == best:
            best_moves.append(i)
    return random.choice(best_moves)


def draw_ttt(s, b, stats, note=""):
    s.erase()
    h, w = s.getmaxyx()
    top = max(1, h // 2 - 6)
    center(s, top, "TIC-TAC-TOE", col(MAGENTA) | curses.A_BOLD)
    center(s, top + 1, f"You (X) {stats[0]}   Computer (O) {stats[1]}   Draws {stats[2]}")
    gx = max(0, (w - 11) // 2)
    gy = top + 3
    for r in range(3):
        put(s, gy + r * 2, gx, "   │   │   ")
        if r < 2:
            put(s, gy + r * 2 + 1, gx, "───┼───┼───")
        for c in range(3):
            i = r * 3 + c
            x = gx + c * 4 + 1
            if b[i] == "X":
                put(s, gy + r * 2, x, "X", col(RED) | curses.A_BOLD)
            elif b[i] == "O":
                put(s, gy + r * 2, x, "O", col(CYAN) | curses.A_BOLD)
            else:
                put(s, gy + r * 2, x, str(i + 1), curses.A_DIM)
    center(s, gy + 7, note or "Press 1-9 to place your X   (q = menu)")
    s.refresh()


def play_ttt(s):
    stats = [0, 0, 0]
    human_first = True
    while True:
        b = [" "] * 9
        turn = "X" if human_first else "O"
        while winner(b) is None and " " in b:
            draw_ttt(s, b, stats)
            if turn == "X":
                k = wait_key(s)
                if is_quit(k):
                    return
                if ord("1") <= k <= ord("9") and b[k - ord("1")] == " ":
                    b[k - ord("1")] = "X"
                    turn = "O"
            else:
                draw_ttt(s, b, stats, "Computer is thinking...")
                time.sleep(0.4)
                b[ai_move(b)] = "O"
                turn = "X"
        w = winner(b)
        if w == "X":
            stats[0] += 1
            record("ttt_wins", 1, "add")
            note = "You win!  Any key = next round, q = menu"
        elif w == "O":
            stats[1] += 1
            note = "Computer wins.  Any key = next round, q = menu"
        else:
            stats[2] += 1
            note = "Draw.  Any key = next round, q = menu"
        draw_ttt(s, b, stats, note)
        if is_quit(wait_key(s)):
            return
        human_first = not human_first


# ---------------------------------------------------------------- hangman
WORDS = (
    "python terminal keyboard monitor network program computer algorithm pixel "
    "arcade cursor window battery browser coffee guitar rocket planet jungle "
    "castle dragon wizard puzzle mystery harbor lantern compass voyage thunder "
    "blanket crystal meadow orange pepper whistle balloon journey kitchen "
    "library factory bridge island garden"
).split()

GALLOWS = [
    "  +---+\n  |   |\n      |\n      |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n      |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n  |   |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|   |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n      |\n=========",
]


def play_hangman(s):
    streak = 0
    while True:
        word = random.choice(WORDS)
        guessed = set()
        misses = 0
        while True:
            s.erase()
            h, w = s.getmaxyx()
            top = max(1, h // 2 - 8)
            center(s, top, f"HANGMAN   streak {streak}   (type letters, q = menu)", col(YELLOW) | curses.A_BOLD)
            art = GALLOWS[misses].split("\n")
            for i, line in enumerate(art):
                center(s, top + 2 + i, line.ljust(10), col(RED))
            shown = " ".join(ch if ch in guessed else "_" for ch in word)
            center(s, top + 11, shown, curses.A_BOLD)
            wrong = " ".join(sorted(g for g in guessed if g not in word))
            center(s, top + 13, f"Wrong: {wrong}   ({6 - misses} left)")
            s.refresh()
            if all(ch in guessed for ch in word):
                streak += 1
                record("hangman_wins", 1, "add")
                result = "You got it!"
                break
            if misses >= 6:
                streak = 0
                result = f"Out of guesses. The word was '{word}'."
                break
            k = wait_key(s)
            if k == 27:
                return
            if 65 <= k <= 90 or 97 <= k <= 122:
                ch = chr(k).lower()
                if ch == "q" and not guessed and misses == 0:
                    pass
                if ch not in guessed:
                    guessed.add(ch)
                    if ch not in word:
                        misses += 1
        k = message(s, result, [f"Word: {word}", "Any key = next word, Esc = menu"],
                    col(GREEN) if result.startswith("You") else col(RED))
        if k == 27:
            return


# ------------------------------------------------------------------- menu
GAMES = [
    ("Snake", play_snake, "Eat, grow, don't crash"),
    ("Pong", play_pong, "Beat the CPU to 7"),
    ("Tic-Tac-Toe", play_ttt, "You vs a mostly unbeatable computer"),
    ("Hangman", play_hangman, "Guess the word in 6 misses"),
]


def menu(s):
    sel = 0
    while True:
        s.erase()
        h, w = s.getmaxyx()
        top = max(1, h // 2 - 8)
        art = [
            "╔════════════════════════════════╗",
            "║             PYCADE             ║",
            "╚════════════════════════════════╝",
        ]
        for i, line in enumerate(art):
            center(s, top + i, line, col(CYAN) | curses.A_BOLD)
        for i, (name, _, desc) in enumerate(GAMES):
            y = top + 5 + i * 2
            if i == sel:
                center(s, y, f"▶ {i + 1}. {name:<12} {desc}", col(GREEN) | curses.A_BOLD)
            else:
                center(s, y, f"  {i + 1}. {name:<12} {desc}")
        sc = load_scores()
        center(s, top + 6 + len(GAMES) * 2,
               f"Snake best: {sc.get('snake', 0)}   Wins - Pong: {sc.get('pong_wins', 0)}  "
               f"Tic-Tac-Toe: {sc.get('ttt_wins', 0)}  Hangman: {sc.get('hangman_wins', 0)}",
               curses.A_DIM)
        center(s, top + 8 + len(GAMES) * 2, "↑/↓ + Enter, or press 1-4.   q = quit", curses.A_DIM)
        s.refresh()

        k = wait_key(s)
        if is_quit(k):
            return
        if k in (curses.KEY_UP, ord("k")):
            sel = (sel - 1) % len(GAMES)
        elif k in (curses.KEY_DOWN, ord("j")):
            sel = (sel + 1) % len(GAMES)
        elif ord("1") <= k <= ord("0") + len(GAMES):
            sel = k - ord("1")
            GAMES[sel][1](s)
        elif k in (10, 13, curses.KEY_ENTER):
            GAMES[sel][1](s)


def main(s):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    s.keypad(True)
    init_colors()
    menu(s)


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    print("Thanks for playing!")
