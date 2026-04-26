import subprocess
import os
from tkinter import Tk, filedialog
import struct
import sys
import random
import uuid
import zlib
import platform
import json
import tempfile
import re


# Define the NTFS and FAT32 signatures (first 8 bytes)
NTFS_SIGNATURE = b'\xEB\x52\x90\x4E\x54\x46\x53\x20'  # NTFS signature
FAT32_SIGNATURE = b'\xEB\x58\x90\x4D\x53\x44\x4F\x53'  # FAT32 signature

GPT_SIGNATURE = b'EFI PART'  # The signature in the GPT header at sector 1
MBR_SIGNATURE = b'\x55\xAA'  # The signature at the end of the first sector (sector 0)

partitions = []
# Define the PartitionRange class to hold partition information
CURRENT_OS = platform.system()  # 'Windows', 'Linux', or 'Darwin'
DEFAULT_SECTOR_SIZE = 512


def normalize_source_path(source_path):
    """Normalize a user-selected disk reference into a readable path."""
    if isinstance(source_path, int):
        if CURRENT_OS == 'Windows':
            return f"\\\\.\\PhysicalDrive{source_path}"
        return source_path

    if isinstance(source_path, str) and CURRENT_OS == 'Windows' and source_path.isdigit():
        return f"\\\\.\\PhysicalDrive{source_path}"

    return source_path


def _load_json_records(json_text):
    """Convert PowerShell JSON output into a list."""
    payload = json.loads(json_text)
    if isinstance(payload, list):
        return payload
    return [payload]


