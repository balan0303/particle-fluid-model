import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QDoubleSpinBox, QSpinBox, QCheckBox,
    QMessageBox, QProgressBar
)
from core.grid import image_to_particle_system
from core.simulation import Simulation
from utils.image_processing import load_image
from interface.visualization import Visualization


class SimulationThread(QThread):
    progress = pyqtSignal(int)
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, simulation):
        super().__init__()
        self.simulation = simulation

    def run(self):
        try:
            result = self.simulation.run(
                progress_callback=lambda current, total: self.progress.emit(
                    int(100 * current / max(total, 1))
                )
            )
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Parcacik Tabanli Kontur Olusumu")
        self.resize(1350, 720)
        self.rgb_grid = None
        self.initial_system = None
        self.worker = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        controls = QHBoxLayout()
        layout.addLayout(controls)

        load_button = QPushButton("Goruntu yukle")
        load_button.clicked.connect(self.load_image)
        controls.addWidget(load_button)

        self.grid_box = self.int_box(24, 4, 100)
        self.ka_box = self.double_box(0.8, 0.0, 10.0, 0.1)
        self.kr_box = self.double_box(0.8, 0.0, 10.0, 0.1)
        self.gamma_box = self.double_box(1.5, 0.0, 20.0, 0.1)
        self.dt_box = self.double_box(0.01, 0.0001, 0.05, 0.001)
        self.steps_box = self.int_box(400, 0, 10000)
        self.radius_box = self.double_box(0.45, 0.1, 0.5, 0.01)

        fields = [
            ("Max grid", self.grid_box), ("k cekim", self.ka_box),
            ("k itim", self.kr_box), ("gamma", self.gamma_box),
            ("dt", self.dt_box), ("Adim", self.steps_box),
            ("Yaricap", self.radius_box),
        ]
        for label, widget in fields:
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)

        self.diagonal_box = QCheckBox("Capraz komsular (8-komsuluk)")
        self.diagonal_box.setChecked(False)
        controls.addWidget(self.diagonal_box)

        self.run_button = QPushButton("Simulasyonu calistir")
        self.run_button.setEnabled(False)
        self.run_button.clicked.connect(self.run_simulation)
        controls.addWidget(self.run_button)

        self.status = QLabel("Once bir goruntu yukleyin.")
        layout.addWidget(self.status)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.canvas = Visualization(self)
        layout.addWidget(self.canvas)

    @staticmethod
    def double_box(value, low, high, step):
        box = QDoubleSpinBox()
        box.setDecimals(4)
        box.setRange(low, high)
        box.setSingleStep(step)
        box.setValue(value)
        return box

    @staticmethod
    def int_box(value, low, high):
        box = QSpinBox()
        box.setRange(low, high)
        box.setValue(value)
        return box

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Goruntu sec", "", "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)"
        )
        if not path:
            return
        try:
            image = load_image(path)
            self.initial_system, self.rgb_grid = image_to_particle_system(
                image, max_cells=self.grid_box.value()
            )
            self.run_button.setEnabled(True)
            self.canvas.draw_results(
                self.rgb_grid, self.initial_system, self.initial_system,
                self.radius_box.value()
            )
            self.status.setText(
                f"Grid: {self.initial_system.rows} x {self.initial_system.cols} | "
                f"Parcacik: {len(self.initial_system.positions)}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Goruntu hatasi", str(exc))

    def run_simulation(self):
        if self.initial_system is None:
            return
        if self.worker is not None and self.worker.isRunning():
            return
        try:
            simulation = Simulation(
                self.initial_system,
                k_attraction=self.ka_box.value(),
                k_repulsion=self.kr_box.value(),
                gamma=self.gamma_box.value(),
                dt=self.dt_box.value(),
                steps=self.steps_box.value(),
                particle_radius=self.radius_box.value(),
                include_diagonals=self.diagonal_box.isChecked(),
            )
            self.run_button.setEnabled(False)
            self.progress_bar.setValue(0)
            self.status.setText("Simulasyon calisiyor...")
            self.worker = SimulationThread(simulation)
            self.worker.progress.connect(self.progress_bar.setValue)
            self.worker.succeeded.connect(self.on_simulation_success)
            self.worker.failed.connect(self.on_simulation_error)
            self.worker.finished.connect(self.on_worker_finished)
            self.worker.start()
        except Exception as exc:
            QMessageBox.critical(self, "Simulasyon hatasi", str(exc))

    def on_simulation_success(self, result):
        final_system = result["system"]
        self.canvas.draw_results(
            self.rgb_grid, self.initial_system, final_system,
            self.radius_box.value()
        )
        displacement = np.linalg.norm(
            final_system.positions - self.initial_system.positions, axis=1
        )
        self.status.setText(
            f"Tamamlandi | Ortalama yer degistirme: {displacement.mean():.4f} hucre | "
            f"Min merkez mesafesi: {result['minimum_distance']:.4f} | "
            f"Hedef: {result['target_distance']:.4f} | "
            f"Son penetrasyon: {result['residual_penetration']:.6f}"
        )

    def on_simulation_error(self, message):
        QMessageBox.critical(self, "Simulasyon hatasi", message)
        self.status.setText("Simulasyon hata verdi.")

    def on_worker_finished(self):
        self.run_button.setEnabled(self.initial_system is not None)
        self.worker = None
