"""
RETRO FC PLATFORMER GAME
========================
Classic Family Computer-style platformer game
Features: Level saving, Leaderboard, Retro graphics
Author: Game Development Team
Version: 2.0
"""

import tkinter as tk
from tkinter import messagebox, font as tkfont
import json
import os
import time
from datetime import datetime
from pathlib import Path
import sys


class RetroGame:
    """Main game class - renamed to match import expectations"""
    
    # ========== GAME CONSTANTS ==========
    WINDOW_WIDTH = 800
    WINDOW_HEIGHT = 600
    FPS = 60
    FRAME_DELAY = 1000 // FPS
    
    # Physics
    GRAVITY = 0.6
    JUMP_POWER = -12
    MOVE_SPEED = 4
    MAX_FALL_SPEED = 15
    
    # Player
    PLAYER_WIDTH = 24
    PLAYER_HEIGHT = 32
    PLAYER_COLOR = "#FF0000"  # Red (Mario-style)
    
    # Enemy
    ENEMY_WIDTH = 24
    ENEMY_HEIGHT = 24
    ENEMY_COLOR = "#8B4513"  # Brown (Goomba-style)
    ENEMY_SPEED = 1.5
    
    # Coin
    COIN_SIZE = 16
    COIN_COLOR = "#FFD700"  # Gold
    
    # Colors (Retro FC Palette)
    COLOR_SKY = "#5C94FC"
    COLOR_GROUND = "#009900"
    COLOR_BRICK = "#CC6600"
    COLOR_TEXT = "#FFFFFF"
    COLOR_UI_BG = "#000000"
    
    # Scoring
    POINTS_COIN = 100
    POINTS_ENEMY = 200
    POINTS_LEVEL = 1000
    
    def __init__(self, root, user_data=None, db_config=None):
        """Initialize the game"""
        self.root = root
        self.user_data = user_data or {"username": "Player"}
        self.db_config = db_config
        
        # Window setup
        self.root.title("🎮 RETRO FC PLATFORMER")
        self.root.resizable(False, False)
        self.root.configure(bg=self.COLOR_UI_BG)
        
        # Create canvas
        self.canvas = tk.Canvas(
            root,
            width=self.WINDOW_WIDTH,
            height=self.WINDOW_HEIGHT,
            bg=self.COLOR_SKY,
            highlightthickness=0
        )
        self.canvas.pack(padx=5, pady=5)
        
        # Retro fonts
        try:
            self.font_large = tkfont.Font(family="Courier", size=20, weight="bold")
            self.font_medium = tkfont.Font(family="Courier", size=14, weight="bold")
            self.font_small = tkfont.Font(family="Courier", size=10, weight="bold")
        except:
            # Fallback fonts if Courier is not available
            self.font_large = tkfont.Font(size=20, weight="bold")
            self.font_medium = tkfont.Font(size=14, weight="bold")
            self.font_small = tkfont.Font(size=10, weight="bold")
        
        # Game state
        self.running = False
        self.paused = False
        self.game_over = False
        
        # Player state
        self.player_x = 50
        self.player_y = 400
        self.player_vx = 0
        self.player_vy = 0
        self.player_facing_right = True
        self.player_on_ground = False
        self.player_lives = 3
        
        # Game progress
        self.current_level = 1
        self.score = 0
        self.coins_collected = 0
        self.enemies_defeated = 0
        self.time_played = 0
        self.start_time = time.time()
        
        # Level objects
        self.platforms = []
        self.coins = []
        self.enemies = []
        self.goal = None
        
        # Controls
        self.keys = {
            'left': False,
            'right': False,
            'jump': False
        }
        
        # Animation
        self.frame_count = 0
        self.coin_animation = 0
        
        # Bind controls
        self.setup_controls()
        
        # Load saved progress
        self.load_game_progress()
        
        # Initialize level
        self.load_level(self.current_level)
        
        # Start game loop
        self.running = True
        self.game_loop()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)
    
    # ========== CONTROL SETUP ==========
    
    def setup_controls(self):
        """Setup keyboard controls"""
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
    
    def on_key_press(self, event):
        """Handle key press"""
        key = event.keysym.lower()
        
        if key in ['a', 'left']:
            self.keys['left'] = True
            self.player_facing_right = False
        elif key in ['d', 'right']:
            self.keys['right'] = True
            self.player_facing_right = True
        elif key in ['w', 'space', 'up']:
            self.keys['jump'] = True
        elif key == 'p':
            self.toggle_pause()
        elif key == 'escape':
            self.show_pause_menu()
    
    def on_key_release(self, event):
        """Handle key release"""
        key = event.keysym.lower()
        
        if key in ['a', 'left']:
            self.keys['left'] = False
        elif key in ['d', 'right']:
            self.keys['right'] = False
        elif key in ['w', 'space', 'up']:
            self.keys['jump'] = False
    
    def toggle_pause(self):
        """Toggle pause state"""
        self.paused = not self.paused
        if self.paused:
            self.save_game_progress()
    
    def show_pause_menu(self):
        """Show pause menu with options"""
        self.paused = True
        menu_window = tk.Toplevel(self.root)
        menu_window.title("PAUSE MENU")
        menu_window.resizable(False, False)
        menu_window.configure(bg=self.COLOR_UI_BG)
        menu_window.transient(self.root)
        menu_window.grab_set()
        
        # Center the menu
        menu_window.geometry("300x400")
        x = self.root.winfo_x() + (self.WINDOW_WIDTH - 300) // 2
        y = self.root.winfo_y() + (self.WINDOW_HEIGHT - 400) // 2
        menu_window.geometry(f"300x400+{x}+{y}")
        
        # Menu options
        tk.Label(menu_window, text="PAUSE MENU", font=self.font_large,
                bg=self.COLOR_UI_BG, fg=self.COLOR_TEXT).pack(pady=20)
        
        tk.Button(menu_window, text="RESUME", font=self.font_medium,
                 command=lambda: self.resume_game(menu_window),
                 bg="#006600", fg="white", width=15).pack(pady=10)
        
        tk.Button(menu_window, text="SAVE GAME", font=self.font_medium,
                 command=lambda: self.save_and_resume(menu_window),
                 bg="#000066", fg="white", width=15).pack(pady=10)
        
        tk.Button(menu_window, text="RESTART LEVEL", font=self.font_medium,
                 command=lambda: self.restart_level(menu_window),
                 bg="#660000", fg="white", width=15).pack(pady=10)
        
        tk.Button(menu_window, text="QUIT GAME", font=self.font_medium,
                 command=self.quit_game,
                 bg="#333333", fg="white", width=15).pack(pady=10)
        
        # Stats
        stats_frame = tk.Frame(menu_window, bg=self.COLOR_UI_BG)
        stats_frame.pack(pady=20)
        
        stats = [
            f"Level: {self.current_level}",
            f"Score: {self.score}",
            f"Coins: {self.coins_collected}",
            f"Lives: {self.player_lives}",
            f"Enemies: {self.enemies_defeated}"
        ]
        
        for stat in stats:
            tk.Label(stats_frame, text=stat, font=self.font_small,
                    bg=self.COLOR_UI_BG, fg=self.COLOR_TEXT).pack()
    
    def resume_game(self, menu_window):
        """Resume the game from pause menu"""
        menu_window.destroy()
        self.paused = False
    
    def save_and_resume(self, menu_window):
        """Save game and resume"""
        self.save_game_progress()
        messagebox.showinfo("Game Saved", "Progress has been saved!")
        menu_window.destroy()
        self.paused = False
    
    def restart_level(self, menu_window):
        """Restart current level"""
        menu_window.destroy()
        self.player_lives -= 1
        if self.player_lives <= 0:
            self.game_over = True
            self.show_game_over()
        else:
            self.load_level(self.current_level)
            self.paused = False
    
    def quit_game(self):
        """Quit the game"""
        self.save_game_progress()
        self.running = False
        self.root.destroy()
        sys.exit(0)
    
    # ========== LEVEL MANAGEMENT ==========
    
    def load_level(self, level_num):
        """Load a specific level"""
        self.current_level = level_num
        self.platforms = []
        self.coins = []
        self.enemies = []
        self.goal = None
        
        # Reset player position
        self.player_x = 50
        self.player_y = 400
        self.player_vx = 0
        self.player_vy = 0
        
        # Create level based on number
        if level_num == 1:
            self.create_level_1()
        elif level_num == 2:
            self.create_level_2()
        elif level_num == 3:
            self.create_level_3()
        elif level_num == 4:
            self.create_level_4()
        elif level_num == 5:
            self.create_level_5()
        else:
            # Victory - no more levels
            self.show_victory()
    
    def create_level_1(self):
        """Level 1: Tutorial - Easy introduction"""
        # Ground
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        # Platforms
        self.platforms.append({'x': 200, 'y': 450, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 350, 'y': 380, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 500, 'y': 310, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 650, 'y': 240, 'w': 100, 'h': 20, 'type': 'brick'})
        
        # Coins
        self.coins.append({'x': 250, 'y': 410, 'collected': False})
        self.coins.append({'x': 400, 'y': 340, 'collected': False})
        self.coins.append({'x': 550, 'y': 270, 'collected': False})
        self.coins.append({'x': 700, 'y': 200, 'collected': False})
        
        # Enemy
        self.enemies.append({'x': 400, 'y': 358, 'vx': 1, 'patrol_min': 350, 'patrol_max': 450, 'alive': True})
        
        # Goal
        self.goal = {'x': 700, 'y': 190, 'w': 30, 'h': 50}
    
    def create_level_2(self):
        """Level 2: Jumper - Focus on jumping"""
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        # Jumping platforms
        self.platforms.append({'x': 100, 'y': 480, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 220, 'y': 410, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 340, 'y': 340, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 460, 'y': 270, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 580, 'y': 200, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 680, 'y': 280, 'w': 100, 'h': 20, 'type': 'brick'})
        
        # Coins
        self.coins.append({'x': 140, 'y': 440, 'collected': False})
        self.coins.append({'x': 260, 'y': 370, 'collected': False})
        self.coins.append({'x': 380, 'y': 300, 'collected': False})
        self.coins.append({'x': 500, 'y': 230, 'collected': False})
        self.coins.append({'x': 620, 'y': 160, 'collected': False})
        self.coins.append({'x': 730, 'y': 240, 'collected': False})
        
        # Enemies
        self.enemies.append({'x': 260, 'y': 388, 'vx': 1, 'patrol_min': 220, 'patrol_max': 300, 'alive': True})
        self.enemies.append({'x': 500, 'y': 248, 'vx': 1, 'patrol_min': 460, 'patrol_max': 540, 'alive': True})
        
        self.goal = {'x': 730, 'y': 230, 'w': 30, 'h': 50}
    
    def create_level_3(self):
        """Level 3: Enemy Zone - More enemies"""
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        # Multiple platforms
        self.platforms.append({'x': 150, 'y': 470, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 320, 'y': 410, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 490, 'y': 350, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 320, 'y': 290, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 150, 'y': 230, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 550, 'y': 190, 'w': 200, 'h': 20, 'type': 'brick'})
        
        # Coins
        self.coins.append({'x': 210, 'y': 430, 'collected': False})
        self.coins.append({'x': 380, 'y': 370, 'collected': False})
        self.coins.append({'x': 550, 'y': 310, 'collected': False})
        self.coins.append({'x': 380, 'y': 250, 'collected': False})
        self.coins.append({'x': 210, 'y': 190, 'collected': False})
        self.coins.append({'x': 650, 'y': 150, 'collected': False})
        
        # Multiple enemies
        self.enemies.append({'x': 210, 'y': 448, 'vx': 1.2, 'patrol_min': 150, 'patrol_max': 270, 'alive': True})
        self.enemies.append({'x': 380, 'y': 388, 'vx': 1.2, 'patrol_min': 320, 'patrol_max': 440, 'alive': True})
        self.enemies.append({'x': 550, 'y': 328, 'vx': 1.2, 'patrol_min': 490, 'patrol_max': 610, 'alive': True})
        self.enemies.append({'x': 650, 'y': 168, 'vx': 1.5, 'patrol_min': 550, 'patrol_max': 750, 'alive': True})
        
        self.goal = {'x': 720, 'y': 140, 'w': 30, 'h': 50}
    
    def create_level_4(self):
        """Level 4: Precision - Narrow platforms"""
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        # Narrow platforms
        self.platforms.append({'x': 100, 'y': 480, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 200, 'y': 420, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 300, 'y': 360, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 400, 'y': 300, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 500, 'y': 240, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 600, 'y': 180, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 680, 'y': 250, 'w': 100, 'h': 20, 'type': 'brick'})
        
        # Coins on each platform
        for plat in self.platforms[1:]:
            self.coins.append({'x': plat['x'] + plat['w']//2, 'y': plat['y'] - 40, 'collected': False})
        
        # Strategic enemies
        self.enemies.append({'x': 235, 'y': 398, 'vx': 1, 'patrol_min': 200, 'patrol_max': 270, 'alive': True})
        self.enemies.append({'x': 435, 'y': 278, 'vx': 1, 'patrol_min': 400, 'patrol_max': 470, 'alive': True})
        self.enemies.append({'x': 730, 'y': 228, 'vx': 1.5, 'patrol_min': 680, 'patrol_max': 780, 'alive': True})
        
        self.goal = {'x': 730, 'y': 200, 'w': 30, 'h': 50}
    
    def create_level_5(self):
        """Level 5: Final Challenge - Everything combined"""
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        # Complex layout
        self.platforms.append({'x': 80, 'y': 490, 'w': 90, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 200, 'y': 440, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 300, 'y': 390, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 400, 'y': 330, 'w': 90, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 520, 'y': 270, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 620, 'y': 210, 'w': 70, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 500, 'y': 150, 'w': 90, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 650, 'y': 100, 'w': 130, 'h': 20, 'type': 'brick'})
        
        # Many coins
        coin_positions = [
            (125, 450), (235, 400), (335, 350), (445, 290),
            (555, 230), (655, 170), (545, 110), (715, 60)
        ]
        for x, y in coin_positions:
            self.coins.append({'x': x, 'y': y, 'collected': False})
        
        # Many enemies
        self.enemies.append({'x': 125, 'y': 468, 'vx': 1, 'patrol_min': 80, 'patrol_max': 170, 'alive': True})
        self.enemies.append({'x': 235, 'y': 418, 'vx': 1, 'patrol_min': 200, 'patrol_max': 270, 'alive': True})
        self.enemies.append({'x': 445, 'y': 308, 'vx': 1.2, 'patrol_min': 400, 'patrol_max': 490, 'alive': True})
        self.enemies.append({'x': 555, 'y': 248, 'vx': 1.2, 'patrol_min': 520, 'patrol_max': 590, 'alive': True})
        self.enemies.append({'x': 715, 'y': 78, 'vx': 1.5, 'patrol_min': 650, 'patrol_max': 780, 'alive': True})
        
        self.goal = {'x': 750, 'y': 50, 'w': 30, 'h': 50}
    
    # ========== GAME LOGIC ==========
    
    def update_physics(self):
        """Update player physics"""
        # Horizontal movement
        if self.keys['left']:
            self.player_vx = -self.MOVE_SPEED
        elif self.keys['right']:
            self.player_vx = self.MOVE_SPEED
        else:
            self.player_vx = 0
        
        # Apply gravity
        self.player_vy += self.GRAVITY
        if self.player_vy > self.MAX_FALL_SPEED:
            self.player_vy = self.MAX_FALL_SPEED
        
        # Jump
        if self.keys['jump'] and self.player_on_ground:
            self.player_vy = self.JUMP_POWER
            self.player_on_ground = False
        
        # Update position
        new_x = self.player_x + self.player_vx
        new_y = self.player_y + self.player_vy
        
        # Check horizontal collision
        if not self.check_platform_collision(new_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT):
            if 0 <= new_x <= self.WINDOW_WIDTH - self.PLAYER_WIDTH:
                self.player_x = new_x
        
        # Check vertical collision
        self.player_on_ground = False
        platform = self.check_platform_collision(self.player_x, new_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT)
        
        if platform:
            if self.player_vy > 0:  # Falling down
                self.player_y = platform['y'] - self.PLAYER_HEIGHT
                self.player_vy = 0
                self.player_on_ground = True
            elif self.player_vy < 0:  # Jumping up
                self.player_y = platform['y'] + platform['h']
                self.player_vy = 0
        else:
            self.player_y = new_y
        
        # Check death (fall off screen)
        if self.player_y > self.WINDOW_HEIGHT:
            self.lose_life()
    
    def check_platform_collision(self, x, y, w, h):
        """Check collision with platforms"""
        for platform in self.platforms:
            if (x + w > platform['x'] and
                x < platform['x'] + platform['w'] and
                y + h > platform['y'] and
                y < platform['y'] + platform['h']):
                return platform
        return None
    
    def update_enemies(self):
        """Update enemy AI and collision"""
        for enemy in self.enemies:
            if not enemy['alive']:
                continue
            
            # Patrol movement
            enemy['x'] += enemy['vx']
            
            # Reverse at patrol boundaries
            if enemy['x'] <= enemy['patrol_min'] or enemy['x'] >= enemy['patrol_max']:
                enemy['vx'] = -enemy['vx']
            
            # Check collision with player
            if self.check_collision(
                self.player_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT,
                enemy['x'], enemy['y'], self.ENEMY_WIDTH, self.ENEMY_HEIGHT
            ):
                # Player jumping on enemy?
                if self.player_vy > 0 and self.player_y + self.PLAYER_HEIGHT - 5 < enemy['y']:
                    enemy['alive'] = False
                    self.score += self.POINTS_ENEMY
                    self.enemies_defeated += 1
                    self.player_vy = -8  # Bounce
                else:
                    self.lose_life()
    
    def update_coins(self):
        """Check coin collection"""
        for coin in self.coins:
            if coin['collected']:
                continue
            
            if self.check_collision(
                self.player_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT,
                coin['x'] - self.COIN_SIZE//2, coin['y'] - self.COIN_SIZE//2,
                self.COIN_SIZE, self.COIN_SIZE
            ):
                coin['collected'] = True
                self.coins_collected += 1
                self.score += self.POINTS_COIN
    
    def check_collision(self, x1, y1, w1, h1, x2, y2, w2, h2):
        """Check if two rectangles collide"""
        return (x1 + w1 > x2 and x1 < x2 + w2 and
                y1 + h1 > y2 and y1 < y2 + h2)
    
    def check_goal(self):
        """Check if player reached goal"""
        if self.goal and self.check_collision(
            self.player_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT,
            self.goal['x'], self.goal['y'], self.goal['w'], self.goal['h']
        ):
            self.complete_level()
    
    def lose_life(self):
        """Player loses a life"""
        self.player_lives -= 1
        
        if self.player_lives <= 0:
            self.game_over = True
            self.show_game_over()
        else:
            # Reset position
            self.player_x = 50
            self.player_y = 400
            self.player_vx = 0
            self.player_vy = 0
            self.paused = True
            self.canvas.after(1000, lambda: setattr(self, 'paused', False))
    
    def complete_level(self):
        """Complete current level"""
        self.score += self.POINTS_LEVEL
        self.save_game_progress()
        
        next_level = self.current_level + 1
        
        if next_level > 5:
            self.show_victory()
        else:
            self.paused = True
            messagebox.showinfo(
                "LEVEL COMPLETE!",
                f"🎉 Level {self.current_level} Cleared!\n\n"
                f"Score: {self.score}\n"
                f"Coins: {self.coins_collected}\n\n"
                f"Loading Level {next_level}..."
            )
            self.load_level(next_level)
            self.paused = False
    
    # ========== RENDERING ==========
    
    def render(self):
        """Render all game objects"""
        self.canvas.delete('all')
        
        # Background
        self.canvas.create_rectangle(
            0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
            fill=self.COLOR_SKY, outline=''
        )
        
        # Platforms
        for platform in self.platforms:
            color = self.COLOR_GROUND if platform['type'] == 'ground' else self.COLOR_BRICK
            self.canvas.create_rectangle(
                platform['x'], platform['y'],
                platform['x'] + platform['w'],
                platform['y'] + platform['h'],
                fill=color, outline='#000000', width=2
            )
            
            # Brick pattern for non-ground platforms
            if platform['type'] == 'brick':
                for i in range(0, platform['w'], 20):
                    self.canvas.create_line(
                        platform['x'] + i, platform['y'],
                        platform['x'] + i, platform['y'] + platform['h'],
                        fill='#000000'
                    )
        
        # Coins
        self.coin_animation = (self.coin_animation + 1) % 20
        for coin in self.coins:
            if not coin['collected']:
                offset = -2 if self.coin_animation < 10 else 2
                self.canvas.create_oval(
                    coin['x'] - self.COIN_SIZE//2,
                    coin['y'] - self.COIN_SIZE//2 + offset,
                    coin['x'] + self.COIN_SIZE//2,
                    coin['y'] + self.COIN_SIZE//2 + offset,
                    fill=self.COIN_COLOR, outline='#FFA500', width=2
                )
                # Shine effect
                self.canvas.create_oval(
                    coin['x'] - 4, coin['y'] - 4 + offset,
                    coin['x'], coin['y'] + offset,
                    fill='#FFFFE0', outline=''
                )
        
        # Enemies
        for enemy in self.enemies:
            if enemy['alive']:
                self.canvas.create_rectangle(
                    enemy['x'], enemy['y'],
                    enemy['x'] + self.ENEMY_WIDTH,
                    enemy['y'] + self.ENEMY_HEIGHT,
                    fill=self.ENEMY_COLOR, outline='#000000', width=2
                )
                # Eyes
                eye_offset = 5 if enemy['vx'] > 0 else 15
                self.canvas.create_oval(
                    enemy['x'] + eye_offset, enemy['y'] + 8,
                    enemy['x'] + eye_offset + 6, enemy['y'] + 14,
                    fill='#FFFFFF', outline='#000000'
                )
        
        # Goal flag
        if self.goal:
            # Pole
            self.canvas.create_rectangle(
                self.goal['x'] + 5, self.goal['y'],
                self.goal['x'] + 10, self.goal['y'] + self.goal['h'],
                fill='#654321', outline='#000000', width=2
            )
            # Flag
            flag_points = [
                self.goal['x'] + 10, self.goal['y'],
                self.goal['x'] + 30, self.goal['y'] + 10,
                self.goal['x'] + 10, self.goal['y'] + 20
            ]
            self.canvas.create_polygon(
                flag_points, fill='#00FF00', outline='#008000', width=2
            )
        
        # Player
        self.canvas.create_rectangle(
            self.player_x, self.player_y,
            self.player_x + self.PLAYER_WIDTH,
            self.player_y + self.PLAYER_HEIGHT,
            fill=self.PLAYER_COLOR, outline='#8B0000', width=2
        )
        # Player eyes
        eye_x = self.player_x + 5 if not self.player_facing_right else self.player_x + 15
        self.canvas.create_oval(
            eye_x, self.player_y + 8,
            eye_x + 6, self.player_y + 14,
            fill='#FFFFFF', outline='#000000'
        )
        
        # UI
        self.render_ui()
        
        # Pause overlay
        if self.paused:
            self.canvas.create_rectangle(
                0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                fill='#000000', stipple='gray50'
            )
            self.canvas.create_text(
                self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2,
                text="PAUSED", fill='#FFFFFF',
                font=self.font_large
            )
    
    def render_ui(self):
        """Render UI elements"""
        # Top bar
        self.canvas.create_rectangle(
            0, 0, self.WINDOW_WIDTH, 50,
            fill=self.COLOR_UI_BG, outline=''
        )
        
        # Score
        self.canvas.create_text(
            100, 25,
            text=f"SCORE: {self.score}",
            fill=self.COLOR_TEXT,
            font=self.font_medium
        )
        
        # Coins
        self.canvas.create_text(
            250, 25,
            text=f"COINS: {self.coins_collected}",
            fill="#FFD700",
            font=self.font_medium
        )
        
        # Lives
        self.canvas.create_text(
            400, 25,
            text=f"LIVES: {self.player_lives}",
            fill="#FF0000",
            font=self.font_medium
        )
        
        # Level
        self.canvas.create_text(
            550, 25,
            text=f"LEVEL: {self.current_level}/5",
            fill="#00FF00",
            font=self.font_medium
        )
        
        # Time
        elapsed_time = int(time.time() - self.start_time)
        minutes = elapsed_time // 60
        seconds = elapsed_time % 60
        self.canvas.create_text(
            700, 25,
            text=f"TIME: {minutes:02d}:{seconds:02d}",
            fill="#FFFFFF",
            font=self.font_medium
        )
        
        # Bottom status bar
        self.canvas.create_rectangle(
            0, self.WINDOW_HEIGHT - 30, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
            fill=self.COLOR_UI_BG, outline=''
        )
        
        # Controls hint
        controls_text = "CONTROLS: A/← = LEFT | D/→ = RIGHT | W/SPACE = JUMP | P = PAUSE | ESC = MENU"
        self.canvas.create_text(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 15,
            text=controls_text,
            fill=self.COLOR_TEXT,
            font=self.font_small
        )
    
    # ========== GAME LOOP ==========
    
    def game_loop(self):
        """Main game loop"""
        if not self.running:
            return
        
        # Update game state
        if not self.paused and not self.game_over:
            self.update_physics()
            self.update_enemies()
            self.update_coins()
            self.check_goal()
            self.time_played += 1/self.FPS
        
        # Render
        self.render()
        
        # Schedule next frame
        self.root.after(self.FRAME_DELAY, self.game_loop)
    
    # ========== SAVE/LOAD SYSTEM ==========
    
    def save_game_progress(self):
        """Save game progress to file"""
        save_data = {
            'username': self.user_data.get('username', 'Player'),
            'level': self.current_level,
            'score': self.score,
            'coins_collected': self.coins_collected,
            'enemies_defeated': self.enemies_defeated,
            'lives': self.player_lives,
            'save_time': datetime.now().isoformat()
        }
        
        # Save to local file
        save_dir = Path("saves")
        save_dir.mkdir(exist_ok=True)
        save_file = save_dir / f"{self.user_data.get('username', 'player')}_save.json"
        
        try:
            with open(save_file, 'w') as f:
                json.dump(save_data, f, indent=2)
            print(f"Game saved to {save_file}")
        except Exception as e:
            print(f"Failed to save to file: {e}")
    
    def load_game_progress(self):
        """Load game progress from file"""
        save_file = Path("saves") / f"{self.user_data.get('username', 'player')}_save.json"
        
        if save_file.exists():
            try:
                with open(save_file, 'r') as f:
                    save_data = json.load(f)
                
                # Load saved data
                self.current_level = save_data.get('level', 1)
                self.score = save_data.get('score', 0)
                self.coins_collected = save_data.get('coins_collected', 0)
                self.enemies_defeated = save_data.get('enemies_defeated', 0)
                self.player_lives = save_data.get('lives', 3)
                
                print(f"Loaded save for {save_data.get('username')}")
            except Exception as e:
                print(f"Failed to load save: {e}")
    
    # ========== GAME STATES ==========
    
    def show_game_over(self):
        """Show game over screen"""
        self.paused = True
        self.running = False
        
        # Save final score
        self.save_game_progress()
        
        # Game over overlay
        self.canvas.create_rectangle(
            0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
            fill='#000000', outline=''
        )
        
        # Game over text
        self.canvas.create_text(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 - 50,
            text="GAME OVER",
            fill='#FF0000',
            font=self.font_large
        )
        
        # Final stats
        stats = [
            f"Final Score: {self.score}",
            f"Level Reached: {self.current_level}",
            f"Coins Collected: {self.coins_collected}",
            f"Enemies Defeated: {self.enemies_defeated}",
            f"Time Played: {int(time.time() - self.start_time)}s"
        ]
        
        for i, stat in enumerate(stats):
            self.canvas.create_text(
                self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 + i * 30,
                text=stat,
                fill='#FFFFFF',
                font=self.font_medium
            )
        
        # Restart button
        restart_btn = tk.Button(
            self.root,
            text="PLAY AGAIN",
            command=self.restart_game,
            font=self.font_medium,
            bg='#006600',
            fg='white',
            padx=20,
            pady=10
        )
        self.canvas.create_window(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 100,
            window=restart_btn
        )
        
        # Quit button
        quit_btn = tk.Button(
            self.root,
            text="QUIT",
            command=self.quit_game,
            font=self.font_medium,
            bg='#660000',
            fg='white',
            padx=20,
            pady=10
        )
        self.canvas.create_window(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 50,
            window=quit_btn
        )
    
    def show_victory(self):
        """Show victory screen"""
        self.paused = True
        self.running = False
        
        # Save final score
        self.save_game_progress()
        
        # Victory overlay
        self.canvas.create_rectangle(
            0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
            fill='#000000', outline=''
        )
        
        # Victory text
        self.canvas.create_text(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 - 100,
            text="🎉 CONGRATULATIONS! 🎉",
            fill='#00FF00',
            font=self.font_large
        )
        
        self.canvas.create_text(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 - 50,
            text="YOU BEAT THE GAME!",
            fill='#FFFF00',
            font=self.font_medium
        )
        
        # Final stats
        stats = [
            f"Final Score: {self.score}",
            f"Total Coins: {self.coins_collected}",
            f"Total Enemies: {self.enemies_defeated}",
            f"Time: {int(time.time() - self.start_time)}s",
            f"Perfect Game!"
        ]
        
        for i, stat in enumerate(stats):
            self.canvas.create_text(
                self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 + i * 30,
                text=stat,
                fill='#FFFFFF',
                font=self.font_medium
            )
        
        # Restart button
        restart_btn = tk.Button(
            self.root,
            text="PLAY AGAIN",
            command=self.restart_game,
            font=self.font_medium,
            bg='#006600',
            fg='white',
            padx=20,
            pady=10
        )
        self.canvas.create_window(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 100,
            window=restart_btn
        )
        
        # Quit button
        quit_btn = tk.Button(
            self.root,
            text="QUIT",
            command=self.quit_game,
            font=self.font_medium,
            bg='#660000',
            fg='white',
            padx=20,
            pady=10
        )
        self.canvas.create_window(
            self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 50,
            window=quit_btn
        )
    
    def restart_game(self):
        """Restart the game"""
        self.save_game_progress()
        self.running = False
        self.root.destroy()
        
        # Restart the game
        root = tk.Tk()
        game = RetroGame(root, self.user_data, self.db_config)
        root.mainloop()
    
    def on_window_close(self):
        """Handle window close event"""
        self.save_game_progress()
        self.running = False
        self.root.destroy()
        sys.exit(0)


# ========== SIMPLE DIRECT LAUNCH ==========

def main():
    """Launch the game directly without launcher"""
    root = tk.Tk()
    
    # Simple user data
    user_data = {
        'username': "Player1"
    }
    
    # Start the game
    try:
        game = RetroGame(root, user_data)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Error", f"Failed to start game: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()