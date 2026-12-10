"""Application theme: original WeTool 9.9.9 inspired blue / light layout."""
from __future__ import annotations

COLORS = {
    "bg": "#F5F7FB",
    "card": "#FFFFFF",
    "border": "#E5EAF2",
    "border_strong": "#D7DEEA",
    "text": "#1F2937",
    "muted": "#7B8798",
    "primary": "#2F6BFF",
    "primary_hover": "#1E5AE8",
    "primary_soft": "#EAF2FF",
    "nav": "#061333",
    "nav_mid": "#0A214E",
    "nav_light": "#0D2B5E",
    "success": "#18A058",
    "success_soft": "#E9F8EF",
    "warning": "#D97706",
    "warning_soft": "#FFF4E5",
    "danger": "#DC2626",
    "danger_soft": "#FDECEC",
    "rail": "#08172F",
    "rail_active": "#061226",
}


QSS = """
* {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 13px;
    color: #1F2937;
}
QMainWindow, QWidget#Root, QWidget#Page { background: #F5F7FB; }

/* ------------------------------------------------------------------ top bar */
QFrame#TopBar {
    background: #F2F3F5;
    border: none;
    border-bottom: 1px solid #D8DDE6;
}
QWidget#BrandBlock { background: transparent; }
QLabel#BrandName { color: #1D2733; font-size: 17px; font-weight: 700; background: transparent; }
QLabel#BrandSub { color: #6F7B8C; font-size: 11px; background: transparent; }
QLabel#BrandDivider { background: rgba(255,255,255,0.22); }
QToolButton#TopNavButton {
    background: transparent; border: none; border-bottom: 3px solid transparent;
    color: #EAF0FF; padding: 4px 6px 2px 6px; font-size: 12px;
}
QToolButton#TopNavButton:hover { background: rgba(255,255,255,0.10); color: #FFFFFF; }
QToolButton#TopNavButton[active="true"] {
    background: rgba(255,255,255,0.14); border-bottom: 3px solid #8FB2FF;
    color: #FFFFFF; font-weight: 600;
}
QFrame#AccountCard {
    background: #FFFFFF;
    border: 1px solid #DDE3EC;
    border-radius: 6px;
}
QLabel#AccountId { color: #25324A; font-size: 12px; background: transparent; }
QLabel#AccountRole { color: #7B8798; font-size: 11px; background: transparent; }
QPushButton#TopServiceButton {
    background: transparent; border: 1px solid #C9D2E0;
    border-radius: 4px; color: #3D4B60; padding: 5px 10px; font-size: 12px;
}
QPushButton#TopServiceButton:hover { background: #E9EEF6; }

/* --------------------------------------------------------------- side rail */
QFrame#SideRail {
    background: #08172F;
    border-right: 1px solid #102B52;
}
QToolButton#SideRailButton {
    background: transparent; border: none; border-left: 3px solid transparent;
    color: #9DB0D0; font-size: 10px; padding: 4px 0 2px 0;
}
QToolButton#SideRailButton:hover { background: #102747; color: #FFFFFF; }
QToolButton#SideRailButton[active="true"] {
    background: #235FD6; border-left: 3px solid #8FB2FF;
    color: #FFFFFF; font-weight: 600;
}
QLabel#RailHint { color: #536C96; font-size: 10px; background: transparent; }

/* ---------------------------------------------------------------- headings */
QFrame#PageHeader {
    background: #FFFFFF; border: 1px solid #E5EAF2; border-radius: 6px;
}
QLabel#PageTitle { font-size: 18px; font-weight: 700; color: #1F2937; }
QLabel#PageSubtitle { font-size: 12px; color: #7B8798; }
QLabel#SectionTitle { font-size: 13px; font-weight: 600; color: #334155; }
QLabel#Muted { color: #7B8798; }
QLabel#Small { font-size: 11px; color: #93A0B1; }
QLabel#Tiny { font-size: 10px; color: #9AA6B6; }

/* --------------------------------------------------------------- nav tabs */
QPushButton#SubTab {
    background: transparent; border: none; border-bottom: 2px solid transparent;
    color: #5B6B82; padding: 7px 14px; font-size: 13px;
}
QPushButton#SubTab:hover { color: #2F6BFF; }
QPushButton#SubTab:checked { color: #2F6BFF; border-bottom: 2px solid #2F6BFF; font-weight: 600; }

/* --------------------------------------------------------------- input/chrome */
QLineEdit, QComboBox, QSpinBox, QDateTimeEdit, QDateEdit, QTimeEdit, QTextEdit, QPlainTextEdit {
    background: #FFFFFF; border: 1px solid #DDE3EC; border-radius: 4px;
    padding: 5px 8px; selection-background-color: #2F6BFF; selection-color: #FFFFFF;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus,
QTextEdit:focus, QPlainTextEdit:focus { border-color: #2F6BFF; }
QLineEdit#SearchBox {
    background: #FFFFFF; border: 1px solid #DDE3EC; border-radius: 4px;
    padding: 6px 28px 6px 10px; min-height: 20px;
}
QLineEdit#SearchBox:focus { border-color: #2F6BFF; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    border: 1px solid #DDE3EC; background: #FFFFFF; outline: 0;
    selection-background-color: #EAF2FF; selection-color: #2F6BFF;
}
QTextEdit#MessageEditor { font-size: 13px; }

/* ------------------------------------------------------------------ buttons */
QPushButton#Primary {
    background: #2F6BFF; color: #FFFFFF; border: none; border-radius: 4px;
    padding: 6px 16px; font-weight: 600; min-height: 18px;
}
QPushButton#Primary:hover { background: #1E5AE8; }
QPushButton#Primary:disabled { background: #B8C9F4; }
QPushButton#Secondary {
    background: #FFFFFF; color: #364152; border: 1px solid #D8DFE9; border-radius: 4px;
    padding: 5px 12px; min-height: 18px;
}
QPushButton#Secondary:hover { border-color: #2F6BFF; color: #2F6BFF; }
QPushButton#Danger {
    background: #FFFFFF; color: #DC2626; border: 1px solid #F0C6C6; border-radius: 4px;
    padding: 5px 12px; min-height: 18px;
}
QPushButton#Danger:hover { background: #FDECEC; }
QPushButton#Ghost { background: transparent; border: none; color: #2F6BFF; padding: 3px 6px; }
QPushButton#Ghost:hover { text-decoration: underline; }
QPushButton#OutlinePrimary {
    background: #FFFFFF; color: #2F6BFF; border: 1px solid #9CB8FF; border-radius: 4px;
    padding: 6px 14px; font-weight: 600;
}
QPushButton#OutlinePrimary:hover { background: #EAF2FF; }
QToolButton#IconButton {
    background: transparent; border: none; border-radius: 4px; padding: 4px;
}
QToolButton#IconButton:hover { background: #EEF3FF; }

/* ------------------------------------------------------------------ cards */
QFrame#Card {
    background: #FFFFFF; border: 1px solid #E5EAF2; border-radius: 6px;
}
QLabel#CardTitle { font-size: 14px; font-weight: 600; color: #25324A; }
QLabel#CardSubtitle { font-size: 12px; color: #7B8798; }
QLabel#StatValue { font-size: 25px; font-weight: 700; color: #25324A; }
QLabel#StatTitle { font-size: 12px; color: #7B8798; }
QLabel#StatHint { font-size: 11px; color: #9AA5B5; }
QLabel#SectionLabel { font-size: 12px; font-weight: 600; color: #4A5568; }

/* ------------------------------------------------------------------- pills */
QLabel#Pill { border-radius: 8px; padding: 2px 8px; font-size: 11px; background: #EAF2FF; color: #2F6BFF; }
QLabel#PillSuccess { border-radius: 8px; padding: 2px 8px; font-size: 11px; background: #E9F8EF; color: #18A058; }
QLabel#PillWarning { border-radius: 8px; padding: 2px 8px; font-size: 11px; background: #FFF4E5; color: #D97706; }
QLabel#PillDanger { border-radius: 8px; padding: 2px 8px; font-size: 11px; background: #FDECEC; color: #DC2626; }
QLabel#PillGray { border-radius: 8px; padding: 2px 8px; font-size: 11px; background: #F0F2F7; color: #7B8798; }

/* ------------------------------------------------------------------ tables */
QTableWidget {
    background: #FFFFFF; border: 1px solid #E5EAF2; border-radius: 4px;
    gridline-color: #EEF1F6; selection-background-color: #EAF2FF; selection-color: #1F2937;
    alternate-background-color: #FAFBFE;
}
QHeaderView::section {
    background: #F7F9FC; color: #5B6B82; border: none; border-bottom: 1px solid #E5EAF2;
    padding: 8px 8px; font-weight: 600; font-size: 12px;
}
QTableWidget::item { padding: 3px 6px; }
QTableCornerButton::section { background: #F7F9FC; border: none; }
QListWidget { background: #FFFFFF; border: none; outline: none; }
QListWidget::item { padding: 0; border-bottom: 1px solid #F1F4F8; }
QListWidget::item:selected { background: #EAF2FF; color: #1F2937; }
QListWidget::item:hover { background: #F5F8FF; }

/* --------------------------------------------------------------- plugin tiles */
QFrame#PluginTile {
    background: #FFFFFF; border: 1px solid #E7ECF4; border-radius: 5px;
}
QFrame#PluginTile:hover { border-color: #AFC5FF; background: #FBFDFF; }
QLabel#TileName { font-size: 12px; color: #364152; background: transparent; }
QLabel#TileState { font-size: 10px; color: #9AA6B6; background: transparent; }
QPushButton#TileEnable {
    background: #F2F6FF; border: 1px solid #C9D9FF; color: #2F6BFF;
    font-size: 10px; padding: 1px 7px; border-radius: 3px;
}

/* ------------------------------------------------------------------ split panels */
QFrame#ListPanel, QFrame#DetailPanel, QFrame#FilterPanel, QFrame#ChatSidebar, QFrame#ChatPanel, QFrame#QuickPanel {
    background: #FFFFFF; border: 1px solid #E5EAF2; border-radius: 4px;
}
QLabel#PanelTitle { font-size: 14px; font-weight: 600; color: #25324A; }
QLabel#PanelCount { font-size: 11px; color: #7B8798; }
QFrame#Divider { background: #EEF2F7; }

/* ------------------------------------------------------------------- chat */
QFrame#BubbleIn { background: #FFFFFF; border: 1px solid #E7ECF4; border-radius: 6px; }
QFrame#BubbleOut { background: #D9E8FF; border: 1px solid #C3D8FF; border-radius: 6px; }
QLabel#BubbleText { background: transparent; font-size: 13px; }
QLabel#BubbleTime { background: transparent; color: #8C98A8; font-size: 10px; }
QPushButton#QuickTab {
    background: transparent; border: none; border-bottom: 2px solid transparent;
    color: #5B6B82; padding: 8px 14px;
}
QPushButton#QuickTab:checked { color: #2F6BFF; border-bottom: 2px solid #2F6BFF; font-weight: 600; }

/* Original customer-service screen: dark conversation column inside light shell. */
QFrame#ChatSidebar {
    background: #0A1B36; border: 1px solid #102A50; border-radius: 4px;
}
QFrame#ChatSidebar QLabel#PanelTitle { color: #F4F7FF; }
QFrame#ChatSidebar QLabel#PanelCount,
QFrame#ChatSidebar QLabel#Tiny { color: #8FA4C8; }
QFrame#ChatSidebar QListWidget {
    background: #0A1B36; color: #D6E1F5; border: none;
}
QFrame#ChatSidebar QListWidget::item {
    border-bottom: 1px solid #142B4D; padding: 6px 4px;
}
QFrame#ChatSidebar QListWidget::item:hover { background: #102A4E; }
QFrame#ChatSidebar QListWidget::item:selected {
    background: #173768; color: #FFFFFF;
}
QFrame#ChatSidebar QLineEdit {
    background: #102746; border: 1px solid #1D3A63; color: #E8F0FF;
}
QFrame#ChatSidebar QLineEdit#SearchBox {
    background: #102746; border: 1px solid #1D3A63; color: #E8F0FF;
}
QFrame#ChatSidebar QPushButton#Ghost { color: #A8BCE0; }
QFrame#ChatSidebar QPushButton#Ghost:hover { color: #FFFFFF; }
QFrame#ChatSidebar QPushButton#ChatSidebarHeader {
    background: #07152B; border: none; border-bottom: 1px solid #142B4D;
    color: #F4F7FF; font-size: 15px; font-weight: 600; text-align: left;
    padding: 8px 12px;
}
QFrame#ChatSidebar QPushButton#ChatSidebarHeader:hover { background: #102A4E; }

/* ------------------------------------------------------------------ dialogs */
QDialog { background: #FFFFFF; }
QMessageBox, QInputDialog { background: #FFFFFF; color: #1F2937; }
QMessageBox QLabel, QInputDialog QLabel { background: transparent; color: #1F2937; font-size: 13px; }
QMessageBox QPushButton, QInputDialog QPushButton, QDialogButtonBox QPushButton {
    background: #2F6BFF; color: #FFFFFF; border: none; border-radius: 4px;
    padding: 6px 16px; min-width: 68px;
}
QMessageBox QPushButton:hover, QInputDialog QPushButton:hover, QDialogButtonBox QPushButton:hover { background: #1E5AE8; }

/* ------------------------------------------------------------------ misc */
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 1px; }
QScrollBar::handle:vertical { background: #C7D0DE; border-radius: 4px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #AAB6C8; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 8px; }
QScrollBar::handle:horizontal { background: #C7D0DE; border-radius: 4px; min-width: 24px; }
QGroupBox { border: 1px solid #E5EAF2; border-radius: 5px; margin-top: 12px; background: #FFFFFF; padding: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #4A5568; font-weight: 600; }
QCheckBox { spacing: 7px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #C6CEDC; border-radius: 3px; background: #FFFFFF; }
QCheckBox::indicator:checked { background: #2F6BFF; border-color: #2F6BFF; }
QStatusBar { background: #FFFFFF; border-top: 1px solid #E5EAF2; color: #7B8798; }
QStatusBar::item { border: none; }
QMenu { background: #FFFFFF; border: 1px solid #E5EAF2; padding: 4px; }
QMenu::item { padding: 6px 22px; border-radius: 3px; }
QMenu::item:selected { background: #EAF2FF; color: #2F6BFF; }
QToolTip { background: #1F2937; color: #FFFFFF; border: none; padding: 4px 8px; }
QProgressBar { border: none; background: #EEF2F9; border-radius: 4px; height: 8px; text-align: center; }
QProgressBar::chunk { background: #2F6BFF; border-radius: 4px; }
QSplitter::handle { background: #EEF2F7; width: 1px; }
"""
