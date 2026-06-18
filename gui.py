import pygame
import math
import sys

BG_COLOR = (179, 179, 179)  # Фон окна
HEX_COLOR = (179, 179, 179) # Цвет заливки свободных гексагонов
LINE_COLOR = (0, 0, 0)      # Цвет сетки

# Цвета для пар
COLORS = {
    1: (219, 121, 121),   
    2: (46, 204, 113),  
    3: (92, 197, 229),  
    4: (241, 196, 15),  
}

radius = 50
width = math.sqrt(3) * radius
height = 2 * radius

def get_pixel_coordinates(x, y):
    pixel_x = x * width
    if y % 2 != 0:
        pixel_x += width / 2
    pixel_y = y * (height * 0.75)
    return pixel_x + 50, pixel_y + 60

def draw_hex(surface, color, center, width=0):
    points = []
    for i in range(6):
        angle_deg = 60 * i - 30 
        angle_rad = math.pi / 180 * angle_deg
        pt_x = center[0] + radius * math.cos(angle_rad)
        pt_y = center[1] + radius * math.sin(angle_rad)
        points.append((pt_x, pt_y))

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

def build_path_map(solution_path, numbers, pairs):
    path_map = {}
    current_tracking_num = numbers[0]
    num_idx = 0
    
    for coord in solution_path:
        path_map[coord] = current_tracking_num
        if coord == pairs[current_tracking_num][1]:
            num_idx += 1
            if num_idx < len(numbers):
                current_tracking_num = numbers[num_idx]
    return path_map

def run_gui(size, board_setup, found_solutions, numbers, pairs, walls = None):
    if walls is None:
        walls = set()
    
    pygame.init()
    pygame.font.init()
    font = pygame.font.SysFont('Arial', 22, bold=True)

    max_x = size["max_x"]
    max_y = size["max_y"]
    
    win_width = int((max_x + 1.5) * width + 15)
    win_height = int((max_y * 0.75 + 1.5) * height + 100)
    screen = pygame.display.set_mode((win_width, win_height))
    
    current_idx = 0
    num_solutions = len(found_solutions)
    
    running = True
    while running:
        pygame.display.set_caption(f"Решение {current_idx + 1} из {num_solutions}")
        
        current_solution_path = found_solutions[current_idx]
        current_path_map = build_path_map(current_solution_path, numbers, pairs)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    current_idx = (current_idx + 1) % num_solutions
                elif event.key == pygame.K_LEFT:
                    current_idx = (current_idx - 1) % num_solutions
                    
        screen.fill(BG_COLOR)
        
        # Отрисовка сетки и пар
        for y in range(max_y + 1):
            for x in range(max_x + 1):
                coord = (x, y)
                center = get_pixel_coordinates(x, y)
                
                if coord in board_setup:
                    num = board_setup[coord]
                    cell_color = COLORS.get(num, HEX_COLOR)
                else:
                    cell_color = HEX_COLOR 
                    
                draw_hex(screen, cell_color, center, width=0)
                draw_hex(screen, LINE_COLOR, center, width=4)

        # Отрисовка пути
        for num in numbers:
            line_color = COLORS.get(num, (255, 255, 255))
            pixel_points = []
            for coord in current_solution_path:
                if current_path_map.get(coord) == num:
                    pixel_center = get_pixel_coordinates(coord[0], coord[1])
                    pixel_points.append(pixel_center)
            
            if len(pixel_points) >= 2:
                pygame.draw.lines(screen, line_color, False, pixel_points, width=7)

        #Отрисовка стен
        for wall in walls:
            cell1, cell2 = list(wall)
            
            center1 = get_pixel_coordinates(cell1[0], cell1[1])
            center2 = get_pixel_coordinates(cell2[0], cell2[1])
            
            points1 = get_hex_points(center1)
            points2 = get_hex_points(center2)
            
            shared_points = []
            for p1 in points1:
                for p2 in points2:
                    if abs(p1[0] - p2[0]) < 2 and abs(p1[1] - p2[1]) < 2:
                        shared_points.append(p1)
                        break
            
            if len(shared_points) >= 2:
                pygame.draw.line(screen, (231, 76, 60), shared_points[0], shared_points[1], width=6)

        # Текст подсказки
        help_text = font.render("Используй <- и -> для переключения", True, (0, 0, 0))
        help_rect = help_text.get_rect(center=(win_width // 2, win_height - 30))
        screen.blit(help_text, help_rect)
        
        pygame.display.flip()
        
    pygame.quit()
    sys.exit()