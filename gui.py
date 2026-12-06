import pygame
import math
import colorsys

from solver import build_path_map

BG_COLOR = (179, 179, 179)  # Фон окна
HEX_COLOR = (179, 179, 179) # Цвет заливки свободных гексагонов
LINE_COLOR = (0, 0, 0)      # Цвет сетки

# Цвета для пар
COLORS = {
    1: (219, 121, 121),   
    2: (46, 204, 113),  
    3: (92, 197, 229),  
    4: (241, 196, 15),
    5: (155, 89, 182),
    6: (230, 126, 34),
    7: (26, 188, 156),
    8: (231, 76, 60),  
}

radius = 50
width = math.sqrt(3) * radius
height = 2 * radius

def get_color(num):
    if num in COLORS:
        return COLORS[num]
    hue = ((num * 0.618033988749895) % 1.0)
    r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 0.9)
    return (int(r * 255), int(g * 255), int(b * 255))

def get_pixel_coordinates(x, y):
    pixel_x = x * width
    if y % 2 != 0:
        pixel_x += width / 2
    pixel_y = y * (height * 0.75)
    return pixel_x + 50, pixel_y + 60

def draw_hex(surface, color, center, width=0):
    points = get_hex_points(center)
    pygame.draw.polygon(surface, color, points, width)

def get_hex_points(center):
    points = []
    for i in range(6):
        angle_deg = 60 * i - 30 
        angle_rad = math.pi / 180 * angle_deg
        pt_x = center[0] + radius * math.cos(angle_rad)
        pt_y = center[1] + radius * math.sin(angle_rad)
        points.append((round(pt_x, 1), round(pt_y, 1)))
    return points

def run_gui(
        size, 
        board_setup, 
        found_solutions, 
        numbers, 
        pairs, 
        walls = None,
        initial_idx=0,
        on_state_change=None):
    if walls is None:
        walls = set()
    
    pygame.init()
    pygame.font.init()
    font = pygame.font.SysFont('Arial', 22, bold=True)
    num_font = pygame.font.SysFont('Arial', 26, bold=True)

    max_x = size["max_x"]
    max_y = size["max_y"]
    
    win_width = max(420, int((max_x + 1.5) * width + 15))
    win_height = int((max_y * 0.75 + 1.5) * height + 100)
    screen = pygame.display.set_mode((win_width, win_height))

    num_solutions = len(found_solutions)
    current_idx = (initial_idx % num_solutions) if num_solutions > 0 else 0
    
    running = True
    while running:
        if num_solutions > 0:
            pygame.display.set_caption(f"Решение {current_idx + 1} из {num_solutions}")
            current_solution_path = found_solutions[current_idx]
            current_path_map = build_path_map(current_solution_path, numbers, pairs)
        else:
            pygame.display.set_caption("Решений не найдено")
            current_solution_path = []
            current_path_map = {}

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_RIGHT and num_solutions > 0:
                    current_idx = (current_idx + 1) % num_solutions
                    if on_state_change is not None:
                        on_state_change(current_idx)
                elif event.key == pygame.K_LEFT and num_solutions > 0:
                    current_idx = (current_idx - 1) % num_solutions
                    if on_state_change is not None:
                        on_state_change(current_idx)
                    
        screen.fill(BG_COLOR)
        
        # Отрисовка сетки и пар
        for y in range(max_y + 1):
            for x in range(max_x + 1):
                coord = (x, y)
                center = get_pixel_coordinates(x, y)
                
                if coord in board_setup:
                    cell_color = get_color(board_setup[coord])
                else:
                    cell_color = HEX_COLOR 
                    
                draw_hex(screen, cell_color, center, width=0)
                draw_hex(screen, LINE_COLOR, center, width=4)

        # Отрисовка пути
        for num in numbers:
            line_color = get_color(num)
            pixel_points = []
            for coord in current_solution_path:
                if current_path_map.get(coord) == num:
                    pixel_points.append(get_pixel_coordinates(coord[0], coord[1]))
            
            if len(pixel_points) >= 2:
                pygame.draw.lines(screen, line_color, False, pixel_points, width=7)

        for coord,num in board_setup.items():
            center = get_pixel_coordinates(coord[0], coord[1])
            label = num_font.render(str(num), True, (0, 0, 0))
            label_rect = label.get_rect(center=center)
            screen.blit(label, label_rect)

        #Отрисовка стен
        for wall in walls:
            cell1, cell2 = list(wall)
            
            points1 = get_hex_points(get_pixel_coordinates(cell1[0], cell1[1]))
            points2 = get_hex_points(get_pixel_coordinates(cell2[0], cell2[1]))
            
            shared_points = []
            for p1 in points1:
                for p2 in points2:
                    if abs(p1[0] - p2[0]) < 2 and abs(p1[1] - p2[1]) < 2:
                        shared_points.append(p1)
                        break
            
            if len(shared_points) >= 2:
                pygame.draw.line(screen, (231, 76, 60), shared_points[0], shared_points[1], width=6)

        # Текст подсказки
        if num_solutions > 0:
            text = "Используй <- и -> для переключения | Esc/Q - выход"
        else:
            text = "Решений не найдено | Esc/Q - выход"

        help_text = font.render(text, True, (0, 0, 0))
        help_rect = help_text.get_rect(center=(win_width // 2, win_height - 30))
        screen.blit(help_text, help_rect)
        
        pygame.display.flip()

    if on_state_change is not None and num_solutions > 0:
        on_state_change(current_idx)
    
    pygame.quit()
    return current_idx