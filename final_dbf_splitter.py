#!/usr/bin/env python3
"""
Final DBF File Splitter

A Python script to split large DBF files into smaller DBF chunks based on row count.
Uses a more robust approach with the dbf library.
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Generator
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from dbfread import DBF
    import dbf
except ImportError:
    logger.error("Required packages not installed. Please install: pip install dbfread dbf")
    sys.exit(1)


class FinalDBFSplitter:
    """Final working class to handle DBF file splitting operations."""
    
    def __init__(self, input_file: str, output_dir: str = None):
        """Initialize the DBF splitter."""
        self.input_file = Path(input_file)
        if not self.input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")
        
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = self.input_file.parent
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.base_name = self.input_file.stem
        logger.info(f"Initialized splitter for: {self.input_file}")
        logger.info(f"Output directory: {self.output_dir}")
    
    def get_total_records(self) -> int:
        """Get the total number of records in the DBF file."""
        try:
            with DBF(str(self.input_file), encoding='utf-8') as table:
                return len(table)
        except UnicodeDecodeError:
            try:
                with DBF(str(self.input_file), encoding='latin1') as table:
                    return len(table)
            except Exception as e:
                logger.error(f"Error reading DBF file: {e}")
                raise
    
    def read_records_in_chunks(self, chunk_size: int) -> Generator[List[dict], None, None]:
        """Read DBF records in chunks."""
        try:
            encoding = 'utf-8'
            table = DBF(str(self.input_file), encoding=encoding)
        except UnicodeDecodeError:
            encoding = 'latin1'
            table = DBF(str(self.input_file), encoding=encoding)
        
        logger.info(f"Reading with encoding: {encoding}")
        
        chunk = []
        for record in table:
            chunk.append(dict(record))
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []
        
        if chunk:
            yield chunk
    
    def create_dbf_from_records(self, records: List[dict], output_path: str):
        """Create a new DBF file from records with improved error handling."""
        if not records:
            logger.warning("No records to write")
            return
        
        # Get field information from the original file
        try:
            original_table = DBF(str(self.input_file), encoding='utf-8')
        except UnicodeDecodeError:
            original_table = DBF(str(self.input_file), encoding='latin1')
        
        # Build field specifications more carefully
        fields = []
        field_names = []
        
        for field in original_table.fields:
            field_name = field.name
            field_names.append(field_name)
            field_type = field.type
            field_length = field.length
            
            # Get decimal count safely
            try:
                field_decimal = field.decimal_count if hasattr(field, 'decimal_count') else 0
            except:
                field_decimal = 0
            
            # Create field specification
            if field_type == 'C':
                fields.append((field_name, 'C', field_length))
            elif field_type == 'N':
                if field_decimal > 0:
                    fields.append((field_name, 'N', field_length, field_decimal))
                else:
                    fields.append((field_name, 'N', field_length))
            elif field_type == 'D':
                fields.append((field_name, 'D'))
            elif field_type == 'L':
                fields.append((field_name, 'L'))
            elif field_type == 'M':
                fields.append((field_name, 'M'))
            else:
                fields.append((field_name, 'C', field_length))
        
        logger.debug(f"Field specifications: {fields}")
        
        # Create new table with explicit field specifications
        new_table = None
        try:
            # Use explicit field list instead of string specification
            new_table = dbf.Table(output_path, fields)
            new_table.open(mode=dbf.READ_WRITE)
            
            # Process each record
            for i, record in enumerate(records):
                try:
                    # Build record values list
                    values = []
                    for j, field_name in enumerate(field_names):
                        original_field = original_table.fields[j]
                        raw_value = record.get(field_name)
                        
                        # Process value based on field type
                        if raw_value is None:
                            values.append(None)
                        elif original_field.type == 'C':
                            # Character field - ensure it's a clean string
                            str_val = str(raw_value) if raw_value is not None else ''
                            # Remove null bytes and control chars, truncate to field length
                            clean_val = ''.join(c for c in str_val if ord(c) >= 32 or c in '\r\n\t')
                            values.append(clean_val[:original_field.length])
                        elif original_field.type == 'N':
                            # Numeric field
                            try:
                                if isinstance(raw_value, (int, float)):
                                    values.append(raw_value)
                                elif isinstance(raw_value, str) and raw_value.strip():
                                    values.append(float(raw_value) if '.' in raw_value else int(raw_value))
                                else:
                                    values.append(0)
                            except (ValueError, TypeError):
                                values.append(0)
                        elif original_field.type == 'D':
                            values.append(raw_value)
                        elif original_field.type == 'L':
                            if isinstance(raw_value, bool):
                                values.append(raw_value)
                            elif isinstance(raw_value, str):
                                values.append(raw_value.upper() in ['T', 'TRUE', 'Y', 'YES', '1'])
                            else:
                                values.append(bool(raw_value) if raw_value is not None else False)
                        else:
                            values.append(raw_value)
                    
                    # Add record to table
                    new_table.append(values)
                    
                except Exception as e:
                    logger.error(f"Error processing record {i}: {e}")
                    logger.error(f"Record data: {record}")
                    raise
            
            logger.info(f"Created {output_path} with {len(records)} records")
            
        except Exception as e:
            logger.error(f"Error creating DBF file: {e}")
            if new_table:
                try:
                    new_table.close()
                except:
                    pass
            # Clean up partial file
            if os.path.exists(output_path):
                try:
                    os.remove(output_path)
                except:
                    pass
            raise
        finally:
            if new_table and not new_table.closed:
                new_table.close()
    
    def split_file(self, rows_per_chunk: int) -> List[str]:
        """Split the DBF file into smaller files."""
        total_records = self.get_total_records()
        logger.info(f"Total records in file: {total_records:,}")
        
        if rows_per_chunk >= total_records:
            logger.warning(f"Chunk size ({rows_per_chunk}) >= total records ({total_records}). No splitting needed.")
            return []
        
        chunks_needed = (total_records + rows_per_chunk - 1) // rows_per_chunk
        logger.info(f"Will create {chunks_needed} chunks of {rows_per_chunk} rows each")
        
        created_files = []
        chunk_number = 1
        
        for chunk_records in self.read_records_in_chunks(rows_per_chunk):
            output_filename = f"{self.base_name}_part{chunk_number:03d}.dbf"
            output_path = self.output_dir / output_filename
            
            logger.info(f"Creating chunk {chunk_number}/{chunks_needed}: {output_filename}")
            
            try:
                self.create_dbf_from_records(chunk_records, str(output_path))
                created_files.append(str(output_path))
                chunk_number += 1
            except Exception as e:
                logger.error(f"Error creating chunk {chunk_number}: {e}")
                raise
        
        logger.info(f"Successfully split file into {len(created_files)} chunks")
        return created_files


def main():
    """Main function to handle command-line usage."""
    parser = argparse.ArgumentParser(
        description="Split DBF files into smaller DBF chunks based on row count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python final_dbf_splitter.py input.dbf -r 1000
  python final_dbf_splitter.py input.dbf -r 5000 -o ./output/
        """
    )
    
    parser.add_argument('input_file', help='Path to the input DBF file')
    parser.add_argument('-r', '--rows', type=int, default=1000,
                        help='Number of rows per output file (default: 1000)')
    parser.add_argument('-o', '--output', 
                        help='Output directory (default: same as input file)')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        if args.rows <= 0:
            raise ValueError("Number of rows must be positive")
        
        splitter = FinalDBFSplitter(args.input_file, args.output)
        created_files = splitter.split_file(args.rows)
        
        if created_files:
            print(f"\nSuccessfully created {len(created_files)} DBF files:")
            for file_path in created_files:
                print(f"  - {file_path}")
        else:
            print("No files were created (file might be smaller than chunk size)")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()