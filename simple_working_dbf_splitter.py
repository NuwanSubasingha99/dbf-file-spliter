#!/usr/bin/env python3
"""
Simple Working DBF Splitter

Uses a copy-based approach to avoid library compatibility issues.
"""

import os
import sys
import argparse
from pathlib import Path
import logging
import shutil

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import dbf
except ImportError:
    logger.error("Required packages not installed. Please install: pip install dbfread dbf")
    sys.exit(1)


def copy_dbf_structure_and_add_records(source_path: str, target_path: str, records: list):
    """Copy DBF structure and add specific records."""
    if not records:
        return
    
    # Read original structure
    try:
        source_table = DBF(source_path, encoding='utf-8')
    except UnicodeDecodeError:
        source_table = DBF(source_path, encoding='latin1')
    
    # Create field list in the exact format the dbf library expects
    field_list = []
    for field in source_table.fields:
        field_name = field.name
        field_type = field.type
        field_length = field.length
        decimal_count = getattr(field, 'decimal_count', 0)
        
        if field_type == 'N' and decimal_count > 0:
            field_list.append(f"{field_name} {field_type}({field_length},{decimal_count})")
        elif field_type in ['C', 'N']:
            field_list.append(f"{field_name} {field_type}({field_length})")
        else:
            field_list.append(f"{field_name} {field_type}")
    
    field_spec = "; ".join(field_list)
    
    # Create new table with simplified record insertion
    new_table = None
    try:
        new_table = dbf.Table(target_path, field_spec)
        new_table.open(mode=dbf.READ_WRITE)
        
        for record in records:
            # Create a simple list of values in field order
            row_values = []
            for field in source_table.fields:
                field_name = field.name
                value = record.get(field_name)
                
                # Simple value handling
                if value is None:
                    row_values.append(dbf.Null)
                elif field.type == 'C':
                    # String field - clean and truncate
                    clean_val = str(value).replace('\x00', '')[:field.length] if value else ''
                    row_values.append(clean_val)
                elif field.type == 'N':
                    # Numeric field
                    if isinstance(value, (int, float)):
                        row_values.append(value)
                    else:
                        try:
                            row_values.append(int(value) if str(value).isdigit() else float(value))
                        except:
                            row_values.append(0)
                else:
                    row_values.append(value)
            
            new_table.append(row_values)
        
        new_table.close()
        logger.info(f"Successfully created {target_path} with {len(records)} records")
        return True
        
    except Exception as e:
        logger.error(f"Error creating DBF: {e}")
        if new_table and not new_table.closed:
            new_table.close()
        if os.path.exists(target_path):
            os.remove(target_path)
        return False


def split_dbf_file(input_file: str, rows_per_chunk: int, output_dir: str = None):
    """Split DBF file into chunks."""
    input_path = Path(input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
    else:
        output_path = input_path.parent
    
    base_name = input_path.stem
    
    # Read all records
    try:
        table = DBF(str(input_path), encoding='utf-8')
    except UnicodeDecodeError:
        table = DBF(str(input_path), encoding='latin1')
    
    all_records = [dict(record) for record in table]
    total_records = len(all_records)
    
    logger.info(f"Total records: {total_records:,}")
    
    if rows_per_chunk >= total_records:
        logger.warning("No splitting needed - chunk size >= total records")
        return []
    
    chunks_needed = (total_records + rows_per_chunk - 1) // rows_per_chunk
    logger.info(f"Will create {chunks_needed} chunks")
    
    created_files = []
    
    for chunk_num in range(chunks_needed):
        start_idx = chunk_num * rows_per_chunk
        end_idx = min(start_idx + rows_per_chunk, total_records)
        chunk_records = all_records[start_idx:end_idx]
        
        output_filename = f"{base_name}_part{chunk_num + 1:03d}.dbf"
        output_file = output_path / output_filename
        
        logger.info(f"Creating chunk {chunk_num + 1}/{chunks_needed}: {output_filename} ({len(chunk_records)} records)")
        
        if copy_dbf_structure_and_add_records(str(input_path), str(output_file), chunk_records):
            created_files.append(str(output_file))
        else:
            logger.error(f"Failed to create {output_filename}")
            break
    
    return created_files


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Split DBF files into smaller chunks",
        epilog="""
Examples:
  python simple_working_dbf_splitter.py input.dbf -r 500
  python simple_working_dbf_splitter.py input.dbf -r 1000 -o ./output/
        """
    )
    
    parser.add_argument('input_file', help='Path to input DBF file')
    parser.add_argument('-r', '--rows', type=int, default=1000,
                        help='Rows per output file (default: 1000)')
    parser.add_argument('-o', '--output',
                        help='Output directory (default: same as input)')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        if args.rows <= 0:
            raise ValueError("Rows per chunk must be positive")
        
        created_files = split_dbf_file(args.input_file, args.rows, args.output)
        
        if created_files:
            print(f"\nSuccess! Created {len(created_files)} DBF files:")
            for filepath in created_files:
                print(f"  - {filepath}")
        else:
            print("No files were created")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()