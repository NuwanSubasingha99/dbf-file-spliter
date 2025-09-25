#!/usr/bin/env python3
"""
CSV to DBF Converter

Converts the CSV files created by simple_dbf_splitter.py back to DBF format.
This is a workaround for DBF library compatibility issues.
"""

import os
import sys
import argparse
import csv
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import dbf
except ImportError:
    logger.error("Required packages not installed: pip install dbfread dbf")
    sys.exit(1)


def csv_to_dbf(csv_file: str, dbf_file: str, original_dbf: str):
    """Convert CSV file to DBF using original DBF as template."""
    # Get structure from original DBF
    try:
        template = DBF(original_dbf, encoding='utf-8')
    except UnicodeDecodeError:
        template = DBF(original_dbf, encoding='latin1')
    
    # Build field specification string
    field_specs = []
    for field in template.fields:
        name = field.name
        ftype = field.type
        length = field.length
        decimal = getattr(field, 'decimal_count', 0)
        
        if ftype == 'N' and decimal > 0:
            field_specs.append(f"{name} {ftype}({length},{decimal})")
        elif ftype in ['C', 'N']:
            field_specs.append(f"{name} {ftype}({length})")
        else:
            field_specs.append(f"{name} {ftype}")
    
    field_spec = "; ".join(field_specs)
    
    # Read CSV data
    with open(csv_file, 'r', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        csv_records = list(reader)
    
    if not csv_records:
        logger.warning(f"No records in {csv_file}")
        return False
    
    # Create DBF using a minimal approach
    try:
        # Try creating with minimal field handling
        table = dbf.Table(dbf_file)
        
        # Add fields one by one
        for field in template.fields:
            if field.type == 'C':
                table.add_field(f"{field.name} C({field.length})")
            elif field.type == 'N':
                decimal = getattr(field, 'decimal_count', 0)
                if decimal > 0:
                    table.add_field(f"{field.name} N({field.length},{decimal})")
                else:
                    table.add_field(f"{field.name} N({field.length})")
            elif field.type == 'D':
                table.add_field(f"{field.name} D")
            elif field.type == 'L':
                table.add_field(f"{field.name} L")
            else:
                table.add_field(f"{field.name} C(10)")
        
        table.open()
        
        # Add records with careful data conversion
        for csv_record in csv_records:
            record_values = []
            for field in template.fields:
                field_name = field.name
                csv_value = csv_record.get(field_name, '')
                
                if field.type == 'C':
                    # Character field
                    clean_value = str(csv_value) if csv_value else ''
                    record_values.append(clean_value[:field.length])
                elif field.type == 'N':
                    # Numeric field
                    if not csv_value or csv_value == '':
                        record_values.append(0)
                    else:
                        try:
                            if '.' in str(csv_value):
                                record_values.append(float(csv_value))
                            else:
                                record_values.append(int(csv_value))
                        except (ValueError, TypeError):
                            record_values.append(0)
                else:
                    record_values.append(csv_value if csv_value else None)
            
            table.append(record_values)
        
        table.close()
        logger.info(f"Converted {csv_file} to {dbf_file} ({len(csv_records)} records)")
        return True
        
    except Exception as e:
        logger.error(f"Error converting {csv_file} to DBF: {e}")
        if os.path.exists(dbf_file):
            try:
                os.remove(dbf_file)
            except:
                pass
        return False


def convert_all_csv_to_dbf(directory: str, original_dbf: str):
    """Convert all CSV files in directory to DBF format."""
    dir_path = Path(directory)
    if not dir_path.exists():
        logger.error(f"Directory not found: {directory}")
        return []
    
    csv_files = list(dir_path.glob("*.csv"))
    if not csv_files:
        logger.error(f"No CSV files found in {directory}")
        return []
    
    logger.info(f"Found {len(csv_files)} CSV files to convert")
    
    converted_files = []
    for csv_file in csv_files:
        dbf_file = csv_file.with_suffix('.dbf')
        logger.info(f"Converting {csv_file.name} to {dbf_file.name}")
        
        if csv_to_dbf(str(csv_file), str(dbf_file), original_dbf):
            converted_files.append(str(dbf_file))
        else:
            logger.error(f"Failed to convert {csv_file.name}")
    
    return converted_files


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Convert CSV files to DBF format using original DBF as template",
        epilog="""
Examples:
  python csv_to_dbf.py original.dbf ./csv_output/
  python csv_to_dbf.py 117.DBF ./dbf_output/ --cleanup
        """
    )
    
    parser.add_argument('original_dbf', help='Path to original DBF file (used as template)')
    parser.add_argument('csv_directory', help='Directory containing CSV files to convert')
    parser.add_argument('--cleanup', action='store_true', 
                        help='Delete CSV files after successful conversion')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        converted_files = convert_all_csv_to_dbf(args.csv_directory, args.original_dbf)
        
        if converted_files:
            print(f"\nSuccessfully converted {len(converted_files)} files to DBF:")
            for filepath in converted_files:
                print(f"  - {filepath}")
            
            if args.cleanup:
                # Remove CSV files
                csv_files = list(Path(args.csv_directory).glob("*.csv"))
                for csv_file in csv_files:
                    try:
                        csv_file.unlink()
                        logger.info(f"Deleted {csv_file}")
                    except Exception as e:
                        logger.warning(f"Could not delete {csv_file}: {e}")
                print(f"\nCleaned up {len(csv_files)} CSV files")
        else:
            print("No files were converted successfully")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()