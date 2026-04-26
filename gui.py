"""
PyQt5 GUI for Partition Recovery Tool with Deleted Partition Recovery
Complete recovery workflow with scanning, recovery, and logging
"""

import sys
import subprocess
import platform
import json
from pathlib import Path
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QLabel, QProgressBar, QTextEdit,
    QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem, QTabWidget,
    QCheckBox, QSpinBox, QDialog, QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QIcon, QColor

# Import functions from main.py
import os
sys.path.insert(0, os.path.dirname(__file__))

try:
    from main import (
        inspect_partition_source, list_physical_disks, CURRENT_OS,
        scan_for_deleted_partitions, verify_partition_accessible_advanced,
        print_partition_verification, prompt_for_partition_recovery,
        RecoveryLog, recover_deleted_ntfs_mbr, recover_deleted_ntfs_gpt,
        recover_deleted_fat32_mbr, recover_deleted_fat32_gpt,
        recover_deleted_exfat_mbr, recover_deleted_exfat_gpt,
        recover_deleted_ext_mbr, recover_deleted_ext_gpt,
        normalize_source_path
    )
except ImportError as e:
    print(f"Error importing from main.py: {e}")
    CURRENT_OS = platform.system()


class AnalysisWorker(QObject):
    """Worker thread for disk analysis"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    result = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, disk_path):
        super().__init__()
        self.disk_path = disk_path
    
    def run(self):
        """Execute disk analysis"""
        try:
            self.status.emit(f"Opening {self.disk_path}...")
            self.progress.emit(10)
            self.status.emit("Parsing partition structures...")
            self.progress.emit(35)

            result = inspect_partition_source(self.disk_path)

            self.progress.emit(85)
            self.status.emit(f"Detected: {result['scheme']}")
            self.progress.emit(100)
            self.result.emit(result)
            
        except Exception as e:
            self.error.emit(f"Analysis failed: {str(e)}")


class ScanDeletedWorker(QObject):
    """Worker thread for deleted partition scanning"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    result = pyqtSignal(list)  # List of deleted partitions
    error = pyqtSignal(str)
    
    def __init__(self, disk_path, existing_partitions):
        super().__init__()
        self.disk_path = disk_path
        self.existing_partitions = existing_partitions
    
    def run(self):
        """Execute deleted partition scan"""
        try:
            self.status.emit("Scanning for deleted partitions...")
            self.progress.emit(10)
            
            deleted_partitions = scan_for_deleted_partitions(
                self.disk_path,
                partition_ranges=self.existing_partitions,
                scan_limit=None
            )
            
            self.progress.emit(100)
            self.status.emit(f"Found {len(deleted_partitions)} deleted partition(s)")
            self.result.emit(deleted_partitions)
            
        except Exception as e:
            self.error.emit(f"Scan failed: {str(e)}")


