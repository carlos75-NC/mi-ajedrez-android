from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.gridlayout import GridLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window
import chess
import random

# --- CONFIGURACIÓN ---
Window.clearcolor = (0.1, 0.1, 0.1, 1)

# Rutas de imágenes
PIECE_IMAGES = {
    'P': 'piezas/wP.png', 'N': 'piezas/wN.png', 'B': 'piezas/wB.png', 
    'R': 'piezas/wR.png', 'Q': 'piezas/wQ.png', 'K': 'piezas/wK.png',
    'p': 'piezas/bP.png', 'n': 'piezas/bN.png', 'b': 'piezas/bB.png', 
    'r': 'piezas/bR.png', 'q': 'piezas/bQ.png', 'k': 'piezas/bK.png'
}

PIECE_VALUES = {
    chess.PAWN: 10, chess.KNIGHT: 30, chess.BISHOP: 30, 
    chess.ROOK: 50, chess.QUEEN: 90, chess.KING: 900
}

GAMBITOS = {
    "Gambito de Rey": ["e4", "e5", "f4"],
    "Gambito de Dama": ["d4", "d5", "c4"],
    "Gambito Evans": ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "b4"],
    "Contragambito Albin": ["d4", "d5", "c4", "e5"],
    "Gambito Benko": ["d4", "Nf6", "c4", "c5", "d5", "b5"],
    "Gambito Halloween": ["e4", "e5", "Nf3", "Nc6", "Nc3", "Nf6", "Nxe5"]
}

# --- WIDGETS ---

class Casilla(Button):
    def __init__(self, color_tablero, **kwargs):
        super().__init__(**kwargs)
        self.color_tablero = color_tablero
        self.background_normal = 'piezas/vacio.png'
        self.background_down = 'piezas/vacio.png'
        self.background_color = (1, 1, 1, 1)
        self.border = (0, 0, 0, 0)
        self.bind(pos=self.actualizar_fondo, size=self.actualizar_fondo)

    def actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.color_tablero)
            Rectangle(pos=self.pos, size=self.size)

class TableroWidget(GridLayout):
    def __init__(self, game_screen, modo='juego', **kwargs):
        super().__init__(**kwargs)
        self.game_screen = game_screen
        self.modo = modo
        self.cols = 8
        self.rows = 8
        self.board = chess.Board()
        self.casillas = {}
        self.selected_square = None
        self.editor_piece = None
        self.crear_casillas()

    def crear_casillas(self):
        self.clear_widgets()
        for row in range(7, -1, -1):
            for col in range(8):
                square = chess.square(col, row)
                if (row + col) % 2 == 0:
                    c = (0.9, 0.8, 0.6, 1)
                else:
                    c = (0.6, 0.4, 0.2, 1)
                
                btn = Casilla(color_tablero=c)
                btn.bind(on_press=lambda instance, s=square: self.clic_casilla(s))
                self.add_widget(btn)
                self.casillas[square] = btn
        self.actualizar_visuales()

    def actualizar_visuales(self):
        for square, btn in self.casillas.items():
            piece = self.board.piece_at(square)
            if piece and piece.symbol() in PIECE_IMAGES:
                btn.background_normal = PIECE_IMAGES[piece.symbol()]
                btn.background_down = PIECE_IMAGES[piece.symbol()]
            else:
                btn.background_normal = 'piezas/vacio.png'
                btn.background_down = 'piezas/vacio.png'

            row = chess.square_rank(square)
            col = chess.square_file(square)
            orig = (0.9, 0.8, 0.6, 1) if (row + col) % 2 == 0 else (0.6, 0.4, 0.2, 1)

            if self.selected_square == square:
                btn.color_tablero = (1, 1, 0, 1)
            elif self.modo == 'juego' and self.board.move_stack and square == self.board.peek().to_square:
                btn.color_tablero = (0.6, 1, 0.6, 1)
            else:
                btn.color_tablero = orig
            btn.actualizar_fondo()

        if hasattr(self.game_screen, 'lbl_info') and self.modo == 'juego':
            turno = "Blancas" if self.board.turn == chess.WHITE else "Negras"
            self.game_screen.lbl_info.text = f"Turno: {turno}"

    def clic_casilla(self, square):
        if self.modo == 'juego':
            if self.selected_square is None:
                piece = self.board.piece_at(square)
                if piece and piece.color == self.board.turn:
                    self.selected_square = square
                    self.actualizar_visuales()
            else:
                move = chess.Move(self.selected_square, square)
                if chess.Move(self.selected_square, square, promotion=chess.QUEEN) in self.board.legal_moves:
                    move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)
                if move in self.board.legal_moves:
                    self.board.push(move)
                    self.selected_square = None
                    self.actualizar_visuales()
                    if self.board.is_game_over():
                        self.game_over()
                    else:
                        Clock.schedule_once(self.turno_ia, 0.2)
                else:
                    piece = self.board.piece_at(square)
                    if piece and piece.color == self.board.turn:
                        self.selected_square = square
                    else:
                        self.selected_square = None
                    self.actualizar_visuales()
        elif self.modo == 'editor':
            if self.editor_piece:
                piece = chess.Piece.from_symbol(self.editor_piece)
                self.board.set_piece_at(square, piece)
            else:
                self.board.remove_piece_at(square)
            self.actualizar_visuales()

    def turno_ia(self, dt):
        move = self.calcular_mejor_movimiento()
        if move:
            self.board.push(move)
            self.actualizar_visuales()
            if self.board.is_game_over():
                self.game_over()

    def calcular_mejor_movimiento(self):
        best_move = None
        best_value = -9999
        moves = list(self.board.legal_moves)
        if not moves: return None
        random.shuffle(moves)
        for move in moves:
            self.board.push(move)
            score = 0
            for sq in chess.SQUARES:
                p = self.board.piece_at(sq)
                if p:
                    val = PIECE_VALUES.get(p.piece_type, 0)
                    if p.color == chess.BLACK: score += val
                    else: score -= val
            self.board.pop()
            if score > best_value:
                best_value = score
                best_move = move
        return best_move

    def game_over(self):
        popup = Popup(title='Fin del Juego', content=Label(text=f'Resultado: {self.board.result()}'), size_hint=(0.8, 0.4))
        popup.open()

    def cargar_posicion(self, board_obj):
        self.board = board_obj.copy()
        self.selected_square = None
        self.actualizar_visuales()

    def resetear(self):
        self.board.reset()
        self.actualizar_visuales()

    def limpiar(self):
        self.board.clear()
        self.actualizar_visuales()

