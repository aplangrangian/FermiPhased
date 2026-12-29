"""Qt interface and CLI-compatible application entry point."""
import json
import os
import sys

from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QTextEdit, QHBoxLayout, QFrame, QCheckBox, QGridLayout,
    QComboBox,
)
from PyQt5.QtCore import Qt

from .config import load_config
from .generation import ScriptGenerator


class FermiScriptGenerator(QWidget):
    """Collect user inputs and delegate script generation."""

    def __init__(self,config):
        super().__init__()
        self.config = config

        self.settings_file = "settings.json"  # Default settings are hardcoded?
        self.setWindowTitle("Phase-resolved analysis with Fermi-Lat data")
        self.setGeometry(100, 100, 900, 800) # Change to full screen? Needs long enough for paths
        self.setStyleSheet("background-color: #0b0d1b; color: white; font-family: Arial;")

        # PtQt5 layout  for GUI
        layout = QVBoxLayout()

        # Fermi Logo
        self.logo_label = QLabel(self)
        self.logo_label.setPixmap(QPixmap("fermi_logo.png").scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.logo_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.logo_label)


        self.input_grid = QGridLayout()
        layout.addLayout(self.input_grid)
        self.input_row = 0
        self.input_col = 0
        self.phase_bins_coords = None
        self.counts_coords = None

        # Title
        title_label = QLabel("Fermi Script Generator")
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self.logo_label.setAlignment(Qt.AlignCenter) 
        layout.addWidget(title_label)

        # Divider Line
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)

        # Label to display the currently loaded settings file
        self.settings_label = QLabel(f"Settings File: {self.settings_file}")
        self.settings_label.setStyleSheet("color: #FFD700;")  # Yellow text
        layout.addWidget(self.settings_label)

        self.mode_switch = QComboBox()
        self.mode_switch.addItems(["Basic", "Adaptive (Fixed Counts) Binning - NOTE: Wait times may vary", "Joint Epoch Fitting"])
        self.mode_switch.currentIndexChanged.connect(self.update_mode_fields)
        layout.addWidget(QLabel("Mode: (Please select one of the following)"))
        self.mode_switch.setFont(QFont("Arial", 14))
        layout.addWidget(self.mode_switch)
        self.mode_switch.setStyleSheet("background-color: #f5deb3; color: black")

        # Input fields
        self.fields = {}
        self.counts_input_layout = None
        self.phase_bins_layout = None
        self.main_layout = layout
        # LS 5039 parameters are set as default
        self.create_input(layout, "Source", "LS 5039")
        self.create_input(layout, "Radius (Deg)", "10")

        self.create_input(layout, "RA (J2000 Deg)", "276.5637")
        self.create_input(layout, "DEC (J2000 Deg)", "-14.8496")

        self.create_input(layout, "T0 (MJD)", "55016.58")
        self.create_input(layout, "Period (Days)", "3.90608")

        self.create_input(layout, "Min Time (MET)", "239557417")
        self.create_input(layout, "Max Time (MET)", "668413063")
        self.create_input(layout, "Min Energy (MeV)", "100")
        self.create_input(layout, "Max Energy (MeV)", "100000")
        self.create_input(layout, "Number of Energy Bins", "14")

        self.create_input(layout, "Partition", "large-gpu")
        self.create_input(layout, "Cores", "8")
        self.create_input(layout, "Runtime", "8:00:00")



        # File paths
        self.create_file_input(layout, "Remote Directory",is_directory=True)
        self.create_file_input(layout, "Local Directory", is_directory=True)
        self.create_file_input(layout, "Spacecraft File", is_directory=False)
        self.create_file_input(layout, "Event File", is_directory=False)



        # Buttons Layout
        buttons_layout = QHBoxLayout()

        self.save_button = QPushButton("Save Settings")
        self.save_button.setStyleSheet("background-color: #005AB5; color: white;")
        self.save_button.clicked.connect(self.save_settings)
        buttons_layout.addWidget(self.save_button)

        # Button to browse and select a settings file
        self.select_settings_button = QPushButton("Select Settings File")
        self.select_settings_button.setStyleSheet("background-color: #34b338; color: white")
        self.select_settings_button.clicked.connect(self.select_settings_file)
        buttons_layout.addWidget(self.select_settings_button)

        self.reset_button = QPushButton("Reset")
        self.reset_button.setStyleSheet("background-color: #B22222; color: white;")
        self.reset_button.clicked.connect(self.reset_settings)
        buttons_layout.addWidget(self.reset_button)

        layout.addLayout(buttons_layout)
        self.upload_toggle = QCheckBox("Send Scripts to Cluster after Generation")
        self.upload_toggle.setStyleSheet("color: #FFD700;")  # Yellow text
        layout.addWidget(self.upload_toggle)
        self.generate_button = QPushButton("Generate Scripts")
        self.generate_button.setStyleSheet("background-color: #FF8C00; color: white;")
        self.generate_button.clicked.connect(self.generate_scripts)
        layout.addWidget(self.generate_button)

        # Status output
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setStyleSheet("background-color: #1A1C2D; color: white;")
        layout.addWidget(self.status_text)

        self.setLayout(layout)

        # Load previous settings in a .JSON format
        self.load_settings()

        self.update_mode_fields()  # Adds correct field depending on initial mode


    def create_input(self, layout, label, default_value=""):
        """Provide a file."""
        lbl = QLabel(f"{label}:")
        lbl.setStyleSheet("color: #00BFFF;")
        entry = QLineEdit()
        entry.setText(default_value)
        entry.setStyleSheet("background-color: #1E1E30; color: white; border: 1px solid #00BFFF;")
        self.fields[label] = entry

        col = self.input_col * 2
        self.input_grid.addWidget(lbl, self.input_row, col)
        self.input_grid.addWidget(entry, self.input_row, col + 1)

        self.input_col += 1
        if self.input_col >= 2:
            self.input_col = 0
            self.input_row += 1


    def create_custom_input(self, label, default_value=""):
        """Provide a file."""
        lbl = QLabel(f"{label}:")
        lbl.setStyleSheet("color: #00BFFF;")
        entry = QLineEdit()
        entry.setText(default_value)
        entry.setStyleSheet("background-color: #1E1E30; color: white; border: 1px solid #00BFFF;")
        self.fields[label] = entry

        col = self.input_col * 2
        self.input_grid.addWidget(lbl, self.input_row, col)
        self.input_grid.addWidget(entry, self.input_row, col + 1)

        self.input_col += 1
        if self.input_col >= 2:
            self.input_col = 0
            self.input_row += 1

        return None  # Layout added directly


    def create_file_input(self, layout, label, is_directory=False):
        """Provide a file."""
        lbl = QLabel(f"{label}:")
        lbl.setStyleSheet("color: #00BFFF;")
        entry = QLineEdit()
        entry.setStyleSheet("background-color: #1E1E30; color: white; border: 1px solid #00BFFF;")
        browse_button = QPushButton("Browse")
        browse_button.setStyleSheet("background-color: #3A3D66; color: white; padding: 3px;")
        browse_button.clicked.connect(lambda: self.browse_file(entry, is_directory))
        self.fields[label] = entry

        file_input_layout = QHBoxLayout()
        file_input_layout.addWidget(entry)
        file_input_layout.addWidget(browse_button)

        col = self.input_col * 2
        self.input_grid.addWidget(lbl, self.input_row, col)
        self.input_grid.addLayout(file_input_layout, self.input_row, col + 1)

        self.input_col += 1
        if self.input_col >= 2:
            self.input_col = 0
            self.input_row += 1


    def update_mode_fields(self):
        """Switch GUI to match selected analysis mode."""
        mode = self.mode_switch.currentText()
        # working_dir = self.fields["Remote Directory"].text().strip()
        # local_dir = self.fields["Local Directory"].text().strip()

        if self.phase_bins_coords:
            row, col = self.phase_bins_coords
            for offset in [0, 1]:
                item = self.input_grid.itemAtPosition(row, col + offset)
                if item and item.widget():
                    item.widget().deleteLater()
            if "Number of Phase Bins" in self.fields:
                del self.fields["Number of Phase Bins"]
            self.phase_bins_coords = None

        if self.counts_coords:
            row, col = self.counts_coords
            for offset in [0, 1]:
                item = self.input_grid.itemAtPosition(row, col + offset)
                if item and item.widget():
                    item.widget().deleteLater()
            if "Number of Counts" in self.fields:
                del self.fields["Number of Counts"]
            self.counts_coords = None

        # Constant Counts needs updating
        if mode == "Adaptive (Fixed Counts) Binning - NOTE: Wait times may vary":
            label = QLabel("Number of Counts:")
            label.setStyleSheet("color: #00BFFF;")
            entry = QLineEdit("10000")
            entry.setStyleSheet("background-color: #1E1E30; color: white; border: 1px solid #00BFFF;")
            self.fields["Number of Counts"] = entry

            col = self.input_col * 2
            self.input_grid.addWidget(label, self.input_row, col)
            self.input_grid.addWidget(entry, self.input_row, col + 1)
            self.counts_coords = (self.input_row, col)

            self.input_col += 1
            if self.input_col >= 2:
                self.input_col = 0
                self.input_row += 1




        else:
            label = QLabel("Number of Phase Bins:")
            label.setStyleSheet("color: #00BFFF;")
            entry = QLineEdit("14")
            entry.setStyleSheet("background-color: #1E1E30; color: white; border: 1px solid #00BFFF;")
            self.fields["Number of Phase Bins"] = entry

            col = self.input_col * 2
            self.input_grid.addWidget(label, self.input_row, col)
            self.input_grid.addWidget(entry, self.input_row, col + 1)
            self.phase_bins_coords = (self.input_row, col)

            self.input_col += 1
            if self.input_col >= 2:
                self.input_col = 0
                self.input_row += 1

        if mode == "Joint Epoch Fitting":
                self.fields["Min Time (MET)"].setPlaceholderText("Comma-separated start times")
                self.fields["Max Time (MET)"].setPlaceholderText("Comma-separated end times")
                self.fields["T0 (MJD)"].setPlaceholderText("Comma-separated T0s")
                self.fields["Period (Days)"].setPlaceholderText("Comma-separated Periods")
        else:
            self.fields["Min Time (MET)"].setPlaceholderText("")
            self.fields["Max Time (MET)"].setPlaceholderText("")
            self.fields["T0 (MJD)"].setPlaceholderText("")
            self.fields["Period (Days)"].setPlaceholderText("")


    def browse_file(self, entry, is_directory=False):
        """Open a file or directory dialog."""
        if is_directory:
            path = QFileDialog.getExistingDirectory(self, "Select Directory")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select File", "", "FITS Files (*.fits);;All Files (*.*)")
        if path:
            entry.setText(path)


    def select_settings_file(self):
        """Allow user to select a settings JSON file."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Settings File", "", "JSON Files (*.json)")
        if file_path:
            self.settings_file = file_path
            self.settings_label.setText(f"Settings File: {self.settings_file}")
            self.load_settings()


    def save_settings(self):
        """Save the current settings to a JSON file."""
        settings = {key: self.fields[key].text() for key in self.fields}
        with open(self.settings_file, "w") as f:
            json.dump(settings, f)
        self.status_text.append(f"Settings saved to {self.settings_file}")


    def load_settings(self):
        """Load settings from the selected JSON file."""
        if os.path.exists(self.settings_file):
            with open(self.settings_file, "r") as f:
                settings = json.load(f)
                for key, value in settings.items():
                    if key in self.fields:
                        self.fields[key].setText(value)
            self.status_text.append(f"Settings loaded from {self.settings_file}")


    def reset_settings(self):
        """Reset settings to default values."""
        for key in self.fields:
            self.fields[key].setText("")
        self.status_text.append("Settings reset.")


    def parse_float_list(self, field_name):
        """Parse input for floats."""
        raw = self.fields[field_name].text()
        print(f"DEBUG: Raw input for {field_name!r} → {repr(raw)}")
        return [float(x.strip()) for x in raw.split(',')]


    def generate_scripts(self):
        """Snapshot the form and delegate to the non-GUI generation service."""
        fields = {key: field.text() for key, field in self.fields.items()}
        fields["Mode"] = self.mode_switch.currentText()
        service = ScriptGenerator(
            fields, self.config,
            upload=self.upload_toggle.isChecked(),
            status=self.status_text.append,
            on_config_written=self.close,
        )
        service.generate_scripts()


def main():
    app = QApplication(sys.argv)
    config = load_config()
    window = FermiScriptGenerator(config)
    window.show()
    return app.exec_()
