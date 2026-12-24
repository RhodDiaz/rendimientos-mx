"""Apariencia de la ventana, en un solo lugar."""

from pathlib import Path

from dca.configuracion import PALETA

RECURSOS = (Path(__file__).parent / "recursos").as_posix()

HOJA_DE_ESTILO = f"""
QMainWindow, QDialog, QWidget#contenido {{ background: {PALETA.fondo}; }}
QWidget {{ color: {PALETA.texto}; font-size: 13px; }}
QToolTip {{ background: {PALETA.texto}; color: {PALETA.fondo}; border: none; padding: 6px; }}

QWidget#lateral {{ background: {PALETA.fondo_lateral}; border-right: 1px solid {PALETA.rejilla}; }}
QLabel#seccion {{ color: {PALETA.texto_suave}; font-size: 11px; font-weight: 600; padding-top: 6px; }}
QLabel#suave {{ color: {PALETA.texto_suave}; font-size: 12px; }}
QLabel#titulo {{ font-size: 24px; font-weight: 700; }}
QLabel#conclusion {{ font-size: 15px; }}

QListWidget {{ background: transparent; border: none; outline: none; }}
QListWidget::item {{ padding: 7px 10px; border-radius: 7px; }}
QListWidget::item:hover {{ background: {PALETA.rejilla}; }}
QListWidget::item:selected {{ background: {PALETA.azul}; color: {PALETA.fondo}; }}

QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background: {PALETA.fondo}; border: 1px solid #D2D2D7; border-radius: 7px;
    padding: 0 10px; min-height: 30px;
    selection-background-color: #C9D3F5; selection-color: {PALETA.texto};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{ border: 1px solid {PALETA.azul}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow, QDateEdit::down-arrow, QSpinBox::down-arrow {{
    image: url({RECURSOS}/abajo.svg); width: 12px; height: 12px;
}}
QSpinBox::up-arrow {{ image: url({RECURSOS}/arriba.svg); width: 12px; height: 12px; }}
QSpinBox::up-button, QSpinBox::down-button {{ border: none; width: 24px; background: transparent; }}
QComboBox QAbstractItemView {{
    background: {PALETA.fondo}; border: 1px solid #D2D2D7; outline: none;
    selection-background-color: {PALETA.azul}; selection-color: {PALETA.fondo};
}}

QPushButton {{
    background: {PALETA.fondo}; border: 1px solid #D2D2D7; border-radius: 7px;
    padding: 0 14px; min-height: 32px; font-weight: 500;
}}
QPushButton:hover {{ background: {PALETA.rejilla}; }}
QPushButton:checked, QPushButton#principal {{
    background: {PALETA.azul}; border-color: {PALETA.azul}; color: {PALETA.fondo};
}}
QPushButton:disabled {{ color: #AEAEB2; background: {PALETA.fondo_lateral}; border-color: {PALETA.rejilla}; }}

QPushButton#enlace {{
    border: none; background: transparent; color: {PALETA.azul}; padding: 0; min-height: 18px;
    font-size: 12px; font-weight: 500;
}}
QPushButton#enlace:hover {{ text-decoration: underline; }}
QPushButton#enlace:disabled {{ color: #AEAEB2; }}
QLabel#aviso {{ background: #FFF4D6; border-radius: 8px; padding: 9px 12px; }}

QCalendarWidget {{ background: {PALETA.fondo}; border: 1px solid #C7C7CC; }}
QCalendarWidget QWidget#encabezado {{ background: {PALETA.fondo}; }}
QCalendarWidget QAbstractItemView {{ background: {PALETA.fondo}; border: none; outline: none; }}
QCalendarWidget QLabel#mes {{ font-size: 14px; font-weight: 600; }}
QToolButton#flecha {{
    border: none; border-radius: 6px; background: transparent; color: {PALETA.azul};
    font-size: 19px; min-width: 28px; min-height: 28px;
}}
QToolButton#flecha:hover {{ background: {PALETA.rejilla}; }}

QFrame#tarjeta {{ background: {PALETA.fondo_lateral}; border-radius: 10px; }}
QFrame#tarjeta QLabel#valor {{ font-size: 21px; font-weight: 700; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #C7C7CC; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #AEAEB2; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent; color: {PALETA.texto_suave}; border: none;
    border-bottom: 2px solid transparent; padding: 8px 2px; margin-right: 22px; font-weight: 500;
}}
QTabBar::tab:selected {{ color: {PALETA.texto}; border-bottom-color: {PALETA.azul}; }}

QTableWidget {{
    background: {PALETA.fondo}; border: 1px solid {PALETA.rejilla}; border-radius: 10px;
    font-size: 14px; outline: none;
}}
QTableWidget::item:selected {{ background: #C9D3F5; color: {PALETA.texto}; }}
QTableWidget::item {{ padding: 0 14px; border-bottom: 1px solid {PALETA.rejilla}; }}
QHeaderView, QHeaderView::section {{ background: transparent; border: none; }}
QHeaderView::section {{
    color: {PALETA.texto_suave}; font-size: 12px; font-weight: 600; padding: 0 14px;
    border-bottom: 1px solid {PALETA.rejilla};
}}
QTextBrowser {{ border: none; background: {PALETA.fondo}; font-size: 14px; }}
"""
