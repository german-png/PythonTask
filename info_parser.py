from collections import Counter

def parsing_coordinates(file):
    field_size = {"max_x": 20, "max_y": 20}
    board = {}
    walls = set()
    
    try:
        with open(file, 'r', encoding='utf-8') as file_obj:
            for line in file_obj:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                if line.startswith('SIZE'):
                    parts = line.split()
                    field_size["max_x"] = int(parts[1])
                    field_size["max_y"] = int(parts[2])
                    continue
                
                if line.startswith('WALL'):
                    parts = line.split()
                    try:
                        x1, y1, x2, y2 = int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])
                        if not (0 <= x1 <= field_size["max_x"]) or not (0 <= y1 <= field_size["max_y"]) or \
                           not (0 <= x2 <= field_size["max_x"]) or not (0 <= y2 <= field_size["max_y"]):
                            print(f"Ошибка: Перегородка '{line}' выходит за границы поля!")
                            return None, None, None
                        
                        walls.add(frozenset([(x1, y1), (x2, y2)]))
                    except (ValueError, IndexError):
                        print(f"Ошибка чтения строки перегородки: '{line}'. Неверный формат.")
                        return None, None, None
                    continue

                try:
                    x_str, y_str, value_str = line.split()
                    x, y, value = int(x_str), int(y_str), int(value_str)
                except ValueError:
                    print(f"Ошибка чтения строки: '{line}'. Неверный формат.")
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
    
    values = list(board.values())
    cnts = Counter(values)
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