# --- PANTALLAS ---

class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=50, spacing=20)
        layout.add_widget(Label(text="AJEDREZ MÓVIL", font_size='40sp', color=(1,1,1,1)))
        
        btn_jugar = Button(text="1. Jugar contra IA", font_size='24sp', background_color=(0.2, 0.6, 1, 1))
        btn_jugar.bind(on_press=self.ir_a_juego)
        layout.add_widget(btn_jugar)

        btn_editor = Button(text="2. Editor de Tablero", font_size='24sp', background_color=(1, 0.8, 0.2, 1))
        btn_editor.bind(on_press=self.ir_a_editor)
        layout.add_widget(btn_editor)
        
        btn_gambitos = Button(text="3. Practicar Gambitos", font_size='24sp', background_color=(0.2, 0.8, 0.2, 1))
        btn_gambitos.bind(on_press=self.ir_a_gambitos)
        layout.add_widget(btn_gambitos)
        
        btn_salir = Button(text="SALIR", font_size='24sp', background_color=(1, 0, 0, 1))
        btn_salir.bind(on_press=self.salir_app)
        layout.add_widget(btn_salir)
        
        self.add_widget(layout)

    def ir_a_juego(self, instance):
        self.manager.get_screen('juego').iniciar_nueva_partida()
        self.manager.current = 'juego'

    def ir_a_editor(self, instance):
        self.manager.get_screen('editor').iniciar_editor()
        self.manager.current = 'editor'

    def ir_a_gambitos(self, instance):
        self.manager.current = 'gambitos'
        
    def salir_app(self, instance):
        App.get_running_app().stop()

class EditorScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        top_bar = BoxLayout(size_hint_y=0.1, padding=5)
        
        btn_menu = Button(text="< Menú", size_hint_x=0.2, background_color=(1, 0.2, 0.2, 1))
        btn_menu.bind(on_press=self.ir_menu)
        
        btn_limpiar = Button(text="Limpiar", size_hint_x=0.2)
        btn_limpiar.bind(on_press=self.limpiar_tablero)

        btn_jugar = Button(text="¡JUGAR!", size_hint_x=0.3, background_color=(0.2, 1, 0.2, 1))
        btn_jugar.bind(on_press=self.transferir_a_juego)

        top_bar.add_widget(btn_menu)
        top_bar.add_widget(btn_limpiar)
        top_bar.add_widget(btn_jugar)
        layout.add_widget(top_bar)
        
        self.tablero_widget = TableroWidget(game_screen=self, modo='editor')
        layout.add_widget(self.tablero_widget)
        
        paleta = BoxLayout(size_hint_y=0.2, orientation='vertical')
        fila_b = BoxLayout()
        for p in ['P', 'N', 'B', 'R', 'Q', 'K']:
            btn = Button(background_normal=PIECE_IMAGES[p], border=(0,0,0,0))
            btn.bind(on_press=lambda x, s=p: self.seleccionar_pieza(s))
            fila_b.add_widget(btn)
        
        fila_n = BoxLayout()
        for p in ['p', 'n', 'b', 'r', 'q', 'k']:
            btn = Button(background_normal=PIECE_IMAGES[p], border=(0,0,0,0))
            btn.bind(on_press=lambda x, s=p: self.seleccionar_pieza(s))
            fila_n.add_widget(btn)
        
        btn_del = Button(text="X", color=(1,0,0,1), font_size='30sp', bold=True)
        btn_del.bind(on_press=lambda x: self.seleccionar_pieza(None))
        fila_n.add_widget(btn_del)

        paleta.add_widget(fila_b)
        paleta.add_widget(fila_n)
        layout.add_widget(paleta)
        
        self.lbl_sel = Label(text="Seleccionado: Nada", size_hint_y=0.05)
        layout.add_widget(self.lbl_sel)
        self.add_widget(layout)

    def iniciar_editor(self):
        self.tablero_widget.resetear()
        self.seleccionar_pieza(None)

    def ir_menu(self, instance):
        self.manager.current = 'menu'

    def limpiar_tablero(self, instance):
        self.tablero_widget.limpiar()

    def seleccionar_pieza(self, simbolo):
        self.tablero_widget.editor_piece = simbolo
        self.lbl_sel.text = f"Seleccionado: {simbolo if simbolo else 'Borrador'}"

    def transferir_a_juego(self, instance):
        if not self.tablero_widget.board.king(chess.WHITE) or not self.tablero_widget.board.king(chess.BLACK):
            popup = Popup(title='Error', content=Label(text='¡Faltan los Reyes!'), size_hint=(0.6, 0.3))
            popup.open()
            return
        juego_screen = self.manager.get_screen('juego')
        juego_screen.iniciar_desde_posicion(self.tablero_widget.board)
        self.manager.current = 'juego'

class GambitosScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        header = BoxLayout(size_hint_y=0.15, padding=10)
        
        btn_volver = Button(text="< Menú", size_hint_x=0.3, background_color=(1, 0.2, 0.2, 1))
        btn_volver.bind(on_press=self.volver)
        
        header.add_widget(btn_volver)
        header.add_widget(Label(text="Selecciona Apertura", font_size='24sp'))
        layout.add_widget(header)

        scroll = ScrollView()
        lista = BoxLayout(orientation='vertical', size_hint_y=None, spacing=10, padding=10)
        lista.bind(minimum_height=lista.setter('height'))

        for nombre, movs in GAMBITOS.items():
            btn = Button(text=nombre, size_hint_y=None, height=150, font_size='20sp')
            btn.bind(on_press=lambda x, m=movs: self.jugar_gambito(m))
            lista.add_widget(btn)

        scroll.add_widget(lista)
        layout.add_widget(scroll)
        self.add_widget(layout)

    def volver(self, instance):
        self.manager.current = 'menu'

    def jugar_gambito(self, movimientos):
        juego_screen = self.manager.get_screen('juego')
        juego_screen.iniciar_con_gambito(movimientos)
        self.manager.current = 'juego'

class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical')
        top_bar = BoxLayout(size_hint_y=0.1, padding=5)
        
        btn_menu = Button(text="< Menú", size_hint_x=0.2, background_color=(1, 0.5, 0, 1))
        btn_menu.bind(on_press=self.ir_menu)
        
        self.lbl_info = Label(text="Turno: Blancas", font_size='18sp')
        top_bar.add_widget(btn_menu)
        top_bar.add_widget(self.lbl_info)
        self.layout.add_widget(top_bar)
        
        self.tablero_widget = TableroWidget(game_screen=self, modo='juego')
        self.layout.add_widget(self.tablero_widget)
        self.add_widget(self.layout)

    def ir_menu(self, instance):
        self.manager.current = 'menu'

    def iniciar_nueva_partida(self):
        self.tablero_widget.resetear()

    def iniciar_con_gambito(self, movimientos):
        self.tablero_widget.resetear()
        for m in movimientos:
            self.tablero_widget.board.push_san(m)
        self.tablero_widget.actualizar_visuales()

    def iniciar_desde_posicion(self, board_personalizado):
        self.tablero_widget.cargar_posicion(board_personalizado)

class AjedrezApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name='menu'))
        sm.add_widget(GameScreen(name='juego'))
        sm.add_widget(GambitosScreen(name='gambitos'))
        sm.add_widget(EditorScreen(name='editor'))
        return sm

if __name__ == '__main__':
    AjedrezApp().run()
