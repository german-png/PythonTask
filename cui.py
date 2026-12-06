from solver import build_path_map

def format_board_cui(size, board, walls=None, solution_path=None, numbers=None, pairs=None):
    if walls is None:
        walls = set()

    max_x = size["max_x"]
    max_y = size["max_y"]
    max_num = max(board.values(), default=1)

    cell_w = 3 if max_num < 10 else max(5, len(str(max_num)) + 2)
    if cell_w % 2 == 0:
        cell_w += 1
    step = cell_w + 1
    half_step = step // 2

    path_map = {}
    if solution_path is not None and numbers and pairs:
        path_map = build_path_map(solution_path, numbers, pairs)

    lines = []
    for y in range(max_y + 1):
        row_prefix = " " * half_step if y % 2 != 0 else ""
        row_parts = []
        for x in range(max_x + 1):
            coord = (x, y)
            if coord in board:
                token = f"[{board[coord]}]"
            elif coord in path_map:
                token = str(path_map[coord])
            else:
                token = "."
            row_parts.append(token.center(cell_w))

            if x < max_x:
                sep = "|" if frozenset([coord, (x + 1, y)]) in walls else " "
                row_parts.append(sep)

        lines.append(row_prefix + "".join(row_parts))

        if y < max_y:
            total_width = (max_x + 1) * step + half_step
            between = [" "] * total_width
            for x in range(max_x + 1):
                if y % 2 == 0:
                    col_left = x * step + half_step
                    if col_left < total_width:
                        between[col_left] = "\\" if frozenset([(x, y), (x, y + 1)]) in walls else " "
                    if x < max_x:
                        col_right = x * step + step
                        if col_right < total_width:
                            between[col_right] = "/" if frozenset([(x + 1, y), (x, y + 1)]) in walls else " "
                else:
                    col_left = x * step + half_step
                    if col_left < total_width:
                        between[col_left] = "/" if frozenset([(x, y), (x, y + 1)]) in walls else " "
                    if x < max_x:
                        col_right = x * step + step
                        if col_right < total_width:
                            between[col_right] = "\\" if frozenset([(x, y), (x + 1, y + 1)]) in walls else " "
            lines.append("".join(between).rstrip())

    return "\n".join(lines)


def format_solution_paths(solution_path, numbers, pairs):
    path_map = build_path_map(solution_path, numbers, pairs)
    grouped = {num: [] for num in numbers}
    for coord in solution_path:
        num = path_map.get(coord)
        if num in grouped:
            grouped[num].append(coord)

    lines = []
    for num in numbers:
        coords_str = " -> ".join(f"({x}, {y})" for x, y in grouped[num])
        lines.append(f"  Пара {num} (длина {len(grouped[num])}): {coords_str}")
    return "\n".join(lines)


def run_cui(
    size,
    board_setup,
    found_solutions,
    numbers,
    pairs,
    walls=None,
    initial_idx=0,
    interactive=True,
    on_state_change=None,
):
    if walls is None:
        walls = set()

    if not found_solutions:
        print(format_board_cui(size, board_setup, walls))
        print("\nРешений не найдено.")
        return 0

    num_solutions = len(found_solutions)
    current_idx = initial_idx % num_solutions

    while True:
        sol = found_solutions[current_idx]
        print(f"\n=== Решение {current_idx + 1} из {num_solutions} ===")
        print(format_board_cui(size, board_setup, walls, sol, numbers, pairs))
        print("Маршруты:")
        print(format_solution_paths(sol, numbers, pairs))
        print("Обозначения: [N] - точка пары, N - линия пути, | / \\ - перегородки")

        if on_state_change is not None:
            on_state_change(current_idx)

        if not interactive:
            return current_idx

        cmd = input("\nКоманда ([n] след., [p] пред., [номер] перейти, [q] выход): ").strip().lower()
        if cmd in ("q", "quit", "exit"):
            return current_idx
        elif cmd in ("n", "next", ""):
            current_idx = (current_idx + 1) % num_solutions
        elif cmd in ("p", "prev"):
            current_idx = (current_idx - 1) % num_solutions
        elif cmd.isdigit():
            target = int(cmd)
            if 1 <= target <= num_solutions:
                current_idx = target - 1
            else:
                print(f"Введите число от 1 до {num_solutions}.")
        else:
            print("Неизвестная команда.")