#!/usr/bin/env python3
"""
iKamva Assessment Suite

An integrated solution for processing student submissions, managing assessments,
and distributing feedback via email.

Dependencies:
    pip install PyQt5
"""
import sys
import os
import re
import shutil
import zipfile
import tempfile
import csv
import smtplib
import mimetypes
import logging
import json
from collections import defaultdict
from email.message import EmailMessage
from smtplib import SMTPAuthenticationError
from datetime import datetime
from pathlib import Path
import base64
from importlib import resources

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton, QFileDialog,
    QListWidget, QListWidgetItem, QTabWidget, QProgressBar,
    QDialog, QFormLayout, QComboBox, QCheckBox, QDialogButtonBox,
    QRadioButton, QMessageBox, QFrame, QAbstractItemView, QAction
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPixmap, QPainter

# Try relative import first, then fallback to absolute import
try:
    from .assets.app_icon import ICON_DATA
except ImportError:
    try:
        # Get the directory containing this script
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # Add the parent directory to sys.path
        parent_dir = os.path.dirname(os.path.dirname(current_dir))
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)
        from ikamva.assets.app_icon import ICON_DATA
    except ImportError as e:
        print("Error: Could not import ICON_DATA. Please ensure you're running from the correct directory.")
        print(f"Error details: {e}")
        ICON_DATA = ""  # Fallback to empty string if import fails

APP_DATA_DIR = Path.home() / '.ikamva'

# Create module-level logger (configured in main()).
logger = logging.getLogger('iKamva')

# ─── Logging Setup ─────────────────────────────────────────────────────────────
def setup_logging():
    """Configure logging for the application.

    Intentionally *not* called at import time to avoid creating log files or
    writing to stdout when the package is merely imported.
    """
    # Create logs directory if it doesn't exist
    log_dir = APP_DATA_DIR / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)

    # Create log filename with timestamp
    log_file = log_dir / f'ikamva_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

    logger = logging.getLogger('iKamva')
    logger.info('Starting iKamva Assessment Suite')
    return logger

def _read_package_text(package_name, filename):
    """Read UTF-8 text from an installed package resource."""
    resource = resources.files(package_name).joinpath(filename)
    return resource.read_text(encoding='utf-8')

def _load_package_pixmap(package_name, filename):
    """Load an image resource into a QPixmap, regardless of install layout."""
    pixmap = QPixmap()
    resource = resources.files(package_name).joinpath(filename)
    with resources.as_file(resource) as resource_path:
        pixmap.load(str(resource_path))
    return pixmap

# ─── Global Settings ────────────────────────────────────────────────────────────
class Settings:
    # File Processing Settings
    VALID_EXTENSIONS = ['.R', '.html', '.xlsx', '.qmd', '.pdf', '.docx', '.txt']
    TEMPLATES = {
        'Surname_Firstname_Studentno_1.ext': '{surname}_{firstname}_{student_number}{idx}{ext}',
        'Studentno_Firstname_Surname_1.ext': '{student_number}_{firstname}_{surname}{idx}{ext}',
        'Firstname_Surname_Studentno_1.ext': '{firstname}_{surname}_{student_number}{idx}{ext}',
    }
    SELECTED_TEMPLATE = 'Surname_Firstname_Studentno_1.ext'
    TITLE_CASE = False
    
    # Email Settings
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    SMTP_USER = ''
    SMTP_PASS = ''
    USE_TLS = True
    
    @classmethod
    def load_settings(cls):
        """Load settings from configuration file."""
        config_dir = APP_DATA_DIR
        config_file = config_dir / 'settings.json'
        
        try:
            if config_file.exists():
                logger.info('Loading settings from configuration file')
                with open(config_file) as f:
                    data = json.load(f)
                    
                # Load email settings
                if 'email' in data:
                    cls.SMTP_SERVER = data['email'].get('server', cls.SMTP_SERVER)
                    cls.SMTP_PORT = data['email'].get('port', cls.SMTP_PORT)
                    cls.SMTP_USER = data['email'].get('user', '')
                    cls.SMTP_PASS = data['email'].get('pass', '')
                    cls.USE_TLS = data['email'].get('use_tls', True)
                
                # Load processing settings
                if 'processing' in data:
                    cls.VALID_EXTENSIONS = data['processing'].get('extensions', cls.VALID_EXTENSIONS)
                    cls.SELECTED_TEMPLATE = data['processing'].get('template', cls.SELECTED_TEMPLATE)
                    cls.TITLE_CASE = data['processing'].get('title_case', cls.TITLE_CASE)
                
                logger.info('Settings loaded successfully')
            else:
                logger.info('No configuration file found, using defaults')
        except Exception as e:
            logger.error(f'Error loading settings: {str(e)}', exc_info=True)
    
    @classmethod
    def save_settings(cls):
        """Save settings to configuration file."""
        config_dir = APP_DATA_DIR
        config_file = config_dir / 'settings.json'
        
        try:
            # Create config directory if it doesn't exist
            config_dir.mkdir(exist_ok=True)
            
            # Prepare settings data
            data = {
                'email': {
                    'server': cls.SMTP_SERVER,
                    'port': cls.SMTP_PORT,
                    'user': cls.SMTP_USER,
                    'pass': cls.SMTP_PASS,
                    'use_tls': cls.USE_TLS
                },
                'processing': {
                    'extensions': cls.VALID_EXTENSIONS,
                    'template': cls.SELECTED_TEMPLATE,
                    'title_case': cls.TITLE_CASE
                }
            }
            
            # Save to file
            logger.info('Saving settings to configuration file')
            with open(config_file, 'w') as f:
                json.dump(data, f, indent=4)
            
            # Set file permissions to user-only read/write
            config_file.chmod(0o600)
            logger.info('Settings saved successfully')
            
        except Exception as e:
            logger.error(f'Error saving settings: {str(e)}', exc_info=True)