def get_windows_disk_number(disk_path):
    """Extract the Windows physical disk number from a device path."""
    match = re.search(r'PhysicalDrive(\d+)$', str(disk_path), re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not determine disk number from path: {disk_path}")
    return int(match.group(1))


def get_source_geometry(source_path, default_sector_size=DEFAULT_SECTOR_SIZE):
    """
    Return (sector_size, total_size_bytes) for a disk or image file.
    """
    source_path = normalize_source_path(source_path)

    if isinstance(source_path, str) and source_path.startswith("\\\\.\\PhysicalDrive"):
        disk_number = get_windows_disk_number(source_path)
        ps_script = (
            f"Get-Disk -Number {disk_number} | "
            "Select-Object -Property LogicalSectorSize, Size | ConvertTo-Json"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"PowerShell error: {result.stderr.strip()}")

        disk_info = json.loads(result.stdout.strip())
        sector_size = disk_info.get("LogicalSectorSize") or default_sector_size
        total_size = disk_info.get("Size")
        if total_size is None:
            raise ValueError(f"Failed to retrieve size for disk: {source_path}")
        return sector_size, total_size

    if isinstance(source_path, str) and source_path.startswith("/dev/"):
        result = subprocess.run(
            ["lsblk", "-b", "-n", "-d", "-o", "LOG-SEC,SIZE", source_path],
            capture_output=True,
            text=True,
            check=False
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"lsblk error for {source_path}: {result.stderr.strip() or result.stdout.strip()}"
            )

        fields = result.stdout.strip().split()
        if len(fields) < 2:
            raise ValueError(f"Unexpected lsblk output for {source_path}: {result.stdout!r}")

        sector_size = int(fields[0]) if fields[0].isdigit() else default_sector_size
        total_size = int(fields[1])
        return sector_size or default_sector_size, total_size

    total_size = os.path.getsize(source_path)
    return default_sector_size, total_size


def get_total_sectors(source_path, default_sector_size=DEFAULT_SECTOR_SIZE):
    """Return the total logical sector count for a disk or image."""
    sector_size, total_size = get_source_geometry(source_path, default_sector_size)
    return total_size // sector_size


def read_source_bytes(source_path, offset, length):
    """Read a byte range from a live disk or image file."""
    source_path = normalize_source_path(source_path)
    with open(source_path, 'rb') as source:
        source.seek(offset)
        return source.read(length)

def generate_random_chs():
    """Generate random CHS values (3 bytes)."""
    return bytes([random.randint(0, 255) for _ in range(3)])

def create_partition_entry(start_lba, num_sectors, partition_type, is_active):
    """
    Create a 16-byte MBR partition entry.

    Args:
        start_lba (int): Starting LBA of the partition.
        num_sectors (int): Number of sectors in the partition.
        partition_type (int): Partition type (e.g., 0x07 for NTFS, 0x83 for Linux).
        is_active (bool): Whether the partition is active.

    Returns:
        bytes: The 16-byte partition entry.
    """
    status = 0x80 if is_active else 0x00  # Active status: 0x80 for active, 0x00 for inactive
    start_chs = generate_random_chs()  # Random starting CHS
    end_chs = generate_random_chs()    # Random ending CHS
    return (
        struct.pack("<B", status) +           # 1 byte: Status (active/inactive)
        start_chs +                           # 3 bytes: Starting CHS
        struct.pack("<B", partition_type) +   # 1 byte: Partition type
        end_chs +                             # 3 bytes: Ending CHS
        struct.pack("<II", start_lba, num_sectors)  # 4 bytes: Starting LBA, 4 bytes: Total sectors
    )

def validate_yes_no_input(prompt):
    """
    Validate yes/no user input.
    
    Args:
        prompt (str): The prompt to display to the user
        
    Returns:
        bool: True if yes, False if no
    """
    while True:
        response = input(prompt).strip().lower()
        if response in ['yes', 'y']:
            return True
        elif response in ['no', 'n']:
            return False
        else:
            print("Please enter 'yes' or 'no'.")

def verify_partition_accessible(disk_path, start_lba, num_sectors, sector_size=512):
    """
    Verify that a recovered partition is accessible by reading its boot sector.
    
    Args:
        disk_path (str): Path to disk or image file
        start_lba (int): Starting LBA of the partition
        num_sectors (int): Number of sectors in partition
        sector_size (int): Size of each sector
        
    Returns:
        bool: True if partition is accessible for reading
    """
    try:
        with open(normalize_source_path(disk_path), 'rb') as f:
            boot_sector_pos = start_lba * sector_size
            f.seek(boot_sector_pos)
            boot_data = f.read(sector_size)
            
            if len(boot_data) < sector_size:
                print(f"  ⚠ Warning: Could not read full sector at LBA {start_lba}")
                return False
            
            # Check for filesystem signatures
            if boot_data[:8] == NTFS_SIGNATURE:
                print(f"  ✓ NTFS partition accessible at LBA {start_lba}")
                return True
            elif boot_data[:8] == FAT32_SIGNATURE:
                print(f"  ✓ FAT32 partition accessible at LBA {start_lba}")
                return True
            elif boot_data[510:512] == b'\x55\xAA':
                print(f"  ✓ Valid boot sector found at LBA {start_lba}")
                return True
            else:
                print(f"  ⚠ Unknown filesystem at LBA {start_lba}")
                return False
                
    except Exception as e:
        print(f"  ✗ Error verifying accessibility: {e}")
        return False


def verify_partition_accessible_advanced(disk_path, start_lba, num_sectors, sector_size=512):
    """
    Advanced partition verification with multiple checks.
    Checks: boot signature, filesystem metadata, sector read access, and integrity.
    
    Args:
        disk_path (str): Path to disk or image
        start_lba (int): Starting LBA
        num_sectors (int): Total sectors in partition
        sector_size (int): Sector size
    
    Returns:
        dict: Detailed verification results
    """
    results = {
        'accessible': False,
        'filesystem': 'Unknown',
        'boot_signature_valid': False,
        'metadata_valid': False,
        'read_accessible': False,
        'size_matches': False,
        'end_lba': start_lba + num_sectors - 1,
        'issues': []
    }
    
    try:
        disk_path_normalized = normalize_source_path(disk_path)
        
        # Check 1: Can we read the boot sector?
        try:
            with open(disk_path_normalized, 'rb') as f:
                boot_sector_pos = start_lba * sector_size
                f.seek(boot_sector_pos)
                boot_data = f.read(sector_size)
                
                if len(boot_data) < sector_size:
                    results['issues'].append("Could not read full boot sector")
                    return results
                
                results['read_accessible'] = True
        except PermissionError:
            results['issues'].append("Permission denied - read access required")
            return results
        except IOError as e:
            results['issues'].append(f"I/O error: {e}")
            return results
        
        # Check 2: Identify filesystem type
        fs_type, confidence = detect_filesystem_type(boot_data)
        results['filesystem'] = fs_type or 'Unknown'
        
        # Check 3: Validate boot signature
        if boot_data[:8] == NTFS_SIGNATURE:
            results['boot_signature_valid'] = True
            results['filesystem'] = 'NTFS'
        elif boot_data[:8] == FAT32_SIGNATURE:
            results['boot_signature_valid'] = True
            results['filesystem'] = 'FAT32'
        elif boot_data[3:11] == EXFAT_SIGNATURE:
            results['boot_signature_valid'] = True
            results['filesystem'] = 'exFAT'
        elif boot_data[1080:1082] == EXT4_SIGNATURE:
            results['boot_signature_valid'] = True
            results['filesystem'] = 'EXT4'
        elif boot_data[510:512] == b'\x55\xAA':
            results['boot_signature_valid'] = True
        
        # Check 4: Validate metadata
        if results['filesystem'] == 'NTFS':
            try:
                ntfs_size = read_ntfs_offset(disk_path, start_lba)
                if ntfs_size and ntfs_size > 0:
                    results['metadata_valid'] = True
                    if abs(ntfs_size - num_sectors) / num_sectors < 0.1:  # Within 10%
                        results['size_matches'] = True
                    else:
                        results['issues'].append(
                            f"Size mismatch: detected {ntfs_size} vs expected {num_sectors}"
                        )
            except Exception as e:
                results['issues'].append(f"NTFS metadata read error: {e}")
        
        elif results['filesystem'] in ['FAT32', 'FAT16', 'FAT12']:
            try:
                fat_size = read_fat32_size(disk_path, start_lba)
                if fat_size and fat_size > 0:
                    results['metadata_valid'] = True
                    if abs(fat_size - num_sectors) / num_sectors < 0.1:
                        results['size_matches'] = True
                    else:
                        results['issues'].append(
                            f"FAT32 size mismatch: detected {fat_size} vs expected {num_sectors}"
                        )
            except Exception as e:
                results['issues'].append(f"FAT32 metadata read error: {e}")
        
        elif results['filesystem'] == 'exFAT':
            try:
                exfat_size = read_exfat_size(disk_path, start_lba)
                if exfat_size and exfat_size > 0:
                    results['metadata_valid'] = True
                    if abs(exfat_size - num_sectors) / num_sectors < 0.1:
                        results['size_matches'] = True
            except Exception as e:
                results['issues'].append(f"exFAT metadata read error: {e}")
        
        elif results['filesystem'] in ['EXT2', 'EXT3', 'EXT4']:
            try:
                ext_size = read_ext_size(disk_path, start_lba)
                if ext_size and ext_size > 0:
                    results['metadata_valid'] = True
                    # EXT sizes are in blocks (usually 4KB), so convert
                    ext_sectors = ext_size * 8  # 4096 / 512 = 8
                    if abs(ext_sectors - num_sectors) / num_sectors < 0.1:
                        results['size_matches'] = True
            except Exception as e:
                results['issues'].append(f"EXT metadata read error: {e}")
        
        # Final verdict
        if results['boot_signature_valid'] and results['read_accessible']:
            results['accessible'] = True
        
        return results
        
    except Exception as e:
        results['issues'].append(f"Verification error: {e}")
        return results


def print_partition_verification(verification_results, partition_number=None):
    """
    Pretty-print partition verification results.
    
    Args:
        verification_results (dict): Results from verify_partition_accessible_advanced
        partition_number (int): Optional partition number for display
    """
    prefix = f"Partition {partition_number}: " if partition_number else ""
    
    print(f"\n{prefix}Accessibility Report")
    print("-" * 50)
    print(f"  Filesystem: {verification_results['filesystem']}")
    print(f"  Accessible: {'✓ Yes' if verification_results['accessible'] else '✗ No'}")
    print(f"  Read Access: {'✓' if verification_results['read_accessible'] else '✗'}")
    print(f"  Boot Valid: {'✓' if verification_results['boot_signature_valid'] else '✗'}")
    print(f"  Metadata Valid: {'✓' if verification_results['metadata_valid'] else '✗'}")
    print(f"  Size Matches: {'✓' if verification_results['size_matches'] else '✗'}")
    
    if verification_results['issues']:
        print(f"  Issues:")
        for issue in verification_results['issues']:
            print(f"    - {issue}")
    
    print()


# ========== FAT32 RECOVERY FUNCTIONS ==========

def get_fat32_partition_type(start_lba, num_sectors):
    """
    Determine the correct FAT32 partition type based on size.
    Returns partition type byte.
    """
    # Calculate partition size in MB
    size_mb = (num_sectors * 512) / (1024 * 1024)
    
    if size_mb < 512:
        return 0x01  # FAT12
    elif size_mb < 2048:
        return 0x04  # FAT16
    elif size_mb < 32768:
        return 0x06  # FAT16 (large)
    else:
        return 0x0C  # FAT32


def recover_deleted_fat32_mbr(disk_path, deleted_partition):
    """
    Recover a deleted FAT32 partition in MBR partition table.
    
    Args:
        disk_path (str): Path to disk or image
        deleted_partition (dict): Partition info with 'start_lba' and 'sectors'
    
    Returns:
        bool: True if recovery successful
    """
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        
        partition_type = get_fat32_partition_type(start_lba, num_sectors)
        is_active = False  # Don't mark as active by default
        
        partition_entry = create_partition_entry(start_lba, num_sectors, partition_type, is_active)
        write_partition_entry(disk_path, partition_entry)
        
        print(f"  ✓ FAT32 partition recovery entry written (LBA {start_lba}, {num_sectors} sectors)")
        return True
        
    except Exception as e:
        print(f"  ✗ Error recovering FAT32 partition: {e}")
        return False


def recover_deleted_fat32_gpt(disk_path, deleted_partition):
    """
    Recover a deleted FAT32 partition in GPT partition table.
    
    Args:
        disk_path (str): Path to disk or image
        deleted_partition (dict): Partition info with 'start_lba' and 'sectors'
    
    Returns:
        bool: True if recovery successful
    """
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        
        # FAT32 GUID for GPT
        fat32_guid = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
        
        # Create GPT partition entry
        partition_type_guid = uuid.UUID(fat32_guid)
        partition_guid = uuid.uuid4()
        
        last_lba = start_lba + num_sectors - 1
        attributes = 0
        name = "FAT32 Recovery"
        name_bytes = name.encode('utf-16le')
        name_padded = name_bytes.ljust(72, b'\x00')
        
        gpt_partition_entry = struct.pack(
            "<16s16sQQQ72s",
            partition_type_guid.bytes_le,
            partition_guid.bytes_le,
            start_lba,
            last_lba,
            attributes,
            name_padded
        )
        
        # Write to primary and backup GPT
        write_partition_entry_to_gpt(disk_path, gpt_partition_entry)
        
        crc = calculate_gpt_crc32_from_sector2(disk_path)
        write_partitioncrc32_to_sector1(disk_path, crc)
        calculate_and_write_gpt_header_checksum(disk_path)
        
        write_partition_entry_to_backup_gpt(disk_path, gpt_partition_entry)
        write_partitioncrc32_to_second_last_sector(disk_path, crc)
        calculate_and_write_backup_gpt_header_checksum(disk_path)
        
        print(f"  ✓ FAT32 partition recovery entry written to GPT (LBA {start_lba}, {num_sectors} sectors)")
        return True
        
    except Exception as e:
        print(f"  ✗ Error recovering FAT32 partition to GPT: {e}")
        return False


def write_partition_entry(file_path, partition_entry):
    """
    Write the partition entry to the first empty slot in the MBR.

    Args:
        file_path (str): Path to the disk or image file.
        partition_entry (bytes): The 16-byte partition entry to write.
    """
    try:
        with open(normalize_source_path(file_path), 'r+b') as disk:
            disk.seek(446)  # Partition table starts at byte 446
            for i in range(4):  # Check all 4 partition slots
                entry = disk.read(16)
                if entry == b'\x00' * 16:  # Empty partition slot
                    disk.seek(-16, os.SEEK_CUR)  # Move back to the start of this slot
                    disk.write(partition_entry)
                    print(f"Partition entry written to slot {i} in the MBR.")
                    return
            print("No empty partition slots available in the MBR.")
    except FileNotFoundError:
        print("File not found. Please provide a valid file path.")
    except PermissionError:
        print("Permission denied. Ensure you have access to write to the file.")
    except Exception as e:
        print(f"An error occurred: {e}")

# Example usage
def create_gpt_partition_entry(start_lba, num_sectors, file_signature):
    # Predefined partition type GUIDs
    partition_type_guids = {
        "ntfs": "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7",
        "fat32": "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7",  # Example for FAT32
        "exfat": "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"   # Example for exFAT
    }

    # Select GUID for the given file signature
    partition_type_guid = partition_type_guids.get(file_signature.lower())
    if not partition_type_guid:
        raise ValueError(f"Unsupported file signature: {file_signature}")

    # Generate unique partition GUID
    partition_guid = uuid.uuid4()

    # Calculate last LBA
    last_lba = start_lba + num_sectors - 1

    # Partition attributes set to 0
    attributes = 0

    # Partition name in UTF-16LE encoding
    name = "Basic data partition"
    name_bytes = name.encode('utf-16le')
    name_padded = name_bytes.ljust(72, b'\x00')  # Ensure it is 72 bytes long

    # Create the GPT partition entry
    gpt_partition_entry = struct.pack(
        "<16s16sQQQ72s",
        uuid.UUID(partition_type_guid).bytes_le,  # Partition Type GUID
        partition_guid.bytes_le,                # Unique Partition GUID
        start_lba,                              # Starting LBA
        last_lba,                               # Last LBA
        attributes,                             # Partition Attributes
        name_padded                             # Partition Name
    )

    return gpt_partition_entry
def write_partition_entry_to_gpt(img_file_path, partition_entry, sector_size=512):
    """Write a partition entry to the first available space in GPT partition table.
    
    Args:
        img_file_path (str): Path to the disk image file
        partition_entry (bytes): The GPT partition entry to write
        sector_size (int): Size of each sector (default 512)
    """
    # Size of each partition entry in GPT is 128 bytes
    partition_entry_size = 128

    # Validate partition entry size
    if len(partition_entry) != partition_entry_size:
        raise ValueError(f"Partition entry must be {partition_entry_size} bytes, got {len(partition_entry)}")

    # Open the GPT disk image file
    try:
        with open(normalize_source_path(img_file_path), 'r+b') as f:
            # Start reading from sector 2 (LBA 2)
            sector_number = 2

            while True:
                # Seek to the current sector
                f.seek(sector_number * sector_size)
                
                # Read the data of the current sector
                current_data = f.read(sector_size)
                
                if not current_data:
                    raise ValueError("Reached end of file without finding available space")

                # Iterate through the sector to find the first available space of 128 bytes
                for offset in range(0, len(current_data), partition_entry_size):
                    if offset + partition_entry_size <= len(current_data):
                        # Check if the current 128-byte block is free
                        if current_data[offset:offset + partition_entry_size] == b'\x00' * partition_entry_size:
                            # Found free space, write the partition entry here
                            updated_data = current_data[:offset] + partition_entry + current_data[offset + partition_entry_size:]

                            # Write the updated data back to the sector
                            f.seek(sector_number * sector_size)
                            f.write(updated_data)
                            print(f"Partition entry written at offset: {offset} in sector {sector_number}")
                            return
                
                sector_number += 1
    except FileNotFoundError:
        print(f"Error: File '{img_file_path}' not found.")
    except Exception as e:
        print(f"An error occurred while writing partition entry: {e}")

def calculate_gpt_crc32_from_sector2(img_file_path):
    # Open the disk image in binary read mode
    with open(normalize_source_path(img_file_path), 'rb') as f:
        # Seek to sector 2 (LBA 2), which starts at byte offset 1024
        f.seek(1024)
        
        # GPT specifies 128 partition entries, each 128 bytes, for a total of 16,384 bytes
        total_size = 16_384
        
        # Read the entire partition entry array
        partition_entries = f.read(total_size)
        
        # If the read data is less than 16,384 bytes, pad with zeros
        if len(partition_entries) < total_size:
            partition_entries = partition_entries.ljust(total_size, b'\x00')
            print(f"Padded to: {len(partition_entries)} bytes")
        elif len(partition_entries) > total_size:
            raise ValueError("Partition entry array exceeds 16,384 bytes. Check the disk image.")
        
        # Calculate CRC32 checksum of the partition entry array
        crc = zlib.crc32(partition_entries) & 0xFFFFFFFF
    
    print(f"Calculated CRC32 checksum: {crc:08X}")
    return crc


def write_partitioncrc32_to_sector1(img_file_path, crc32_checksum):
    # Open the GPT disk image file
    with open(normalize_source_path(img_file_path), 'r+b') as f:
        # Seek to sector 1 (LBA 1) which is at 512 bytes offset
        f.seek(512)  # Sector 1 starts at byte 512
        sector_data = f.read(512)  # Read the entire sector 1
        
        # Convert the CRC32 checksum to a 4-byte representation (little-endian)
        crc32_bytes = crc32_checksum.to_bytes(4, byteorder='little')

        # Replace the bytes at the 0x58 offset (88 in decimal) with the CRC32 checksum
        updated_sector_data = sector_data[:0x58] + crc32_bytes + sector_data[0x5C:]

        # Write the updated data back to sector 1
        f.seek(512)  # Seek back to sector 1
        f.write(updated_sector_data)

    print(f"CRC32 checksum written to sector 1 at offset 0x58: {crc32_checksum:08X}")

def write_partitioncrc32_to_second_last_sector(img_file_path, crc32_checksum):
    """
    Writes a CRC32 checksum to the second-to-last sector of a GPT disk image.
    
    :param img_file_path: Path to the disk image file.
    :param crc32_checksum: CRC32 checksum as an integer.
    """
    try:
        # Open the disk image file in binary read-write mode
        with open(normalize_source_path(img_file_path), 'r+b') as f:
            # Get the size of the disk image in bytes
            file_size = os.path.getsize(img_file_path)
            
            # Assume 512 bytes per sector
            sector_size = 512
            
            # Calculate the total number of sectors
            total_sectors = file_size // sector_size
            
            if total_sectors < 2:
                raise ValueError("Disk image has less than 2 sectors. Invalid for GPT structure.")
            
            
            # Calculate the byte offset of the second-to-last sector
            if img_file_path.endswith(".vhd"):
                second_last_sector_offset = (total_sectors - 2) * sector_size
            else:
                second_last_sector_offset = (total_sectors - 1) * sector_size
            # Seek to the second-to-last sector
            f.seek(second_last_sector_offset)
            sector_data = f.read(sector_size)  # Read the entire sector
            
            # Convert the CRC32 checksum to a 4-byte representation (little-endian)
            crc32_bytes = crc32_checksum.to_bytes(4, byteorder='little')
            
            # Replace the bytes at the 0x58 offset (88 in decimal) with the CRC32 checksum
            updated_sector_data = sector_data[:0x58] + crc32_bytes + sector_data[0x5C:]
            
            # Write the updated data back to the second-to-last sector
            f.seek(second_last_sector_offset)  # Seek back to the second-to-last sector
            f.write(updated_sector_data)
        
        print(f"CRC32 checksum written to the second-to-last sector at offset 0x58: {crc32_checksum:08X}")
    
    except FileNotFoundError:
        print(f"Error: File '{img_file_path}' not found.")
    except PermissionError:
        print(f"Error: Insufficient permissions to modify '{img_file_path}'.")
    except ValueError as ve:
        print(f"Error: {ve}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

def calculate_and_write_gpt_header_checksum(img_file_path):
    # Open the GPT disk image in binary read-write mode
    with open(normalize_source_path(img_file_path), 'r+b') as f:
        # Seek to sector 1 (LBA 1, 512 bytes offset)
        f.seek(512)  # Start of sector 1
        
        # Read the first 92 bytes of the GPT header
        gpt_header = f.read(92)
        
        # Zero out the checksum field (bytes at offset 0x10 to 0x13)
        gpt_header = gpt_header[:0x10] + b'\x00\x00\x00\x00' + gpt_header[0x14:]
        
        # Calculate the CRC32 checksum for the header
        crc32_checksum = zlib.crc32(gpt_header) & 0xFFFFFFFF
        
        # Convert checksum to 4-byte little-endian format
        crc32_bytes = crc32_checksum.to_bytes(4, byteorder='little')
        
        # Write the checksum back to offset 0x10 in the original header
        f.seek(512 + 0x10)  # Move to offset 0x10 in sector 1
        f.write(crc32_bytes)

    print(f"GPT header checksum calculated and written: {crc32_checksum:08X}")

def write_partition_entry_to_backup_gpt(img_file_path, partition_entry, sector_size=512):
    """Write a partition entry to the backup GPT partition table (near end of disk).
    
    Args:
        img_file_path (str): Path to the disk image file
        partition_entry (bytes): The GPT partition entry to write
        sector_size (int): Size of each sector (default 512)
    """
    partition_entry_size = 128
    
    if len(partition_entry) != partition_entry_size:
        raise ValueError(f"Partition entry must be {partition_entry_size} bytes, got {len(partition_entry)}")
    
    try:
        with open(normalize_source_path(img_file_path), 'r+b') as f:
            file_size = os.path.getsize(img_file_path)
            total_sectors = file_size // sector_size
            
            # Backup GPT table is typically in the second-to-last sector range
            # Start from sector before last and work backwards
            start_sector = (total_sectors - 2) if img_file_path.endswith(".vhd") else (total_sectors - 1)
            
            # Search backwards from the backup GPT location
            for offset in range(0, 128 * sector_size, partition_entry_size):
                sector_offset = start_sector * sector_size + offset
                
                if sector_offset >= file_size:
                    break
                    
                f.seek(sector_offset)
                existing_data = f.read(partition_entry_size)
                
                if existing_data == b'\x00' * partition_entry_size:
                    f.seek(sector_offset)
                    f.write(partition_entry)
                    print(f"Backup partition entry written at byte offset: {sector_offset}")
                    return
            
            print("No free space found in backup GPT table")
    except FileNotFoundError:
        print(f"Error: File '{img_file_path}' not found.")
    except Exception as e:
        print(f"An error occurred while writing backup partition entry: {e}")

def calculate_and_write_backup_gpt_header_checksum(img_file_path):
    """
    Calculates the CRC32 checksum of the backup GPT header (in the second-to-last sector)
    and writes it back to the checksum field.

    :param img_file_path: Path to the GPT disk image file.
    """
    try:
        # Open the GPT disk image in binary read-write mode
        with open(normalize_source_path(img_file_path), 'r+b') as f:
            # Get the size of the disk image in bytes
            file_size = os.path.getsize(img_file_path)
            
            # Assume 512 bytes per sector
            sector_size = 512
            
            # Calculate the total number of sectors
            total_sectors = file_size // sector_size
            
            if total_sectors < 2:
                raise ValueError("Disk image has less than 2 sectors. Invalid for GPT structure.")
            
            
            # Calculate the offset of the second-to-last sector
            if img_file_path.endswith(".vhd"):
                backup_gpt_header_offset = (total_sectors - 2) * sector_size
            else:
                backup_gpt_header_offset = (total_sectors - 1) * sector_size
            
            # Seek to the second-to-last sector
            f.seek(backup_gpt_header_offset)
            
            # Read the first 92 bytes of the backup GPT header
            backup_gpt_header = f.read(92)
            
            # Zero out the checksum field (bytes at offset 0x10 to 0x13)
            backup_gpt_header = backup_gpt_header[:0x10] + b'\x00\x00\x00\x00' + backup_gpt_header[0x14:]
            
            # Calculate the CRC32 checksum for the backup GPT header
            crc32_checksum = zlib.crc32(backup_gpt_header) & 0xFFFFFFFF
            
            # Convert checksum to 4-byte little-endian format
            crc32_bytes = crc32_checksum.to_bytes(4, byteorder='little')
            
            # Write the checksum back to offset 0x10 in the backup GPT header
            f.seek(backup_gpt_header_offset + 0x10)  # Move to offset 0x10 in the second-to-last sector
            f.write(crc32_bytes)
        
        print(f"Backup GPT header checksum calculated and written: {crc32_checksum:08X}")
    
    except FileNotFoundError:
        print(f"Error: File '{img_file_path}' not found.")
    except PermissionError:
        print(f"Error: Insufficient permissions to modify '{img_file_path}'.")
    except ValueError as ve:
        print(f"Error: {ve}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

class PartitionRange:
    def __init__(self, start_lba, end_lba):
        self.start_lba = start_lba
        self.end_lba = end_lba

    def __lt__(self, other):
        return self.start_lba < other.start_lba


def format_guid(raw_guid):
    """Format a GPT GUID stored in little-endian byte order."""
    try:
        return str(uuid.UUID(bytes_le=raw_guid)).upper()
    except (ValueError, AttributeError):
        return raw_guid.hex().upper()


def parse_mbr_partitions(mbr_data, sector_size=DEFAULT_SECTOR_SIZE):
    """Parse the four primary MBR entries."""
    parsed_partitions = []
    partition_ranges = []
    partition_table_offset = 446
    partition_entry_size = 16
    num_partitions = 4

    for i in range(num_partitions):
        entry_offset = partition_table_offset + (i * partition_entry_size)
        entry = mbr_data[entry_offset:entry_offset + partition_entry_size]

        if entry == b'\x00' * partition_entry_size:
            continue

        status = entry[0]
        start_chs = entry[1:4]
        partition_type = entry[4]
        end_chs = entry[5:8]
        start_lba = struct.unpack_from("<I", entry, 8)[0]
        num_sectors = struct.unpack_from("<I", entry, 12)[0]

        parsed_partitions.append({
            'index': i + 1,
            'type': f'0x{partition_type:02X}',
            'status': 'Active' if status == 0x80 else 'Inactive',
            'start_lba': start_lba,
            'sectors': num_sectors,
            'size_mb': (num_sectors * sector_size) / (1024 * 1024),
            'start_chs': start_chs.hex().upper(),
            'end_chs': end_chs.hex().upper(),
            'entry_hex': format_hex_data(entry),
        })
        partition_ranges.append(PartitionRange(start_lba, start_lba + num_sectors - 1))

    return parsed_partitions, partition_ranges


def parse_gpt_partitions(source_path, sector_size=DEFAULT_SECTOR_SIZE):
    """Parse GPT header and partition-entry array from a disk or image."""
    with open(normalize_source_path(source_path), 'rb') as disk:
        disk.seek(sector_size)
        gpt_header = disk.read(sector_size)

        partition_entry_lba = struct.unpack_from("<Q", gpt_header, 72)[0]
        num_partition_entries = struct.unpack_from("<I", gpt_header, 80)[0]
        partition_entry_size = struct.unpack_from("<I", gpt_header, 84)[0]
        partition_entry_array_crc32 = struct.unpack_from("<I", gpt_header, 88)[0]

        partition_table_offset = partition_entry_lba * sector_size
        partition_table_size = num_partition_entries * partition_entry_size
        disk.seek(partition_table_offset)
        partition_table = disk.read(partition_table_size)

    parsed_partitions = []
    partition_ranges = []

    for i in range(num_partition_entries):
        offset = i * partition_entry_size
        entry = partition_table[offset:offset + partition_entry_size]
        if len(entry) < partition_entry_size or entry == b'\x00' * partition_entry_size:
            continue

        first_lba = struct.unpack_from("<Q", entry, 32)[0]
        last_lba = struct.unpack_from("<Q", entry, 40)[0]
        num_sectors = last_lba - first_lba + 1
        attributes = struct.unpack_from("<Q", entry, 48)[0]
        partition_name = entry[56:128].decode('utf-16le', errors='ignore').rstrip('\x00')
        type_guid = format_guid(entry[:16])
        unique_guid = format_guid(entry[16:32])

        parsed_partitions.append({
            'index': i + 1,
            'type': partition_name or type_guid,
            'status': 'Present',
            'start_lba': first_lba,
            'sectors': num_sectors,
            'size_mb': (num_sectors * sector_size) / (1024 * 1024),
            'first_lba': first_lba,
            'last_lba': last_lba,
            'partition_type_guid': type_guid,
            'unique_partition_guid': unique_guid,
            'attributes': attributes,
            'partition_name': partition_name or '(unnamed)',
            'entry_hex': format_hex_data(entry),
        })
        partition_ranges.append(PartitionRange(first_lba, last_lba))

    return {
        'gpt_header': gpt_header,
        'partition_entry_lba': partition_entry_lba,
        'num_partition_entries': num_partition_entries,
        'partition_entry_size': partition_entry_size,
        'partition_entry_array_crc32': partition_entry_array_crc32,
        'partition_table': partition_table,
        'partitions': parsed_partitions,
        'partition_ranges': partition_ranges,
    }


def inspect_partition_source(source_path):
    """Analyze a disk or image and return a structured summary."""
    source_path = normalize_source_path(source_path)
    part_style = detect_partition_style(source_path)

    if part_style == "MBR":
        mbr_data = read_source_bytes(source_path, 0, DEFAULT_SECTOR_SIZE)
        parsed_partitions, partition_ranges = parse_mbr_partitions(mbr_data)
        partition_table_area = mbr_data[446:512]
        hex_display = (
            "=== MBR Sector (LBA 0) ===\n"
            f"{format_hex_data(mbr_data)}\n"
            "=== MBR Partition Table Area (offset 0x1BE) ===\n"
            f"{format_hex_data(partition_table_area)}"
        )
        return {
            'disk': source_path,
            'scheme': 'MBR',
            'partitions': parsed_partitions,
            'partition_ranges': partition_ranges,
            'header_hex': format_hex_data(mbr_data),
            'partition_table_hex': format_hex_data(partition_table_area),
            'hex_display': hex_display,
        }

    if part_style == "GPT":
        protective_mbr = read_source_bytes(source_path, 0, DEFAULT_SECTOR_SIZE)
        gpt_details = parse_gpt_partitions(source_path)
        hex_display = (
            "=== Protective MBR (LBA 0) ===\n"
            f"{format_hex_data(protective_mbr)}\n"
            "=== GPT Header (LBA 1) ===\n"
            f"{format_hex_data(gpt_details['gpt_header'])}\n"
            f"=== GPT Partition Entry Array (starting LBA {gpt_details['partition_entry_lba']}) ===\n"
            f"{format_hex_data(gpt_details['partition_table'])}"
        )
        return {
            'disk': source_path,
            'scheme': 'GPT',
            'partitions': gpt_details['partitions'],
            'partition_ranges': gpt_details['partition_ranges'],
            'header_hex': format_hex_data(gpt_details['gpt_header']),
            'partition_table_hex': format_hex_data(gpt_details['partition_table']),
            'hex_display': hex_display,
            'partition_entry_lba': gpt_details['partition_entry_lba'],
            'partition_entry_size': gpt_details['partition_entry_size'],
            'num_partition_entries': gpt_details['num_partition_entries'],
            'partition_entry_array_crc32': gpt_details['partition_entry_array_crc32'],
        }

    raise ValueError(f"Unsupported or unknown partition style for {source_path}: {part_style}")
    
def read_first_8_bytes(disk_path, sector_number, sector_size=512):
    with open(normalize_source_path(disk_path), 'rb') as f:
        f.seek(sector_number * sector_size)  # Seek to the sector's starting point
        raw_data = f.read(8)  # Read only the first 8 bytes
        return raw_data

def read_ntfs_offset(disk_path, start_lba, offset=0x28, sector_size=512):
    try:
        # Open the disk or disk image
        with open(normalize_source_path(disk_path), 'rb') as disk:
            # Calculate the byte position of the boot sector
            boot_sector_pos = start_lba * sector_size
            
            # Seek to the boot sector
            disk.seek(boot_sector_pos + offset)
            
            # Read 8 bytes (since Total Sectors is an 8-byte value)
            total_sectors_bytes = disk.read(8)
            
            # Convert bytes to an integer (little-endian format)
            total_sectors = struct.unpack('<Q', total_sectors_bytes)[0]  # '<Q' for little-endian 64-bit integer
            
            return total_sectors
    except FileNotFoundError:
        print(f"Error: Disk image or device '{disk_path}' not found.")
    except Exception as e:
        print(f"An error occurred: {e}")


# Function to process sectors and skip partition ranges
def process_sectors(disk_path, total_sectors, partitions):

    # Initialize the current sector
    sector = 0
    partition_idx = 0

    # Loop through all sectors
    while sector < total_sectors:
        # If there's a partition range that the current sector falls within, skip it
        if partition_idx < len(partitions) and partitions[partition_idx].start_lba <= sector <= partitions[partition_idx].end_lba:
            # Skip the sector within this partition range by moving to the next partition's end + 1
            sector = partitions[partition_idx].end_lba + 1
            partition_idx += 1  # Move to the next partition range
        else:
            # If the sector is not within a partition range, process the sector
            # For example, check if the sector contains an NTFS or FAT32 signature
            
            # In your case, check for NTFS and FAT32 signatures here (first 8 bytes, etc.)
            # read_first_8_bytes(disk_path, sector) and signature check can be added here
            sector_data = read_first_8_bytes(disk_path, sector)

            # Check if the first 8 bytes match NTFS or FAT32 signature
            if sector_data == NTFS_SIGNATURE:
                print(f"NTFS signature found at sector {sector}")
                deleted_marker_sector = check_partition_deleted(disk_path, sector, 512)
                
                if deleted_marker_sector:
                    style=detect_partition_style(disk_path)
                    if style=="MBR":

                        recovery = validate_yes_no_input("Recover deleted partition? (yes/no): ")
                        # Create partition entry
                        
                        if recovery:
                            start_lba = sector
                            num_sectors = read_ntfs_offset(disk_path, sector)
                            partition_type = 0x07
                            is_active = 0
                            partition_entry = create_partition_entry(start_lba, num_sectors, partition_type, is_active)
                            write_partition_entry(disk_path, partition_entry)
                            # Verify recovered partition is accessible
                            print("Verifying recovered partition accessibility...")
                            verify_partition_accessible(disk_path, start_lba, num_sectors)
                    elif style=="GPT":
                        recovery = validate_yes_no_input("Recover deleted partition? (yes/no): ")
                        if recovery:
                            # Create partition entry
                            start_lba = sector
                            num_sectors = read_ntfs_offset(disk_path, sector)
                            partition_entry = create_gpt_partition_entry(start_lba, num_sectors + 1, "ntfs")
                            write_partition_entry_to_gpt(disk_path, partition_entry)
                            crc = calculate_gpt_crc32_from_sector2(disk_path)
                            write_partitioncrc32_to_sector1(disk_path, crc)
                            calculate_and_write_gpt_header_checksum(disk_path)

                            write_partition_entry_to_backup_gpt(disk_path, partition_entry)
                            write_partitioncrc32_to_second_last_sector(disk_path, crc)
                            calculate_and_write_backup_gpt_header_checksum(disk_path)
                            # Verify recovered partition is accessible
                            print("Verifying recovered partition accessibility...")
                            verify_partition_accessible(disk_path, start_lba, num_sectors)

            elif sector_data == FAT32_SIGNATURE:
                print(f"FAT32 deleted partition found at sector {sector}")
            
            # Update progress on the same line
            sys.stdout.write(f"Processing sector {sector}\r")
            sys.stdout.flush()

            # Move to the next sector
            sector += 1

    print("\nProcessing complete!")  # Indicate that processing is finished

def list_linux_disks():
    """
    List physical disks on Linux using lsblk.
    
    Returns:
        tuple: (list of disk paths, count of disks)
    """
    try:
        result = subprocess.run(['lsblk', '-d', '-n', '-o', 'NAME,SIZE'], 
                              capture_output=True, text=True, check=False)
        if result.returncode != 0:
            print("Error: Could not retrieve disk list. You may need sudo privileges.")
            return [], 0
        
        disks = []
        lines = result.stdout.strip().split('\n')
        
        print("\nDetected Disks (Linux):")
        print("-" * 40)
        for i, line in enumerate(lines):
            if line.strip():
                parts = line.split()
                disk_name = parts[0] if parts else ''
                disk_size = ' '.join(parts[1:]) if len(parts) > 1 else 'Unknown'
                disk_path = f"/dev/{disk_name}"
                disks.append(disk_path)
                print(f"{i}: {disk_path} - {disk_size}")
        
        return disks, len(disks)
    except FileNotFoundError:
        print("Error: lsblk command not found. This tool requires linux-utils.")
        return [], 0
    except Exception as e:
        print(f"Error listing disks: {e}")
        return [], 0

def list_windows_disks():
    """
    List physical disks on Windows using PowerShell.
    
    Returns:
        tuple: (list of disk paths, count of disks)
    """
    ps_command = (
        "Get-Disk | "
        "Select-Object -Property Number, FriendlyName, PartitionStyle, Size | "
        "ConvertTo-Json"
    )
    result = subprocess.run(
        ['powershell', '-NoProfile', '-Command', ps_command],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return [], 0

    output = result.stdout.strip()
    if not output:
        print("No physical disks detected.")
        return [], 0

    try:
        disk_records = _load_json_records(output)
    except json.JSONDecodeError as exc:
        print(f"Error parsing PowerShell output: {exc}")
        return [], 0

    disks = []
    print("\nDetected Disks (Windows):")
    print("-" * 60)
    for index, record in enumerate(disk_records):
        disk_number = record.get('Number')
        if disk_number is None:
            continue

        disk_path = f"\\\\.\\PhysicalDrive{disk_number}"
        disks.append(disk_path)

        friendly_name = record.get('FriendlyName') or 'Unknown Disk'
        partition_style = record.get('PartitionStyle') or 'Unknown'
        disk_size = record.get('Size') or 0
        size_gb = disk_size / (1024 ** 3) if disk_size else 0
        print(f"{index}: {disk_path} - {friendly_name} - {partition_style} - {size_gb:.2f} GB")

    return disks, len(disks)

def list_physical_disks():
    """
    List physical disks on the current operating system.
    
    Returns:
        tuple: (list of disk paths or identifiers, count of disks)
    """
    if CURRENT_OS == 'Windows':
        return list_windows_disks()
    elif CURRENT_OS == 'Linux':
        return list_linux_disks()
    else:
        print(f"Unsupported operating system: {CURRENT_OS}")
        return [], 0

# Function to select a forensic image file
def select_image_file():
    print("Please select a forensic image file...\n")
    Tk().withdraw()  # Hide the Tkinter root window
    file_path = filedialog.askopenfilename(
        title="Select Forensic Image",
        filetypes=[("Disk Image Files", "*.dd *.001 *.img *.raw *.vhd"), ("All Files", "*.*")]
    )
    if file_path:
        print(f"Selected image file: {file_path}")
        return file_path
    else:
        print("No file selected.")
        return None

def detect_partition_style(vhd_file_path):
    try:
        first_two_sectors = read_source_bytes(vhd_file_path, 0, 1024)

        # Check for GPT signature at the start of sector 1 (bytes 512-523)
        if first_two_sectors[512:520] == GPT_SIGNATURE:
            print("GPT PARTITION")
            return "GPT"

        # Check for MBR signature at the end of sector 0 (bytes 510-511)
        if first_two_sectors[510:512] == MBR_SIGNATURE:
            print("MBR PARTITION")
            return "MBR"

        # If neither signature is found, it's an unknown partition style
        return "Unknown"

    except PermissionError as e:
        error_msg = f"Permission denied accessing {vhd_file_path}. This may require administrator privileges."
        print(f"error: {error_msg}")
        return f"Error: {error_msg}"
    except FileNotFoundError as e:
        error_msg = f"File not found: {vhd_file_path}"
        print(f"error: {error_msg}")
        return f"Error: {error_msg}"
    except Exception as e:
        print(f"error {e}")
        return f"Error: {e}"

# Function to determine whether a disk uses GPT or MBR
def determine_partition_scheme(disk_number):
    source_path = normalize_source_path(disk_number)
    partition_style = detect_partition_style(source_path)
    if partition_style in {"MBR", "GPT"}:
        print(f"Disk {source_path} uses {partition_style} partition style.")
        return partition_style

    print(f"Unknown partition style for disk {source_path}.")
    return None

# Function to format hex data into readable blocks
def format_hex_data(data):
    hex_str = data.hex()
    formatted_hex = ""
    
    # Format hex output into 16-byte chunks
    for i in range(0, len(hex_str), 32):
        chunk = hex_str[i:i+32]
        hex_block = " ".join([chunk[j:j+2] for j in range(0, len(chunk), 2)])
        ascii_block = "".join([chr(int(chunk[j:j+2], 16)) if 32 <= int(chunk[j:j+2], 16) <= 126 else '.' for j in range(0, len(chunk), 2)])
        formatted_hex += f"{hex_block}  {ascii_block}\n"
    
    return formatted_hex


def print_partition_analysis(analysis_result):
    """Render a structured analysis result in the CLI."""
    source_path = analysis_result['disk']
    scheme = analysis_result['scheme']
    parsed_partitions = analysis_result.get('partitions', [])

    if scheme == "MBR":
        print(f"MBR data from {source_path}:\n")
        print(analysis_result['hex_display'])
        print("\nParsed MBR Partition Table:")
        for partition in parsed_partitions:
            print(f"\nPartition {partition['index']}:")
            print(f"  Status: {partition['status']}")
            print(f"  Partition Type: {partition['type']}")
            print(f"  Start LBA: {partition['start_lba']}")
            print(f"  Number of Sectors: {partition['sectors']}")
            print(f"  CHS Start: {partition['start_chs']}")
            print(f"  CHS End: {partition['end_chs']}")
    elif scheme == "GPT":
        print(f"GPT data from {source_path}:\n")
        print(analysis_result['hex_display'])
        print("\nParsed GPT Header Fields:")
        print(f"Partition Entry Starting LBA: {analysis_result['partition_entry_lba']}")
        print(f"Number of Partition Entries: {analysis_result['num_partition_entries']}")
        print(f"Partition Entry Size: {analysis_result['partition_entry_size']}")
        print(f"Partition Array CRC32: {analysis_result['partition_entry_array_crc32']}")

        print("\nPartition Table Entries:")
        for partition in parsed_partitions:
            print(f"\nPartition {partition['index']}:")
            print(f"  Partition Type GUID: {partition['partition_type_guid']}")
            print(f"  Unique Partition GUID: {partition['unique_partition_guid']}")
            print(f"  First LBA: {partition['first_lba']}")
            print(f"  Last LBA: {partition['last_lba']}")
            print(f"  Attributes: {partition['attributes']}")
            print(f"  Partition Name: {partition['partition_name']}")
def get_disk_size(disk_number=0):
    try:
        return get_total_sectors(disk_number)

    except Exception as e:
        print(f"Error: {e}")
# Function to extract the MBR partition table from a selected physical disk
def extract_mbr_from_disk(disk_number, partitions):
    disk_path = normalize_source_path(disk_number)

    try:
        # Initialize recovery log
        recovery_log = RecoveryLog(disk_path)
        
        # Analyze partition source
        analysis = inspect_partition_source(disk_path)
        partitions.clear()
        partitions.extend(analysis['partition_ranges'])
        print_partition_analysis(analysis)

        # Verify existing partitions
        if analysis['scheme'] == "GPT":
            for i, partition in enumerate(analysis['partitions'], 1):
                print(f"\nVerifying existing partition {i}...")
                verification = verify_partition_accessible_advanced(
                    disk_path,
                    partition['start_lba'],
                    partition['sectors']
                )
                print_partition_verification(verification, i)
                recovery_log.add_verification(
                    partition['start_lba'],
                    partition.get('filesystem', 'Unknown'),
                    verification['accessible']
                )
        else:
            for i, partition in enumerate(analysis['partitions'], 1):
                print(f"\nVerifying existing partition {i}...")
                verification = verify_partition_accessible_advanced(
                    disk_path,
                    partition['start_lba'],
                    partition['sectors']
                )
                print_partition_verification(verification, i)
                recovery_log.add_verification(
                    partition['start_lba'],
                    'Unknown',
                    verification['accessible']
                )

        # Ask user if they want to scan for deleted partitions
        scan_deleted = validate_yes_no_input("\nDo you want to scan for deleted partitions? (yes/no): ")
        
        if scan_deleted:
            # Comprehensive scan for deleted partitions
            deleted_partitions = scan_for_deleted_partitions(
                disk_path,
                partition_ranges=partitions,
                scan_limit=None  # Scan entire disk
            )
            
            if deleted_partitions:
                # Prompt for recovery
                recovered = prompt_for_partition_recovery(
                    disk_path,
                    deleted_partitions,
                    analysis['scheme'],
                    recovery_log
                )
                print(f"\n✓ Successfully recovered {recovered}/{len(deleted_partitions)} partitions")
            else:
                print("No deleted partitions found.")
        
        # Save recovery log
        save_log = validate_yes_no_input("\nSave recovery log? (yes/no): ")
        if save_log:
            recovery_log.save_to_file()
        
        # Print summary
        recovery_log.print_summary()
        
    except FileNotFoundError:
        print("Disk not found. Make sure the disk path is correct.")
    except PermissionError:
        print("Permission denied. You might need administrator privileges to read the disk.")
    except Exception as e:
        print(f"Error reading disk: {e}")

def get_image_file_size_alternative(file_path):
    try:
        return get_total_sectors(file_path)
    except FileNotFoundError:
        print("File not found. Please provide a valid file path.")
        return None
    except PermissionError:
        print("Permission denied. Ensure you have access to the file.")

def extract_mbr_gpt_from_img(image_path, partition_scheme):
    _ = partition_scheme

    try:
        # Initialize recovery log
        recovery_log = RecoveryLog(image_path)
        
        # Analyze partition source
        analysis = inspect_partition_source(image_path)
        partitions.clear()
        partitions.extend(analysis['partition_ranges'])
        print_partition_analysis(analysis)

        # Verify existing partitions
        if analysis['scheme'] == "GPT":
            for i, partition in enumerate(analysis['partitions'], 1):
                print(f"\nVerifying existing partition {i}...")
                verification = verify_partition_accessible_advanced(
                    image_path,
                    partition['start_lba'],
                    partition['sectors']
                )
                print_partition_verification(verification, i)
                recovery_log.add_verification(
                    partition['start_lba'],
                    partition.get('filesystem', 'Unknown'),
                    verification['accessible']
                )
        else:
            for i, partition in enumerate(analysis['partitions'], 1):
                print(f"\nVerifying existing partition {i}...")
                verification = verify_partition_accessible_advanced(
                    image_path,
                    partition['start_lba'],
                    partition['sectors']
                )
                print_partition_verification(verification, i)
                recovery_log.add_verification(
                    partition['start_lba'],
                    'Unknown',
                    verification['accessible']
                )

        # Ask user if they want to scan for deleted partitions
        scan_deleted = validate_yes_no_input("\nDo you want to scan for deleted partitions? (yes/no): ")
        
        if scan_deleted:
            # Comprehensive scan for deleted partitions
            deleted_partitions = scan_for_deleted_partitions(
                image_path,
                partition_ranges=partitions,
                scan_limit=None  # Scan entire disk
            )
            
            if deleted_partitions:
                # Prompt for recovery
                recovered = prompt_for_partition_recovery(
                    image_path,
                    deleted_partitions,
                    analysis['scheme'],
                    recovery_log
                )
                print(f"\n✓ Successfully recovered {recovered}/{len(deleted_partitions)} partitions")
            else:
                print("No deleted partitions found.")
        
        # Save recovery log
        save_log = validate_yes_no_input("\nSave recovery log? (yes/no): ")
        if save_log:
            recovery_log.save_to_file()
        
        # Print summary
        recovery_log.print_summary()

    except FileNotFoundError:
        print("Disk not found. Make sure the disk path is correct.")
    except PermissionError:
        print("Permission denied. You might need administrator privileges to read the disk.")
    except Exception as e:
        print(f"An error occurred: {e}")


# ========== COMPREHENSIVE DELETED PARTITION SCANNING ==========

# Additional filesystem signatures
EXFAT_SIGNATURE = b'EXFAT   '  # ExFAT OEM ID at offset 3
EXT4_SIGNATURE = b'\x53\xEF'    # EXT4 magic at offset 1080 (0x438)
EXT3_SIGNATURE = b'\x53\xEF'    # EXT3 magic at offset 1080
EXT2_SIGNATURE = b'\x53\xEF'    # EXT2 magic at offset 1080

def read_fat32_size(disk_path, start_lba, sector_size=512):
    """
    Extract total sectors from FAT32 boot sector.
    For FAT32, total sectors can be at offset 0x20 (32 bits) or 0x13 (16 bits for FAT12/16).
    """
    try:
        with open(normalize_source_path(disk_path), 'rb') as f:
            boot_pos = start_lba * sector_size
            f.seek(boot_pos + 0x20)
            fat32_sectors = struct.unpack('<I', f.read(4))[0]
            
            if fat32_sectors == 0:
                # Try 16-bit value at 0x13
                f.seek(boot_pos + 0x13)
                fat32_sectors = struct.unpack('<H', f.read(2))[0]
            
            return fat32_sectors if fat32_sectors > 0 else None
    except Exception as e:
        print(f"Error reading FAT32 size: {e}")
        return None

def read_exfat_size(disk_path, start_lba, sector_size=512):
    """
    Extract total sectors from exFAT boot sector.
    Total sectors at offset 0x48 (8 bytes).
    """
    try:
        with open(normalize_source_path(disk_path), 'rb') as f:
            boot_pos = start_lba * sector_size
            f.seek(boot_pos + 0x48)
            exfat_sectors = struct.unpack('<Q', f.read(8))[0]
            return exfat_sectors if exfat_sectors > 0 else None
    except Exception as e:
        print(f"Error reading exFAT size: {e}")
        return None

def read_ext_size(disk_path, start_lba, sector_size=512):
    """
    Extract total blocks from EXT2/3/4 superblock.
    Total blocks at offset 4 (4 bytes) in superblock (at sector 1 or 0x400).
    """
    try:
        with open(normalize_source_path(disk_path), 'rb') as f:
            # EXT superblock starts at byte offset 1024
            super_pos = start_lba * sector_size + 1024
            f.seek(super_pos + 4)
            ext_blocks = struct.unpack('<I', f.read(4))[0]
            return ext_blocks if ext_blocks > 0 else None
    except Exception as e:
        print(f"Error reading EXT size: {e}")
        return None

def detect_filesystem_type(boot_data):
    """
    Detect filesystem type from boot sector data.
    Returns tuple: (filesystem_type, confidence_score)
    """
    detections = []
    
    # Check NTFS
    if boot_data[:8] == NTFS_SIGNATURE:
        detections.append(('NTFS', 100))
    
    # Check FAT32 - has jump instruction and MSDOS at offset 3
    if boot_data[0:1] in [b'\xEB', b'\xE9'] and boot_data[3:11] == b'MSDOS5.0':
        detections.append(('FAT32', 95))
    elif boot_data[0:1] in [b'\xEB', b'\xE9'] and b'FAT' in boot_data[54:62]:
        detections.append(('FAT16', 90))
    elif boot_data[0:1] in [b'\xEB', b'\xE9'] and b'FAT12' in boot_data[54:62]:
        detections.append(('FAT12', 85))
    
    # Check exFAT
    if boot_data[3:11] == EXFAT_SIGNATURE:
        detections.append(('exFAT', 98))
    
    # Check EXT4/EXT3/EXT2
    if len(boot_data) > 1082 and boot_data[1080:1082] == EXT4_SIGNATURE:
        # Additional check: EXT4 has feature flags at offset 0x460
        detections.append(('EXT4', 95))
    elif len(boot_data) > 1082 and boot_data[1080:1082] == EXT3_SIGNATURE:
        detections.append(('EXT3', 90))
    elif len(boot_data) > 1082 and boot_data[1080:1082] == EXT2_SIGNATURE:
        detections.append(('EXT2', 85))
    
    # Check HFS+ (macOS) - signature at offset 0
    if boot_data[0:2] in [b'H+', b'HX']:
        detections.append(('HFS+', 90))
    
    if detections:
        return max(detections, key=lambda x: x[1])
    
    return (None, 0)

def scan_for_deleted_partitions(disk_path, partition_ranges=None, sector_size=512, scan_limit=None):
    """
    Comprehensively scan for deleted partitions by looking for filesystem signatures.
    
    Args:
        disk_path (str): Path to disk or image
        partition_ranges (list): List of existing partition ranges to skip
        sector_size (int): Sector size (default 512)
        scan_limit (int): Maximum sectors to scan (None = all)
    
    Returns:
        list: List of detected deleted partitions with details
    """
    deleted_partitions = []
    
    try:
        total_sectors = get_total_sectors(disk_path, sector_size)
        if scan_limit:
            total_sectors = min(total_sectors, scan_limit)
        
        print(f"\n=== Scanning for deleted partitions ({total_sectors} sectors) ===")
        
        # Build list of occupied sectors
        occupied_ranges = []
        if partition_ranges:
            occupied_ranges = partition_ranges
        
        sector = 0
        checked_sectors = set()
        
        while sector < total_sectors:
            # Skip occupied partition ranges
            skip = False
            for part_range in occupied_ranges:
                if part_range.start_lba <= sector <= part_range.end_lba:
                    sector = part_range.end_lba + 1
                    skip = True
                    break
            
            if skip:
                continue
            
            # Skip if already checked nearby
            if sector in checked_sectors:
                sector += 1
                continue
            
            try:
                # Read boot sector
                boot_data = read_source_bytes(disk_path, sector * sector_size, sector_size)
                
                if len(boot_data) < sector_size:
                    sector += 1
                    continue
                
                # Detect filesystem
                fs_type, confidence = detect_filesystem_type(boot_data)
                
                if fs_type and confidence >= 85:
                    # Get size based on filesystem type
                    size = None
                    if fs_type == 'NTFS':
                        size = read_ntfs_offset(disk_path, sector)
                    elif fs_type in ['FAT32', 'FAT16', 'FAT12']:
                        size = read_fat32_size(disk_path, sector)
                    elif fs_type == 'exFAT':
                        size = read_exfat_size(disk_path, sector)
                    elif fs_type in ['EXT2', 'EXT3', 'EXT4']:
                        size = read_ext_size(disk_path, sector)
                    
                    if size and size > 0:
                        deleted_part = {
                            'start_lba': sector,
                            'sectors': size,
                            'end_lba': sector + size - 1,
                            'filesystem': fs_type,
                            'confidence': confidence,
                            'boot_signature': boot_data[0:8].hex()
                        }
                        deleted_partitions.append(deleted_part)
                        
                        print(f"  ✓ {fs_type} partition found at LBA {sector} "
                              f"({size} sectors, confidence: {confidence}%)")
                        
                        # Mark sectors as checked to avoid duplicates
                        for s in range(sector, min(sector + size, total_sectors)):
                            checked_sectors.add(s)
                        
                        sector += size
                        continue
                
            except Exception as e:
                pass  # Continue scanning on error
            
            # Progress indicator
            if sector % 10000 == 0:
                sys.stdout.write(f"  Scanned {sector}/{total_sectors} sectors\r")
                sys.stdout.flush()
            
            sector += 1
        
        print(f"\nScan complete! Found {len(deleted_partitions)} potential deleted partition(s)")
        return deleted_partitions
        
    except Exception as e:
        print(f"Error scanning for deleted partitions: {e}")
        return []


def check_partition_deleted(disk_path, sector, sector_size=512):
    """
    Check if the NTFS partition is deleted by analyzing the immediate next sector.
    """
    try:
        with open(normalize_source_path(disk_path), 'rb') as f:
            # Read the next 32 bytes of the following sector
            f.seek((sector + 1) * sector_size)
            next_32_bytes = f.read(32)

            # Define the pattern to match
            pattern = (
                b'\x07\x00\x42\x00\x4F\x00\x4F\x00\x54\x00\x4D\x00\x47\x00\x52\x00'
                b'\x04\x00\x24\x00\x49\x00\x33\x00\x30\x00\x00\xD4\x00\x00\x00\x24'
            )

            if next_32_bytes.startswith(pattern):
                print(f"Deleted partition marker detected in sector {sector + 1}.")
                return sector + 1  # Return the offset of the deleted partition marker
            else:
                return None
    except Exception as e:
        print(f"Error while checking for deleted partition: {e}")
        return None
#ntfs speceifc dkedted partitoin
# def process_sectors_with_partition_check(disk_path, total_sectors, partitions, sector_size=512):
#     """
#     Extended process_sectors function to include NTFS-specific deleted partition detection.
#     """
#     sector = 0
#     partition_idx = 0
#     deleted_sectors = []

#     while sector < total_sectors:
#         if partition_idx < len(partitions) and partitions[partition_idx].start_lba <= sector <= partitions[partition_idx].end_lba:
#             sector = partitions[partition_idx].end_lba + 1
#             partition_idx += 1
#         else:
#             # Read the first 8 bytes of the sector
#             sector_data = read_first_8_bytes(disk_path, sector, sector_size)

#             if sector_data == NTFS_SIGNATURE:
#                 print(f"NTFS signature detected at sector {sector}. Checking for deleted marker...")
#                 deleted_marker_sector = check_partition_deleted(disk_path, sector, sector_size)
#                 if deleted_marker_sector is not None:
#                     deleted_sectors.append(deleted_marker_sector)

#             # Progress update
#             sys.stdout.write(f"Processing sector {sector}\r")
#             sys.stdout.flush()
#             sector += 1

#     # Final output after processing all sectors
#     if deleted_sectors:
#         print("\nDeleted partition markers detected at the following sectors:")
#         for deleted_sector in deleted_sectors:
#             print(f"  - Sector {deleted_sector}")
#     else:
#         print("\nNo deleted partition markers found.")


# ========== RECOVERY STATUS & LOGGING ==========

class RecoveryLog:
    """Track and log partition recovery operations."""
    
    def __init__(self, disk_path):
        self.disk_path = disk_path
        self.timestamp = __import__('datetime').datetime.now()
        self.recoveries = []
        self.verifications = []
        self.errors = []
    
    def add_recovery(self, partition_type, start_lba, sectors, success, details=""):
        """Log a partition recovery attempt."""
        self.recoveries.append({
            'type': partition_type,
            'start_lba': start_lba,
            'sectors': sectors,
            'success': success,
            'details': details,
            'timestamp': __import__('datetime').datetime.now()
        })
    
    def add_verification(self, start_lba, filesystem, accessible, details=""):
        """Log a partition verification."""
        self.verifications.append({
            'start_lba': start_lba,
            'filesystem': filesystem,
            'accessible': accessible,
            'details': details,
            'timestamp': __import__('datetime').datetime.now()
        })
    
    def add_error(self, error_msg):
        """Log an error."""
        self.errors.append({
            'message': error_msg,
            'timestamp': __import__('datetime').datetime.now()
        })
    
    def print_summary(self):
        """Print recovery session summary."""
        print("\n" + "="*60)
        print("RECOVERY SESSION SUMMARY")
        print("="*60)
        print(f"Disk: {self.disk_path}")
        print(f"Session Start: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        if self.recoveries:
            successful = sum(1 for r in self.recoveries if r['success'])
            print(f"Partition Recoveries: {len(self.recoveries)} total")
            print(f"  ✓ Successful: {successful}")
            print(f"  ✗ Failed: {len(self.recoveries) - successful}")
            
            print("\nRecovery Details:")
            for i, rec in enumerate(self.recoveries, 1):
                status = "✓" if rec['success'] else "✗"
                print(f"  {i}. [{status}] {rec['type']}: LBA {rec['start_lba']} ({rec['sectors']} sectors)")
                if rec['details']:
                    print(f"      {rec['details']}")
        else:
            print("No partition recoveries performed.")
        
        print()
        
        if self.verifications:
            accessible = sum(1 for v in self.verifications if v['accessible'])
            print(f"Partition Verifications: {len(self.verifications)} total")
            print(f"  ✓ Accessible: {accessible}")
            print(f"  ✗ Not Accessible: {len(self.verifications) - accessible}")
            
            print("\nVerification Details:")
            for i, ver in enumerate(self.verifications, 1):
                status = "✓" if ver['accessible'] else "✗"
                print(f"  {i}. [{status}] {ver['filesystem']}: LBA {ver['start_lba']}")
                if ver['details']:
                    print(f"      {ver['details']}")
        else:
            print("No partition verifications performed.")
        
        print()
        
        if self.errors:
            print(f"Errors Encountered: {len(self.errors)}")
            for i, err in enumerate(self.errors, 1):
                print(f"  {i}. {err['message']}")
        else:
            print("No errors encountered.")
        
        print("="*60 + "\n")
    
    def save_to_file(self, output_file=None):
        """Save recovery log to JSON file."""
        if not output_file:
            output_file = f"recovery_log_{self.timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        
        log_data = {
            'disk': self.disk_path,
            'timestamp': self.timestamp.isoformat(),
            'recoveries': self.recoveries,
            'verifications': self.verifications,
            'errors': self.errors,
            'summary': {
                'total_recoveries': len(self.recoveries),
                'successful_recoveries': sum(1 for r in self.recoveries if r['success']),
                'total_verifications': len(self.verifications),
                'accessible_partitions': sum(1 for v in self.verifications if v['accessible']),
                'total_errors': len(self.errors)
            }
        }
        
        try:
            with open(output_file, 'w') as f:
                json.dump(log_data, f, indent=2, default=str)
            print(f"✓ Recovery log saved to: {output_file}")
            return output_file
        except Exception as e:
            print(f"✗ Error saving recovery log: {e}")
            return None


def prompt_for_partition_recovery(disk_path, deleted_partitions, partition_scheme, recovery_log):
    """
    Prompt user to recover detected deleted partitions.
    
    Args:
        disk_path (str): Path to disk or image
        deleted_partitions (list): List of detected deleted partitions
        partition_scheme (str): 'MBR' or 'GPT'
        recovery_log (RecoveryLog): Log object for tracking
    
    Returns:
        int: Number of successfully recovered partitions
    """
    if not deleted_partitions:
        print("No deleted partitions detected for recovery.")
        return 0
    
    print(f"\n{'='*60}")
    print(f"DETECTED {len(deleted_partitions)} DELETED PARTITION(S)")
    print(f"{'='*60}")
    
    for i, part in enumerate(deleted_partitions, 1):
        print(f"\n{i}. {part['filesystem']} Partition")
        print(f"   Start LBA: {part['start_lba']}")
        print(f"   Size: {part['sectors']} sectors ({part['sectors'] * 512 / (1024**3):.2f} GB)")
        print(f"   Confidence: {part.get('confidence', 'N/A')}%")
    
    print(f"\n{'='*60}")
    
    recovered_count = 0
    
    for i, part in enumerate(deleted_partitions, 1):
        print(f"\nRecover partition {i}? (yes/no/skip all):", end=" ")
        choice = input().strip().lower()
        
        if choice in ['no', 'n']:
            continue
        elif choice in ['skip', 'skip all']:
            break
        elif choice not in ['yes', 'y']:
            continue
        
        try:
            print(f"\n  Recovering {part['filesystem']} partition...")
            
            if part['filesystem'] == 'NTFS':
                if partition_scheme == 'MBR':
                    success = recover_deleted_ntfs_mbr(disk_path, part)
                else:
                    success = recover_deleted_ntfs_gpt(disk_path, part)
            
            elif part['filesystem'] in ['FAT32', 'FAT16', 'FAT12']:
                if partition_scheme == 'MBR':
                    success = recover_deleted_fat32_mbr(disk_path, part)
                else:
                    success = recover_deleted_fat32_gpt(disk_path, part)
            
            elif part['filesystem'] == 'exFAT':
                if partition_scheme == 'MBR':
                    success = recover_deleted_exfat_mbr(disk_path, part)
                else:
                    success = recover_deleted_exfat_gpt(disk_path, part)
            
            elif part['filesystem'] in ['EXT2', 'EXT3', 'EXT4']:
                if partition_scheme == 'MBR':
                    success = recover_deleted_ext_mbr(disk_path, part)
                else:
                    success = recover_deleted_ext_gpt(disk_path, part)
            
            else:
                print(f"  ✗ Unsupported filesystem: {part['filesystem']}")
                recovery_log.add_recovery(part['filesystem'], part['start_lba'], 
                                        part['sectors'], False, "Unsupported filesystem")
                continue
            
            if success:
                recovered_count += 1
                print(f"  ✓ Partition {i} recovered successfully")
                recovery_log.add_recovery(part['filesystem'], part['start_lba'], 
                                        part['sectors'], True)
                
                # Verify accessibility
                print(f"  Verifying accessibility...")
                verification = verify_partition_accessible_advanced(disk_path, part['start_lba'], 
                                                                   part['sectors'])
                print_partition_verification(verification, i)
                recovery_log.add_verification(part['start_lba'], part['filesystem'], 
                                            verification['accessible'])
            else:
                recovery_log.add_recovery(part['filesystem'], part['start_lba'], 
                                        part['sectors'], False, "Recovery failed")
        
        except Exception as e:
            print(f"  ✗ Error recovering partition {i}: {e}")
            recovery_log.add_error(f"Partition {i} recovery: {e}")
    
    return recovered_count


def recover_deleted_ntfs_mbr(disk_path, deleted_partition):
    """Recover deleted NTFS in MBR."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        partition_entry = create_partition_entry(start_lba, num_sectors, 0x07, False)
        write_partition_entry(disk_path, partition_entry)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def recover_deleted_ntfs_gpt(disk_path, deleted_partition):
    """Recover deleted NTFS in GPT."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        partition_entry = create_gpt_partition_entry(start_lba, num_sectors, "ntfs")
        write_partition_entry_to_gpt(disk_path, partition_entry)
        crc = calculate_gpt_crc32_from_sector2(disk_path)
        write_partitioncrc32_to_sector1(disk_path, crc)
        calculate_and_write_gpt_header_checksum(disk_path)
        write_partition_entry_to_backup_gpt(disk_path, partition_entry)
        write_partitioncrc32_to_second_last_sector(disk_path, crc)
        calculate_and_write_backup_gpt_header_checksum(disk_path)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def recover_deleted_exfat_mbr(disk_path, deleted_partition):
    """Recover deleted exFAT in MBR."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        partition_entry = create_partition_entry(start_lba, num_sectors, 0x07, False)
        write_partition_entry(disk_path, partition_entry)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def recover_deleted_exfat_gpt(disk_path, deleted_partition):
    """Recover deleted exFAT in GPT."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        exfat_guid = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
        partition_type_guid = uuid.UUID(exfat_guid)
        partition_guid = uuid.uuid4()
        last_lba = start_lba + num_sectors - 1
        attributes = 0
        name = "exFAT Recovery"
        name_bytes = name.encode('utf-16le')
        name_padded = name_bytes.ljust(72, b'\x00')
        
        gpt_partition_entry = struct.pack(
            "<16s16sQQQ72s",
            partition_type_guid.bytes_le,
            partition_guid.bytes_le,
            start_lba,
            last_lba,
            attributes,
            name_padded
        )
        
        write_partition_entry_to_gpt(disk_path, gpt_partition_entry)
        crc = calculate_gpt_crc32_from_sector2(disk_path)
        write_partitioncrc32_to_sector1(disk_path, crc)
        calculate_and_write_gpt_header_checksum(disk_path)
        write_partition_entry_to_backup_gpt(disk_path, gpt_partition_entry)
        write_partitioncrc32_to_second_last_sector(disk_path, crc)
        calculate_and_write_backup_gpt_header_checksum(disk_path)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def recover_deleted_ext_mbr(disk_path, deleted_partition):
    """Recover deleted EXT in MBR."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        partition_entry = create_partition_entry(start_lba, num_sectors, 0x83, False)
        write_partition_entry(disk_path, partition_entry)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def recover_deleted_ext_gpt(disk_path, deleted_partition):
    """Recover deleted EXT in GPT."""
    try:
        start_lba = deleted_partition['start_lba']
        num_sectors = deleted_partition['sectors']
        linux_guid = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
        partition_type_guid = uuid.UUID(linux_guid)
        partition_guid = uuid.uuid4()
        last_lba = start_lba + num_sectors - 1
        attributes = 0
        name = "EXT Recovery"
        name_bytes = name.encode('utf-16le')
        name_padded = name_bytes.ljust(72, b'\x00')
        
        gpt_partition_entry = struct.pack(
            "<16s16sQQQ72s",
            partition_type_guid.bytes_le,
            partition_guid.bytes_le,
            start_lba,
            last_lba,
            attributes,
            name_padded
        )
        
        write_partition_entry_to_gpt(disk_path, gpt_partition_entry)
        crc = calculate_gpt_crc32_from_sector2(disk_path)
        write_partitioncrc32_to_sector1(disk_path, crc)
        calculate_and_write_gpt_header_checksum(disk_path)
        write_partition_entry_to_backup_gpt(disk_path, gpt_partition_entry)
        write_partitioncrc32_to_second_last_sector(disk_path, crc)
        calculate_and_write_backup_gpt_header_checksum(disk_path)
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

# Main function to drive the tool
def main():
    print()
    print("="*50)
    print("  Partition Recovery Tool")
    print(f"  Operating System: {CURRENT_OS}")
    print("="*50)
    print()
    print("0. Analyze Live System")
    print("1. Analyze Forensic Image File")
    print()
    
    choice = input("Enter your choice (0 or 1): ")
    global scantype
    try:
        scantype = int(choice)
    except ValueError:
        print("Invalid choice. Exiting.")
        return
    
    if choice == '0':
        if CURRENT_OS == 'Linux':
            print("\n⚠ WARNING: Analyzing live Linux disks requires ROOT privileges")
            print("   For safety, consider creating a forensic image first.\n")
        
        print("You chose: Analyze Live System\n")
        disks, num_disks = list_physical_disks()
        print()
        print(f"Detected {num_disks} physical disk(s).")
        if disks:
            disk_choice = input("\nChoose a disk number to analyze (0, 1, 2, etc.): ")
            try:
                disk_choice = int(disk_choice)
                if 0 <= disk_choice < len(disks):
                    extract_mbr_from_disk(disks[disk_choice], partitions)
                else:
                    print("Invalid disk number.")
            except ValueError:
                print("Invalid input.")
        else:
            print("\nNo disks detected. Exiting.")
            
    elif choice == '1':
        print("\nYou chose: Analyze Forensic Image File\n")
        image_file = select_image_file()
        if image_file:
            print("\nForensic image file loaded. Proceeding with further analysis...")
            partstyle = detect_partition_style(image_file)
            extract_mbr_gpt_from_img(image_file, partstyle)
        else:
            print("\nNo file loaded. Exiting.")
    
    else:
        print("\nInvalid choice. Exiting.")
    
    print("\n" + "="*50)
    print("Analysis complete.")  
    print("="*50)

# Run the main function
if __name__ == "__main__":
    main()
