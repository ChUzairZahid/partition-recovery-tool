#!/usr/bin/env python
"""
Launcher for Partition Recovery Tool
Allows user to choose between CLI and GUI modes
"""

import sys
import os


def check_pyqt5():
    """Check if PyQt5 is installed"""
    try:
        import PyQt5
        return True
    except ImportError:
        return False


def install_pyqt5_prompt():
    """Prompt user to install PyQt5"""
    print("\n" + "="*60)
    print("PyQt5 not found but is required for GUI mode")
    print("="*60)
    print("\nTo install PyQt5, run one of these commands:\n")
    print("  Windows:  pip install PyQt5")
    print("  Linux:    pip install PyQt5  (or  sudo apt install python3-pyqt5)")
    print("  macOS:    pip install PyQt5")
    print("\n" + "="*60 + "\n")


def main():
    """Main launcher logic"""
    print("\n" + "="*60)
    print("  Partition Recovery Tool - Launcher")
    print("="*60 + "\n")
    
    has_pyqt5 = check_pyqt5()
    
    if has_pyqt5:
        print("Choose mode:")
        print("  0 - Command Line Interface (CLI)")
        print("  1 - Graphical User Interface (GUI)")
        print("  2 - Exit")
        
        choice = input("\nEnter your choice (0, 1, or 2): ").strip()
        
        if choice == '0':
            print("\n[*] Starting CLI mode...")
            os.system(f"{sys.executable} main.py")
        
        elif choice == '1':
            print("\n[*] Starting GUI mode...")
            try:
                os.system(f"{sys.executable} gui.py")
            except Exception as e:
                print(f"Error starting GUI: {e}")
                print("\nFalling back to CLI mode...")
                os.system(f"{sys.executable} main.py")
        
        elif choice == '2':
            print("\nExiting...")
            sys.exit(0)
        
        else:
            print("Invalid choice. Exiting.")
            sys.exit(1)
    
    else:
        print("GUI mode requires PyQt5 (not installed)")
        print("\nAvailable modes:")
        print("  0 - Command Line Interface (CLI)")
        print("  1 - Exit")
        
        choice = input("\nEnter your choice (0 or 1): ").strip()
        
        if choice == '0':
            print("\n[*] Starting CLI mode...")
            os.system(f"{sys.executable} main.py")
        
        elif choice == '1':
            print("\nTo enable GUI mode:")
            install_pyqt5_prompt()
            sys.exit(0)
        
        else:
            print("Invalid choice.")
            install_pyqt5_prompt()
            sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)
