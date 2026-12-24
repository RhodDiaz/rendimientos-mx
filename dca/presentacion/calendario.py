"""Campo de fecha con calendario propio y un atajo al extremo de la historia."""

from PySide6.QtCore import QDate, QLocale, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QTextCharFormat
from PySide6.QtWidgets import (
    QCalendarWidget, QDateEdit, QHBoxLayout, QLabel, QPushButton, QToolButton, QVBoxLayout, QWidget,
)

from dca.configuracion import PALETA


class Calendario(QCalendarWidget):
    """Calendario de un mes. Las flechas dobles saltan un año, útiles en historias largas."""

    COLOR_INACTIVO = "#C7C7CC"

    def __init__(self):
        super().__init__()
        self.setLocale(QLocale(QLocale.Language.Spanish, QLocale.Country.Mexico))
        self.setNavigationBarVisible(False)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.ShortDayNames)
        self.setFixedSize(290, 280)
        self.mes = QLabel(alignment=Qt.AlignmentFlag.AlignCenter, objectName="mes")
        self._quitar_colores_de_fabrica()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.layout().setContentsMargins(1, 1, 1, 1)
        self.layout().insertWidget(0, self._crear_encabezado())
        self.currentPageChanged.connect(self._escribir_mes)
        self._escribir_mes(self.yearShown(), self.monthShown())

    def paintCell(self, pintor: QPainter, celda: QRect, dia: QDate) -> None:
        """Dibuja un día: círculo azul si está elegido, gris si no se puede elegir."""
        lado = min(celda.width(), celda.height()) - 4
        circulo = QRectF(0, 0, lado, lado)
        circulo.moveCenter(QRectF(celda).center())
        elegido = dia == self.selectedDate()
        disponible = self.minimumDate() <= dia <= self.maximumDate()
        color = PALETA.texto if disponible and dia.month() == self.monthShown() else self.COLOR_INACTIVO
        pintor.save()
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.fillRect(celda, QColor(PALETA.fondo))
        if elegido:
            pintor.setPen(Qt.PenStyle.NoPen)
            pintor.setBrush(QColor(PALETA.azul))
            pintor.drawEllipse(circulo)
            color = PALETA.fondo
        pintor.setPen(QPen(QColor(color)))
        pintor.drawText(celda, Qt.AlignmentFlag.AlignCenter, str(dia.day()))
        pintor.restore()

    def _quitar_colores_de_fabrica(self) -> None:
        """Qt pinta de rojo los fines de semana y de gris la fila de días."""
        normal = QTextCharFormat()
        normal.setForeground(QColor(PALETA.texto_suave))
        normal.setBackground(QColor(PALETA.fondo))
        self.setHeaderTextFormat(normal)
        for dia in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday):
            self.setWeekdayTextFormat(dia, normal)

    def _crear_encabezado(self) -> QWidget:
        encabezado = QWidget(objectName="encabezado")
        fila = QHBoxLayout(encabezado)
        fila.setContentsMargins(8, 8, 8, 4)
        fila.setSpacing(2)
        fila.addWidget(self._flecha("«", "Año anterior", self.showPreviousYear))
        fila.addWidget(self._flecha("‹", "Mes anterior", self.showPreviousMonth))
        fila.addWidget(self.mes, stretch=1)
        fila.addWidget(self._flecha("›", "Mes siguiente", self.showNextMonth))
        fila.addWidget(self._flecha("»", "Año siguiente", self.showNextYear))
        return encabezado

    def _flecha(self, texto: str, ayuda: str, accion) -> QToolButton:
        boton = QToolButton(text=texto, toolTip=ayuda, objectName="flecha")
        boton.clicked.connect(accion)
        return boton

    def _escribir_mes(self, anio: int, mes: int) -> None:
        nombre = self.locale().standaloneMonthName(mes)
        self.mes.setText(f"{nombre.capitalize()} {anio}")


class CampoFecha(QWidget):
    """Título, atajo y fecha. El atajo lleva al primer o al último día con datos."""

    cambio = Signal()

    def __init__(self, titulo: str, atajo: str, va_al_inicio: bool):
        super().__init__()
        self.va_al_inicio = va_al_inicio
        self.atajo = QPushButton(atajo, objectName="enlace")
        self.atajo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fecha = QDateEdit(calendarPopup=True, displayFormat="dd/MM/yyyy")
        self.fecha.setCalendarWidget(Calendario())
        self.fecha.setKeyboardTracking(False)
        encabezado = QHBoxLayout()
        encabezado.addWidget(QLabel(titulo), stretch=1)
        encabezado.addWidget(self.atajo)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(0, 0, 0, 0)
        columna.setSpacing(2)
        columna.addLayout(encabezado)
        columna.addWidget(self.fecha)
        self.atajo.clicked.connect(self.ir_al_extremo)
        self.fecha.dateChanged.connect(self._avisar)

    def ir_al_extremo(self, *_) -> None:
        self.fecha.setDate(self.fecha.minimumDate() if self.va_al_inicio else self.fecha.maximumDate())

    def fijar_rango(self, minimo: QDate, maximo: QDate) -> None:
        """Cambia los límites y se coloca en su extremo, sin avisar del cambio."""
        self.fecha.blockSignals(True)
        self.fecha.setDateRange(minimo, maximo)
        self.ir_al_extremo()
        self.fecha.blockSignals(False)
        self._revisar_atajo()

    def _avisar(self, *_) -> None:
        self._revisar_atajo()
        self.cambio.emit()

    def _revisar_atajo(self) -> None:
        """El atajo se apaga cuando ya se está en el extremo."""
        extremo = self.fecha.minimumDate() if self.va_al_inicio else self.fecha.maximumDate()
        self.atajo.setEnabled(self.fecha.date() != extremo)
