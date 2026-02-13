# iKamva Assessment Processor

## Overview

The iKamva Assessment Processor is a macOS graphical utility made for academic instructors and teaching assistants who need to efficiently process student assessment submissions downloaded from the iKamva learning management system. It automates the tedious task of extracting, organising, and standardising filenames from bulk submission archives. It dramatically reduces the administrative overhead associated with grading large classes.

## Key Features

- **Batch Processing:** Processes multiple ZIP archives containing student submissions simultaneously
- **Intelligent File Handling:** Automatically identifies and extracts valid student submissions while filtering system files
- **Flexible Filename Templating:** Offers configurable naming conventions to standardise student submission filenames
- **Format Filtering:** Processes only specified file extensions based on configurable preferences
- **Comprehensive Reporting:** Generates detailed processing statistics and submission summaries
- **Output Options:** Supports both standalone files and repackaged ZIP archives
- **Intuitive Interface:** Features drag-and-drop functionality for easy file selection

## Technical Architecture

The application is built with Python and PyQt5. It utilises a clean object-oriented structure:

1. **Main Window (MainWindow):** Handles the primary user interactions, file selection, and processing workflow
2. **Settings Dialog (SettingsDialog):** Provides interface for user configuration of file extensions and naming templates
3. **Processing Core:** Implements the extraction, renaming, and aggregation functionality

## Processing Pipeline

1. **Input Phase:** User adds ZIP files via drag-and-drop or file selection
2. **Extraction:** Archives are decompressed to temporary directories
3. **Cleanup:** System files (e.g., timestamp.txt, __MACOSX) are removed
4. **Parsing:** Student information is extracted from directory structures
5. **Standardization:** Files are renamed according to configured templates
6. **Aggregation:** Processed files are copied to output location
7. **Reporting:** Summary statistics and CSV reports are generated

## Filename Templating System

The processor offers eight predefined naming templates using the following components:
- Student surname
- First name or full names
- Student number
- File index (for multiple submissions)
- Original file extension

Templates can be selected through the Settings dialog, allowing instructors to maintain consistent naming conventions across courses.

## Usage Workflow

1. Launch the application
2. Drag and drop iKamva submission ZIP files onto the interface
3. Configure output preferences (list or ZIP archive)
4. Select output directory (optional)
5. Process files
6. Review generated summary reports

## System Requirements

- macOS operating system
- Python 3.x
- PyQt5 library (`pip install PyQt5`)

## Implementation Details

The application employs several techniques:
- Regular expression parsing for student information extraction
- Temporary directory management for safe extraction
- Defaultdict data structures for efficient submission tracking
- Cross-platform path handling for filesystem operations
- Multi-step validation to ensure data integrity

This utility significantly streamlines the assessment workflow, transforming a labor-intensive manual process into an automated system that ensures consistency and reduces administrative burden.