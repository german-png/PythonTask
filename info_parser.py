from collections import Counter

def parsing_coordinates(file):
    field_size = None
    size_defined = False
    board = {}
    walls = set()
    
    try:
        with open(file, 'r', encoding='utf-8') as file_obj:
            for line in file_obj:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                if line.startswith('SIZE'):
                    if size_defined:
                        print("Ошибка: Размер поля (SIZE) указан в файле более одного раза!")
                        return None, None, None

                    normalized = line.replace(':', ' ', 1)
                    parts = normalized.split()
                    if parts[0] != 'SIZE' or len(parts) != 3:
                        print(f"Ошибка чтения размера поля: '{line}'. Ожидается 'SIZE max_x max_y'.")
                        return None, None, None

                    try:
                        max_x, max_y = int(parts[1]), int(parts[2])
                    except ValueError:
                        print(f"Ошибка чтения размера поля: '{line}'. Размеры должны быть целыми числами.")
                        return None, None, None

                    if max_x < 0 or max_y < 0:
                        print(f"Ошибка: Размеры поля не могут быть отрицательными ({max_x}, {max_y})!")
                        return None, None, None

                    field_size = {"max_x": max_x, "max_y": max_y}
                    size_defined = True
                    continue

                if not size_defined:
                    print(f"Ошибка: Размер поля (SIZE) должен быть задан до строки '{line}'!")
                    return None, None, None

                if line.startswith('WALL'):
                    parts = line.split()
                    if parts[0] != 'WALL' or len(parts) != 5:
                        print(f"Ошибка чтения строки перегородки: '{line}'. Неверный формат.")
                        return None, None, None
                    try:
                        x1, y1, x2, y2 = int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])
                    except ValueError:
                        print(f"Ошибка чтения строки перегородки: '{line}'. Неверный формат.")
                        return None, None, None

                    if (
                        not (0 <= x1 <= field_size["max_x"])
                        or not (0 <= y1 <= field_size["max_y"])
                        or not (0 <= x2 <= field_size["max_x"])
                        or not (0 <= y2 <= field_size["max_y"])
                    ):
                        print(f"Ошибка: Перегородка '{line}' выходит за границы поля!")
                        return None, None, None

                    if (x1, y1) == (x2, y2) or (x2, y2) not in get_neighbours(x1, y1, field_size):
                        print(f"Ошибка: Перегородка '{line}' должна располагаться между соседними клетками!")
                        return None, None, None

                    walls.add(frozenset([(x1, y1), (x2, y2)]))
                    continue

                parts = line.split()
                if len(parts) != 3:
                    print(f"Ошибка чтения строки: '{line}'. Неверный формат.")
                    return None, None, None
                
                try:
                    x, y, value = int(parts[0]), int(parts[1]), int(parts[2])
                except ValueError:
                    print(f"Ошибка чтения строки: '{line}'. Неверный формат.")
                    return None, None, None

                if value <= 0:
                    print(f"Ошибка: Значение цифры должно быть положительным, получено {value}!")
                    return None, None, None

                
                if not (0 <= x <= field_size["max_x"]) or not (0 <= y <= field_size["max_y"]):
                    print(f"Ошибка: Точка ({x}, {y}) выходит за границы поля {field_size['max_x']}x{field_size['max_y']}!")
                    return None, None, None
                
                if (x, y) in board:
                    print(f"Ошибка: Координата ({x}, {y}) указана в файле дважды!")
                    return None, None, None
                
                board[(x, y)] = value

    except FileNotFoundError:
        print(f"Ошибка: Файл '{file}' не найден.")
        return None, None, None

    if not size_defined:
        print("Ошибка: В файле не указан размер поля (SIZE)!")
        return None, None, None

    if not board:
        print("Ошибка: В файле не указано ни одной пары цифр!")
        return None, None, None

    cnts = Counter(board.values())
    for num, count in cnts.items():
        if count != 2:
            print(f"Ошибка: Цифра {num} встречается {count} раз(а). Должно быть строго 2 (пара)!")
            return None, None, None
        
    return field_size, board, walls

def get_neighbours(x, y, size):
    if y % 2 == 0:
        candidates = [(x+1, y), (x-1, y), (x, y+1), (x, y-1), (x-1, y-1), (x-1, y+1)]
    else:
        candidates = [(x+1, y), (x-1, y), (x, y+1), (x, y-1), (x+1, y-1), (x+1, y+1)]
    
    neighbours = []
    for xn, yn in candidates:
        if 0 <= xn <= size["max_x"] and 0 <= yn <= size["max_y"]:
            neighbours.append((xn, yn))

    return neighbours

def hex_distance(c1, c2):
    x1, y1 = c1
    x2, y2 = c2

    q1 = x1 - (y1 - (y1 & 1)) // 2
    r1 = y1
    s1 = -q1 - r1

    q2 = x2 - (y2 - (y2 & 1)) // 2
    r2 = y2
    s2 = -q2 - r2

    return (abs(q1 - q2) + abs(r1 - r2) + abs(s1 - s2)) // 2