class RecoveryWorker(QObject):
    """Worker thread for partition recovery"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    recovered = pyqtSignal(dict)  # Recovery results
    error = pyqtSignal(str)
    
    def __init__(self, disk_path, partition, partition_scheme):
        super().__init__()
        self.disk_path = disk_path
        self.partition = partition
        self.partition_scheme = partition_scheme
    
    def run(self):
        """Execute partition recovery"""
        try:
            self.status.emit(f"Recovering {self.partition['filesystem']} partition...")
            self.progress.emit(20)
            
            fs_type = self.partition['filesystem']
            success = False
            
            if fs_type == 'NTFS':
                if self.partition_scheme == 'MBR':
                    success = recover_deleted_ntfs_mbr(self.disk_path, self.partition)
                else:
                    success = recover_deleted_ntfs_gpt(self.disk_path, self.partition)
            
            elif fs_type in ['FAT32', 'FAT16', 'FAT12']:
                if self.partition_scheme == 'MBR':
                    success = recover_deleted_fat32_mbr(self.disk_path, self.partition)
                else:
                    success = recover_deleted_fat32_gpt(self.disk_path, self.partition)
            
            elif fs_type == 'exFAT':
                if self.partition_scheme == 'MBR':
                    success = recover_deleted_exfat_mbr(self.disk_path, self.partition)
                else:
                    success = recover_deleted_exfat_gpt(self.disk_path, self.partition)
            
            elif fs_type in ['EXT2', 'EXT3', 'EXT4']:
                if self.partition_scheme == 'MBR':
                    success = recover_deleted_ext_mbr(self.disk_path, self.partition)
                else:
                    success = recover_deleted_ext_gpt(self.disk_path, self.partition)
            
            if not success:
                raise Exception(f"Recovery failed for {fs_type}")
            
            self.progress.emit(60)
            self.status.emit("Verifying accessibility...")
            
            verification = verify_partition_accessible_advanced(
                self.disk_path,
                self.partition['start_lba'],
                self.partition['sectors']
            )
            
            self.progress.emit(100)
            self.status.emit("Recovery complete")
            
            self.recovered.emit({
                'success': True,
                'partition': self.partition,
                'verification': verification
            })
            
        except Exception as e:
            self.error.emit(f"Recovery failed: {str(e)}")


class PartitionRecoveryGUI(QMainWindow):
    """Main GUI window with modern dark theme"""
    
    def __init__(self):
        super().__init__()
        self.disk_data = []  # Store actual disk paths
        self.current_disk_path = None
        self.current_partition_scheme = None
        self.current_partitions = []
        self.deleted_partitions = []
        self.recovery_log = None
        
        self.worker_thread = None
        self.worker = None
        
        self.init_ui()
        self.apply_dark_theme()
        self.setWindowTitle("Partition Recovery Tool v2.0")
        self.setGeometry(100, 100, 1600, 950)
    
    def apply_dark_theme(self):
        """Apply modern dark theme stylesheet"""
        dark_stylesheet = """
        * {
            background-color: #0d1117;
            color: #c9d1d9;
            border: none;
        }
        
        QMainWindow {
            background-color: #0d1117;
        }
        
        QWidget {
            background-color: #0d1117;
        }
        
        QLabel {
            color: #c9d1d9;
            font-weight: 500;
        }
        
        QLineEdit, QTextEdit, QPlainTextEdit {
            background-color: #161b22;
            color: #c9d1d9;
            border: 2px solid #30363d;
            border-radius: 6px;
            padding: 8px;
            selection-background-color: #1f6feb;
        }
        
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
            border: 2px solid #1f6feb;
            background-color: #0d1117;
        }
        
        QComboBox {
            background-color: #161b22;
            color: #c9d1d9;
            border: 2px solid #30363d;
            border-radius: 6px;
            padding: 6px 10px;
            min-height: 32px;
        }
        
        QComboBox:hover {
            border: 2px solid #1f6feb;
        }
        
        QComboBox:focus {
            border: 2px solid #1f6feb;
            background-color: #0d1117;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 30px;
        }
        
        QComboBox::down-arrow {
            image: none;
            color: #1f6feb;
        }
        
        QComboBox QAbstractItemView {
            background-color: #161b22;
            color: #c9d1d9;
            border: 2px solid #30363d;
            selection-background-color: #1f6feb;
            outline: none;
        }
        
        QPushButton {
            background-color: #1f6feb;
            color: #ffffff;
            border: none;
            border-radius: 6px;
            padding: 10px 16px;
            font-weight: 600;
            font-size: 13px;
            min-height: 32px;
        }
        
        QPushButton:hover {
            background-color: #388bfd;
        }
        
        QPushButton:pressed {
            background-color: #1f6feb;
        }
        
        QPushButton#successBtn {
            background-color: #238636;
        }
        
        QPushButton#successBtn:hover {
            background-color: #2ea043;
        }
        
        QPushButton#dangerBtn {
            background-color: #da3633;
        }
        
        QPushButton#dangerBtn:hover {
            background-color: #f85149;
        }
        
        QPushButton#warningBtn {
            background-color: #d29922;
        }
        
        QPushButton#warningBtn:hover {
            background-color: #e8b709;
        }
        
        QTableWidget {
            background-color: #0d1117;
            alternate-background-color: #161b22;
            gridline-color: #30363d;
            border: 1px solid #30363d;
            border-radius: 6px;
        }
        
        QTableWidget::item {
            padding: 6px;
            border: none;
        }
        
        QTableWidget::item:selected {
            background-color: #1f6feb;
        }
        
        QTableWidget::item:hover {
            background-color: #1f6feb;
        }
        
        QHeaderView::section {
            background-color: #161b22;
            color: #c9d1d9;
            padding: 8px;
            border: none;
            border-right: 1px solid #30363d;
            border-bottom: 1px solid #30363d;
            font-weight: 600;
        }
        
        QProgressBar {
            background-color: #161b22;
            border: 2px solid #30363d;
            border-radius: 6px;
            height: 24px;
            text-align: center;
            color: #c9d1d9;
        }
        
        QProgressBar::chunk {
            background-color: #238636;
            border-radius: 4px;
        }
        
        QTabWidget::pane {
            border: 1px solid #30363d;
        }
        
        QTabBar::tab {
            background-color: #161b22;
            color: #8b949e;
            padding: 10px 16px;
            border: 1px solid #30363d;
            border-bottom: none;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            font-weight: 500;
        }
        
        QTabBar::tab:hover {
            background-color: #0d1117;
            color: #c9d1d9;
            border-top: 2px solid #1f6feb;
        }
        
        QTabBar::tab:selected {
            background-color: #0d1117;
            color: #c9d1d9;
            border-bottom: 3px solid #1f6feb;
        }
        
        QScrollBar:vertical {
            background-color: #0d1117;
            width: 14px;
            border-radius: 7px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #30363d;
            border-radius: 7px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #484f58;
        }
        
        QScrollBar:horizontal {
            background-color: #0d1117;
            height: 14px;
            border-radius: 7px;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #30363d;
            border-radius: 7px;
            min-width: 20px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #484f58;
        }
        
        QMessageBox {
            background-color: #0d1117;
        }
        
        QMessageBox QLabel {
            color: #c9d1d9;
        }
        """
        
        self.setStyleSheet(dark_stylesheet)
    
    def init_ui(self):
        """Initialize UI"""
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # ===== HEADER SECTION =====
        header_layout = QVBoxLayout()
        
        title_label = QLabel("Partition Recovery Tool")
        title_font = QFont()
        title_font.setPointSize(20)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #58a6ff; margin-bottom: 5px;")
        header_layout.addWidget(title_label)
        
        subtitle_label = QLabel("Advanced forensic partition recovery with deleted partition scanning")
        subtitle_font = QFont()
        subtitle_font.setPointSize(10)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setStyleSheet("color: #8b949e;")
        header_layout.addWidget(subtitle_label)
        
        main_layout.addLayout(header_layout)
        
        # Separator
        separator = QLabel()
        separator.setStyleSheet("border-top: 1px solid #30363d;")
        separator.setMinimumHeight(1)
        main_layout.addWidget(separator)
        
        # ===== CONTROL SECTION =====
        control_layout = QVBoxLayout()
        control_layout.setSpacing(12)
        
        # Source selection
        source_layout = QHBoxLayout()
        source_label = QLabel("Source Type:")
        source_label.setStyleSheet("font-weight: bold; color: #c9d1d9;")
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Live Disk", "Forensic Image"])
        self.source_combo.currentTextChanged.connect(self.on_source_changed)
        source_layout.addWidget(source_label)
        source_layout.addWidget(self.source_combo)
        source_layout.addStretch()
        control_layout.addLayout(source_layout)
        
        # Disk/File selection
        select_layout = QHBoxLayout()
        select_label = QLabel("Target:")
        select_label.setStyleSheet("font-weight: bold; color: #c9d1d9;")
        self.disk_combo = QComboBox()
        self.load_disks_btn = QPushButton("Refresh Disks")
        self.load_disks_btn.setMaximumWidth(120)
        self.load_disks_btn.clicked.connect(self.load_disks)
        self.browse_btn = QPushButton("Browse Image...")
        self.browse_btn.setMaximumWidth(120)
        self.browse_btn.clicked.connect(self.browse_image)
        self.browse_btn.setVisible(False)
        select_layout.addWidget(select_label)
        select_layout.addWidget(self.disk_combo)
        select_layout.addWidget(self.load_disks_btn)
        select_layout.addWidget(self.browse_btn)
        select_layout.addStretch()
        control_layout.addLayout(select_layout)
        
        # Analyze button
        analyze_btn = QPushButton("▶ Start Analysis")
        analyze_btn.setObjectName("successBtn")
        analyze_btn.setMinimumHeight(42)
        analyze_btn.setFont(QFont("Arial", 11, QFont.Bold))
        analyze_btn.clicked.connect(self.analyze_disk)
        control_layout.addWidget(analyze_btn)
        
        control_widget = QWidget()
        control_widget.setLayout(control_layout)
        main_layout.addWidget(control_widget)
        
        # ===== PROGRESS SECTION =====
        self.status_label = QLabel("Ready to analyze disk or image")
        status_font = QFont()
        status_font.setPointSize(10)
        self.status_label.setFont(status_font)
        self.status_label.setStyleSheet("color: #3fb950; font-weight: bold;")
        main_layout.addWidget(self.status_label)
        
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setMinimumHeight(28)
        main_layout.addWidget(self.progress)
        
        # ===== TABBED RESULTS SECTION =====
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                min-width: 120px;
                min-height: 36px;
            }
        """)
        
        # Tab 1: Existing Partitions
        self.existing_tab = QWidget()
        existing_layout = QVBoxLayout()
        self.partition_table = QTableWidget()
        self.partition_table.setColumnCount(6)
        self.partition_table.setHorizontalHeaderLabels([
            "Index", "Type", "Status", "Start LBA", "Sectors", "Size (MB)"
        ])
        self.partition_table.horizontalHeader().setStretchLastSection(False)
        self.partition_table.resizeColumnsToContents()
        self.partition_table.setAlternatingRowColors(True)
        self.partition_table.setMinimumHeight(200)
        existing_layout.addWidget(self.partition_table)
        self.existing_tab.setLayout(existing_layout)
        self.tabs.addTab(self.existing_tab, "📊 Existing Partitions")
        
        # Tab 2: Deleted Partitions
        self.deleted_tab = QWidget()
        deleted_layout = QVBoxLayout()
        
        scan_btn = QPushButton("🔍 Scan for Deleted Partitions")
        scan_btn.setObjectName("warningBtn")
        scan_btn.setMinimumHeight(40)
        scan_btn.setFont(QFont("Arial", 10, QFont.Bold))
        scan_btn.clicked.connect(self.scan_deleted_partitions)
        deleted_layout.addWidget(scan_btn)
        
        self.deleted_table = QTableWidget()
        self.deleted_table.setColumnCount(7)
        self.deleted_table.setHorizontalHeaderLabels([
            "Index", "Filesystem", "Start LBA", "Sectors", "Size (MB)", "Confidence", "Action"
        ])
        self.deleted_table.setAlternatingRowColors(True)
        self.deleted_table.setMinimumHeight(200)
        deleted_layout.addWidget(self.deleted_table)
        
        self.deleted_tab.setLayout(deleted_layout)
        self.tabs.addTab(self.deleted_tab, "🗑️ Deleted Partitions")
        
        # Tab 3: Recovery Log
        self.log_tab = QWidget()
        log_layout = QVBoxLayout()
        
        log_label = QLabel("Recovery Operations Log")
        log_label_font = QFont()
        log_label_font.setPointSize(11)
        log_label_font.setBold(True)
        log_label.setFont(log_label_font)
        log_label.setStyleSheet("color: #58a6ff;")
        log_layout.addWidget(log_label)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFontFamily("Courier New")
        self.log_text.setFontPointSize(9)
        log_layout.addWidget(self.log_text)
        
        log_btn_layout = QHBoxLayout()
        save_log_btn = QPushButton("💾 Save Log")
        save_log_btn.setMaximumWidth(120)
        save_log_btn.clicked.connect(self.save_recovery_log)
        log_btn_layout.addWidget(save_log_btn)
        log_btn_layout.addStretch()
        log_layout.addLayout(log_btn_layout)
        
        self.log_tab.setLayout(log_layout)
        self.tabs.addTab(self.log_tab, "📝 Recovery Log")
        
        # Tab 4: Hex Viewer
        self.hex_tab = QWidget()
        hex_layout = QVBoxLayout()
        
        hex_label = QLabel("Hex Dump (MBR/GPT Header)")
        hex_label_font = QFont()
        hex_label_font.setPointSize(11)
        hex_label_font.setBold(True)
        hex_label.setFont(hex_label_font)
        hex_label.setStyleSheet("color: #58a6ff;")
        hex_layout.addWidget(hex_label)
        
        self.hex_view = QTextEdit()
        self.hex_view.setReadOnly(True)
        self.hex_view.setFontFamily("Courier New")
        self.hex_view.setFontPointSize(9)
        self.hex_view.setMinimumHeight(250)
        hex_layout.addWidget(self.hex_view)
        
        self.hex_tab.setLayout(hex_layout)
        self.tabs.addTab(self.hex_tab, "🔷 Hex Viewer")
        
        # Tab 5: Detailed Analysis
        self.analysis_tab = QWidget()
        analysis_layout = QVBoxLayout()
        
        analysis_label = QLabel("Detailed Partition Analysis")
        analysis_label_font = QFont()
        analysis_label_font.setPointSize(11)
        analysis_label_font.setBold(True)
        analysis_label.setFont(analysis_label_font)
        analysis_label.setStyleSheet("color: #58a6ff;")
        analysis_layout.addWidget(analysis_label)
        
        self.analysis_text = QTextEdit()
        self.analysis_text.setReadOnly(True)
        self.analysis_text.setFontFamily("Courier New")
        self.analysis_text.setFontPointSize(9)
        analysis_layout.addWidget(self.analysis_text)
        
        self.analysis_tab.setLayout(analysis_layout)
        self.tabs.addTab(self.analysis_tab, "📋 Detailed Analysis")
        
        # Tab 6: Verification Details
        self.verification_tab = QWidget()
        verification_layout = QVBoxLayout()
        
        verification_label = QLabel("Partition Verification Details")
        verification_label_font = QFont()
        verification_label_font.setPointSize(11)
        verification_label_font.setBold(True)
        verification_label.setFont(verification_label_font)
        verification_label.setStyleSheet("color: #58a6ff;")
        verification_layout.addWidget(verification_label)
        
        self.verification_text = QTextEdit()
        self.verification_text.setReadOnly(True)
        self.verification_text.setFontFamily("Courier New")
        self.verification_text.setFontPointSize(9)
        verification_layout.addWidget(self.verification_text)
        
        verify_btn = QPushButton("✓ Verify All Partitions")
        verify_btn.setMaximumWidth(180)
        verify_btn.clicked.connect(self.verify_all_partitions)
        verification_layout.addWidget(verify_btn)
        
        self.verification_tab.setLayout(verification_layout)
        self.tabs.addTab(self.verification_tab, "✓ Verification")
        
        main_layout.addWidget(self.tabs, 1)
        
        # ===== BOTTOM BUTTONS =====
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(10)
        
        export_btn = QPushButton("📥 Export Results")
        export_btn.setMinimumHeight(36)
        export_btn.setMaximumWidth(150)
        export_btn.clicked.connect(self.export_results)
        bottom_layout.addWidget(export_btn)
        
        bottom_layout.addStretch()
        
        main_layout.addLayout(bottom_layout)
        
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)
    
    def on_source_changed(self):
        """Handle source type change"""
        is_image = self.source_combo.currentText() == "Forensic Image"
        self.disk_combo.setVisible(not is_image)
        self.load_disks_btn.setVisible(not is_image)
        self.browse_btn.setVisible(is_image)
        self.disk_combo.clear()
        self.disk_data = []
    
    def load_disks(self):
        """Load available disks"""
        try:
            self.disk_combo.clear()
            self.disk_data = []
            self.status_label.setText("Loading disks...")

            disks, _ = list_physical_disks()
            for disk_path in disks:
                self.disk_combo.addItem(disk_path)
                self.disk_data.append(disk_path)

            if len(self.disk_data) == 0:
                QMessageBox.warning(self, "Warning", "No disks found")
                self.status_label.setText("No disks found")
            else:
                self.status_label.setText(f"Loaded {len(self.disk_data)} disk(s)")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load disks: {str(e)}")
            self.status_label.setText("Error loading disks")
    
    def browse_image(self):
        """Browse for image file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Forensic Image", "",
            "Disk Images (*.dd *.001 *.img *.raw *.vhd);;All Files (*)"
        )
        if file_path:
            self.disk_combo.clear()
            self.disk_data = [file_path]
            self.disk_combo.addItem(Path(file_path).name)
            self.status_label.setText(f"Image: {Path(file_path).name}")
    
    def analyze_disk(self):
        """Start disk analysis"""
        if len(self.disk_data) == 0 or self.disk_combo.currentIndex() < 0:
            QMessageBox.warning(self, "Warning", "Please select a disk or image")
            return
        
        disk_path = self.disk_data[self.disk_combo.currentIndex()]
        self.current_disk_path = disk_path
        
        # Initialize recovery log
        self.recovery_log = RecoveryLog(disk_path)
        
        # Disable UI
        self.setEnabled(False)
        self.progress.setValue(0)
        self.deleted_table.setRowCount(0)
        self.deleted_partitions = []
        
        # Run analysis in thread
        self.worker_thread = QThread()
        self.worker = AnalysisWorker(disk_path)
        self.worker.moveToThread(self.worker_thread)
        
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.status.connect(self.update_status)
        self.worker.result.connect(self.display_results)
        self.worker.error.connect(self.show_error)
        self.worker.result.connect(lambda _: self.worker_thread.quit())
        self.worker.error.connect(lambda _: self.worker_thread.quit())
        self.worker_thread.finished.connect(lambda: self.setEnabled(True))
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        
        self.worker_thread.start()
    
    def scan_deleted_partitions(self):
        """Scan for deleted partitions"""
        if not self.current_disk_path:
            QMessageBox.warning(self, "Warning", "Please analyze a disk first")
            return
        
        # Disable UI
        self.setEnabled(False)
        self.progress.setValue(0)
        self.deleted_table.setRowCount(0)
        self.deleted_partitions = []
        
        # Run scan in thread
        self.worker_thread = QThread()
        self.worker = ScanDeletedWorker(self.current_disk_path, self.current_partitions)
        self.worker.moveToThread(self.worker_thread)
        
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.status.connect(self.update_status)
        self.worker.result.connect(self.display_deleted_results)
        self.worker.error.connect(self.show_error)
        self.worker.result.connect(lambda _: self.worker_thread.quit())
        self.worker.error.connect(lambda _: self.worker_thread.quit())
        self.worker_thread.finished.connect(lambda: self.setEnabled(True))
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        
        self.worker_thread.start()
    
    def update_status(self, status):
        """Update status label"""
        self.status_label.setText(status)
    
    def display_results(self, result):
        """Display analysis results"""
        # Clear tables
        self.partition_table.setRowCount(0)
        self.hex_view.clear()
        
        # Store partition scheme
        self.current_partition_scheme = result.get('scheme', 'MBR')
        self.current_partitions = result.get('partition_ranges', [])
        
        # Populate partition table
        partitions = result.get('partitions', [])
        for i, partition in enumerate(partitions):
            row = self.partition_table.rowCount()
            self.partition_table.insertRow(row)
            
            self.partition_table.setItem(row, 0, QTableWidgetItem(str(i)))
            self.partition_table.setItem(row, 1, QTableWidgetItem(partition.get('type', 'Unknown')))
            self.partition_table.setItem(row, 2, QTableWidgetItem(partition.get('status', 'Active')))
            self.partition_table.setItem(row, 3, QTableWidgetItem(str(partition.get('start_lba', 0))))
            self.partition_table.setItem(row, 4, QTableWidgetItem(str(partition.get('sectors', 0))))
            
            sectors = partition.get('sectors', 0)
            size_mb = (sectors * 512) / (1024 * 1024)
            self.partition_table.setItem(row, 5, QTableWidgetItem(f"{size_mb:.2f}"))
        
        # Display hex dump
        self.hex_view.setText(result.get('hex_display', 'N/A'))
        
        # Populate detailed analysis tab
        self.populate_detailed_analysis(result)
        
        # Clear verification tab
        self.verification_text.clear()
        
        self.status_label.setText("Analysis complete - Ready to scan for deleted partitions")
        self.tabs.setCurrentIndex(0)
    
    def display_deleted_results(self, deleted_partitions):
        """Display deleted partition scan results"""
        self.deleted_partitions = deleted_partitions
        self.deleted_table.setRowCount(0)
        
        for i, partition in enumerate(deleted_partitions):
            row = self.deleted_table.rowCount()
            self.deleted_table.insertRow(row)
            
            # Index
            self.deleted_table.setItem(row, 0, QTableWidgetItem(str(i + 1)))
            
            # Filesystem
            self.deleted_table.setItem(row, 1, QTableWidgetItem(partition.get('filesystem', 'Unknown')))
            
            # Start LBA
            self.deleted_table.setItem(row, 2, QTableWidgetItem(str(partition.get('start_lba', 0))))
            
            # Sectors
            self.deleted_table.setItem(row, 3, QTableWidgetItem(str(partition.get('sectors', 0))))
            
            # Size
            sectors = partition.get('sectors', 0)
            size_mb = (sectors * 512) / (1024 * 1024)
            self.deleted_table.setItem(row, 4, QTableWidgetItem(f"{size_mb:.2f}"))
            
            # Confidence
            confidence = partition.get('confidence', 0)
            self.deleted_table.setItem(row, 5, QTableWidgetItem(f"{confidence}%"))
            
            # Recover button
            recover_btn = QPushButton("Recover")
            recover_btn.setStyleSheet("background-color: #da3633; color: white;")
            recover_btn.clicked.connect(lambda checked, idx=i: self.recover_partition(idx))
            self.deleted_table.setCellWidget(row, 6, recover_btn)
        
        self.status_label.setText(f"Found {len(deleted_partitions)} deleted partition(s) - Click 'Recover' to restore")
        self.tabs.setCurrentIndex(1)
    
    def recover_partition(self, partition_index):
        """Recover a specific partition"""
        if partition_index >= len(self.deleted_partitions):
            QMessageBox.warning(self, "Error", "Invalid partition index")
            return
        
        partition = self.deleted_partitions[partition_index]
        
        reply = QMessageBox.question(
            self, "Confirm Recovery",
            f"Recover {partition['filesystem']} partition at LBA {partition['start_lba']}?\n"
            f"Size: {(partition['sectors'] * 512) / (1024**3):.2f} GB",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Disable UI
        self.setEnabled(False)
        self.progress.setValue(0)
        
        # Run recovery in thread
        self.worker_thread = QThread()
        self.worker = RecoveryWorker(
            self.current_disk_path,
            partition,
            self.current_partition_scheme
        )
        self.worker.moveToThread(self.worker_thread)
        
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.status.connect(self.update_status)
        self.worker.recovered.connect(self.recovery_complete)
        self.worker.error.connect(self.recovery_failed)
        self.worker.recovered.connect(lambda _: self.worker_thread.quit())
        self.worker.error.connect(lambda _: self.worker_thread.quit())
        self.worker_thread.finished.connect(lambda: self.setEnabled(True))
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        
        self.worker_thread.start()
    
    def recovery_complete(self, result):
        """Handle successful recovery"""
        partition = result['partition']
        verification = result['verification']
        
        msg = f"✓ {partition['filesystem']} partition recovered successfully!\n"
        msg += f"LBA: {partition['start_lba']}\n"
        msg += f"Size: {(partition['sectors'] * 512) / (1024**3):.2f} GB\n"
        msg += f"Accessible: {'Yes' if verification['accessible'] else 'No'}"
        
        QMessageBox.information(self, "Recovery Complete", msg)
        
        # Log recovery
        if self.recovery_log:
            self.recovery_log.add_recovery(
                partition['filesystem'],
                partition['start_lba'],
                partition['sectors'],
                True
            )
            self.recovery_log.add_verification(
                partition['start_lba'],
                partition['filesystem'],
                verification['accessible']
            )
            self.update_log_display()
    
    def recovery_failed(self, error):
        """Handle recovery failure"""
        self.status_label.setText(f"Error: {error}")
        QMessageBox.critical(self, "Recovery Failed", error)
        
        if self.recovery_log:
            self.recovery_log.add_error(error)
            self.update_log_display()
    
    def update_log_display(self):
        """Update recovery log display"""
        if not self.recovery_log:
            return
        
        log_text = "=== RECOVERY LOG ===\n"
        log_text += f"Disk: {self.recovery_log.disk_path}\n"
        log_text += f"Session: {self.recovery_log.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        if self.recovery_log.recoveries:
            log_text += f"Recoveries: {len(self.recovery_log.recoveries)}\n"
            for i, rec in enumerate(self.recovery_log.recoveries, 1):
                status = "✓" if rec['success'] else "✗"
                log_text += f"  {i}. [{status}] {rec['type']}: LBA {rec['start_lba']} ({rec['sectors']} sectors)\n"
        
        if self.recovery_log.verifications:
            log_text += f"\nVerifications: {len(self.recovery_log.verifications)}\n"
            accessible = sum(1 for v in self.recovery_log.verifications if v['accessible'])
            log_text += f"  Accessible: {accessible}/{len(self.recovery_log.verifications)}\n"
        
        if self.recovery_log.errors:
            log_text += f"\nErrors: {len(self.recovery_log.errors)}\n"
            for i, err in enumerate(self.recovery_log.errors, 1):
                log_text += f"  {i}. {err['message']}\n"
        
        self.log_text.setText(log_text)
        self.tabs.setCurrentIndex(2)
    
    def show_error(self, error):
        """Show error message"""
        self.status_label.setText(f"Error: {error}")
        QMessageBox.critical(self, "Error", error)
    
    def save_recovery_log(self):
        """Save recovery log to file"""
        if not self.recovery_log or (not self.recovery_log.recoveries and not self.recovery_log.errors):
            QMessageBox.warning(self, "Warning", "No recovery log to save")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Recovery Log", "",
            "JSON Files (*.json);;Text Files (*.txt)"
        )
        
        if file_path:
            if file_path.endswith('.json'):
                self.recovery_log.save_to_file(file_path)
                QMessageBox.information(self, "Success", f"Log saved to {file_path}")
            else:
                # Save as text
                try:
                    with open(file_path, 'w') as f:
                        f.write(self.log_text.toPlainText())
                    QMessageBox.information(self, "Success", f"Log saved to {file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to save log: {e}")
    
    def populate_detailed_analysis(self, result):
        """Populate detailed analysis tab with comprehensive partition information"""
        analysis_text = ""
        
        # Header
        source_path = result.get('disk', 'Unknown')
        scheme = result.get('scheme', 'MBR')
        analysis_text += f"SOURCE: {source_path}\n"
        analysis_text += f"PARTITION SCHEME: {scheme}\n"
        analysis_text += "=" * 80 + "\n\n"
        
        # GPT specific info
        if scheme == "GPT":
            analysis_text += "GPT HEADER INFORMATION\n"
            analysis_text += "-" * 80 + "\n"
            analysis_text += f"Partition Entry Starting LBA: {result.get('partition_entry_lba', 'N/A')}\n"
            analysis_text += f"Number of Partition Entries: {result.get('num_partition_entries', 'N/A')}\n"
            analysis_text += f"Partition Entry Size: {result.get('partition_entry_size', 'N/A')} bytes\n"
            analysis_text += f"Partition Array CRC32: {result.get('partition_entry_array_crc32', 'N/A')}\n"
            analysis_text += "\n"
        
        # Partition table details
        partitions = result.get('partitions', [])
        if partitions:
            analysis_text += f"PARTITION TABLE ({len(partitions)} partition{'s' if len(partitions) != 1 else ''})\n"
            analysis_text += "-" * 80 + "\n\n"
            
            for partition in partitions:
                analysis_text += f"Partition {partition.get('index', 'N/A')}:\n"
                
                if scheme == "MBR":
                    analysis_text += f"  Status: {partition.get('status', 'N/A')}\n"
                    analysis_text += f"  Partition Type: {partition.get('type', 'N/A')}\n"
                    analysis_text += f"  Start LBA: {partition.get('start_lba', 'N/A')}\n"
                    analysis_text += f"  Number of Sectors: {partition.get('sectors', 'N/A')}\n"
                    sectors = partition.get('sectors', 0)
                    size_mb = (sectors * 512) / (1024 * 1024)
                    analysis_text += f"  Size: {size_mb:.2f} MB\n"
                    analysis_text += f"  CHS Start: {partition.get('start_chs', 'N/A')}\n"
                    analysis_text += f"  CHS End: {partition.get('end_chs', 'N/A')}\n"
                else:  # GPT
                    analysis_text += f"  Partition Type GUID: {partition.get('partition_type_guid', 'N/A')}\n"
                    analysis_text += f"  Unique Partition GUID: {partition.get('unique_partition_guid', 'N/A')}\n"
                    analysis_text += f"  First LBA: {partition.get('first_lba', 'N/A')}\n"
                    analysis_text += f"  Last LBA: {partition.get('last_lba', 'N/A')}\n"
                    analysis_text += f"  Attributes: {partition.get('attributes', 'N/A')}\n"
                    analysis_text += f"  Partition Name: {partition.get('partition_name', 'N/A')}\n"
                
                # Calculate size for GPT
                if scheme == "GPT":
                    first_lba = partition.get('first_lba', 0)
                    last_lba = partition.get('last_lba', 0)
                    sectors = last_lba - first_lba + 1
                    size_mb = (sectors * 512) / (1024 * 1024)
                    analysis_text += f"  Size: {size_mb:.2f} MB ({sectors} sectors)\n"
                
                analysis_text += "\n"
        else:
            analysis_text += "No partitions found in partition table.\n"
        
        self.analysis_text.setText(analysis_text)
    
    def verify_all_partitions(self):
        """Verify all partitions and display detailed results"""
        if not self.current_disk_path or not self.current_partitions:
            QMessageBox.warning(self, "Warning", "Please analyze a disk first")
            return
        
        self.status_label.setText("Verifying all partitions...")
        self.setEnabled(False)
        
        verification_text = "PARTITION VERIFICATION REPORT\n"
        verification_text += "=" * 80 + "\n"
        verification_text += f"Source: {self.current_disk_path}\n"
        verification_text += f"Partitions to verify: {len(self.current_partitions)}\n"
        verification_text += "=" * 80 + "\n\n"
        
        try:
            for i, partition in enumerate(self.current_partitions, 1):
                verification_text += f"Partition {i}:\n"
                verification_text += "-" * 80 + "\n"
                
                try:
                    verification = verify_partition_accessible_advanced(
                        self.current_disk_path,
                        partition['start_lba'],
                        partition['sectors']
                    )
                    
                    verification_text += f"  Filesystem: {verification.get('filesystem', 'Unknown')}\n"
                    verification_text += f"  Accessible: {'✓ Yes' if verification.get('accessible') else '✗ No'}\n"
                    verification_text += f"  Read Access: {'✓' if verification.get('read_accessible') else '✗'}\n"
                    verification_text += f"  Boot Signature Valid: {'✓' if verification.get('boot_signature_valid') else '✗'}\n"
                    verification_text += f"  Metadata Valid: {'✓' if verification.get('metadata_valid') else '✗'}\n"
                    verification_text += f"  Size Matches: {'✓' if verification.get('size_matches') else '✗'}\n"
                    
                    issues = verification.get('issues', [])
                    if issues:
                        verification_text += f"  Issues:\n"
                        for issue in issues:
                            verification_text += f"    - {issue}\n"
                    else:
                        verification_text += f"  Issues: None\n"
                    
                except Exception as e:
                    verification_text += f"  ✗ Verification Error: {str(e)}\n"
                
                verification_text += "\n"
            
            self.verification_text.setText(verification_text)
            self.status_label.setText("Verification complete")
            self.tabs.setCurrentIndex(5)  # Switch to verification tab
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Verification failed: {str(e)}")
            self.status_label.setText(f"Error: {str(e)}")
        finally:
            self.setEnabled(True)
    
    def export_results(self):
        """Export results to file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Results", "",
            "CSV Files (*.csv);;JSON Files (*.json);;Text Files (*.txt)"
        )
        
        if file_path:
            try:
                if file_path.endswith('.json'):
                    data = {
                        'disk': self.current_disk_path,
                        'partition_scheme': self.current_partition_scheme,
                        'timestamp': datetime.now().isoformat(),
                        'existing_partitions': [],
                        'deleted_partitions': self.deleted_partitions
                    }
                    with open(file_path, 'w') as f:
                        json.dump(data, f, indent=2, default=str)
                
                elif file_path.endswith('.csv'):
                    with open(file_path, 'w') as f:
                        f.write("Type,Index,Filesystem,Start LBA,Sectors,Size (MB),Confidence\n")
                        
                        # Write deleted partitions
                        for i, part in enumerate(self.deleted_partitions):
                            size_mb = (part['sectors'] * 512) / (1024 * 1024)
                            f.write(f"Deleted,{i + 1},{part.get('filesystem', 'Unknown')},"
                                  f"{part['start_lba']},{part['sectors']},{size_mb:.2f},"
                                  f"{part.get('confidence', 0)}%\n")
                
                else:
                    with open(file_path, 'w') as f:
                        f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(f"Disk: {self.current_disk_path}\n")
                        f.write(f"Scheme: {self.current_partition_scheme}\n\n")
                        
                        f.write(f"Deleted Partitions: {len(self.deleted_partitions)}\n")
                        for i, part in enumerate(self.deleted_partitions):
                            size_mb = (part['sectors'] * 512) / (1024 * 1024)
                            f.write(f"  {i + 1}. {part.get('filesystem', 'Unknown')}: "
                                  f"LBA {part['start_lba']} ({size_mb:.2f} MB, "
                                  f"Confidence: {part.get('confidence', 0)}%)\n")
                
                QMessageBox.information(self, "Success", f"Results exported to {file_path}")
            
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export: {e}")


                self.status_label.setText("Results exported")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Export failed: {str(e)}")


def run_gui():
    """Run the GUI application"""
    app = QApplication(sys.argv)
    window = PartitionRecoveryGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    run_gui()
