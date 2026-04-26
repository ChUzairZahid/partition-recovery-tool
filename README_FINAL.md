# 🔍 Partition Recovery Tool - Comprehensive Documentation

**Version:** 2.0 Final  
**Last Updated:** April 2026  
**Status:** ✅ Production Ready

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Key Features](#key-features)
3. [System Requirements](#system-requirements)
4. [Installation](#installation)
5. [Quick Start](#quick-start)
6. [Usage Guide](#usage-guide)
7. [Supported Filesystems](#supported-filesystems)
8. [Partition Schemes](#partition-schemes)
9. [Architecture](#architecture)
10. [GUI Documentation](#gui-documentation)
11. [CLI Documentation](#cli-documentation)
12. [Recovery Process](#recovery-process)
13. [Verification & Safety](#verification--safety)
14. [Logging & Reporting](#logging--reporting)
15. [Examples](#examples)
16. [Troubleshooting](#troubleshooting)
17. [FAQ](#faq)

---

## Overview

### Purpose

The **Partition Recovery Tool** is a professional-grade forensic utility designed for IT security investigators, data recovery specialists, and system administrators. It enables detection, analysis, and recovery of deleted or corrupted partition tables from both live systems and forensic disk images.

### Key Capabilities

- ✅ **Deleted Partition Detection** - Scans disk sectors to identify deleted partitions using filesystem signatures
- ✅ **Partition Table Rebuild** - Restores deleted partitions to MBR or GPT partition tables
- ✅ **Multi-Platform Support** - Windows and Linux with native OS integration
- ✅ **Flexible Input Sources** - Live physical disks or forensic disk images
- ✅ **Comprehensive Verification** - 6-point accessibility and integrity checks
- ✅ **Professional GUI** - Dark-themed PyQt5 interface with real-time progress
- ✅ **Forensic Logging** - Audit trail with timestamps for chain-of-custody
- ✅ **Hex Analysis** - Formatted hexadecimal dumps of MBR/GPT tables

### Supported Use Cases

1. **Forensic Investigation** - Recover deleted partitions from suspect drives
2. **Data Recovery** - Restore accidentally deleted partition tables
3. **System Repair** - Rebuild corrupted partition metadata
4. **Disk Analysis** - Detailed partition structure examination
5. **Evidence Preservation** - Export hex dumps and logs for court proceedings

---

## Key Features

### 🔧 Core Functionality

#### Partition Detection & Analysis
- Reads and parses both MBR and GPT partition tables
- Identifies partition types, sizes, locations, and attributes
- Detects GUID Partition Table (GPT) with full header analysis
- Supports up to 128 partitions per GPT disk
- Calculates partition sizes in sectors and megabytes

#### Deleted Partition Scanning
- **Multi-signature detection** for 8 filesystem types
- Confidence scoring (85-100%) for detected partitions
- Sector-by-sector scanning across entire disk
- Configurable scan limits for performance optimization
- Progress indicators during long scans

#### Partition Recovery
- **MBR Recovery**: Writes partition entries to available MBR slots (max 4)
- **GPT Recovery**: Creates full 128-byte partition entries with proper GUIDs
- **Dual Table Update**: Synchronizes primary and backup GPT headers
- **CRC32 Validation**: Recalculates partition array checksums for data integrity
- **Filesystem-specific**: Tailored recovery logic per filesystem type

#### Advanced Verification
Six-point verification system:
1. **Boot Signature Validation** - Checks for 0x55AA boot marker
2. **Filesystem Detection** - Identifies filesystem type at partition location
3. **Metadata Validation** - Reads and verifies filesystem metadata
4. **Accessibility Check** - Confirms partition is readable
5. **Size Matching** - Validates partition size matches detected data
6. **Issue Reporting** - Detailed diagnostics for failed verifications

#### Hex Display & Analysis
- Formatted hexadecimal dumps of MBR and GPT headers
- 16-byte chunks with ASCII representation
- Includes boot sectors, partition entries, and header fields
- Color-coded output for easy interpretation
- Raw byte-level forensic examination

### 📊 User Interfaces

#### Graphical User Interface (PyQt5)
- **6 Tabbed Interface**:
  1. 📊 Existing Partitions - Quick summary table
  2. 🗑️ Deleted Partitions - Scan results with recovery buttons
  3. 📝 Recovery Log - Operation audit trail
  4. 🔷 Hex Viewer - Raw sector dumps
  5. 📋 Detailed Analysis - Complete partition information
  6. ✓ Verification - Partition health checks

- **Professional Features**:
  - Dark theme (GitHub-style colors)
  - Real-time progress bars
  - Interactive disk/image selection
  - Per-partition recovery controls
  - One-click "Verify All" button
  - Export results (JSON/CSV/TXT)

#### Command-Line Interface (CLI)
- Interactive menu-driven interface
- Detailed ASCII formatted output
- Status indicators (✓, ✗, ⚠)
- Partition table visualization
- Recovery operation tracking
- JSON log export

### 🌐 Cross-Platform Support

**Windows**
- PowerShell integration for disk enumeration
- Native PhysicalDrive access
- Full live disk support with admin privileges
- Forensic image analysis without privileges

**Linux**
- lsblk utility integration
- /dev/* device access
- Full live disk support with root/sudo
- Forensic image analysis without privileges

### 🔒 Security & Forensics

- **No Data Modification** (read-only mode available)
- **Audit Trail** - Timestamped operation logging
- **Chain of Custody** - JSON export with forensic metadata
- **Non-Intrusive** - Doesn't alter original data during scanning
- **Safe Recovery** - Writes to partition table only, preserves data

---

## System Requirements

### Minimum Requirements

| Component | Requirement |
|-----------|------------|
| **OS** | Windows 7+ or Linux (any modern distro) |
| **Python** | 3.6 or later |
| **RAM** | 512 MB minimum |
| **Disk Space** | 50 MB for tool + space for logs |
| **Privileges** | Admin (Windows) / Root (Linux) for live disks |

### Recommended Specifications

| Component | Recommendation |
|-----------|----------------|
| **OS** | Windows 10/11 or Ubuntu 20.04+ |
| **Python** | 3.9 or later |
| **RAM** | 2 GB or more |
| **Disk Space** | 1 GB for logs and exports |
| **Processor** | Multi-core (for faster scanning) |

### Platform-Specific Requirements

**Windows**
- Windows PowerShell 5.1 or later (built-in)
- Administrator privileges for live disk access
- Visual C++ Redistributable (optional, for PyQt5)

**Linux**
- lsblk utility (pre-installed on most distros)
- Root or sudo privileges for live disk access
- X11 or Wayland display server (for GUI mode)

### Python Dependencies

#### Core (Standard Library - Always Included)
```
subprocess, os, struct, sys, json, tkinter, platform, zlib, random, uuid
```

#### Optional (GUI Mode Only)
```
PyQt5 (for graphical interface)
```

---

## Installation

### Method 1: Quick Setup (Recommended)

```bash
# 1. Clone or download the project
cd partition-recovery-tool

# 2. Create virtual environment (optional but recommended)
python -m venv venv

# 3. Activate virtual environment
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the tool
python launcher.py
```

### Method 2: Manual Setup

```bash
# 1. Ensure Python 3.6+ is installed
python --version

# 2. Download project files

# 3. Install PyQt5 (for GUI, optional)
pip install PyQt5

# 4. Run
python launcher.py          # Launcher (choose CLI or GUI)
python main.py              # CLI mode directly
python gui.py               # GUI mode directly
```

### Method 3: Admin/Root Privileges

**Windows (Run as Administrator)**
```powershell
# Open PowerShell as Administrator
python launcher.py
```

**Linux (With sudo)**
```bash
sudo python3 launcher.py
# or
sudo python3 gui.py
```

### Verification

```bash
# Test installation
python -c "import PyQt5; print('✓ PyQt5 installed')"

# Test core functionality
python main.py
```

---

## Quick Start

### For GUI Users (Easiest)

```bash
# 1. Run the tool
python gui.py

# 2. Select input source
#    - "Live Disk" for physical drives
#    - "Forensic Image" for disk images

# 3. Choose your disk/image from dropdown

# 4. Click "▶ Start Analysis" button

# 5. Click "🔍 Scan for Deleted Partitions" when ready

# 6. Click "Recover" button on any deleted partition

# 7. View results in the tabs:
#    - 📊 Existing Partitions
#    - 📋 Detailed Analysis
#    - ✓ Verification
#    - 🔷 Hex Viewer
#    - 📝 Recovery Log

# 8. Export results using "📥 Export Results" button
```

### For CLI Users

```bash
# 1. Run the tool
python main.py

# 2. Choose option:
#    Enter 0 for Live System
#    Enter 1 for Forensic Image

# 3. Select disk number or image file path

# 4. Answer prompts:
#    Scan for deleted partitions? (yes/no)
#    Recover each partition? (yes/no/skip all)
#    Save recovery log? (yes/no)

# 5. View results in terminal
# 6. Check recovery_log_YYYYMMDD_HHMMSS.json
```

---

## Usage Guide

### GUI Mode - Complete Walkthrough

#### Step 1: Launch the GUI
```bash
python gui.py
```
Screen shows:
- Source type selector (Live Disk / Forensic Image)
- Disk/Image selector dropdown
- Refresh and Browse buttons
- Analysis progress bar

#### Step 2: Select Input Source

**For Live Disk Analysis:**
1. Select "Live Disk" from dropdown
2. Click "🔄 Refresh Disks"
3. Choose disk from list (e.g., `\\.\PhysicalDrive0 - WD PC SN740...`)

**For Forensic Image:**
1. Select "Forensic Image" from dropdown
2. Click "📂 Browse..." button
3. Select image file (`.dd`, `.img`, `.raw`, `.vhd`, `.001`)

#### Step 3: Analyze Disk/Image
1. Click "▶ Start Analysis" button
2. Watch progress bar
3. Status shows: "Opening...", "Parsing...", "Detected: MBR/GPT"
4. Results appear in tabs

#### Step 4: View Analysis Results

**📊 Existing Partitions Tab:**
- Shows current partition table
- Columns: Index, Type, Status, Start LBA, Sectors, Size (MB)

**📋 Detailed Analysis Tab:**
- MBR partitions: Type, Status, CHS values, LBAs
- GPT partitions: Type GUID, Unique GUID, Attributes, Names
- GPT header info: Entry LBA, CRC32, etc.

**🔷 Hex Viewer Tab:**
- Formatted hex dump of MBR/GPT
- 16-byte chunks with ASCII
- Sector offsets shown

#### Step 5: Scan for Deleted Partitions
1. Click "🔍 Scan for Deleted Partitions" button
2. Watch progress (may take minutes on large disks)
3. Results appear in "🗑️ Deleted Partitions" tab

**Deleted Partitions Table Shows:**
- Filesystem type (NTFS, FAT32, EXT4, etc.)
- Start LBA and sector count
- Size in MB
- Confidence score (85-100%)
- Action button to recover

#### Step 6: Recover Partitions
1. Click "↻ Recover" button on desired partition
2. Confirm dialog appears
3. Partition is recovered to partition table
4. Status updates in log

**Recovery Log Shows:**
- Partition type (NTFS, FAT32, etc.)
- Start LBA recovered
- Success/failure status
- Timestamp

#### Step 7: Verify Recovered Partitions
1. Click "✓ Verify All Partitions" button (in Verification tab)
2. Detailed report generated:
   - Filesystem detected
   - Accessibility status
   - Boot signature validity
   - Metadata validity
   - Size matching
   - Issues (if any)

#### Step 8: Export Results
1. Click "📥 Export Results" button
2. Choose format:
   - JSON (structured data)
   - CSV (spreadsheet compatible)
   - TXT (human readable)
3. File saved with timestamp

### CLI Mode - Step by Step

#### Startup
```
==================================================
  Partition Recovery Tool
  Operating System: Windows
==================================================

0. Analyze Live System
1. Analyze Forensic Image File

Enter your choice (0 or 1): 
```

#### Live System Analysis
```
You chose: Analyze Live System

Detected 1 physical disk(s).

Choose a disk number to analyze (0, 1, 2, etc.): 0
```

#### Forensic Image Analysis
```
You chose: Analyze Forensic Image File

Select image file (browser dialog opens)
Forensic image file loaded. Proceeding with further analysis...
```

#### Scanning & Recovery
```
Do you want to scan for deleted partitions? (yes/no): yes

Scanning for deleted partitions...
Found 3 deleted partition(s)

Partition 1: NTFS (Start LBA: 2097152, Size: 500 MB) [95% confidence]
Recover this partition? (yes/no/skip all): yes
✓ NTFS partition recovery entry written (LBA 2097152, 1024000 sectors)

Do you want to scan for deleted partitions? (yes/no): yes
Recovery complete.
```

#### Logging
```
Save recovery log? (yes/no): yes
✓ Recovery log saved to: recovery_log_20260426_153000.json
```

---

## Supported Filesystems

### NTFS (New Technology File System)

| Property | Value |
|----------|-------|
| **Signature** | `\xEB\x52\x90NTFS\x20` |
| **Confidence** | 100% on exact match |
| **Detection Offset** | 0 (boot sector start) |
| **Size Extraction** | Offset 0x28 (8 bytes, little-endian) |
| **MBR Type Code** | 0x07 (HPFS/NTFS/exFAT) |
| **GPT GUID** | `EBD0A0A2-B9E5-4433-A866-C16E7EF50C8B` |
| **Bootable** | Yes |
| **Recovery Support** | MBR & GPT |

### FAT32 (File Allocation Table 32-bit)

| Property | Value |
|----------|-------|
| **Signature** | `\xEB\x58\x90MSDOS5.0` or variants |
| **Confidence** | 95% on signature |
| **Detection Offset** | 0 (boot sector start) |
| **Size Extraction** | Offset 0x20 (4 bytes, little-endian) |
| **MBR Type Code** | 0x0C (FAT32 with LBA) or 0x04 (FAT16) |
| **GPT GUID** | `EBD0A0A2-B9E5-4433-A866-C16E7EF50C8B` |
| **Bootable** | Yes |
| **Recovery Support** | MBR & GPT |

### FAT16 (File Allocation Table 16-bit)

| Property | Value |
|----------|-------|
| **Signature** | Jump instruction + FAT table signature |
| **Confidence** | 90% |
| **Detection Offset** | 0-11 bytes |
| **Size Extraction** | Offset 0x13 (2 bytes, little-endian) |
| **MBR Type Code** | 0x06 |
| **Bootable** | Yes |
| **Recovery Support** | MBR & GPT |

### FAT12 (File Allocation Table 12-bit)

| Property | Value |
|----------|-------|
| **Signature** | Jump instruction + FAT table signature |
| **Confidence** | 85% |
| **Detection Offset** | 0-11 bytes |
| **Size Extraction** | Offset 0x13 (2 bytes, little-endian) |
| **MBR Type Code** | 0x01 |
| **Bootable** | Yes (typically) |
| **Recovery Support** | MBR & GPT |

### exFAT (Extended File Allocation Table)

| Property | Value |
|----------|-------|
| **Signature** | `EXFAT   ` at offset 3 |
| **Confidence** | 98% on exact match |
| **Detection Offset** | 3 (OEM ID field) |
| **Size Extraction** | Offset 0x48 (8 bytes, little-endian) |
| **MBR Type Code** | 0x07 |
| **GPT GUID** | `EBD0A0A2-B9E5-4433-A866-C16E7EF50C8B` |
| **Bootable** | Yes |
| **Recovery Support** | MBR & GPT |

### EXT2/3/4 (Extended Filesystem)

| Property | Value |
|----------|-------|
| **Signature** | `0x53EF` (magic number) at offset 1080 |
| **Confidence** | EXT4: 95%, EXT3: 90%, EXT2: 85% |
| **Detection Offset** | 1080 (superblock magic) |
| **Size Extraction** | Offset 4-7 in superblock (little-endian) |
| **Superblock Location** | Offset 0x400 from partition start |
| **MBR Type Code** | 0x83 (Linux) |
| **GPT GUID** | `0FC63DAF-8483-4772-8E79-3D69D8477DE4` |
| **Bootable** | Yes |
| **Recovery Support** | MBR & GPT |

### HFS+ (Hierarchical File System Plus)

| Property | Value |
|----------|-------|
| **Signature** | `H+` or `HX` at offset 0 |
| **Confidence** | 90% |
| **Detection Offset** | 0 |
| **Size Extraction** | Not currently extracted |
| **Bootable** | Yes |
| **Recovery Support** | Detection only (macOS not officially supported) |

### Detection Algorithm

1. **Read boot sector** (512 bytes) at partition start LBA
2. **Check all 8 signatures** in order of likelihood
3. **Extract size** from filesystem-specific offset
4. **Assign confidence** based on match quality
5. **Return**: (filesystem_type, confidence_score)

---

## Partition Schemes

### MBR (Master Boot Record)

#### Overview
- **Location**: Sector 0 (first 512 bytes)
- **Maximum Partitions**: 4 primary partitions
- **Partition Entry Size**: 16 bytes each
- **Total Table Size**: 64 bytes (4 entries × 16 bytes)
- **Boot Signature**: 0x55AA at bytes 510-511
- **Compatibility**: All operating systems

#### Partition Entry Structure
```
Offset  Size  Description
------  ----  -----------
0       1     Boot Flag (0x80 = bootable, 0x00 = not)
1       3     CHS Start Address
4       1     Partition Type (0x07=NTFS, 0x0C=FAT32, 0x83=Linux, etc.)
5       3     CHS End Address
8       4     Start LBA (little-endian)
12      4     Number of Sectors (little-endian)
```

#### Recovery Process
1. Scan disk for deleted partition signatures
2. Identify filesystem type and size
3. Find first available MBR slot (max 4)
4. Write 16-byte partition entry
5. Write 0x55AA boot signature
6. Verify partition accessibility

#### Limitations
- Maximum 4 partitions (need extended partitions for more)
- 32-bit LBA limits disk size to 2TB
- Limited metadata

### GPT (GUID Partition Table)

#### Overview
- **Location**: Sector 1 (after MBR)
- **Backup**: Last sector on disk
- **Maximum Partitions**: 128 (standard), up to 256+ (configurable)
- **Partition Entry Size**: 128 bytes each
- **Redundancy**: Primary + Backup tables
- **Validation**: CRC32 checksums
- **Compatibility**: Modern systems (Windows 10+, UEFI)

#### GPT Header Structure (Sector 1)
```
Offset  Size  Description
------  ----  -----------
0       8     Signature ("EFI PART")
8       4     Revision (0x00010000 for v1.0)
12      4     Header Size (usually 92 bytes)
16      4     CRC32 of Header
20      4     Reserved
24      8     Current LBA (1 for primary)
32      8     Backup LBA
40      8     First Usable LBA
48      8     Last Usable LBA
56      16    Disk GUID
72      8     Partition Entry LBA (usually 2)
80      4     Number of Partition Entries
84      4     Partition Entry Size (usually 128)
88      4     Partition Entry Array CRC32
```

#### Partition Entry Structure (128 bytes)
```
Offset  Size  Description
------  ----  -----------
0       16    Partition Type GUID
16      16    Unique Partition GUID
32      8     First LBA (little-endian)
40      8     Last LBA (little-endian)
48      8     Attributes
56      72    Partition Name (Unicode)
```

#### Recovery Process
1. Scan disk for deleted partition signatures
2. Identify filesystem type and size
3. Create 128-byte GPT entry with GUIDs
4. Write to first available slot (sector 2+)
5. Update partition array CRC32
6. Write to backup GPT (disk end)
7. Update all CRC32 checksums
8. Verify partition accessibility

#### Advantages Over MBR
- Unlimited partitions (up to 256+)
- Supports disks > 2TB
- Redundant backup copy
- CRC32 validation
- Unique partition GUIDs
- Better metadata

---

## Architecture

### Project Structure

```
partition-recovery-tool/
├── main.py                          # Core recovery engine (2200+ lines)
├── gui.py                           # PyQt5 GUI interface (1200+ lines)
├── launcher.py                      # Mode selector (CLI vs GUI)
├── requirements.txt                 # Python dependencies
├── recovery_log_*.json              # Generated log files
└── README_FINAL.md                  # This file
```

### Code Architecture

#### main.py - Core Engine

**Module Sections:**

1. **Imports & Constants** (lines 1-30)
   - Standard library imports
   - Platform detection
   - Filesystem signatures and GUIDs
   - MBR/GPT constants

2. **Utility Functions** (lines 30-200)
   - `normalize_source_path()` - Standardize disk paths
   - `get_source_geometry()` - Query disk size/sector size
   - `read_sectors()` - Read raw disk data
   - `write_sectors()` - Write to disk

3. **Partition Parsing** (lines 200-400)
   - `parse_mbr()` - Parse MBR partition table
   - `parse_gpt_header()` - Parse GPT header
   - `parse_gpt_entries()` - Parse GPT partition entries
   - `read_fat32_size()` - Extract FAT32 size
   - `read_ext_size()` - Extract EXT4 size

4. **Filesystem Detection** (lines 400-600)
   - `detect_filesystem_type()` - Identify 8 filesystem types
   - Confidence scoring algorithm
   - Signature matching logic

5. **Deleted Partition Scanning** (lines 600-800)
   - `scan_for_deleted_partitions()` - Main scanning engine
   - Sector-by-sector iteration
   - Performance optimization
   - Progress tracking

6. **Recovery Functions** (lines 800-1400)
   - `recover_deleted_ntfs_mbr/gpt()` - NTFS recovery
   - `recover_deleted_fat32_mbr/gpt()` - FAT32 recovery
   - `recover_deleted_exfat_mbr/gpt()` - exFAT recovery
   - `recover_deleted_ext_mbr/gpt()` - EXT4 recovery
   - CRC32 calculation and writing

7. **Verification Functions** (lines 1400-1600)
   - `verify_partition_accessible()` - Basic check
   - `verify_partition_accessible_advanced()` - 6-point verification
   - Metadata validation per filesystem

8. **Analysis Functions** (lines 1600-1800)
   - `inspect_partition_source()` - Complete disk analysis
   - `detect_partition_style()` - MBR vs GPT detection
   - `print_partition_analysis()` - Formatted output

9. **Logging System** (lines 1800-1900)
   - `RecoveryLog` class - Operation tracking
   - JSON export
   - Summary reporting

10. **CLI Interface** (lines 1900-2200)
    - `main()` - Menu system
    - `list_physical_disks()` - Enumerate disks
    - `select_image_file()` - File dialog

#### gui.py - PyQt5 Interface

**Class Hierarchy:**

```
AnalysisWorker(QObject)
├── run() - Disk analysis in background
├── Signals: progress, status, result, error

ScanDeletedWorker(QObject)
├── run() - Deleted partition scanning
├── Signals: progress, status, result, error

RecoveryWorker(QObject)
├── run() - Partition recovery + verification
├── Signals: progress, status, recovered, error

PartitionRecoveryGUI(QMainWindow)
├── __init__() - Initialize UI
├── setup_ui() - Create all widgets
├── apply_dark_theme() - Apply stylesheet
├── on_source_changed() - Handle input source change
├── load_disks() - Load available disks
├── analyze_disk() - Launch analysis worker
├── scan_deleted_partitions() - Launch scan worker
├── recover_partition() - Launch recovery worker
├── verify_all_partitions() - Verify all partitions
├── display_results() - Update partition table
├── display_deleted_results() - Update deleted partitions table
├── populate_detailed_analysis() - Fill analysis tab
├── export_results() - Save to JSON/CSV/TXT
```

**Signal/Slot Architecture:**

```
Worker Thread                    Main Thread
├─ run()                        ├─ progress signal → progress.setValue()
├─ emit(progress, 10)           ├─ status signal → status_label.setText()
├─ emit(status, "Scanning...")  ├─ result signal → display_results()
├─ emit(result, data)           └─ error signal → show_error()
└─ quit()
```

### Data Flow

#### Analysis Flow
```
User Selection
    ↓
Source Path
    ↓
Read Sector 0 (MBR)
    ↓
Detect MBR vs GPT
    ↓
Parse Partition Table
    ↓
Verify Each Partition
    ↓
Display Results
```

#### Recovery Flow
```
Deleted Partition Detected
    ↓
Scan for Filesystem Signature
    ↓
Extract Partition Size
    ↓
User Confirmation
    ↓
Write to Partition Table
    ↓
Recalculate CRC32 (GPT)
    ↓
Verify Recovery
    ↓
Log Operation
    ↓
Update UI
```

#### Verification Flow
```
Partition Entry
    ↓
Read Boot Sector
    ↓
Check 0x55AA Signature
    ↓
Detect Filesystem Type
    ↓
Extract Metadata
    ↓
Compare Size
    ↓
Generate Report
```

---

## GUI Documentation

### Main Window Layout

```
╔════════════════════════════════════════════════════════════════╗
║  Partition Recovery Tool - Dark Theme                          ║
╠════════════════════════════════════════════════════════════════╣
║                                                                ║
║  📌 Source Type: [Live Disk ▼] | 💾 Disk: [PhysicalDrive0 ▼] ║
║                  [🔄 Refresh]        [📂 Browse...]           ║
║                                                                ║
║  ▶ Start Analysis         [||||||||________] 80%              ║
║  Status: Analysis complete - Ready to scan for deleted...     ║
║                                                                ║
╠════════════════════════════════════════════════════════════════╣
║  📊 Existing  🗑️ Deleted  📝 Recovery  🔷 Hex  📋 Analysis  ✓ V║
╠════════════════════════════════════════════════════════════════╣
║  [Partition Table / Deleted Partitions / Logs / Hex / Info]   ║
║                                                                ║
╠════════════════════════════════════════════════════════════════╣
║  [📥 Export Results] ________________________ [💾 Save Log]    ║
╚════════════════════════════════════════════════════════════════╝
```

### Tab 1: 📊 Existing Partitions

**Purpose**: Quick summary of current partition table

**Display**:
| Index | Type | Status | Start LBA | Sectors | Size (MB) |
|-------|------|--------|-----------|---------|-----------|
| 0 | NTFS | Active | 2048 | 524288000 | 256000.00 |
| 1 | FAT32 | Inactive | 524290048 | 2097152 | 1024.00 |

**Features**:
- Color-coded rows
- Sortable columns
- Double-click for details
- Alternating row colors

### Tab 2: 🗑️ Deleted Partitions

**Purpose**: Scan results with recovery options

**Controls**:
- 🔍 Scan for Deleted Partitions (button)

**Display**:
| Index | Filesystem | Start LBA | Sectors | Size (MB) | Confidence | Action |
|-------|-----------|-----------|---------|-----------|-----------|--------|
| 1 | NTFS | 524290048 | 1048576 | 512.00 | 95% | ↻ Recover |

**Features**:
- Real-time scan progress
- Confidence percentages
- Per-partition recovery button
- Confirmation dialog before recovery

### Tab 3: 📝 Recovery Log

**Purpose**: Audit trail of all operations

**Display**:
```
RECOVERY LOG - Session 2026-04-26 15:30:00
================================================================

RECOVERIES (2):
  ✓ Partition 1: NTFS
    Start LBA: 524290048, Sectors: 1048576
    Status: Successfully recovered (2026-04-26 15:35:12)
    
  ✓ Partition 2: FAT32
    Start LBA: 1572866048, Sectors: 2097152
    Status: Successfully recovered (2026-04-26 15:35:18)

VERIFICATIONS (2):
  ✓ Partition 1 (NTFS): Accessible - All checks passed
  ✓ Partition 2 (FAT32): Accessible - All checks passed

ERRORS: None

Summary: 2 partitions recovered, 2 verified, 0 errors
```

**Controls**:
- 💾 Save Log (JSON or TXT)

### Tab 4: 🔷 Hex Viewer

**Purpose**: Raw forensic examination

**Display**:
```
Sector 0 (MBR):
00000000:  eb 3c 90 4e 54 46 53 20 00 02 08 00 00 00 00 00  │ .<.NTFS  .......│
00000010:  00 00 00 00 00 f8 00 00 3f 00 ff 00 00 00 00 00  │ .......?........│
...
000001f0:  00 00 00 00 00 00 00 00 00 00 00 00 00 00 55 aa  │ .............Uª│

Sector 1 (GPT Header):
00000000:  45 46 49 20 50 41 52 54 00 00 01 00 5c 00 00 00  │ EFI PART..\.....│
...
```

**Features**:
- 16-byte chunks
- ASCII representation
- Sector offsets
- Color-coded output

### Tab 5: 📋 Detailed Analysis

**Purpose**: Complete partition structure

**Display for MBR**:
```
SOURCE: \\.\PhysicalDrive0
PARTITION SCHEME: MBR
================================================================================

PARTITION TABLE (2 partitions)
--------------------------------------------------------------------------------

Partition 0:
  Status: Active
  Partition Type: NTFS (0x07)
  Start LBA: 2048
  Number of Sectors: 524288000
  Size: 256000.00 MB
  CHS Start: (0, 1, 1)
  CHS End: (1023, 254, 63)

Partition 1:
  Status: Inactive
  Partition Type: FAT32 (0x0C)
  Start LBA: 524290048
  Number of Sectors: 2097152
  Size: 1024.00 MB
  CHS Start: (1023, 254, 63)
  CHS End: (1023, 254, 63)
```

**Display for GPT**:
```
SOURCE: \\.\PhysicalDrive0
PARTITION SCHEME: GPT
================================================================================

GPT HEADER INFORMATION
--------------------------------------------------------------------------------
Partition Entry Starting LBA: 2
Number of Partition Entries: 128
Partition Entry Size: 128 bytes
Partition Array CRC32: 0x12345678

PARTITION TABLE (2 partitions)
--------------------------------------------------------------------------------

Partition 0:
  Partition Type GUID: EBD0A0A2-B9E5-4433-A866-C16E7EF50C8B (NTFS)
  Unique Partition GUID: A1B2C3D4-E5F6-4A5B-9C8D-7E6F5A4B3C2D
  First LBA: 2048
  Last LBA: 524290047
  Attributes: 0x0000000000000000
  Partition Name: System
  Size: 256000.00 MB (524288000 sectors)
```

### Tab 6: ✓ Verification

**Purpose**: Health checks for all partitions

**Display**:
```
PARTITION VERIFICATION REPORT
================================================================================
Source: \\.\PhysicalDrive0
Partitions to verify: 3
================================================================================

Partition 1:
--------------------------------------------------------------------------------
  Filesystem: NTFS
  Accessible: ✓ Yes
  Read Access: ✓
  Boot Signature Valid: ✓
  Metadata Valid: ✓
  Size Matches: ✓
  Issues: None

Partition 2:
--------------------------------------------------------------------------------
  Filesystem: FAT32
  Accessible: ✓ Yes
  Read Access: ✓
  Boot Signature Valid: ✓
  Metadata Valid: ✓
  Size Matches: ✓
  Issues: None

Partition 3:
--------------------------------------------------------------------------------
  Filesystem: Unknown
  Accessible: ✗ No
  Read Access: ✗
  Boot Signature Valid: ✗
  Metadata Valid: ✗
  Size Matches: ✗
  Issues:
    - Could not read sector at LBA 2097152
    - Invalid boot signature
```

**Controls**:
- ✓ Verify All Partitions (button)

### Color Scheme (Dark Theme)

| Element | Color | RGB |
|---------|-------|-----|
| Background | Dark Navy | #0d1117 |
| Input/Table | Darker | #161b22 |
| Text | Light Gray | #c9d1d9 |
| Primary Button | Blue | #1f6feb |
| Success | Green | #238636 |
| Danger | Red | #da3633 |
| Warning | Gold | #d29922 |
| Border | Medium Gray | #30363d |

---

## CLI Documentation

### Main Menu

```
==================================================
  Partition Recovery Tool
  Operating System: Windows
==================================================

0. Analyze Live System
1. Analyze Forensic Image File

Enter your choice (0 or 1): 
```

### Live System Mode

```
You chose: Analyze Live System

Detected 1 physical disk(s).

Choose a disk number to analyze (0, 1, 2, etc.): 0

MBR data from \\.\PhysicalDrive0:

    Offset      Hex Display                                  ASCII
    ------      -----------                                  -----
    0x000000    EB 3C 90 4E 54 46 53 20 00 02 08 00 00 00   │ .<.NTFS  .......│
    ...

Parsed MBR Partition Table:

Partition 0:
  Status: Active
  Partition Type: NTFS (0x07)
  Start LBA: 2048
  Number of Sectors: 524288000
  CHS Start: (0, 1, 1)
  CHS End: (1023, 254, 63)

Do you want to scan for deleted partitions? (yes/no): yes

Scanning for deleted partitions...
[████████████████████░░░░░░░░░░] 78%

Found 2 deleted partition(s).

Partition 1: NTFS (Start LBA: 524290048, Sectors: 1048576) [95% confidence]
Recover this partition? (yes/no/skip all): yes
  ✓ NTFS partition recovery entry written (LBA 524290048, 1048576 sectors)

Recover this partition? (yes/no/skip all): skip all

✓ Successfully recovered 1/2 partitions

Verifying existing partition 1...
  Accessibility Report
  --------------------------------------------------
    Filesystem: NTFS
    Accessible: ✓ Yes
    Read Access: ✓
    Boot Valid: ✓
    Metadata Valid: ✓
    Size Matches: ✓

Save recovery log? (yes/no): yes
✓ Recovery log saved to: recovery_log_20260426_150000.json

==================================================
Analysis complete.
==================================================
```

### Forensic Image Mode

```
You chose: Analyze Forensic Image File

[File Browser Opens]
Select Image: /path/to/image.dd

Forensic image file loaded. Proceeding with further analysis...
[Rest is same as live system mode]
```

### Status Indicators

| Symbol | Meaning | Example |
|--------|---------|---------|
| ✓ | Success | ✓ NTFS partition recovered |
| ✗ | Error | ✗ Permission denied |
| ⚠ | Warning | ⚠ Low confidence partition |
| [████░] | Progress | Scanning: 70% complete |

---

## Recovery Process

### Step-by-Step Recovery Algorithm

#### 1. Signature Detection

```
For each sector in disk:
  Read 512 bytes
  For each supported filesystem:
    Check signature at known offset
    If match:
      Extract size from boot sector
      Calculate confidence score
      Add to candidates list
```

#### 2. Deduplication

```
Sort candidates by LBA
For each candidate:
  If overlaps with existing partition:
    Skip (likely data inside existing partition)
  Else:
    Add to deleted partition list
```

#### 3. Recovery Execution

```
For each deleted partition:
  Get user confirmation
  If MBR partition table:
    Find first empty slot (max 4)
    Write 16-byte entry
    Write 0x55AA signature
  Else if GPT partition table:
    Create 128-byte entry with GUIDs
    Find next available slot
    Write to partition array (sector 2+)
    Recalculate CRC32
    Write to backup GPT (disk end)
    Update GPT header checksums
  
  Verify recovery
  Log operation
```

#### 4. Verification

```
For recovered partition:
  Read boot sector
  Check for 0x55AA signature
  Detect filesystem type
  Read filesystem metadata
  Calculate size
  Compare with recovered size
  Report status
```

### MBR Recovery Example

**Before Recovery**:
```
MBR Partition Table (only 3 entries):
Entry 0: NTFS active partition
Entry 1: FAT32 inactive
Entry 2: EXT4 inactive
Entry 3: [EMPTY]
```

**Deleted Partition Found**:
```
Signature: NTFS at LBA 1572866048
Size: 512 MB (1048576 sectors)
Confidence: 95%
```

**After Recovery**:
```
MBR Partition Table (4 entries):
Entry 0: NTFS active partition
Entry 1: FAT32 inactive
Entry 2: EXT4 inactive
Entry 3: NTFS [RECOVERED] - 512 MB starting at LBA 1572866048
```

### GPT Recovery Example

**Before Recovery**:
```
GPT Partition Array (128 slots possible):
Slot 1: NTFS partition
Slot 2: FAT32 partition
Slots 3-128: [EMPTY]

Backup GPT: Synchronized
CRC32: 0xABCD1234
```

**Deleted Partition Found**:
```
Signature: EXT4 at LBA 2097152000
Size: 1 GB (2097152 sectors)
Confidence: 88%
```

**After Recovery**:
```
GPT Partition Array:
Slot 1: NTFS partition
Slot 2: FAT32 partition
Slot 3: EXT4 [RECOVERED] - 1 GB starting at LBA 2097152000
Slots 4-128: [EMPTY]

Partition Type GUID: 0FC63DAF-8483-4772-8E79-3D69D8477DE4 (Linux FS)
Unique GUID: [Generated UUID]

Backup GPT: Updated
CRC32: 0xBEEF5678 [Recalculated]
Primary GPT Header CRC: 0xCAFE9999 [Recalculated]
```

---

## Verification & Safety

### 6-Point Verification System

#### 1. Boot Signature Check
```python
Read bytes 510-511 from boot sector
If == 0x55AA:
    ✓ Boot signature valid
Else:
    ✗ Boot signature missing (possibly corrupted data)
```

#### 2. Filesystem Detection
```python
Read first 512 bytes of partition
For each supported filesystem:
    If signature matches:
        ✓ Filesystem: [Type]
        Confidence: [Score]%
```

#### 3. Metadata Validation
```python
Based on filesystem type:
    NTFS: Read total sectors from offset 0x28
    FAT32: Read total sectors from offset 0x20
    EXT4: Read total blocks from superblock
    exFAT: Read total sectors from offset 0x48

If metadata readable:
    ✓ Metadata valid
Else:
    ✗ Metadata corrupted
```

#### 4. Accessibility Check
```python
Try to read 512 bytes from partition start
If successful:
    ✓ Read accessible
Else:
    ✗ Cannot read (permission or I/O error)
```

#### 5. Size Matching
```python
Detected size = Extracted from metadata
Recovered size = From partition table

Tolerance = 10%
If |Detected - Recovered| < 10%:
    ✓ Size matches
Else:
    ✗ Size mismatch (warning sign)
```

#### 6. Issue Reporting
```python
Collect all issues:
  - Boot signature missing
  - Metadata unreadable
  - Size mismatch
  - I/O errors
  - Filesystem unrecognized

If issues:
    Report all issues with severity
Else:
    ✓ No issues found
```

### Safety Guarantees

#### Read-Only Default
- Tool does NOT write during scanning
- First scan never modifies disk
- User must explicitly confirm recovery

#### Verification Before Writing
- Deleted partition verified as valid
- User shown all details before recovery
- Confirmation dialog with partition info

#### Backup Considerations
- ⚠ Always backup MBR/GPT before recovery
  ```bash
  # Windows
  powershell "Get-Disk | Save-Partition"
  
  # Linux
  sudo dd if=/dev/sda of=/backup/sda_mbr.bin bs=512 count=1
  ```

#### Rollback Prevention
- Creates immutable log of all operations
- Timestamped recovery records
- JSON export for documentation

### Forensic Best Practices

1. **Chain of Custody**
   - Log all access to source media
   - Export logs immediately after analysis
   - Include timestamp and operator ID

2. **Write Blocking**
   - Use hardware write blocker when possible
   - Mount images as read-only
   - Verify no unintended writes

3. **Data Integrity**
   - Calculate MD5/SHA-1 hash of image (manual)
   - Document hash in recovery log
   - Verify hash after analysis

4. **Documentation**
   - Export all logs to JSON
   - Include hex dumps for evidence
   - Screenshot GUI output
   - Keep audit trail

---

## Logging & Reporting

### Recovery Log Structure (JSON)

```json
{
  "metadata": {
    "timestamp": "2026-04-26T15:30:00Z",
    "source": "\\.\PhysicalDrive0",
    "source_type": "live_disk",
    "partition_scheme": "GPT",
    "tool_version": "2.0",
    "operator": "user@system"
  },
  "summary": {
    "total_recoveries": 2,
    "successful_recoveries": 2,
    "failed_recoveries": 0,
    "total_verifications": 3,
    "verification_passed": 3,
    "total_errors": 0
  },
  "recoveries": [
    {
      "timestamp": "2026-04-26T15:35:12Z",
      "partition_number": 1,
      "filesystem_type": "NTFS",
      "start_lba": 524290048,
      "sectors": 1048576,
      "size_mb": 512.00,
      "recovery_method": "mbr",
      "success": true,
      "details": "NTFS partition successfully recovered to MBR slot 3"
    },
    {
      "timestamp": "2026-04-26T15:35:18Z",
      "partition_number": 2,
      "filesystem_type": "FAT32",
      "start_lba": 1572866048,
      "sectors": 2097152,
      "size_mb": 1024.00,
      "recovery_method": "gpt",
      "success": true,
      "details": "FAT32 partition successfully recovered to GPT slot 4, CRC32 updated"
    }
  ],
  "verifications": [
    {
      "timestamp": "2026-04-26T15:35:25Z",
      "partition_lba": 524290048,
      "filesystem": "NTFS",
      "accessible": true,
      "boot_signature_valid": true,
      "metadata_valid": true,
      "read_accessible": true,
      "size_matches": true,
      "issues": []
    }
  ],
  "errors": []
}
```

### Export Formats

#### JSON Export
- **Filename**: `recovery_[DATE]_[TIME].json`
- **Size**: Compact, machine-readable
- **Use**: System integration, automated processing

#### CSV Export
- **Filename**: `partition_table_[DATE]_[TIME].csv`
- **Format**:
  ```
  Index,Filesystem,Start_LBA,Sectors,Size_MB,Confidence
  1,NTFS,524290048,1048576,512.00,95%
  2,FAT32,1572866048,2097152,1024.00,98%
  ```
- **Use**: Spreadsheet analysis, reporting

#### TXT Export
- **Filename**: `recovery_report_[DATE]_[TIME].txt`
- **Format**: Human-readable summary
- **Use**: Documentation, email, printing

### Log Analysis Tools

**Python Script to Parse Log**:
```python
import json

with open('recovery_log_20260426_150000.json', 'r') as f:
    log = json.load(f)

print(f"Source: {log['metadata']['source']}")
print(f"Scheme: {log['metadata']['partition_scheme']}")
print(f"Recovered: {log['summary']['successful_recoveries']}")

for recovery in log['recoveries']:
    print(f"\n{recovery['filesystem_type']} at LBA {recovery['start_lba']}")
    if recovery['success']:
        print("  ✓ Successfully recovered")
    else:
        print("  ✗ Recovery failed")
```

---

## Examples

### Example 1: Recover Deleted NTFS Partition (Live Disk - Windows)

```bash
# 1. Open PowerShell as Administrator
# 2. Navigate to project
cd C:\Users\user\partition-recovery-tool

# 3. Run GUI
python gui.py

# 4. In GUI:
#    - Select "Live Disk"
#    - Click "Refresh Disks"
#    - Choose PhysicalDrive0 (main drive)
#    - Click "Start Analysis"
#    - (Wait for analysis...)
#    - Click "Scan for Deleted Partitions"
#    - (Wait for scan...)
#    - Find NTFS partition
#    - Click "Recover" button
#    - Confirm recovery
#    - Click "Verify All" in Verification tab
#    - Click "Export Results"

# 5. Check recovery_log_*.json for details
```

### Example 2: Analyze Forensic Image (No Admin Required)

```bash
# 1. Open terminal (no admin needed)
cd C:\Users\user\partition-recovery-tool

# 2. Run CLI mode
python main.py

# 3. Choose option 1 (Forensic Image)

# 4. Browse to image file (e.g., suspect_drive.dd)

# 5. Answer prompts:
#    Scan for deleted? yes
#    Recover partition? yes
#    Save log? yes

# 6. Log saved to recovery_log_*.json
```

### Example 3: Batch Recover Multiple Images (Python Script)

```python
import os
import json
from main import (
    inspect_partition_source, scan_for_deleted_partitions,
    prompt_for_partition_recovery, RecoveryLog
)

# Process all .dd files in directory
image_dir = "/path/to/images"
for image_file in os.listdir(image_dir):
    if image_file.endswith('.dd'):
        print(f"\nProcessing: {image_file}")
        
        # Analyze
        analysis = inspect_partition_source(image_file)
        partitions = analysis['partition_ranges']
        
        # Scan
        deleted = scan_for_deleted_partitions(image_file, partitions)
        
        # Recover
        log = RecoveryLog(image_file)
        recovered = prompt_for_partition_recovery(
            image_file, deleted, analysis['scheme'], log
        )
        
        # Save log
        log_name = f"recovery_{image_file.replace('.dd', '')}.json"
        log.save_to_file(log_name)
        print(f"Recovered {recovered}/{len(deleted)} partitions")
        print(f"Log saved: {log_name}")
```

### Example 4: Extract Hex Dump for Analysis

```python
from main import inspect_partition_source

disk = "\\.\PhysicalDrive0"
analysis = inspect_partition_source(disk)

# Get hex dump
hex_output = analysis['hex_display']

# Save to file
with open("mbr_dump.txt", "w") as f:
    f.write(hex_output)

# View in forensic tools
print(hex_output)
```

---

## Troubleshooting

### Issue: "Permission denied" on Windows

**Cause**: Not running as administrator

**Solution**:
```powershell
# Option 1: Run PowerShell as Administrator
# Then run: python gui.py

# Option 2: Use forensic image instead (no admin needed)
python gui.py
# Select "Forensic Image"
# Browse to .dd file
```

### Issue: "Permission denied" on Linux

**Cause**: Not running with sudo for live disk

**Solution**:
```bash
# For live disk analysis
sudo python3 gui.py

# For forensic image (no sudo needed)
python3 gui.py
```

### Issue: "No disks detected"

**Cause**: 
- No physical disks on system
- PowerShell/lsblk not found
- Insufficient privileges

**Solution**:
```bash
# Windows: Check disks
Get-Disk

# Linux: Check disks
lsblk

# If still not detected, use forensic image
```

### Issue: Scanning too slow

**Cause**: Scanning entire large disk (10TB+)

**Solution**:
```python
# In main.py, modify scan limit:
deleted_partitions = scan_for_deleted_partitions(
    disk_path,
    scan_limit=1000000  # Limit to first 1M sectors (~500 GB)
)
```

### Issue: GUI won't start

**Cause**: PyQt5 not installed

**Solution**:
```bash
pip install PyQt5

# If still fails, use CLI
python main.py
```

### Issue: "Invalid image file" or scan finds nothing

**Cause**:
- Image is corrupted
- Image format not recognized
- Wrong partition scheme

**Solution**:
```bash
# Verify image
md5sum suspect_drive.dd

# Check image format
file suspect_drive.dd

# Try hex dump
hexdump -C suspect_drive.dd | head -20
```

### Issue: Recovery appears to hang

**Cause**: Waiting for user input (terminal not visible)

**Solution**:
```bash
# Check if prompt is waiting
# Answer with: yes or no

# Or check log file
tail -f recovery_log_*.json
```

### Issue: Recovered partition not visible in OS

**Cause**: 
- Partition table written but OS cache not refreshed
- Partition entry incorrect
- Filesystem corrupted

**Solution**:
```bash
# Windows: Rescan disks
# Disk Management: Action > Rescan Disks

# Linux: Refresh partition table
sudo partprobe
sudo fdisk -l /dev/sda
```

### Issue: CRC32 verification fails

**Cause**: GPT corruption

**Solution**:
```bash
# Rebuild backup GPT
sudo gdisk /dev/sda
# Type: r (recovery mode)
# Type: g (rebuild GPT from MBR)
```

---

## FAQ

### Q: Is my data safe?
**A**: Yes. The tool defaults to read-only scanning. It only writes when you explicitly confirm recovery. Always backup important data first.

### Q: Can I recover files or just partitions?
**A**: Currently, the tool recovers partition table entries only. For file recovery, use dedicated tools like PhotoRec or Testdisk.

### Q: Does it work on encrypted disks (BitLocker, LUKS)?
**A**: The tool can detect encrypted partitions but cannot decrypt them. You must provide decryption keys separately.

### Q: Can I use it on virtual machines?
**A**: Yes. For VM disks (VMDK, VHD), export to .dd format first, then use forensic image mode.

### Q: How long does scanning take?
**A**: Depends on disk size:
- 100 GB: 2-5 minutes
- 1 TB: 20-30 minutes
- 10 TB: 2-3 hours
Tip: Use scan_limit parameter to speed up.

### Q: Can I recover from SSDs?
**A**: Yes, but TRIM may have erased deleted data. Recovered partitions may be empty even if structure is recoverable.

### Q: Does it support network drives?
**A**: Not directly. For network drives, mount via SMB/NFS first as local path, then use forensic image mode.

### Q: Can I automate recovery?
**A**: Yes. See "Examples" section for Python script automation.

### Q: Is there a GUI for Linux?
**A**: Yes. Same PyQt5 GUI works on Linux if X11/Wayland is available.

### Q: Can I run in headless mode?
**A**: Yes, use CLI mode (python main.py) instead of GUI.

### Q: Where are logs saved?
**A**: `recovery_log_YYYYMMDD_HHMMSS.json` in current directory.

### Q: Can I integrate this with other tools?
**A**: Yes. Export JSON logs and parse with Python/PowerShell scripts.

### Q: What about RAID arrays?
**A**: Currently not supported. For RAID, use imaging tools to extract individual drives first.

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.0 | Apr 2026 | Enhanced GUI, verification system, detailed analysis tabs |
| 1.5 | Mar 2026 | Added comprehensive logging, JSON export |
| 1.0 | Feb 2026 | Initial release, basic MBR/GPT support |

---

## Support & Contributing

### Reporting Issues
1. Gather recovery logs: `recovery_log_*.json`
2. Include hex dump: Screenshot from Hex Viewer tab
3. Document steps to reproduce
4. Include OS and Python version

### Contributing
- Suggestions welcome
- Test on Windows and Linux
- Follow PEP 8 style guide
- Add docstrings to new functions

---

## License

[Include your license here]

---

## Disclaimer

**USE AT YOUR OWN RISK**

This tool is provided as-is for legitimate forensic investigation and data recovery purposes. Users are responsible for:
- Obtaining proper authorization before accessing any disk
- Maintaining chain of custody for evidence
- Complying with all applicable laws
- Backing up data before using recovery features
- Testing on non-critical systems first

The developers assume no liability for misuse or data loss.

---

## Contact & Attribution

- **Tool Version**: 2.0 Final
- **Last Updated**: April 2026
- **Platform Support**: Windows, Linux
- **GUI Framework**: PyQt5
- **Python Version**: 3.6+

---

**End of Documentation**

For questions or updates, refer to project repository or documentation.
