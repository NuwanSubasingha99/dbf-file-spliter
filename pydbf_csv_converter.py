#!/usr/bin/env python3
"""
CSV to DBF Converter using pydbf library

This version uses the pydbf library which should be more reliable.
"""

import os
import sys
import csv
import argparse
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import pydbf
except ImportError as e:
    logger.error(f"Required packages not installed: pip install dbfread pydbf")
    logger.error(f"Import error: {e}")
    sys.exit(1)


def get_field_definitions(template_dbf_path: str):
    """Get field definitions from template DBF file."""
    try:
        template = DBF(template_dbf_path, encoding='utf-8')
    except UnicodeDecodeError:
        template = DBF(template_dbf_path, encoding='latin1')
    
    fields = []
    for field in template.fields:
        field_info = {
            'name': field.name,
            'type': field.type,
            'length': field.length,
            'decimal_count': getattr(field, 'decimal_count', 0)
        }
        fields.append(field_info)
    
    return fields


def convert_csv_to_dbf_pydbf(csv_path: str, dbf_path: str, field_definitions: list):
    """Convert CSV to DBF using pydbf library."""
    try:
        # Read CSV data
        with open(csv_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            csv_records = list(reader)
        
        if not csv_records:
            logger.warning(f"No records in {csv_path}")
            return False
        
        logger.info(f"Converting {len(csv_records)} records from {Path(csv_path).name}")
        
        # Create DBF structure
        dbf_fields = []
        for field in field_definitions:
            if field['type'] == 'C':
                dbf_fields.append((field['name'], 'C', field['length']))
            elif field['type'] == 'N':
                if field['decimal_count'] > 0:
                    dbf_fields.append((field['name'], 'N', field['length'], field['decimal_count']))
                else:
                    dbf_fields.append((field['name'], 'N', field['length']))
            elif field['type'] == 'D':
                dbf_fields.append((field['name'], 'D', 8))
            elif field['type'] == 'L':
                dbf_fields.append((field['name'], 'L', 1))
            else:
                dbf_fields.append((field['name'], 'C', 10))
        
        # Create new DBF file
        with pydbf.Dbf(dbf_path, new=True) as dbf_file:
            # Add field definitions
            for field_def in dbf_fields:
                if len(field_def) == 3:
                    name, ftype, length = field_def
                    dbf_file.add_field(name, ftype, length)
                elif len(field_def) == 4:
                    name, ftype, length, decimal = field_def
                    dbf_file.add_field(name, ftype, length, decimal)
            
            # Add records
            for csv_record in csv_records:
                dbf_record = {}
                for field in field_definitions:
                    field_name = field['name']
                    csv_value = csv_record.get(field_name, '')
                    
                    # Convert value based on field type
                    if field['type'] == 'C':
                        dbf_record[field_name] = str(csv_value)[:field['length']] if csv_value else ''
                    elif field['type'] == 'N':
                        if csv_value == '' or csv_value is None:
                            dbf_record[field_name] = 0
                        else:
                            try:
                                if field['decimal_count'] > 0:
                                    dbf_record[field_name] = float(csv_value)
                                else:
                                    dbf_record[field_name] = int(csv_value)
                            except (ValueError, TypeError):
                                dbf_record[field_name] = 0
                    elif field['type'] == 'L':
                        if isinstance(csv_value, str):
                            dbf_record[field_name] = csv_value.upper() in ['T', 'TRUE', 'Y', 'YES', '1']
                        else:
                            dbf_record[field_name] = bool(csv_value)
                    else:
                        dbf_record[field_name] = csv_value
                
                dbf_file.append(dbf_record)
        
        logger.info(f"Successfully created {dbf_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error converting {csv_path}: {e}")
        return False


def convert_all_csv_files(template_dbf: str, csv_directory: str, cleanup: bool = False):
    """Convert all CSV files in directory to DBF."""
    csv_dir = Path(csv_directory)
    if not csv_dir.exists():
        raise FileNotFoundError(f"Directory not found: {csv_directory}")
    
    # Get field definitions from template
    field_definitions = get_field_definitions(template_dbf)
    logger.info(f"Template fields: {[f['name'] for f in field_definitions]}")
    
    # Find CSV files
    csv_files = sorted(list(csv_dir.glob("*.csv")))
    if not csv_files:
        logger.warning(f"No CSV files found in {csv_directory}")
        return []
    
    logger.info(f"Found {len(csv_files)} CSV files to convert")
    
    converted_files = []
    for csv_file in csv_files:
        dbf_file = csv_file.with_suffix('.dbf')
        
        logger.info(f"Processing {csv_file.name} -> {dbf_file.name}")
        
        if convert_csv_to_dbf_pydbf(str(csv_file), str(dbf_file), field_definitions):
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
        description="Convert CSV files to DBF using pydbf library",
        epilog="""
Examples:
  python pydbf_csv_converter.py 117.DBF ./dbf_output/
  python pydbf_csv_converter.py 117.DBF ./dbf_output/ --cleanup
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
        converted_files = convert_all_csv_files(args.template_dbf, args.csv_directory, args.cleanup)
        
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