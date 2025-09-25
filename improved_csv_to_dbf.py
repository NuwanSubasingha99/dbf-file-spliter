#!/usr/bin/env python3
"""
CSV to DBF Converter - Improved Version

Converts CSV files back to DBF format using a more reliable approach.
"""

import os
import sys
import csv
import argparse
from pathlib import Path
import logging
from typing import Dict, List, Any

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import dbf
except ImportError:
    logger.error("Required packages not installed: pip install dbfread dbf")
    sys.exit(1)


class CSVToDBFConverter:
    """Convert CSV files to DBF format using original DBF structure."""
    
    def __init__(self, template_dbf_path: str):
        """Initialize with template DBF file."""
        self.template_dbf_path = template_dbf_path
        self.template_fields = self._get_template_fields()
    
    def _get_template_fields(self):
        """Get field definitions from template DBF."""
        try:
            template = DBF(self.template_dbf_path, encoding='utf-8')
        except UnicodeDecodeError:
            template = DBF(self.template_dbf_path, encoding='latin1')
        
        fields = []
        for field in template.fields:
            field_info = {
                'name': field.name,
                'type': field.type,
                'length': field.length,
                'decimal_count': getattr(field, 'decimal_count', 0)
            }
            fields.append(field_info)
        
        logger.info(f"Template has {len(fields)} fields: {[f['name'] for f in fields]}")
        return fields
    
    def _create_field_spec_list(self):
        """Create field specification list for dbf.Table."""
        field_specs = []
        
        for field in self.template_fields:
            name = field['name']
            ftype = field['type']
            length = field['length']
            decimal = field['decimal_count']
            
            if ftype == 'C':  # Character
                field_specs.append((name, 'C', length))
            elif ftype == 'N':  # Numeric
                if decimal > 0:
                    field_specs.append((name, 'N', length, decimal))
                else:
                    field_specs.append((name, 'N', length))
            elif ftype == 'D':  # Date
                field_specs.append((name, 'D'))
            elif ftype == 'L':  # Logical
                field_specs.append((name, 'L'))
            elif ftype == 'M':  # Memo
                field_specs.append((name, 'M'))
            else:
                # Default to character
                field_specs.append((name, 'C', 10))
        
        return field_specs
    
    def _convert_value(self, value: str, field_info: Dict) -> Any:
        """Convert CSV string value to appropriate type for DBF field."""
        if value == '' or value is None:
            if field_info['type'] == 'N':
                return 0
            else:
                return None
        
        field_type = field_info['type']
        
        try:
            if field_type == 'C':  # Character
                # Ensure string and truncate to field length
                str_value = str(value)
                return str_value[:field_info['length']]
            
            elif field_type == 'N':  # Numeric
                # Convert to number
                if '.' in str(value) or field_info['decimal_count'] > 0:
                    return float(value)
                else:
                    return int(value)
            
            elif field_type == 'D':  # Date
                # Return as-is for dates (dbfread should handle parsing)
                return value if value else None
            
            elif field_type == 'L':  # Logical
                # Convert to boolean
                if isinstance(value, str):
                    return value.upper() in ['T', 'TRUE', 'Y', 'YES', '1']
                return bool(value)
            
            else:
                return value
                
        except (ValueError, TypeError) as e:
            logger.warning(f"Error converting value '{value}' for field {field_info['name']}: {e}")
            # Return appropriate default
            if field_type == 'N':
                return 0
            elif field_type == 'L':
                return False
            else:
                return None
    
    def convert_csv_to_dbf(self, csv_path: str, dbf_path: str) -> bool:
        """Convert a single CSV file to DBF."""
        try:
            # Read CSV data
            with open(csv_path, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                csv_records = list(reader)
            
            if not csv_records:
                logger.warning(f"No records in {csv_path}")
                return False
            
            logger.info(f"Converting {len(csv_records)} records from {Path(csv_path).name}")
            
            # Create DBF using field specifications
            field_specs = self._create_field_spec_list()
            
            # Remove existing file if it exists
            if os.path.exists(dbf_path):
                os.remove(dbf_path)
            
            # Create new DBF table
            table = dbf.Table(dbf_path, field_specs)
            table.open(mode=dbf.READ_WRITE)
            
            try:
                # Process each record
                for i, csv_record in enumerate(csv_records):
                    record_values = []
                    
                    for field_info in self.template_fields:
                        field_name = field_info['name']
                        csv_value = csv_record.get(field_name, '')
                        
                        # Convert value to appropriate type
                        converted_value = self._convert_value(csv_value, field_info)
                        record_values.append(converted_value)
                    
                    # Add record to table
                    table.append(record_values)
                
                table.close()
                logger.info(f"Successfully created {dbf_path} with {len(csv_records)} records")
                return True
                
            except Exception as e:
                logger.error(f"Error adding records to DBF: {e}")
                table.close()
                if os.path.exists(dbf_path):
                    os.remove(dbf_path)
                return False
                
        except Exception as e:
            logger.error(f"Error converting {csv_path}: {e}")
            return False
    
    def convert_directory(self, csv_dir: str, cleanup: bool = False) -> List[str]:
        """Convert all CSV files in directory to DBF format."""
        csv_path = Path(csv_dir)
        
        if not csv_path.exists():
            raise FileNotFoundError(f"Directory not found: {csv_dir}")
        
        # Find all CSV files
        csv_files = list(csv_path.glob("*.csv"))
        if not csv_files:
            logger.warning(f"No CSV files found in {csv_dir}")
            return []
        
        logger.info(f"Found {len(csv_files)} CSV files to convert")
        
        converted_files = []
        
        for csv_file in sorted(csv_files):  # Sort for consistent order
            dbf_file = csv_file.with_suffix('.dbf')
            
            logger.info(f"Converting {csv_file.name} -> {dbf_file.name}")
            
            if self.convert_csv_to_dbf(str(csv_file), str(dbf_file)):
                converted_files.append(str(dbf_file))
                
                # Cleanup CSV if requested and conversion successful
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
        description="Convert CSV files to DBF format using original DBF as template",
        epilog="""
Examples:
  python improved_csv_to_dbf.py 117.DBF ./dbf_output/
  python improved_csv_to_dbf.py 117.DBF ./dbf_output/ --cleanup
        """
    )
    
    parser.add_argument('template_dbf', help='Path to original DBF file (template)')
    parser.add_argument('csv_directory', help='Directory containing CSV files')
    parser.add_argument('--cleanup', action='store_true',
                        help='Delete CSV files after successful conversion')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Validate template file
        if not os.path.exists(args.template_dbf):
            raise FileNotFoundError(f"Template DBF file not found: {args.template_dbf}")
        
        # Create converter and process files
        converter = CSVToDBFConverter(args.template_dbf)
        converted_files = converter.convert_directory(args.csv_directory, args.cleanup)
        
        if converted_files:
            print(f"\n✅ Successfully converted {len(converted_files)} files to DBF:")
            for filepath in converted_files:
                print(f"  - {filepath}")
        else:
            print("\n❌ No files were converted successfully")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()