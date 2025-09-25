#!/usr/bin/env python3
"""
Manual DBF Creation from CSV

Since the DBF libraries have compatibility issues, this creates DBF files
by manually copying the structure and replacing data.
"""

import os
import sys
import csv
import shutil
import struct
import argparse
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
except ImportError:
    logger.error("Required package not installed: pip install dbfread")
    sys.exit(1)


def create_empty_dbf_template(template_dbf_path: str, output_dbf_path: str):
    """Create an empty DBF file by copying the template structure."""
    # Copy the template DBF file
    shutil.copy2(template_dbf_path, output_dbf_path)
    
    # Now we need to truncate it to remove all records but keep the header
    with open(output_dbf_path, 'r+b') as f:
        # Read the header to find where data starts
        f.seek(8)  # Skip to header length position
        header_length = struct.unpack('<H', f.read(2))[0]
        
        # Set number of records to 0
        f.seek(4)
        f.write(struct.pack('<L', 0))  # Zero records
        
        # Truncate file at end of header
        f.seek(header_length)
        f.truncate()
        
        # Add the EOF marker
        f.write(b'\x1A')


def manual_csv_to_dbf_converter(csv_path: str, dbf_path: str, template_dbf: str):
    """Convert CSV to DBF by manually managing the binary format."""
    try:
        # Read the CSV data
        with open(csv_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            csv_records = list(reader)
        
        if not csv_records:
            logger.warning(f"No records in {csv_path}")
            return False
        
        # Get field info from template
        try:
            template = DBF(template_dbf, encoding='utf-8')
        except UnicodeDecodeError:
            template = DBF(template_dbf, encoding='latin1')
        
        logger.info(f"Converting {len(csv_records)} records from {Path(csv_path).name}")
        
        # Create empty template
        create_empty_dbf_template(template_dbf, dbf_path)
        
        # Now manually add records to the DBF file
        with open(dbf_path, 'r+b') as f:
            # Read header info
            f.seek(8)
            header_length = struct.unpack('<H', f.read(2))[0]
            f.seek(10)
            record_length = struct.unpack('<H', f.read(2))[0]
            
            # Update record count
            f.seek(4)
            f.write(struct.pack('<L', len(csv_records)))
            
            # Move to end of header (start of data)
            f.seek(header_length)
            
            # Write each record
            for csv_record in csv_records:
                record_data = bytearray(record_length)
                record_data[0] = ord(' ')  # Not deleted marker
                
                pos = 1  # Start after the deletion marker
                
                for field in template.fields:
                    field_name = field.name
                    field_length = field.length
                    field_type = field.type
                    
                    # Get value from CSV
                    csv_value = csv_record.get(field_name, '')
                    
                    if field_type == 'C':  # Character
                        # Convert to bytes and pad with spaces
                        value_str = str(csv_value) if csv_value else ''
                        value_bytes = value_str.encode('latin1', errors='replace')[:field_length]
                        value_bytes = value_bytes.ljust(field_length, b' ')
                        record_data[pos:pos+field_length] = value_bytes
                    
                    elif field_type == 'N':  # Numeric
                        # Convert to right-aligned string
                        try:
                            if csv_value == '' or csv_value is None:
                                num_value = 0
                            else:
                                num_value = float(csv_value) if '.' in str(csv_value) else int(csv_value)
                            
                            decimal_count = getattr(field, 'decimal_count', 0)
                            if decimal_count > 0:
                                format_str = f"{{:>{field_length}.{decimal_count}f}}"
                            else:
                                format_str = f"{{:>{field_length}d}}"
                            
                            value_str = format_str.format(num_value)
                        except (ValueError, TypeError):
                            value_str = '0'.rjust(field_length)
                        
                        value_bytes = value_str.encode('latin1')[:field_length]
                        record_data[pos:pos+field_length] = value_bytes
                    
                    elif field_type == 'L':  # Logical
                        if isinstance(csv_value, str):
                            logical_value = b'T' if csv_value.upper() in ['T', 'TRUE', 'Y', 'YES', '1'] else b'F'
                        else:
                            logical_value = b'T' if csv_value else b'F'
                        record_data[pos] = logical_value[0]
                    
                    elif field_type == 'D':  # Date
                        # For now, just pad with spaces (dates need special formatting)
                        value_bytes = str(csv_value).encode('latin1')[:field_length].ljust(field_length, b' ')
                        record_data[pos:pos+field_length] = value_bytes
                    
                    pos += field_length
                
                # Write the record
                f.write(record_data)
            
            # Write EOF marker
            f.write(b'\x1A')
        
        logger.info(f"Successfully created {dbf_path} with {len(csv_records)} records")
        return True
        
    except Exception as e:
        logger.error(f"Error converting {csv_path}: {e}")
        if os.path.exists(dbf_path):
            try:
                os.remove(dbf_path)
            except:
                pass
        return False


def convert_directory_manual(template_dbf: str, csv_directory: str, cleanup: bool = False):
    """Convert all CSV files using manual approach."""
    csv_dir = Path(csv_directory)
    if not csv_dir.exists():
        raise FileNotFoundError(f"Directory not found: {csv_directory}")
    
    csv_files = sorted(list(csv_dir.glob("*.csv")))
    if not csv_files:
        logger.warning(f"No CSV files found in {csv_directory}")
        return []
    
    logger.info(f"Found {len(csv_files)} CSV files to convert")
    
    converted_files = []
    for csv_file in csv_files:
        dbf_file = csv_file.with_suffix('.dbf')
        
        logger.info(f"Converting {csv_file.name} -> {dbf_file.name}")
        
        if manual_csv_to_dbf_converter(str(csv_file), str(dbf_file), template_dbf):
            converted_files.append(str(dbf_file))
            
            if cleanup:
                try:
                    csv_file.unlink()
                    logger.info(f"Deleted {csv_file.name}")
                except Exception as e:
                    logger.warning(f"Could not delete {csv_file.name}: {e}")
        else:
            logger.error(f"Failed to convert {csv_file.name}")
    
    return converted_files


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Convert CSV files to DBF using manual binary approach",
        epilog="""
Examples:
  python manual_csv_to_dbf.py 117.DBF ./dbf_output/
  python manual_csv_to_dbf.py 117.DBF ./dbf_output/ --cleanup
        """
    )
    
    parser.add_argument('template_dbf', help='Original DBF file (template)')
    parser.add_argument('csv_directory', help='Directory with CSV files')
    parser.add_argument('--cleanup', action='store_true',
                        help='Delete CSV files after conversion')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        if not os.path.exists(args.template_dbf):
            raise FileNotFoundError(f"Template DBF not found: {args.template_dbf}")
        
        converted_files = convert_directory_manual(args.template_dbf, args.csv_directory, args.cleanup)
        
        if converted_files:
            print(f"\n🎉 Successfully converted {len(converted_files)} files to DBF:")
            for filepath in converted_files:
                print(f"  ✅ {filepath}")
        else:
            print("\n❌ No files were converted successfully")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()