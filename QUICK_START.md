# Quick Start Guide

## 🚀 Fastest Way to Get Started

### Windows Users
```powershell
# 1. Open PowerShell as Administrator
# 2. Navigate to project folder
cd c:\Users\your_username\Downloads\project

# 3. Run the launcher
python launcher.py

# 4. Choose mode (0 for CLI, 1 for GUI)
```

### Linux Users
```bash
# 1. Open Terminal
# 2. Navigate to project folder
cd ~/Downloads/project

# 3. Run the launcher with sudo
sudo python launcher.py

# 4. Choose mode (0 for CLI, 1 for GUI)
```

---

## 📋 Menu Options

### Startup Menu
```
Choose mode:
  0 - Command Line Interface (CLI)
  1 - Graphical User Interface (GUI)
  2 - Exit
```

### Main Tool Menu (CLI)
```
Partition Recovery Tool

0. Analyze Live System
1. Analyze Forensic Image File

Enter your choice (0 or 1):
```

---

## 🎯 Common Tasks

### Task 1: Analyze a Live Disk (Windows)
```
1. Run: python launcher.py
2. Choose: 0 (CLI mode)
3. Choose: 0 (Analyze Live System)
4. Select: PhysicalDisk0
5. View: Partition information and hex dump
```

### Task 2: Analyze a Forensic Image (Any Platform)
```
1. Run: python launcher.py
2. Choose: 0 (CLI) or 1 (GUI)
3. Choose: 1 (Analyze Forensic Image File)
4. Browse/Select: image.dd (or .001, .vhd, .raw, .img)
5. View: Partition analysis results
```

### Task 3: Use GUI for Visual Analysis
```
1. Install PyQt5: pip install PyQt5
2. Run: python launcher.py
3. Choose: 1 (GUI mode)
4. Select disk/image using dropdown or browse
5. Click "Analyze" and view results in tabs
6. Export results as JSON or text
```

### Task 4: Recover Deleted Partitions
```
1. Run: python main.py (CLI only for write operations)
2. Choose: 0 or 1 (analyze system/image)
3. When prompted: yes (check for deleted partitions)
4. When found: yes (recover deleted partition)
5. Verify: Partition accessibility confirmed
```

---

## 📊 GUI Features

| Feature | Description |
|---------|-------------|
| **Disk Selection** | Dropdown menu with live disks or browse for images |
| **Partition Table** | Structured view of all partitions with sizes and status |
| **Hex Dump Viewer** | Raw hexadecimal display of MBR/GPT headers |
| **Analysis Results** | Summary statistics and partition information |
| **Progress Bar** | Real-time progress during analysis |
| **Export** | Save results to JSON or TXT format |
| **Cross-Platform** | Works on Windows and Linux |

---

## ⚠️ Important Notes

### Prerequisites
- **Python 3.6+** installed
- **Administrator/sudo** access for live disk analysis
- **PyQt5** optional (for GUI mode only)

### GUI Mode
- **Read-only** by default (safe for analysis)
- **No write operations** to disk
- **Best for**: Investigators, forensic analysis

### CLI Mode  
- **Full functionality** including recovery
- **Write operations** available
- **Best for**: Automated scripts, recovery operations

### Performance
- GUI: Smooth for up to 128 partitions
- CLI: Handles any number of partitions
- Scanning: Displays real-time progress

---

## 🔧 Troubleshooting

### "PyQt5 not found" error
```bash
pip install PyQt5
```

### Permission denied (Windows)
- Right-click Command Prompt/PowerShell
- Select "Run as Administrator"

### Permission denied (Linux)
- Use `sudo`: `sudo python launcher.py`
- Or `sudo python main.py`

### Disk not found
- Windows: Check disk is visible in Disk Management
- Linux: Check disk with `lsblk` command

### Analysis takes too long
- GUI: Displaying large partition tables (normal)
- CLI: Scanning all sectors for deleted partitions (normal)
- Use Ctrl+C to cancel

---

## 📚 File Structure

```
project/
├── main.py              # Core CLI logic
├── gui.py               # PyQt5 GUI interface
├── launcher.py          # Mode selector (CLI or GUI)
├── Readme.md            # Full documentation
├── requirements.txt     # Python dependencies
├── QUICK_START.md       # This file
└── UPDATES.md           # Recent changes
```

---

## 💡 Tips & Tricks

1. **Export results**: GUI can export analysis to JSON for Excel/import
2. **Batch recovery**: CLI mode can be used in scripts for automation
3. **Compare images**: Analyze multiple images and compare results
4. **Safe testing**: Always test on copies of forensic images first
5. **Linux recovery**: Create /dev images with `dd if=/dev/sda of=backup.dd`

---

## 🆘 Getting Help

### Common Issues:

**Q: How do I run as admin on Windows?**
A: Right-click Command Prompt/PowerShell → "Run as Administrator"

**Q: How do I run as root on Linux?**
A: Prefix command with `sudo`: `sudo python launcher.py`

**Q: Can I recover files, not just partitions?**
A: This tool recovers partition tables. For file recovery, consider tools like:
- Windows: Recuva, EaseUS
- Linux: foremost, photorec

**Q: Is my data safe?**
A: GUI mode is read-only (safe). CLI recovery mode makes backups recommended.

---

**Version**: 2.0 (with GUI)  
**Last Updated**: April 23, 2026  
**Platform**: Windows, Linux  
**Python**: 3.6+