# ─── Shared Components ──────────────────────────────────────────────────────────
# ─── Shared Components ──────────────────────────────────────────────────────────
class DropListWidget(QListWidget):
    def __init__(self, parent=None, accept_types=None, show_background=False, is_common_files=False):
        super().__init__(parent)
        self.accept_types = accept_types or ['.zip']
        self.is_common_files = is_common_files
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DropOnly)
        self.setDefaultDropAction(Qt.CopyAction)
        
        # Set minimum size for better appearance
        self.setMinimumHeight(150)
        
        # Load and set the background image
        self.background_image = None
        self.show_background = show_background
        if show_background:
            try:
                self.background_image = _load_package_pixmap('ikamva.assets', 'image.png')
            except Exception as e:
                logger.warning(f'Could not load background image: {str(e)}')
                self.background_image = QPixmap()

    def paintEvent(self, event):
        """Custom paint event to draw the background image."""
        painter = QPainter(self.viewport())
        painter.save()
        
        # Fill with white background
        painter.fillRect(self.rect(), Qt.white)
        
        # Only show background if list is empty and background is enabled
        if self.show_background and self.count() == 0 and self.background_image and not self.background_image.isNull():
            # Calculate desired height (70% of widget height)
            target_height = int(self.height() * 0.7)
            
            # Scale image maintaining aspect ratio
            scaled_image = self.background_image.scaled(
                target_height, target_height,  # Use height for both to maintain aspect ratio
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            # Calculate position (70% from the left)
            x = int(self.width() * 0.7) - (scaled_image.width() // 2)
            y = (self.height() - scaled_image.height()) // 2
            
            # Draw the image with reduced opacity
            painter.setOpacity(0.15)
            painter.drawPixmap(x, y, scaled_image)
        
        painter.restore()
        
        # Draw the items
        super().paintEvent(event)

    def dragEnterEvent(self, e):
        logger.debug(f'dragEnterEvent: {e.mimeData().urls() if e.mimeData().hasUrls() else "No URLs"}')
        if e.mimeData().hasUrls():
            for url in e.mimeData().urls():
                file_path = url.toLocalFile()
                logger.debug(f'Dragged file: {file_path}')
                if self._is_valid_file(file_path):
                    logger.debug('File is valid, accepting drop action')
                    e.acceptProposedAction()
                    return
            logger.debug('No valid files found in drag')
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            if any(self._is_valid_file(u.toLocalFile()) for u in e.mimeData().urls()):
                e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def _is_valid_file(self, path):
        # Handle macOS file paths that might start with /private/var/
        if path.startswith('/private/var/'):
            path = path.replace('/private/var/', '/private/tmp/')
        # Get the file extension
        ext = os.path.splitext(path)[1].lower()
        # Check if the extension is in the accepted types (case-insensitive)
        return any(ext == accepted_ext.lower() for accepted_ext in self.accept_types)

    def dropEvent(self, e):
        logger.debug('dropEvent triggered')
        try:
            # Get the parent widget to access the tab
            parent_widget = self.parent()
            while parent_widget and not isinstance(parent_widget, (ProcessingTab, EmailTab)):
                parent_widget = parent_widget.parent()
                
            if not parent_widget:
                logger.error('Could not find parent tab widget')
                e.ignore()
                return
                
            current_tab = parent_widget
            
            if not e.mimeData().hasUrls():
                logger.warning('No URLs in drop event')
                e.ignore()
                return
                
            logger.debug(f'Processing {len(e.mimeData().urls())} dropped items')
            
            for url in e.mimeData().urls():
                try:
                    path = url.toLocalFile()
                    logger.debug(f'Processing dropped file: {path}')
                    
                    # Check if file exists and is valid
                    if not os.path.exists(path):
                        logger.warning(f'File does not exist: {path}')
                        continue
                        
                    if not os.path.isfile(path):
                        logger.warning(f'Not a regular file: {path}')
                        continue
                        
                    if not self._is_valid_file(path):
                        logger.warning(f'Invalid file type: {path}')
                        continue
                    
                    logger.debug(f'Adding file: {path}')
                    
                    # Handle based on which tab we're in
                    if isinstance(current_tab, EmailTab):
                        if self.is_common_files:
                            # Add to common files if not already there
                            if path not in current_tab.common_files:
                                current_tab.common_files.append(path)
                                self.addItem(QListWidgetItem(path))
                                logger.info(f'Added common file via drag & drop: {path}')
                        else:
                            # Add to student-specific files if not already there
                            if path not in current_tab.file_list:
                                current_tab.file_list.append(path)
                                self.addItem(QListWidgetItem(path))
                                logger.info(f'Added student-specific file via drag & drop: {path}')
                    elif isinstance(current_tab, ProcessingTab):
                        # For processing tab, add to file list if not already there
                        if path not in current_tab.file_list:
                            current_tab.file_list.append(path)
                            # Add item to the list widget with just the filename for cleaner display
                            item = QListWidgetItem(os.path.basename(path))
                            item.setToolTip(path)  # Show full path in tooltip
                            self.addItem(item)
                            logger.info(f'Added file to processing queue: {path}')
                            logger.debug(f'Current file list: {current_tab.file_list}')
                            
                except Exception as ex:
                    logger.error(f'Error processing dropped file {path}: {str(ex)}', exc_info=True)
            
            e.acceptProposedAction()
            logger.debug('Drop event processed successfully')
            
            # Force a repaint to ensure the background is hidden
            self.viewport().update()
            
        except Exception as ex:
            logger.error(f'Error in dropEvent: {str(ex)}', exc_info=True)
            e.ignore()

# ─── Settings Dialog ────────────────────────────────────────────────────────────
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Settings')
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Create tabs for different settings
        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)
        
        # Processing Settings Tab
        proc_widget = QWidget()
        proc_layout = QFormLayout(proc_widget)
        
        self.ext_edit = QLineEdit(','.join(Settings.VALID_EXTENSIONS))
        self.tpl_combo = QComboBox()
        self.tpl_combo.addItems(Settings.TEMPLATES.keys())
        self.tpl_combo.setCurrentText(Settings.SELECTED_TEMPLATE)
        self.case_check = QCheckBox('Convert to Title Case')
        self.case_check.setChecked(Settings.TITLE_CASE)
        
        proc_layout.addRow('Valid extensions:', self.ext_edit)
        proc_layout.addRow('Filename template:', self.tpl_combo)
        proc_layout.addRow('', self.case_check)
        
        self.tabs.addTab(proc_widget, 'Processing')
        
        # Email Settings Tab
        email_widget = QWidget()
        email_layout = QFormLayout(email_widget)
        
        self.smtp_server = QLineEdit(Settings.SMTP_SERVER)
        self.smtp_server.setReadOnly(True)  # Lock to Gmail for UWC accounts
        self.smtp_port = QLineEdit(str(Settings.SMTP_PORT))
        self.smtp_port.setReadOnly(True)  # Lock to Gmail port
        self.smtp_user = QLineEdit(Settings.SMTP_USER)
        self.smtp_user.setPlaceholderText('your.name@uwc.ac.za or your.name@myuwc.ac.za')
        
        # Setup password field with auto space removal
        self.smtp_pass = QLineEdit(Settings.SMTP_PASS)
        self.smtp_pass.setEchoMode(QLineEdit.Password)
        self.smtp_pass.setPlaceholderText('Your Gmail App Password')
        self.smtp_pass.textChanged.connect(self._clean_password)
        
        # Add a note about spaces being automatically removed
        pass_note = QLabel('Spaces will be automatically removed from the App Password')
        pass_note.setStyleSheet('color: gray; font-size: 10px;')
        
        self.use_tls = QCheckBox('Use STARTTLS')
        self.use_tls.setChecked(True)
        self.use_tls.setEnabled(False)  # Required for Gmail
        
        email_layout.addRow('SMTP Server:', self.smtp_server)
        email_layout.addRow('Port:', self.smtp_port)
        email_layout.addRow('UWC Email:', self.smtp_user)
        email_layout.addRow('App Password:', self.smtp_pass)
        email_layout.addRow('', pass_note)
        email_layout.addRow('', self.use_tls)
        
        # Add Gmail setup instructions
        instructions = QLabel(
            '<b>Important Gmail Setup Instructions:</b><br><br>'
            '1. You can use either UWC Gmail account format:<br>'
            '   - <code>your.name@uwc.ac.za</code>, or<br>'
            '   - <code>your.name@myuwc.ac.za</code><br>'
            '2. You need to generate an App Password:<br>'
            '   a. Go to <a href="https://myaccount.google.com/security">Google Account Security</a><br>'
            '   b. Under "2-Step Verification", find "App passwords"<br>'
            '   c. Generate a new App password for "Mail"<br>'
            '   d. Copy and paste the password here (spaces will be removed automatically)<br><br>'
            '3. Regular Gmail password will not work with 2FA enabled'
        )
        instructions.setTextFormat(Qt.RichText)
        instructions.setOpenExternalLinks(True)
        instructions.setWordWrap(True)
        email_layout.addRow('', instructions)
        
        # Add test email button
        test_btn = QPushButton('Send Test Email')
        test_btn.clicked.connect(self._send_test_email)
        email_layout.addRow('', test_btn)
        
        self.tabs.addTab(email_widget, 'Email')
        
        # Dialog buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _clean_password(self, text):
        """Remove spaces from password field."""
        cleaned = text.replace(' ', '')
        if cleaned != text:
            # Only set if different to avoid recursive loop
            self.smtp_pass.setText(cleaned)

    def _send_test_email(self):
        try:
            logger.info('Attempting to send test email')
            
            # Validate email format
            email = self.smtp_user.text().strip()
            if not (email.endswith('@uwc.ac.za') or email.endswith('@myuwc.ac.za')):
                QMessageBox.critical(
                    self,
                    'Invalid Email',
                    'Please enter your UWC email address (@uwc.ac.za or @myuwc.ac.za)'
                )
                return
                
            # Get password with spaces removed
            password = self.smtp_pass.text().replace(' ', '')
            
            # Validate app password format
            if len(password) != 16:
                QMessageBox.critical(
                    self,
                    'Invalid App Password',
                    'The App Password should be 16 characters long.\n\n'
                    'Please make sure you are using an App Password, not your regular Gmail password.\n'
                    'See the instructions above for how to generate an App Password.'
                )
                return
            
            # Create test message
            msg = EmailMessage()
            msg.set_content('This is a test email from iKamva Assessment Suite.')
            msg['Subject'] = 'Test Email - iKamva Assessment Suite'
            msg['From'] = email
            msg['To'] = email

            logger.debug(f'Connecting to SMTP server {self.smtp_server.text().strip()}:{self.smtp_port.text()}')
            # Connect to SMTP server
            with smtplib.SMTP(self.smtp_server.text().strip(), int(self.smtp_port.text()), timeout=30) as server:
                if self.use_tls.isChecked():
                    logger.debug('Initiating STARTTLS')
                    server.starttls()
                logger.debug(f'Attempting login for user: {email}')
                server.login(email, password)
                logger.debug('Sending test message')
                server.send_message(msg)

            logger.info('Test email sent successfully')
            QMessageBox.information(
                self,
                'Success',
                'Test email sent successfully! Please check your inbox.'
            )
        except SMTPAuthenticationError:
            logger.error('Authentication failed - likely invalid app password', exc_info=True)
            QMessageBox.critical(
                self,
                'Authentication Failed',
                'Gmail rejected your login credentials.\n\n'
                'Common issues:\n'
                '1. Using regular Gmail password instead of App Password\n'
                '2. Incorrect App Password\n'
                '3. App Password not generated correctly\n\n'
                'Please follow the instructions above to generate and use an App Password.'
            )
        except Exception as e:
            logger.error(f'Failed to send test email: {str(e)}', exc_info=True)
            QMessageBox.critical(
                self,
                'Error',
                f'Failed to send test email:\n\n{str(e)}\n\n'
                'Please verify your email settings and internet connection.'
            )

    def accept(self):
        # Save Processing Settings
        Settings.VALID_EXTENSIONS = [
            e.strip() if e.strip().startswith('.') else '.'+e.strip()
            for e in self.ext_edit.text().split(',') if e.strip()
        ]
        Settings.SELECTED_TEMPLATE = self.tpl_combo.currentText()
        Settings.TITLE_CASE = self.case_check.isChecked()
        
        # Save Email Settings
        Settings.SMTP_USER = self.smtp_user.text().strip()
        Settings.SMTP_PASS = self.smtp_pass.text().replace(' ', '')
        Settings.USE_TLS = self.use_tls.isChecked()
        
        # Save to configuration file
        Settings.save_settings()
        
        super().accept()

# ─── Tab Base Class ────────────────────────────────────────────────────────────
class TabBase(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_list = []
        self._setup_ui()
        
    def _setup_ui(self):
        raise NotImplementedError
        
    def clear_list(self):
        self.file_list.clear()
        self.list_widget.clear()

# ─── Processing Tab ────────────────────────────────────────────────────────────
# ─── Processing Tab (Fixed Version) ────────────────────────────────────────────
class ProcessingTab(TabBase):
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(11, 11, 11, 11)
        
        # Header
        header = QLabel('Process Student Submissions')
        header.setStyleSheet('font-size: 15px; font-weight: bold;')
        layout.addWidget(header)
        
        # Instructions
        instructions = QLabel('Drag & drop iKamva ZIP files containing student submissions:')
        layout.addWidget(instructions)
        
        # File list
        self.list_widget = DropListWidget(self, accept_types=['.zip'], show_background=True)
        layout.addWidget(self.list_widget, 1)
        
        # Options
        options = QHBoxLayout()
        options.setContentsMargins(0, 0, 0, 0)
        options.setSpacing(5)
        self.list_radio = QRadioButton('Show as list')
        self.zip_radio = QRadioButton('Create ZIP archive')
        self.list_radio.setChecked(True)
        options.addWidget(self.list_radio)
        options.addWidget(self.zip_radio)
        options.addStretch()
        layout.addLayout(options)
        
        # Output selection
        out_layout = QHBoxLayout()
        out_layout.setContentsMargins(0, 0, 0, 0)
        out_layout.setSpacing(5)
        self.out_label = QLabel('Output: same folder as input')
        out_layout.addWidget(self.out_label)
        self.out_button = QPushButton('Choose Output...')
        self.out_button.clicked.connect(self._choose_output)
        out_layout.addWidget(self.out_button)
        out_layout.addStretch()
        layout.addLayout(out_layout)
        
        # Buttons
        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(5)
        self.clear_btn = QPushButton('Clear List')
        self.clear_btn.clicked.connect(self.clear_list)
        self.process_btn = QPushButton('Process Files')
        self.process_btn.clicked.connect(self._process_files)
        buttons.addWidget(self.clear_btn)
        buttons.addStretch()
        buttons.addWidget(self.process_btn)
        layout.addLayout(buttons)
        
        # Progress
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        self.output_base = None

    def _choose_output(self):
        dir = QFileDialog.getExistingDirectory(self, 'Select Output Folder')
        if dir:
            self.output_base = dir
            self.out_label.setText(f'Output: {dir}')
        else:
            self.output_base = None
            self.out_label.setText('Output: same folder as input')

    def _process_files(self):
        if not self.file_list:
            QMessageBox.warning(self, 'No Files', 'Please add at least one ZIP to process.')
            return
            
        try:
            logger.info('Starting file processing')
            logger.info(f'Processing {len(self.file_list)} files')
            
            self.progress.setVisible(True)
            self.progress.setMaximum(len(self.file_list))
            
            summary_rows = []
            processed_root = None
            
            for idx, zip_path in enumerate(self.file_list, 1):
                self.progress.setValue(idx)
                QApplication.processEvents()
                
                # Determine output base directory
                out_base = self.output_base or os.path.dirname(zip_path)
                
                # Create processed root directory if not exists
                if processed_root is None:
                    processed_root = os.path.join(out_base, 'processed')
                    os.makedirs(processed_root, exist_ok=True)
                
                # Create directory for this zip file
                base = os.path.splitext(os.path.basename(zip_path))[0]
                proc_dir = os.path.join(processed_root, base)
                os.makedirs(proc_dir, exist_ok=True)
                
                # Process the zip file
                with tempfile.TemporaryDirectory() as tmp:
                    try:
                        # Extract zip
                        zipfile.ZipFile(zip_path).extractall(tmp)
                        
                        # Find the actual content directory
                        entries = [e for e in os.listdir(tmp) if not e.startswith('__MACOSX')]
                        if len(entries) == 1 and os.path.isdir(os.path.join(tmp, entries[0])):
                            work = os.path.join(tmp, entries[0])
                        else:
                            work = tmp
                        
                        # Remove timestamp files
                        self._remove_timestamp_files(work)
                        
                        # Rename files according to pattern
                        mapping = self._rename_files(work)
                        
                        # Copy renamed files to processed directory
                        for paths in mapping.values():
                            for src in paths:
                                dst = os.path.join(proc_dir, os.path.basename(src))
                                try:
                                    shutil.copy2(src, dst)
                                except Exception as e:
                                    logger.error(f'Failed to copy {src} to {dst}: {str(e)}')
                        
                        # Create zip archive if requested
                        if self.zip_radio.isChecked():
                            zout = os.path.join(proc_dir, f'{base}_processed.zip')
                            with zipfile.ZipFile(zout, 'w', zipfile.ZIP_DEFLATED) as zf:
                                for fn in os.listdir(proc_dir):
                                    if any(fn.lower().endswith(e.lower()) for e in Settings.VALID_EXTENSIONS):
                                        zf.write(os.path.join(proc_dir, fn), fn)
                        
                        # Generate summary
                        text, stats = self._summarize_submissions(work, mapping)
                        with open(os.path.join(proc_dir, 'summary.txt'), 'w') as f:
                            f.write(text)
                        
                        # Collect summary data
                        t, v, iv, n, valid, invalid, none = stats
                        summary_rows.append({
                            'zip': base,
                            'total': t,
                            'valid': v,
                            'invalid': iv,
                            'none': n,
                            'valid_list': '|'.join(valid),
                            'invalid_list': '|'.join(invalid),
                            'none_list': '|'.join(none)
                        })
                        
                    except Exception as e:
                        logger.error(f'Failed to process {zip_path}: {str(e)}', exc_info=True)
                        QMessageBox.warning(
                            self,
                            'Processing Error',
                            f'Error processing {os.path.basename(zip_path)}:\n{str(e)}'
                        )
            
            # Write aggregated CSV summary
            csvp = None
            if processed_root and summary_rows:
                csvp = os.path.join(processed_root, 'aggregated_summary.csv')
                with open(csvp, 'w', newline='') as cf:
                    w = csv.DictWriter(cf, fieldnames=list(summary_rows[0].keys()))
                    w.writeheader()
                    w.writerows(summary_rows)
            
            self.progress.setVisible(False)
            QMessageBox.information(
                self,
                'Done',
                f'Processed {len(summary_rows)} archives.\n' +
                (f'CSV at {csvp}' if csvp else '')
            )
            
        except Exception as e:
            logger.error(f'File processing failed: {str(e)}', exc_info=True)
            self.progress.setVisible(False)
            QMessageBox.critical(
                self,
                'Error',
                f'Processing failed:\n\n{str(e)}'
            )

    def _parse_student_label(self, label):
        """
        Parse student information from directory label.
        Expected format: "SURNAME, FIRSTNAME(STUDENTNUMBER)"
        """
        logger.debug(f'Parsing student label: {label}')
        
        # Use the same regex pattern as the original
        m = re.match(r'^([^,]+),\s*(.+)\((\d+)\)$', label)
        if not m:
            logger.warning(f'Invalid label format: {label}')
            return {
                'surname': label,
                'fullnames': '',
                'firstname': '',
                'student_number': ''
            }
        
        surname, rest, num = m.groups()
        names = rest.split()
        
        return {
            'surname': surname,
            'fullnames': rest,
            'firstname': names[0] if names else '',
            'student_number': num
        }

    def _remove_timestamp_files(self, base_dir):
        """Remove all timestamp.txt files from the directory tree."""
        for root, _, files in os.walk(base_dir):
            for fn in files:
                if fn.lower() == 'timestamp.txt':
                    try:
                        os.remove(os.path.join(root, fn))
                        logger.debug(f'Removed timestamp file: {os.path.join(root, fn)}')
                    except Exception as e:
                        logger.warning(f'Failed to remove timestamp file: {str(e)}')

    def _rename_files(self, base_dir):
        """Rename files according to the selected template pattern."""
        counters = defaultdict(int)
        mapping = defaultdict(list)
        template = Settings.TEMPLATES[Settings.SELECTED_TEMPLATE]
        
        for root, _, files in os.walk(base_dir):
            parts = root.split(os.sep)
            if len(parts) < 2:
                continue
            
            # Determine the student label from directory structure
            last = parts[-1]
            student_label = parts[-2] if 'submission' in last.lower() else last
            info = self._parse_student_label(student_label)
            
            # Skip if we couldn't parse student info
            if not info['student_number']:
                continue
            
            for fn in files:
                ext = os.path.splitext(fn)[1]
                if ext.lower() not in (e.lower() for e in Settings.VALID_EXTENSIONS):
                    continue
                
                # Generate counter for multiple files of same type
                counter_key = f"{student_label}_{ext.lower()}"
                counters[counter_key] += 1
                idx = counters[counter_key]
                idx_str = f'_{idx}' if idx > 1 else ''
                
                # Format new filename
                new_name = template.format(
                    firstname=info['firstname'],
                    surname=info['surname'],
                    fullnames=info['fullnames'],
                    student_number=info['student_number'],
                    idx=idx_str,
                    ext=ext
                )
                
                # Apply title case if enabled
                if Settings.TITLE_CASE:
                    base, extension = os.path.splitext(new_name)
                    new_name = base.title() + extension.lower()
                
                # Rename the file
                old_path = os.path.join(root, fn)
                new_path = os.path.join(root, new_name)
                
                try:
                    os.rename(old_path, new_path)
                    mapping[student_label].append(new_path)
                    logger.debug(f'Renamed {fn} to {new_name}')
                except OSError as e:
                    logger.error(f'Failed to rename {old_path}: {str(e)}')
        
        return mapping

    def _summarize_submissions(self, root_dir, mapping):
        """Generate a summary of processed submissions."""
        # Get all student directories
        students = sorted(d for d in os.listdir(root_dir)
                         if os.path.isdir(os.path.join(root_dir, d)))
        total = len(students)
        
        # Categorize submissions
        valid = sorted(mapping.keys())
        invalid = []
        none = []
        details = []
        
        for student in students:
            st_path = os.path.join(root_dir, student)
            all_files = []
            
            # Walk the student directory to find all files
            for root, _, files in os.walk(st_path):
                for f in files:
                    if f.lower() != 'timestamp.txt':
                        all_files.append(f)
            
            if student in mapping and mapping[student]:
                details.append(f"{student}: processed {len(mapping[student])} file(s)")
            elif all_files:
                invalid.append(student)
                details.append(f"{student}: invalid files ({len(all_files)})")
            else:
                none.append(student)
                details.append(f"{student}: no files submitted")
        
        # Build summary text
        lines = [f'Total students: {total}\n']
        lines.append(f'Valid submissions ({len(valid)}):')
        lines += [f'  - {s}' for s in valid] if valid else ['  None']
        lines.append(f'\nInvalid submissions ({len(invalid)}):')
        lines += [f'  - {s}' for s in invalid] if invalid else ['  None']
        lines.append(f'\nNo submissions ({len(none)}):')
        lines += [f'  - {s}' for s in none] if none else ['  None']
        lines.append('\nPer-student details:')
        lines += [f'  {d}' for d in details]
        
        text = '\n'.join(lines)
        return text, (total, len(valid), len(invalid), len(none), valid, invalid, none)

# ─── Assessment Tab ────────────────────────────────────────────────────────────
class AssessmentTab(TabBase):
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel('Manage Assessments')
        header.setStyleSheet('font-size: 15px; font-weight: bold;')
        layout.addWidget(header)
        
        # Instructions
        instructions = QLabel(
            'This tab will provide tools for:\n'
            '- Viewing processed submissions\n'
            '- Recording grades and feedback\n'
            '- Generating assessment reports'
        )
        layout.addWidget(instructions)
        
        # Placeholder for future assessment management features
        placeholder = QLabel('Assessment management features coming soon...')
        placeholder.setStyleSheet('color: gray; font-style: italic;')
        layout.addWidget(placeholder)
        layout.addStretch()

# ─── Email Tab ───────────────────────────────────────────────────────────────
class EmailTab(TabBase):
    def clear_list(self):
        """Override to only clear student-specific files."""
        logger.info('Clearing student-specific files list')
        self.file_list.clear()
        self.list_widget.clear()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel('Send Email Feedback')
        header.setStyleSheet('font-size: 15px; font-weight: bold;')
        layout.addWidget(header)
        
        # Email configuration status
        config_layout = QHBoxLayout()
        self.status_label = QLabel()
        self.update_status_label()
        config_layout.addWidget(self.status_label)
        
        config_btn = QPushButton('Configure Email')
        config_btn.clicked.connect(self._configure_email)
        config_layout.addWidget(config_btn)
        config_layout.addStretch()
        layout.addLayout(config_layout)
        
        # Create two sections using a splitter
        splitter = QFrame()
        splitter.setFrameShape(QFrame.HLine)
        splitter.setFrameShadow(QFrame.Sunken)
        
        # Student-specific files section
        student_section = QWidget()
        student_layout = QVBoxLayout(student_section)
        
        student_header = QLabel('Student-Specific Feedback Files')
        student_header.setStyleSheet('font-weight: bold;')
        student_layout.addWidget(student_header)
        
        instructions = QLabel(
            'Drop feedback files here or click Add Files. '
            'Files will be grouped by student number for batch sending.'
        )
        instructions.setWordWrap(True)
        student_layout.addWidget(instructions)
        
        # Student-specific file list
        self.list_widget = DropListWidget(accept_types=['.pdf', '.html', '.txt', '.csv', '.docx', '.xlsx', '.qmd', '.R'], show_background=False, is_common_files=False)
        student_layout.addWidget(self.list_widget)
        
        # Student-specific buttons
        student_btn_layout = QHBoxLayout()
        add_btn = QPushButton('Add Files')
        add_btn.clicked.connect(self._add_files)
        student_btn_layout.addWidget(add_btn)
        
        clear_btn = QPushButton('Clear List')
        clear_btn.clicked.connect(self.clear_list)
        student_btn_layout.addWidget(clear_btn)
        student_btn_layout.addStretch()
        student_layout.addLayout(student_btn_layout)
        
        layout.addWidget(student_section)
        layout.addWidget(splitter)
        
        # Common files section
        common_section = QWidget()
        common_layout = QVBoxLayout(common_section)
        
        common_header = QLabel('Files to Send to All Students')
        common_header.setStyleSheet('font-weight: bold;')
        common_layout.addWidget(common_header)
        
        common_instructions = QLabel(
            'Drop or add files that should be sent to all students. '
            'These will be attached to every email.'
        )
        common_instructions.setWordWrap(True)
        common_layout.addWidget(common_instructions)
        
        # Common files list
        self.common_list_widget = DropListWidget(accept_types=['.pdf', '.html', '.txt', '.csv', '.docx', '.xlsx', '.qmd', '.R'], show_background=False, is_common_files=True)
        common_layout.addWidget(self.common_list_widget)
        
        # Common files buttons
        common_btn_layout = QHBoxLayout()
        add_common_btn = QPushButton('Add Common Files')
        add_common_btn.clicked.connect(self._add_common_files)
        common_btn_layout.addWidget(add_common_btn)
        
        clear_common_btn = QPushButton('Clear Common Files')
        clear_common_btn.clicked.connect(self._clear_common_files)
        common_btn_layout.addWidget(clear_common_btn)
        common_btn_layout.addStretch()
        common_layout.addLayout(common_btn_layout)
        
        layout.addWidget(common_section)
        
        # Email subject & body inputs
        subject_layout = QHBoxLayout()
        subject_label = QLabel('Email Subject:')
        self.subject_edit = QLineEdit('Feedback on your submission')
        subject_layout.addWidget(subject_label)
        subject_layout.addWidget(self.subject_edit)
        layout.addLayout(subject_layout)

        body_label = QLabel('Email Body:')
        self.body_edit = QTextEdit('Dear Student,\n\nPlease find attached feedback for your recent submission.\n\nKind regards,')
        self.body_edit.setFixedHeight(100)
        layout.addWidget(body_label)
        layout.addWidget(self.body_edit)
        
        # Send button at the bottom
        send_btn = QPushButton('Send Emails')
        send_btn.clicked.connect(self._send_emails)
        layout.addWidget(send_btn)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.hide()
        layout.addWidget(self.progress)
        
        # Initialize common files list
        self.common_files = []

    def update_status_label(self):
        """Update the email configuration status label."""
        if all([Settings.SMTP_SERVER, Settings.SMTP_PORT, Settings.SMTP_USER, Settings.SMTP_PASS]):
            self.status_label.setText(f'Sender email configured for: {Settings.SMTP_USER}')
            self.status_label.setStyleSheet('color: green;')
        else:
            self.status_label.setText('Email not configured')
            self.status_label.setStyleSheet('color: red;')

    def _configure_email(self):
        """Open the settings dialog focused on the email tab."""
        dialog = SettingsDialog(self)
        dialog.tabs.setCurrentIndex(1)  # Switch to Email tab
        dialog.exec_()
        self.update_status_label()

    def _add_files(self):
        """Allow user to select files through a file dialog."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            'Select Feedback Files',
            '',
            'Feedback Files (*.pdf *.html *.txt *.csv);;All Files (*.*)'
        )
        
        if files:
            logger.info(f'Adding {len(files)} files to email list')
            for file in files:
                if file not in self.file_list:
                    self.file_list.append(file)
                    self.list_widget.addItem(QListWidgetItem(file))
                    logger.debug(f'Added file: {file}')

    def _add_common_files(self):
        """Allow user to select files to send to all students."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            'Select Files to Send to All Students',
            '',
            'Feedback Files (*.pdf *.html *.txt *.csv);;All Files (*.*)'
        )
        
        if files:
            logger.info(f'Adding {len(files)} common files')
            for file in files:
                if file not in self.common_files:
                    self.common_files.append(file)
                    self.common_list_widget.addItem(QListWidgetItem(file))
                    logger.debug(f'Added common file: {file}')
            logger.info(f'Current common files list contains {len(self.common_files)} files: {self.common_files}')

    def _clear_common_files(self):
        """Clear the list of common files."""
        logger.info('Clearing common files list')
        self.common_files.clear()
        self.common_list_widget.clear()

    def _send_emails(self):
        if not self.file_list:
            QMessageBox.warning(self, 'No Files', 'Please add student-specific files to send.')
            return
            
        if not all([Settings.SMTP_SERVER, Settings.SMTP_PORT, Settings.SMTP_USER, Settings.SMTP_PASS]):
            QMessageBox.critical(
                self,
                'Email Not Configured',
                'Please configure your email settings first.\n\n'
                'You can do this by:\n'
                '1. Clicking the "Configure Email" button above, or\n'
                '2. Going to Settings → Configure... in the menu bar'
            )
            return
            
        try:
            logger.info('Starting email sending process')
            logger.info(f'Common files list contains {len(self.common_files)} files: {self.common_files}')
            # Group files by student
            student_files = self._group_by_student(self.file_list)  # Only process student-specific files
            if not student_files:
                QMessageBox.warning(
                    self,
                    'No Valid Files',
                    'No valid student-specific files found.\nPlease check that filenames contain valid student numbers.'
                )
                return
                
            logger.info(f'Found {len(student_files)} students to process')
            
            # Configure progress bar
            self.progress.setMaximum(len(student_files))
            self.progress.setValue(0)
            self.progress.show()
            
            # Connect to SMTP server
            logger.debug(f'Connecting to SMTP server {Settings.SMTP_SERVER}:{Settings.SMTP_PORT}')
            with smtplib.SMTP(Settings.SMTP_SERVER, Settings.SMTP_PORT) as server:
                if Settings.USE_TLS:
                    logger.debug('Initiating STARTTLS')
                    server.starttls()
                logger.debug(f'Attempting login for user: {Settings.SMTP_USER}')
                server.login(Settings.SMTP_USER, Settings.SMTP_PASS)
                
                # Process each student's files
                for student_number, student_info in student_files.items():
                    try:
                        logger.info(f'Processing student: {student_number}')
                        # Create message
                        msg = EmailMessage()
                        msg['From'] = Settings.SMTP_USER
                        msg['To'] = student_info['email']
                        custom_subject = self.subject_edit.text().strip()
                        msg['Subject'] = custom_subject if custom_subject else f'Feedback for {student_info["firstname"]}'
                        body_text = self.body_edit.toPlainText().strip()
                        msg.set_content(body_text if body_text else 'Please find attached feedback for your submission.')
                        
                        # First attach student-specific files
                        for file in student_info['files']:
                            try:
                                logger.debug(f'Attaching student-specific file: {file}')
                                with open(file, 'rb') as f:
                                    file_data = f.read()
                                    maintype, subtype = (mimetypes.guess_type(file)[0] or 'application/octet-stream').split('/')
                                    msg.add_attachment(
                                        file_data,
                                        maintype=maintype,
                                        subtype=subtype,
                                        filename=os.path.basename(file)
                                    )
                            except Exception as e:
                                logger.error(f'Failed to attach file {file}: {str(e)}', exc_info=True)
                                raise
                        
                        # Then attach common files
                        logger.info(f'Attaching {len(self.common_files)} common files for student {student_number}')
                        for common_file in self.common_files:
                            try:
                                logger.info(f'Attempting to attach common file: {common_file}')
                                with open(common_file, 'rb') as f:
                                    file_data = f.read()
                                    maintype, subtype = (mimetypes.guess_type(common_file)[0] or 'application/octet-stream').split('/')
                                    msg.add_attachment(
                                        file_data,
                                        maintype=maintype,
                                        subtype=subtype,
                                        filename=os.path.basename(common_file)
                                    )
                                logger.info(f'Successfully attached common file: {common_file}')
                            except Exception as e:
                                logger.error(f'Failed to attach common file {common_file}: {str(e)}', exc_info=True)
                                raise
                        
                        # Send message
                        logger.debug(f'Sending email to {student_info["email"]}')
                        server.send_message(msg)
                        logger.info(f'Successfully sent email to student {student_number}')
                        
                        # Update progress
                        self.progress.setValue(self.progress.value() + 1)
                        QApplication.processEvents()
                        
                    except Exception as e:
                        logger.error(f'Failed to process student {student_number}: {str(e)}', exc_info=True)
                        QMessageBox.warning(
                            self,
                            'Warning',
                            f'Failed to send email to student {student_number}:\n{str(e)}'
                        )
            
            logger.info('Email sending process completed')
            self.progress.hide()
            QMessageBox.information(
                self,
                'Success',
                'All emails have been sent successfully!'
            )
            
        except Exception as e:
            logger.error(f'Email sending process failed: {str(e)}', exc_info=True)
            self.progress.hide()
            QMessageBox.critical(
                self,
                'Error',
                f'Failed to send emails:\n\n{str(e)}\n\n'
                'Please verify your email settings and internet connection.'
            )

    def _group_by_student(self, files):
        """Group files by student number."""
        groups = {}
        for path in files:
            try:
                sno, fn, _ = self._parse_filename(path)
                if not sno:
                    logger.warning(f'Could not parse student info from filename: {path}')
                    continue
                
                # Only process numeric student numbers
                if sno.isdigit():
                    rec = groups.setdefault(sno, {
                        'email': f'{sno}@myuwc.ac.za',
                        'firstname': fn or '',
                        'files': []
                    })
                    rec['files'].append(path)
                    logger.debug(f'Added file for student {sno}')
                    
            except Exception as e:
                logger.warning(f'Error processing file {path}: {str(e)}')
                continue
        return groups

    def _parse_filename(self, path):
        """Parse student info from filename supporting multiple templates."""
        base = os.path.basename(path)
        name, _ = os.path.splitext(base)
        parts = name.split('_')
        sno = next((p for p in parts if p.isdigit()), None)
        if not sno:
            return None, None, None
        # Assume first non-numeric is firstname, last non-numeric is surname when 3 parts
        non_num = [p for p in parts if not p.isdigit()]
        firstname = non_num[1].title() if len(non_num) >= 2 else (non_num[0].title() if non_num else '')
        surname = non_num[0].title() if non_num else ''
        return sno, firstname, surname

    def clear_list(self):
        """Override to only clear student-specific files."""
        logger.info('Clearing student-specific files list')
        self.file_list.clear()
        self.list_widget.clear()

# ─── Help Dialog ──────────────────────────────────────────────────────────────
class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Email Setup Guide')
        self.resize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # Create text display
        self.text = QTextEdit()
        self.text.setReadOnly(True)
        self.text.setStyleSheet("""
            QTextEdit {
                background-color: white;
                color: #2c2c2c;
                padding: 10px;
                line-height: 1.5;
            }
        """)
        layout.addWidget(self.text)
        
        # Load help content
        try:
            content = _read_package_text('ikamva.docs', 'email_setup_guide.md')
            self.text.setMarkdown(content)
        except Exception as e:
            self.text.setPlainText(f'Error loading help file: {str(e)}\nPlease check the documentation.')
        
        # Close button
        btn_layout = QHBoxLayout()
        btn = QPushButton('Close')
        btn.setFixedWidth(100)
        btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(btn)
        layout.addLayout(btn_layout)

# ─── Icon Setup ──────────────────────────────────────────────────────────────
def create_app_icon():
    """Create QIcon from bundled icon resources."""
    try:
        default_icon = QIcon()

        if ICON_DATA:
            image_data = base64.b64decode(ICON_DATA)
            pixmap = QPixmap()
            if pixmap.loadFromData(image_data):
                return QIcon(pixmap)

        pixmap = _load_package_pixmap('ikamva.assets', 'image.png')
        icon = QIcon(pixmap)
        if icon.isNull():
            logger.error('Failed to create icon from bundled resources')
            return default_icon

        return icon
    except Exception as e:
        logger.error(f'Failed to create app icon: {str(e)}', exc_info=True)
        return QIcon()

# ─── Main Window ────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('iKamva Assessment Suite')
        self.resize(800, 600)
        
        # Set application icon
        self.setWindowIcon(create_app_icon())
        
        # Create menu bar first
        self._setup_menus()
        # Then setup the rest of the UI
        self._setup_ui()
    
    def _setup_menus(self):
        menubar = self.menuBar()
        
        # Settings menu
        settings_menu = menubar.addMenu('Settings')
        config_action = QAction('Configure...', self)
        config_action.setShortcut('Ctrl+,')
        config_action.triggered.connect(self._open_settings)
        settings_menu.addAction(config_action)
        
        # Help menu
        help_menu = menubar.addMenu('Help')
        email_guide_action = QAction('Email Setup Guide', self)
        email_guide_action.triggered.connect(self._show_email_guide)
        help_menu.addAction(email_guide_action)
        
        about_action = QAction('About', self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_ui(self):
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # Create tab widget
        self.tabs = QTabWidget()
        self.proc_tab = ProcessingTab()
        self.assess_tab = AssessmentTab()
        self.email_tab = EmailTab()
        
        self.tabs.addTab(self.proc_tab, 'Process Submissions')
        self.tabs.addTab(self.assess_tab, 'Assessment')
        self.tabs.addTab(self.email_tab, 'Email Feedback')
        
        # Set initial current tab
        self.current_tab = self.proc_tab  # Default to first tab
        
        # Connect tab change signal
        self.tabs.currentChanged.connect(self._on_tab_changed)
        
        layout.addWidget(self.tabs)

    def _on_tab_changed(self, index):
        """Handle tab changes and update the current_tab reference."""
        if index == 0:
            self.current_tab = self.proc_tab
        elif index == 1:
            self.current_tab = self.assess_tab
        elif index == 2:
            self.current_tab = self.email_tab
            
        logger.debug(f'Switched to tab {index}: {self.current_tab.__class__.__name__}')

    def _open_settings(self):
        SettingsDialog(self).exec_()

    def _show_email_guide(self):
        HelpDialog(self).exec_()
        
    def _show_about(self):
        QMessageBox.about(self, 'About iKamva Assessment Suite',
            'iKamva Assessment Suite\n\n'
            'An integrated solution for processing student submissions,\n'
            'managing assessments, and distributing feedback via email.\n\n'
            'For UWC Faculty\n'
            'Version 1.0')

def main():
    # Configure logging early (avoid side effects on import).
    setup_logging()

    # Create application instance
    app = QApplication(['iKamva Assessment Suite'])  # Set argv[0] to app name
    
    # Load saved settings
    Settings.load_settings()
    
    # Set application properties
    app.setApplicationName('iKamva Assessment Suite')
    app.setApplicationDisplayName('iKamva Assessment Suite')
    app.setOrganizationName('UWC')
    app.setOrganizationDomain('uwc.ac.za')
    
    # Create and set application icon
    icon = create_app_icon()
    app.setWindowIcon(icon)
    
    # Set macOS specific properties
    if sys.platform == 'darwin':
        try:
            from Foundation import NSBundle, NSString
            bundle = NSBundle.mainBundle()
            if bundle is not None:
                info = bundle.infoDictionary()
                if info is not None:
                    info['CFBundleName'] = NSString.stringWithString_('iKamva Assessment Suite')
                    info['CFBundleDisplayName'] = NSString.stringWithString_('iKamva Assessment Suite')
                    info['CFBundleIdentifier'] = NSString.stringWithString_('za.ac.uwc.ikamva-assessment-suite')
        except:
            pass  # Silently fail if Foundation import fails
    
    # Apply system-wide styling on macOS
    if sys.platform == 'darwin':
        app.setStyle('Macintosh')
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Start event loop
    return app.exec_()

if __name__ == '__main__':
    sys.exit(main()) 
